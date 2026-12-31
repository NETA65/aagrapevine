"""The GitHub issues Website update keeps (.github/workflows/update.yml, job "report"):

    python -m scripts.ops.report_issues sources      # "A content source has stopped updating"
    python -m scripts.ops.report_issues updates      # "The website update keeps failing"
    python -m scripts.ops.report_issues mornings     # "The daily quote missed the morning goal"
    python -m scripts.ops.report_issues covers       # "A magazine cover is missing"

Each issue opens when something has gone wrong twice in a row (once can be a passing hiccup — the covers issue:
once a new magazine issue has been online for a day), is edited silently while it stays wrong (GitHub e-mails
nobody about an edit) and closes by itself, with a comment, once it works again.
The job runs after every Website update run and never fails it (each step is continue-on-error). Standard library
only: the job installs no packages (python3 of the runner). `gh` (GitHub's command line, logged in with the job's
GH_TOKEN, repository GH_REPO) does the issue work.

"sources" and "updates" are the job's two first steps, moved out of the workflow in November 2026 line for line
(report_sources / report_updates are the steps' former scripts; env as the steps give it: HEALTH, SITE_URL, RUN_URL,
REPO_URL — and EVENT, ACTOR, RUN_ID, SYNC, TESTS, BUILD, PUBLISH for "updates"). tests/test_automation.py
(FailingUpdates), tests/test_morning.py, tests/test_r33_misc.py, tests/test_r25_lavina_podcast.py and
tests/test_sync_pipeline.py run them through the steps.

"mornings" — the daily-quote morning goal (config/site.yml site.morning_goal, 5:30 AM Central: the Morning check,
.github/workflows/morning.yml, puts the new day and both quotes on the site by then). Reads HEALTH (the sync job's
`health` output, one line of JSON: `quote_days` = data/site/status.json quote_days, `tz` = site.timezone, `site`)
and decides each morning the same way as /status/ (eleventy/filters/freshness.js quoteMorning): "met" when both
quotes came in by the goal, "missed" when the goal passed without both, "pending" before the goal. Only while the
outside morning alarm is set up (HEALTH `alarm` = config/site.yml site.morning_alarm: true — GitHub's own schedule
alone can run hours late): two missed mornings in a row open the issue (the alarm at cron-job.org has usually
stopped: docs/OPERATIONS.md → "Set up the cron-job.org alarm later") — only mornings whose goal came after the
alarm was switched on (HEALTH `alarm_since` = status.json morning_alarm_since, when a build first saw it on; not
known → every morning counts), so switching it on never opens the issue at once over the mornings before. The
first morning that meets the goal closes an open issue, alarm or not.

"covers" (round 49) — a new issue of Grapevine or La Viña whose cover is not in the committee's Drive covers archive
(photos/AAGrapevine_covers/YYYY, photos/AALavina_covers/YYYY: the covers on /photos/), which only a person can fill
(the site reads Drive with an API key), or whose cover the website itself could not read from the magazine's
editor's letter (/read/ then shows the drawn placeholder). Reads HEALTH `covers` (run_summary: status.json
covers_watch — built by build_data, which works out the exact file name, the Drive folder and its link, since this
module cannot import scripts/sync — `checked`: this run read Drive in full; None when this run did not rebuild
status.json) and acts only on positive evidence: a cover is "due" when Drive is missing it on a run that read Drive
in full and the issue has been online for a day (the row's `ready`), or when the website could not read the newest
issue's cover for a while (`site_gap`). The issue names the file to save, the folder to save it in and the
publisher's full-size picture; it is edited silently while the list changes (hidden markers
`<!-- missing-covers: … -->` and `<!-- covers-detail: … -->` — never the whole body: the run's link changes every
run), gets a comment only when a new cover joins, and closes by itself once nothing is due — after a run that did
not read Drive in full, only when every cover it lists for Drive was found there.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any, Callable, Sequence
from urllib.parse import quote, unquote, urlsplit

# --------------------------------------------------------------------------- shared
Gh = Callable[..., str]


def run_gh(*args: str) -> str:
    """`gh <args>` → its output; a failure stops the step with gh's message (the step is continue-on-error)."""
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"'gh {' '.join(args[:2])}' failed: {r.stderr.strip()}")
    return r.stdout


def open_issue(gh: Gh, title: str) -> dict | None:
    """The open issue with exactly this title, or None."""
    issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "100", "--json", "number,title,body") or "[]")
    return next((i for i in issues if i.get("title") == title), None)


def moment(iso: Any) -> datetime | None:
    """An ISO instant ("2026-11-25T14:06:56Z") → an aware datetime; None for anything else."""
    try:
        t = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# --------------------------------------------------------------------------- sources
def report_sources() -> None:
    """The step 'Open, update or close the report issue': HEALTH's `stale` sources → the issue 'A content source has stopped updating'."""
    import json, os, re, subprocess

    TITLE = "A content source has stopped updating"
    h = json.loads(os.environ["HEALTH"])
    stale, limit = h.get("stale") or [], h.get("days") or 7
    # The Status page link: the live address (SITE_URL, from the Pages settings — the custom domain), else the
    # sync job's stand-in from config/site.yml (a run whose build stopped early)
    site = (os.environ.get("SITE_URL") or h.get("site") or "").rstrip("/")
    run_url, repo_url = os.environ["RUN_URL"], os.environ["REPO_URL"]
    # What the chair can do about each kind of source (everything else: generic advice).
    HINTS = {
        "drive": "check that the committee folder (config/site.yml → drive → root_folder_id) is still "
                 "shared as **Anyone with the link — Viewer** (README → section 2).",
        "instagram": "Instagram keeps refusing the site's robot. The last posts stay on the site; for a lasting "
                     "fix add the free Instagram token (README → section 10 b) or list posts by hand (section 9).",
        "area_emails": "open the Area's e-mail archive page (config/site.yml → sources.area_emails → archive_url) in a "
                       "browser: if the Area moved its Mailchimp list, its webmaster can give the new address to paste "
                       "there. The e-mails found before stay on the Bulletin page; archive_url: \"\" stops the reading.",
        "group_emails": "open the committee's Google Group (config/site.yml → links → google_group) in a private browser "
                        "window: its conversations must open without signing in (the group's settings: who can view "
                        "conversations → anyone on the web). If they do, Google changed the page or refuses the site's "
                        "robot (the problem reported then says HTTP 403 or 429): send this issue to whoever helps "
                        "with the website. The e-mails found before stay on the Bulletin page; "
                        "sources.group_emails → read: false stops the reading.",
        "writers_archive": "check the newest file in content/archive: it must keep the archive's columns, and a "
                           "file much smaller than the one used before is not used (the run summary's \"CSV "
                           "file to fix\" line says which). The archive already on the site stays meanwhile.",
        # one podcast show ("podcasts:<key>") — the others still update
        "podcasts:": "the show's feed no longer answers: open its feed address (config/site.yml → sources.podcasts "
                    "→ feed) in a browser. A show that moved to a new feed needs the new address there (its "
                    "Apple Podcasts or host page names it). Its episodes stay on the site meanwhile.",
    }
    # A source that still works but that no run has tried for a week ("not checked" in the run summary).
    UNCHECKED = ("no run has got to it for {n} days: the update stops before it (open the latest \"Nightly full "
                 "update\" run and look for the step that failed or ran out of time), or no longer runs it.")

    def hint(source):   # a source's own advice; "podcasts:<key>" (one show) takes the "podcasts:" one
        s = str(source or "")
        return (HINTS.get(s) or (HINTS.get(s.split(":")[0] + ":") if ":" in s else None)
                or "the other website may have changed or be down. Send this issue to whoever helps with the website.")

    def gh(*args):
        r = subprocess.run(["gh", *args], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"'gh {' '.join(args[:2])}' failed: {r.stderr.strip()}")
        return r.stdout

    def code(s):   # inline code: keeps "@name" in error texts from notifying GitHub users
        s = re.sub(r"\s+", " ", str(s or "")).replace("`", "'").strip()
        return f"`{s}`" if s else "—"

    issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "100",
                           "--json", "number,title,body") or "[]")
    issue = next((i for i in issues if i.get("title") == TITLE), None)

    if not stale:
        if issue:
            gh("issue", "close", str(issue["number"]), "--comment",
               f"Every content source is updating again ({run_url}). Closing automatically.")
            print(f"Closed issue #{issue['number']}")
        else:
            print(f"No source has been failing for {limit}+ days.")
        raise SystemExit(0)

    rows, todo = [], []
    for x in stale:
        when = (f"{x['updated'][:10]} ({x['days']} days ago)" if x.get("updated") and x.get("days") is not None
                else "never")
        rows.append(f"| {x['label']} | {when} | {code(x.get('error'))} |")
        todo.append(f"- **{x['label']}:** " + (UNCHECKED.format(n=x["unchecked"]) if x.get("unchecked") else hint(x.get("source"))))
    keys = sorted(str(x.get("source")) for x in stale)
    status = f"[Status page]({site}/status/) · " if site else ""
    body = "\n".join([
        f"**{len(stale)} content source(s) of the website have not updated for {limit} days or more.** "
        "The website still works and keeps showing their older items, but nothing new arrives from "
        "them until the cause is fixed.", "",
        "| Source | Last successful update | Problem reported |", "|---|---|---|", *rows, "",
        "**What to do**", "", *todo, "",
        f"{status}[Latest run]({run_url}) · [Troubleshooting]({repo_url}#15-troubleshooting)", "",
        "*This issue is updated after every Website update run and closes by itself once every "
        "source works again.*",
        f"<!-- failing-sources: {','.join(keys)} -->",
    ])

    if not issue:
        gh("issue", "create", "--title", TITLE, "--body", body)
        print("Opened a new issue:\n" + body)
        raise SystemExit(0)
    num = str(issue["number"])
    m = re.search(r"<!-- failing-sources: ([^>]*?) -->", issue.get("body") or "")
    before = set(filter(None, (m.group(1) if m else "").split(",")))
    gh("issue", "edit", num, "--body", body)       # silent: edits send no e-mail
    added = [x["label"] for x in stale if str(x.get("source")) not in before]
    if added:                                      # a comment does: only for a NEW problem
        gh("issue", "comment", num, "--body", "Now also not updating: " + ", ".join(added)
           + f". See the updated description above ({run_url}).")
    print(f"Updated issue #{num}" + (f" (new: {', '.join(added)})" if added else ""))


# --------------------------------------------------------------------------- updates
def report_updates() -> None:
    """The step 'Open, update or close the issue about failing updates': this run's job results against the previous run → 'The website update keeps failing'."""
    import json, os, re, subprocess

    TITLE = "The website update keeps failing"
    BOT = "github-actions[bot]"
    # this run's jobs (their names on the run's page) → how each ended; what to do when one fails
    JOBS = {"sync": ("Sync content + translate", os.environ.get("SYNC", "")),
            "tests": ("Test the code before publishing", os.environ.get("TESTS", "")),
            "build": ("Build website", os.environ.get("BUILD", "")),
            "publish": ("Publish to GitHub Pages", os.environ.get("PUBLISH", ""))}
    HINTS = {
        "sync": "the site data could not be built, or the data commit could not be saved — its log says which "
                "step; the site was still published with the data it had (if the other jobs worked).",
        "tests": "a change to the code broke the tests, so nothing was published (the live site keeps the version "
                 "before): the run summary lists the failing tests and says which of them read the committee's "
                 "own files — fix the change or undo it (a fix in tests/ starts a run too).",
        "build": "the website could not be built (often a text missing from src/_i18n after an edit): fix the "
                 "change or undo it; the live site keeps the version before.",
        "publish": "GitHub Pages did not take the new version — usually GitHub's own trouble: open the run and "
                   "press \"Re-run failed jobs\", or wait for the next run.",
    }
    FAILED = ("failure", "timed_out", "startup_failure")
    run_id, run_url, repo_url = os.environ["RUN_ID"], os.environ["RUN_URL"], os.environ["REPO_URL"]

    def gh(*args):
        r = subprocess.run(["gh", *args], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"'gh {' '.join(args[:2])}' failed: {r.stderr.strip()}")
        return r.stdout

    # (a job that ran out of time is "cancelled" here: this job runs only when the run itself was not cancelled)
    failed = [k for k, (_name, result) in JOBS.items() if result in ("failure", "cancelled")]
    worked = all(result == "success" for _name, result in JOBS.values())
    unattended = os.environ.get("EVENT") == "schedule" or (os.environ.get("EVENT") == "workflow_dispatch"
                                                           and os.environ.get("ACTOR") == BOT)
    issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "100", "--json", "number,title,body") or "[]")
    issue = next((i for i in issues if i.get("title") == TITLE), None)

    if worked:
        if issue:
            gh("issue", "close", str(issue["number"]), "--comment",
               f"The website update works again: this run published the site ({run_url}). Closing automatically.")
            print(f"Closed issue #{issue['number']}: the update works again.")
        else:
            print("This run worked.")
        raise SystemExit(0)
    if not failed:
        print("No job failed (" + ", ".join(f"{n}: {r or '?'}" for n, r in JOBS.values()) + ") — nothing to report.")
        raise SystemExit(0)

    # the previous Website update run that ended (not this one, still going; not one replaced or cancelled)
    runs = json.loads(gh("api", "repos/{owner}/{repo}/actions/workflows/update.yml/runs?status=completed&per_page=30")
                      or "{}").get("workflow_runs") or []
    prev = next((r for r in runs if str(r.get("id")) != run_id
                 and r.get("conclusion") not in ("cancelled", "skipped", "neutral", None)), None)
    prev_failed = bool(prev) and prev.get("conclusion") in FAILED
    what = [f"- **{JOBS[k][0]}** failed: {HINTS[k]}" for k in failed]
    keys = ",".join(failed)

    def body(n: int) -> str:
        lines = [f"**The website update has failed {n} times in a row.** The last time: [this run]({run_url}).", "",
                 *what, "",
                 "**What to do:** open the run, then the job with the red ✗: its red step says what went wrong. "
                 "The live site stays as it was published last; the Morning check reports a morning that did not "
                 "reach the site.", "",
                 f"[All Website update runs]({repo_url}/actions/workflows/update.yml) · "
                 f"[Troubleshooting]({repo_url}#15-troubleshooting)", "",
                 "*This issue is updated after every failed run and closes by itself after the next run that "
                 "works.*",
                 f"<!-- failing-jobs: {keys} --> <!-- failures: {n} -->"]
        return "\n".join(lines)

    if issue:
        old = issue.get("body") or ""
        m = re.search(r"<!-- failures: (\d+) -->", old)
        n = (int(m.group(1)) if m else 2) + 1
        gh("issue", "edit", str(issue["number"]), "--body", body(n))       # silent: edits send no e-mail
        m = re.search(r"<!-- failing-jobs: ([^>]*?) -->", old)
        new = [k for k in failed if k not in set(filter(None, (m.group(1) if m else "").split(",")))]
        if new:                                                            # a comment does: a new kind of failure
            gh("issue", "comment", str(issue["number"]), "--body",
               "Now also failing: " + ", ".join(JOBS[k][0] for k in new) + f" ({run_url}).")
        print(f"Updated issue #{issue['number']} ({n} failures in a row)")
    elif unattended and prev_failed:
        gh("issue", "create", "--title", TITLE, "--body", body(2))
        print(f"Opened the issue: this run and the previous one ({prev.get('html_url')}) failed.")
    elif unattended:
        print("This run failed, the previous one did not: no issue yet (it opens if the next run fails too).")
    else:
        print("This run failed; it was started by a person, whom GitHub e-mails about it — no issue.")


# --------------------------------------------------------------------------- mornings
MORNING_TITLE = "The daily quote missed the morning goal"
MISSED_IN_A_ROW = 2                    # like the failing-updates issue: one miss can be a passing hiccup
PUBS = (("gv", "Grapevine"), ("lv", "La Viña"))
MARKER = re.compile(r"<!-- missed-mornings: ([^>]*?) -->")


def zone(name: str | None):
    """The site's time zone (site.timezone, America/Chicago); UTC when this computer has no zone data."""
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name or "America/Chicago")
    except Exception:  # noqa: BLE001 — a missing tzdata never stops the report
        return timezone.utc


def morning_verdicts(quote_days: Any, now: datetime) -> list[dict]:
    """status.json quote_days → its days, newest first, each with `state`: "met" (both quotes came in by the
    goal), "missed" (the goal has passed without both: one came in late, or has not come in) or "pending" (the goal
    is still ahead and not both are in yet). A row without a readable day or goal is left out."""
    days = quote_days.get("days") if isinstance(quote_days, dict) else None
    out = []
    for r in days if isinstance(days, list) else []:
        if not isinstance(r, dict) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("day") or "")):
            continue
        goal = moment(r.get("goal_at"))
        if goal is None:
            continue
        seen = {p: moment(r.get(p)) for p, _name in PUBS}
        if all(seen.values()) and max(seen.values()) <= goal:
            state = "met"
        elif now > goal:
            state = "missed"
        else:
            state = "pending"
        out.append({"day": r["day"], "goal_at": goal, **seen, "state": state})
    return out


def missed_streak(verdicts: Sequence[dict]) -> tuple[list[dict], dict | None]:
    """→ (the missed mornings in a row up to the newest decided one, newest first; the newest decided morning).
    A pending morning (today before the goal) is not decided yet and is skipped."""
    decided = [v for v in verdicts if v["state"] != "pending"]
    streak = []
    for v in decided:
        if v["state"] != "missed":
            break
        streak.append(v)
    return streak, (decided[0] if decided else None)


def _clock(t: datetime | None, tz) -> str:
    if t is None:
        return "not yet"
    local = t.astimezone(tz)
    return local.strftime("%I:%M %p").lstrip("0") + (f" {local.tzname()}" if local.tzname() else "")


def _day(ymd: str) -> str:
    d = datetime.strptime(ymd, "%Y-%m-%d")
    return f"{d:%a}, {d:%b} {d.day}"


def morning_body(streak: Sequence[dict], tz, site: str, repo_url: str, run_url: str) -> str:
    rows = [f"| {_day(v['day'])} | {_clock(v['goal_at'], tz)} | "
            + " | ".join(_clock(v[p], tz) for p, _name in PUBS) + " |" for v in streak]
    goal = _clock(streak[0]["goal_at"], tz).split(" ")
    goal_s = " ".join(goal[:2])
    status = f"[Status page]({site}/status/) · " if site else ""
    return "\n".join([
        f"**The daily quotes were not on the website by the {goal_s} goal on {len(streak)} mornings in a row** "
        f"(the last: {_day(streak[0]['day'])}). The site still works; only the new day's quotes came in late.", "",
        "| Morning | Goal | " + " | ".join(f"{name} quote came in" for _p, name in PUBS) + " |",
        "|---|---|---|---|", *rows, "",
        "**What to do**", "",
        "1. **Check the morning alarm** at cron-job.org (README → 10 d, \"The morning alarm\"). Its history shows "
        "each morning's call: **401** means its GitHub key has expired — make a new one and paste it there; **404** "
        "means the address is wrong (the workflow file was renamed or the repository moved); no call at all means "
        "the alarm is switched off. GitHub's own schedule is only a backstop: it often starts hours late or not "
        "at all.",
        f"2. Open the [Morning check's runs]({repo_url}/actions/workflows/morning.yml): each morning should have a "
        "run at about 4:30 AM Central started by the alarm's owner. A red run there says what went wrong.",
        "3. If a Morning check run says *\"A daily quote is late at the source\"*, the magazine itself published "
        "late: nothing to fix on our side (the issue closes after the next good morning).", "",
        f"{status}[Morning check runs]({repo_url}/actions/workflows/morning.yml) · [Latest run]({run_url})", "",
        "*This issue is updated after every Website update run and closes by itself after the first morning whose "
        "quotes are on the site by the goal.*",
        f"<!-- missed-mornings: {','.join(sorted(v['day'] for v in streak))} -->",
    ])


def report_mornings(health: dict, gh: Gh, now: datetime, repo_url: str, run_url: str, site_url: str = "") -> str:
    """Opens, updates or closes the "missed the morning goal" issue → what it did (printed in the log)."""
    tz = zone(health.get("tz"))
    streak, newest = missed_streak(morning_verdicts(health.get("quote_days"), now))
    site = (site_url or health.get("site") or "").rstrip("/")
    issue = open_issue(gh, MORNING_TITLE)
    if newest is None:
        return "No morning to judge yet (status.json has no quote_days)."
    if newest["state"] == "met":
        if not issue:
            return f"The quotes of {newest['day']} were on the site by the goal."
        gh("issue", "close", str(issue["number"]), "--comment",
           f"The daily quotes of {_day(newest['day'])} came in by the goal "
           f"({_clock(max(newest[p] for p, _n in PUBS), tz)}). Closing automatically ({run_url}).")
        return f"Closed issue #{issue['number']}: the quotes of {newest['day']} were on time."
    if not issue and not health.get("alarm"):
        # GitHub's own schedule alone can run hours late: a missed morning is no news until the alarm is set up
        return (f"The goal was missed on {len(streak)} morning(s) in a row (the last: {newest['day']}), but no outside "
                "morning alarm is set up (config/site.yml site.morning_alarm: false) — GitHub's own schedule can run "
                "late, so no issue is opened.")
    # The alarm was switched on after some of these mornings (status.json morning_alarm_since): they blame no alarm —
    # only the mornings whose goal came after it count, and only they are listed (an issue still open from an
    # earlier time it was on keeps its mornings until one comes after the switch).
    since = moment(health.get("alarm_since"))
    fresh = [v for v in streak if since is None or v["goal_at"] > since]
    if not issue and len(fresh) < len(streak) and len(fresh) < MISSED_IN_A_ROW:
        return (f"The goal was missed on {len(streak)} morning(s) in a row (the last: {newest['day']}), but "
                f"{'only ' + str(len(fresh)) if fresh else 'none'} of them since the morning alarm was switched on "
                f"(config/site.yml site.morning_alarm, first seen {since:%Y-%m-%d %H:%M} UTC): no issue yet (it opens "
                f"after {MISSED_IN_A_ROW} missed mornings in a row with the alarm on).")
    streak = fresh or streak
    if not issue and len(streak) < MISSED_IN_A_ROW:
        return (f"The goal was missed on {newest['day']}, the morning before was not: no issue yet "
                "(it opens if the next morning misses it too).")
    body = morning_body(streak, tz, site, repo_url, run_url)
    if not issue:
        gh("issue", "create", "--title", MORNING_TITLE, "--body", body)
        return f"Opened the issue: {len(streak)} mornings in a row missed the goal.\n{body}"
    m = MARKER.search(issue.get("body") or "")
    if m and m.group(1) == ",".join(sorted(v["day"] for v in streak)):
        return f"Issue #{issue['number']} already lists these mornings."
    gh("issue", "edit", str(issue["number"]), "--body", body)          # silent: edits send no e-mail
    return f"Updated issue #{issue['number']} ({len(streak)} missed mornings in a row)."


# --------------------------------------------------------------------------- covers
COVERS_TITLE = "A magazine cover is missing"
# What the issue lists, kept between runs: "drive:gv:2027-01" (not in the committee's Drive), "site:lv:2027-01" (the
# website could not read it) — and, in the detail marker, whether the publisher's full-size picture was known
# ("drive:gv:2027-01:p", "…:-"), so the issue is edited once the magazine's site shows the cover.
COVERS_MARKER = re.compile(r"<!-- missing-covers: ([^>]*?) -->")
COVERS_DETAIL = re.compile(r"<!-- covers-detail: ([^>]*?) -->")
MAGAZINES = dict(PUBS)
_COVER_ID = re.compile(r"(gv|lv):\d{4}-\d{2}")


def cover_rows(covers: dict) -> list[dict]:
    """HEALTH covers → its issues that can be read (a mapping with an id "gv:2027-01" / "lv:2027-01"), in their order
    (newest first, Grapevine before La Viña)."""
    rows = covers.get("issues")
    return [r for r in (rows if isinstance(rows, list) else [])
            if isinstance(r, dict) and _COVER_ID.fullmatch(str(r.get("id") or ""))]


def _text(v: Any) -> str:
    """Text from the data (a Drive folder's name, the publisher's file name) for the issue's Markdown: one line, no
    character that would end a link or start a code span, and no @name that would notify a GitHub user."""
    s = re.sub(r"([\\`*\[\]<>])", r"\\\1", " ".join(str(v if v is not None else "").split()))
    return s.replace("@", "@​")


def _code(v: Any) -> str:
    """Inline code (a file name to type exactly): one line, no backtick to end it early."""
    s = " ".join(str(v if v is not None else "").split()).replace("`", "'")
    return f"`{s}`" if s else ""


def _link(u: Any) -> str:
    """A link's address from the data: http(s) only ("" otherwise), its spaces and brackets escaped so that the
    Markdown link holds together (the publisher's picture is "…/GV%20JANUARY%2027.jpg" — kept as it is)."""
    u = str(u or "").strip()
    if not re.match(r"https?://[^\s/]", u, re.I):
        return ""
    return quote(u, safe="/:?#[]@!$&'*+,;=%~")


def _picture_name(url: str) -> str:
    """The last part of a picture's address as a person reads it: "GV JANUARY 27.jpg"."""
    return unquote(urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1])


def _picture_size(v: Any) -> str:
    if (isinstance(v, (list, tuple)) and len(v) == 2
            and all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in v)):
        return f" ({v[0]} × {v[1]})"
    return ""


def _date(iso: Any, tz) -> str:
    """An ISO instant → its day in the site's time zone: "Dec 8, 2026" ("" when it is not one)."""
    t = moment(iso)
    if t is None:
        return ""
    d = t.astimezone(tz)
    return f"{d:%b} {d.day}, {d.year}"


def _cover_name(row: dict) -> str:
    """"Grapevine — January 2027" / "La Viña — January–February 2027"."""
    pub, key = row["id"].split(":", 1)
    mag = str(row.get("magazine") or MAGAZINES.get(pub, pub))
    return " ".join(f"{mag} — {row.get('label') or key}".split())


def _listed_name(entry: str, by_id: dict) -> str:
    """The name of a cover an earlier run listed ("drive:gv:2027-01"), also once it is no longer among the rows."""
    cid = entry.split(":", 1)[1]
    if cid in by_id:
        return _cover_name(by_id[cid])
    pub, key = cid.split(":", 1)
    return f"{MAGAZINES.get(pub, pub)} — {key}"


def _shown(row: dict) -> bool:
    """The website shows this issue's cover and knows its editor's letter, but not the full-size picture's address."""
    return row.get("site_cover") is True and bool(_link(row.get("letter")))


def _drive_section(row: dict, tz) -> list[str]:
    """The cover a person saves in Drive: its exact name, the folder (and the year folder to create first), the
    publisher's full-size picture and where the magazine shows it."""
    parts = [p.strip() for p in str(row.get("folder") or "").split("/") if p.strip()]
    path, url = " › ".join(_text(p) for p in parts), _link(row.get("folder_url"))
    year, parent = (parts[-1], parts[-2] if len(parts) > 1 else "") if parts else ("", "")
    where = f"[{path}]({url})" if path and url else path or "the magazine's covers folder in the committee's Drive"
    if row.get("year_folder") is not True and year:
        # no cover of that year yet: folder_url is the magazine's covers folder, where the year's folder goes
        where += (f" — the link opens {_text(parent)}: create a folder named just {_text(year)} there first, then "
                  "save the cover in it" if url and parent else
                  f" — create a folder named just {_text(year)} there first")
    file = _code(row.get("file"))
    pic = _link(row.get("picture"))
    lines = [f"### {_cover_name(row)}", "",
             f"- **Save it as:** {file} (exactly this name)" if file else
             "- **Save it as:** a name like the other covers' in that folder",
             f"- **In this Drive folder:** {where}"]
    letter, since = _link(row.get("letter")), _date(row.get("online"), tz)
    if pic:
        name = _text(_picture_name(pic)) or "the picture"
        lines.append(f"- **The cover, full size:** [{name}{_picture_size(row.get('picture_size'))}]({pic}) — open it, "
                     "then right-click → Save image as…")
    elif _shown(row):
        # (review of round 49) a cover the website took before round 49 (or from the letter's own thumbnail) keeps no
        # address of the full-size picture, and the letter is never read again: the letter itself is the way to it
        lines.append(f"- **The cover, full size:** it is the picture on [the editor's letter]({letter}) — open the "
                     "letter, then right-click the cover → Save image as…")
    else:
        lines.append("- **The cover, full size:** the magazine's website does not show it yet (this issue adds the "
                     "link once it does)")
    if letter:
        lines.append(f"- **Where the magazine shows it:** [the editor's letter]({letter})"
                     + (f" · online since {since}" if since else ""))
    elif since:
        lines.append(f"- **Online since:** {since}")
    return lines + [""]


def _site_section(row: dict, tz, site: str) -> list[str]:
    """The website could not read the cover itself (/read/ shows the drawn placeholder): nothing for Drive — the
    site tries again once a day for about a week; a letter the site no longer finds needs a developer."""
    read = f"[The Read page]({site}/read/)" if site else "The website's Read page"
    letter = _link(row.get("letter"))
    the_letter = f"[the editor's letter]({letter})" if letter else "the editor's letter"
    lines = [f"### The website's cover of {_cover_name(row)}", ""]
    if row.get("site_reason") == "no-letter":
        lines += [f"- {read} shows a drawn placeholder for this issue: the website found no editor's letter for it — "
                  "the page it takes the cover from. The magazine may have renamed it.",
                  "- **What to do:** send this issue to whoever helps with the website: a developer should look at "
                  "`scripts/sync/articles.py` (how it recognizes the editor's letter)."]
    else:
        why = (" — the letter shows no portrait picture yet (the magazine often adds the cover a little later)"
               if row.get("site_reason") == "no-portrait" else "")
        lines += [f"- {read} shows a drawn placeholder for this issue: the website could not read the cover from "
                  f"{the_letter}{why}. It tries again once a day for about a week (seven tries), so this often fixes "
                  "itself.",
                  "- **What to do:** nothing in Drive. If it stays like this for a few more days, send this issue to "
                  "whoever helps with the website: a developer should look at `scripts/sync/articles.py` (how the "
                  "cover is taken from the editor's letter)."]
    since = _date(row.get("online"), tz)
    if since:
        lines.append(f"- **Online since:** {since}")
    return lines + [""]


def covers_body(entries: Sequence[tuple[str, dict]], rows: Sequence[dict], unrecognized: int, tz, site: str,
                run_url: str) -> str:
    """The issue's text for the owner of the committee's Drive (not a developer): what to save, where, and from where."""
    drive = [r for k, r in entries if k == "drive"]
    ids = list(dict.fromkeys(r["id"] for _k, r in entries))
    newest: dict[str, str] = {}
    for r in rows:
        pub, key = r["id"].split(":", 1)
        newest[pub] = max(newest.get(pub, key), key)
    if len(ids) == 1:
        r = entries[0][1]
        pub, key = r["id"].split(":", 1)
        what = (f"the {'new ' if newest.get(pub) == key else ''}{MAGAZINES.get(pub, pub)} issue "
                f"({' '.join(str(r.get('label') or key).split())})")
        if drive:
            lead = (f"**{what[0].upper() + what[1:]} is online, but its cover is not in the committee's Drive yet"
                    + (", and the website could not read it from the magazine's site either.**"
                       if len(entries) > 1 else ".**"))
        else:
            lead = f"**The website could not read the cover of {what} from the magazine's site.**"
    else:
        lead = f"**{len(ids)} new magazine covers need attention.**"
    lines = [lead, ""]
    if drive:
        lines += ["The website lists a new issue as soon as the magazine puts it online. The covers folders in the "
                  "committee's Drive are the committee's own archive of covers — the covers on the website's Photos "
                  "page come from there — and only a person can add a cover to them.", ""]
    for kind, r in entries:
        lines += _drive_section(r, tz) if kind == "drive" else _site_section(r, tz, site)
    if drive:
        lines += ["**What to do**", "",
                  "1. Open the full-size picture (the link under **The cover, full size** above) and save it on your "
                  "computer: right-click → *Save image as…*."
                  + (" No link yet? This issue adds it once the magazine's website shows the cover; a scan of the "
                     "printed cover will do too." if any(not _link(r.get("picture")) and not _shown(r)
                                                         for r in drive) else ""),
                  "2. Name it exactly as shown under **Save it as** — the same capitals and underscores, ending in "
                  "`.jpg` — and upload it into the Drive folder shown (open the folder, then drag the file into it).",
                  "3. That is all: the next website update (within a few hours) finds it, adds it to the covers on "
                  "the Photos page and closes this issue.", ""]
        if unrecognized:
            lines += [f"- **Note:** {unrecognized} file(s) in the covers folders have a name the site cannot read — "
                      "rename them like the name above (on the Photos page they are the covers titled after their "
                      "file name, without a month).", ""]
    links = ([f"[{MAGAZINES[p]} covers on the site]({site}/photos/?mag={p}#covers)"
              for p in dict.fromkeys(r["id"].split(":")[0] for r in drive)] if site else [])
    if site and len(drive) < len(entries):
        links.append(f"[The Read page]({site}/read/)")
    links.append(f"[Latest run]({run_url})")
    lines += [" · ".join(links), "",
              "*This issue is updated after every Website update run and closes by itself once every cover listed "
              "here is in Drive and shown on the site.*",
              f"<!-- missing-covers: {','.join(_entry(k, r) for k, r in entries)} -->",
              f"<!-- covers-detail: {','.join(_detail(k, r) for k, r in entries)} -->"]
    return "\n".join(lines)


def _entry(kind: str, row: dict) -> str:
    """"drive:gv:2027-01" / "site:lv:2027-01": one thing the issue lists."""
    return f"{kind}:{row['id']}"


def _detail(kind: str, row: dict) -> str:
    """_entry + whether the publisher's full-size picture is known ("p") or not ("-")."""
    return f"{_entry(kind, row)}:{'p' if _link(row.get('picture')) else '-'}"


_MARK_ENTRY = re.compile(r"(?:drive|site):(?:gv|lv):\d{4}-\d{2}(?::[p-])?")


def _marked(rx: re.Pattern, body: str) -> list[str]:
    """The entries of one hidden marker — only well-formed ones ("drive:gv:2027-01", "site:lv:2027-01", with ":p" / ":-"
    in the detail marker): a person editing the issue's text may damage it (review of round 49)."""
    m = rx.search(body or "")
    return [x for x in (x.strip() for x in (m.group(1) if m else "").split(",")) if _MARK_ENTRY.fullmatch(x)]


def _fixed(entry: str, by_id: dict, checked: bool) -> str:
    """What became of a cover an earlier run listed, for the comment that closes the issue."""
    name, row = _listed_name(entry, by_id), by_id.get(entry.split(":", 1)[1])
    if entry.startswith("drive:"):
        if row and row.get("drive") == "found":
            return f"{name} is in the committee's Drive now" + (f" ({_code(row.get('file'))})" if row.get("file") else "")
        return f"{name} is no longer checked" if row is None and checked else f"{name} is no longer missing in Drive"
    if row and row.get("site_cover") is True:
        return f"the website shows the cover of {name} now"
    return f"the website no longer reports the cover of {name} as missing"


def report_covers(health: dict, gh: Gh, now: datetime, repo_url: str, run_url: str, site_url: str = "") -> str:
    """Opens, updates or closes the "A magazine cover is missing" issue → what it did (printed in the log).

    Due: a cover Drive misses on a run that read Drive in full (`checked`) once the issue has been online for a day
    (`ready`), and a cover the website could not read (`site_gap`, whatever Drive did). A run that did not read Drive
    in full trusts only what it FOUND there: it keeps the Drive covers the issue lists (unless found) and never adds
    one."""
    covers = health.get("covers")
    if not isinstance(covers, dict):
        return "No cover check in this run (status.json has no covers_watch, or this run did not rebuild it)."
    checked = covers.get("checked") is True
    rows = cover_rows(covers)
    by_id = {r["id"]: r for r in rows}
    tz = zone(health.get("tz"))
    site = (site_url or health.get("site") or "").rstrip("/")
    unrecognized = covers.get("unrecognized")
    unrecognized = unrecognized if isinstance(unrecognized, int) and not isinstance(unrecognized, bool) and unrecognized > 0 else 0
    issue = open_issue(gh, COVERS_TITLE)
    listed = _marked(COVERS_MARKER, issue.get("body") or "") if issue else []
    if issue and not listed and not checked:
        # (review of round 49) every issue this step writes lists its covers in the hidden marker: none readable means
        # a person changed the text (or made the issue by hand) — without a complete Drive read, nothing to go by
        return (f"Issue #{issue['number']} has no readable list of covers (its hidden marker was changed by hand) and "
                "Drive was not read in full by this run: the issue is left as it is.")
    if checked:
        # a cover the issue lists stays listed while Drive still misses it: only "found" (or no longer checked at
        # all) takes it off
        in_drive = {r["id"] for r in rows if r.get("drive") == "missing"
                    and (r.get("ready") is True or _entry("drive", r) in listed)}
    else:
        # Drive was not read in full: a cover it did not see may still be there — only one it found counts (the
        # issue keeps listing the others, as an earlier, complete read saw them)
        kept = [e.split(":", 1)[1] for e in listed if e.startswith("drive:")]
        kept = [c for c in kept if (by_id.get(c) or {}).get("drive") != "found"]
        if issue and any(c not in by_id for c in kept):
            return (f"Drive was not read in full by this run, and a cover issue #{issue['number']} lists is no longer "
                    "among the issues checked: the issue is left as it is.")
        in_drive = set(kept)
    on_site = {r["id"] for r in rows if r.get("site_gap") is True}
    entries = [(k, r) for r in rows for k, due in (("drive", r["id"] in in_drive), ("site", r["id"] in on_site)) if due]
    if not entries:
        if issue:
            fixed = "; ".join(_fixed(e, by_id, checked) for e in listed) or "nothing is missing any more"
            gh("issue", "close", str(issue["number"]), "--comment",
               f"Every magazine cover listed here is in place: {fixed}. Closing automatically ({run_url}).")
            return f"Closed issue #{issue['number']}: {fixed}."
        waiting = [r for r in rows if checked and r.get("drive") == "missing"]
        if waiting:
            return ("Not in the committee's Drive yet, but out for less than a day: "
                    + ", ".join(_cover_name(r) for r in waiting) + " — the issue opens if it is still missing then.")
        if not checked:
            return ("Drive was not read in full by this run: the covers in Drive were not checked (the website's own "
                    "covers are fine).")
        return f"Every magazine cover of the {len(rows)} issue(s) checked is in the committee's Drive and on the site."
    body = covers_body(entries, rows, unrecognized, tz, site, run_url)
    ids = [_entry(k, r) for k, r in entries]
    if not issue:
        gh("issue", "create", "--title", COVERS_TITLE, "--body", body)
        return f"Opened the issue: {', '.join(ids)}.\n{body}"
    num = str(issue["number"])
    detail = [_detail(k, r) for k, r in entries]
    if sorted(listed) == sorted(ids) and sorted(_marked(COVERS_DETAIL, issue.get("body") or "")) == sorted(detail):
        return f"Issue #{num} already lists these covers."
    gh("issue", "edit", num, "--body", body)                           # silent: edits send no e-mail
    new = [(k, r) for k, r in entries if _entry(k, r) not in listed] if listed else []   # (no marker: a rewrite only)
    if new:                                                            # a comment does: only for a NEW cover
        said = [f"{_cover_name(r)} is not in the committee's Drive yet"
                + (f" (save it as {_code(r.get('file'))})" if r.get("file") else "") if k == "drive" else
                f"the website could not read the cover of {_cover_name(r)}" for k, r in new]
        gh("issue", "comment", num, "--body",
           "Now also: " + "; ".join(said) + f". See the updated description above ({run_url}).")
    added = f" (new: {', '.join(_entry(k, r) for k, r in new)})" if new else ""
    return f"Updated issue #{num}: {', '.join(ids)}{added}."


# --------------------------------------------------------------------------- command line
def main(argv: Sequence[str] | None = None, gh: Gh = run_gh, now: datetime | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    what = args[0] if args else ""
    env = os.environ
    now = now or datetime.now(timezone.utc)
    if what == "sources":
        report_sources()
        return 0
    if what == "updates":
        report_updates()
        return 0
    if what in ("mornings", "covers"):
        try:
            health = json.loads(env.get("HEALTH") or "{}")
        except ValueError as e:
            print(f"HEALTH is not JSON ({e}) — nothing reported.")
            return 0
        report = report_mornings if what == "mornings" else report_covers
        print(report(health if isinstance(health, dict) else {}, gh, now, env.get("REPO_URL", ""),
                     env.get("RUN_URL", ""), env.get("SITE_URL", "")))
        return 0
    print("usage: python -m scripts.ops.report_issues sources|updates|mornings|covers", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
