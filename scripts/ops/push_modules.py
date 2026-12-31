"""The sources a push to main ALSO runs: the ones only the full daily update reads (run_all FULL_ONLY), when the
push changed a file — or the part of config/site.yml — that they read while they sync.

A push (a settings, content or template edit) starts a QUICK run of .github/workflows/update.yml (run_all
--quick: Drive, the bulletin, podcasts, the daily quote, the writers archive, then the site data and the build).
An edit of what a full-update-only source reads — the Instagram posts listed by hand, La Viña's weekly open
meeting, the meeting lists — would otherwise show only after the next nightly run, up to a day later. So the
step "Decide what to sync" runs this script, and passes the sources it names to run_all --also:

    content/instagram.yml          → instagram  (the posts listed by hand)
    data/geo/texas_places.json     → meetings   (which meetings are in our Area)
    scripts/sync/<source>.py       → that source (its own script changed: how it reads its pages), for each one
                                     only the full update reads (editorial.py → editorial, meetings.py → meetings …)
    config/site.yml                → only the sources whose part of it changed (SETTINGS below); what the site
                                     data or the pages read is rebuilt by every run anyway

Never the search of the magazine sites, their stories or their store (crawl, articles, shop: many polite requests
to aagrapevine.org / aalavina.org) — those run every night.

The changed files come from git, as GitHub's own `paths:` filter sees the push: the files that differ between the
commit the push started from and its last commit — `before` and `after` in the event file GitHub writes for the run
($GITHUB_EVENT_PATH; `after` is also $GITHUB_SHA) — git diff --name-only <before> <after>. The checkout has only
the newest commit, so a commit it lacks is fetched first, one commit deep (git fetch --depth=1 origin <commit>);
config/site.yml as it was before the push is then git show <before>:config/site.yml. The event file of a workflow
run lists no files per commit (a webhook's does: those lists are added). When git cannot say — no commit before
the push (a new branch's 000…0), a commit that cannot be fetched — those lists are used alone; without any,
nothing is added and a notice says so: those sources show the change after the next full daily update. The same
for config/site.yml alone when its copy from before the push cannot be read.

A push run GitHub replaced in the queue never runs at all (update.yml's concurrency group keeps ONE run waiting:
a newer push's run, a schedule's or a morning refresh takes its place), so its extra sources would wait for the
next full daily update. So the comparison starts, when it can, from the last commit those sources have run with —
SEEN (data/state/sources-seen.json, committed with the data): update.yml writes it (--record) after a full update
(the commit it checked out: every source read it) and after a push run (the push's last commit, when git said what
the push changed: every source whose input changed since then ran), each time only when the sync step ended well.
The next push's run then compares SEEN with its own last commit — so it also runs what a replaced run's push
needed — and reads the earlier copy of config/site.yml from SEEN too. No SEEN yet, or a commit git cannot fetch (a
rewritten history): the commit before the push, as above (a notice says so when SEEN could not be used).

A quick run that is not a push — the midday or the evening refresh, a quick refresh by hand — may be the one that
took a push run's place in the queue, so since round 39 it runs this script too, with --since-seen: the files that
differ between SEEN and its own commit (git rev-parse HEAD: the checkout of the branch's latest commit) decide, as
for a push (owed_changes, decide); no SEEN yet, or SEEN is that very commit: nothing. It writes `processed` (its own
commit) only when it added a source — every run's data commit moves HEAD, and a run that owed nothing leaves SEEN as
it is. Never the morning refresh (its 5:30 AM goal) and never a full update (it runs them all).

    python -m scripts.ops.push_modules --output "$RUNNER_TEMP/push-also.txt"      # on GitHub (push runs)
    python -m scripts.ops.push_modules --since-seen --output "$RUNNER_TEMP/push-also.txt"   # (a midday / evening refresh)
    python -m scripts.ops.push_modules --event push.json --previous-config old-site.yml
    python -m scripts.ops.push_modules --record <commit> --by "full update"         # writes SEEN

It prints what it decided, and writes `also=<the sources, in run_all's order, comma-separated>`,
`also_why=<one line: which change brought each one>` (both empty when nothing is added) and `processed=<the
push's last commit, when git said what changed; else empty>` — what to --record once the sources ran — to
--output. It never stops the step (exit 0): on any surprise it adds nothing and says why. Standard library and
PyYAML only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, NamedTuple

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG = "config/site.yml"
# The last commit the sources only the full update reads have run with — {"commit", "by", "recorded"} (see above).
SEEN = "data/state/sources-seen.json"

# The sources only the full daily update reads (run_all.FULL_ONLY, in run_all's order — tests/test_push_modules.py
# checks both) → the parts of config/site.yml each one reads while it syncs, as read in the module itself. Left
# out: what a source reads only to name itself (sources.crawler.user_agent; site.url, instagram's referer) or to
# know today's date (site.timezone) — an edit of those changes nothing it collects.
SETTINGS: dict[str, tuple[str, ...]] = {
    # youtube.py main(): the channels
    "youtube": ("sources.youtube",),
    # instagram.py main(): the accounts, anonymous, keep_per_account, enrich_per_run, graph_version, …
    "instagram": ("sources.instagram",),
    # editorial.settings(): the two "contribute" pages, La Viña's themes page and the link to its themes document
    "editorial": ("sources.grapevine.base", "sources.grapevine.contribute", "sources.lavina.base",
                  "sources.lavina.contribute", "sources.lavina.themes_page", "sources.lavina.rlv_resources",
                  "sources.lavina.themes_link"),
    # weekly_open.py main(): the Grapevine Weekly Open page and its full join link, and La Viña's weekly open meeting
    # (from its flyer)
    "weekly_open": ("sources.grapevine.base", "sources.grapevine.weekly_open", "grapevine_weekly_open",
                    "lavina_weekly_open"),
    # audio_project.settings(): the record-your-story pages (the links to the other three are kept with the item)
    "audio_project": ("sources.grapevine.base", "sources.grapevine.audio_project", "sources.lavina.base",
                      "sources.lavina.record_story", "sources.lavina.record_instructions",
                      "sources.lavina.record_tips", "sources.lavina.record_topics", "sources.lavina.sample_audio"),
    # meetings.settings(): the offices and their lists; area_of() → geo: the Area 65 counties
    "meetings": ("meetings", "spotlight.neta65_counties"),
    # events_external.py: the event calendar's sitemap (Grapevine's site) and the two calendar pages
    "events_external": ("sources.grapevine.base", "sources.lavina.base"),
    # area_emails.settings(): the Area's e-mail archive page (round 46; its subscribe_url and show are the pages' own:
    # every run rebuilds them)
    "area_emails": ("sources.area_emails.archive_url",),
    # group_emails.settings(): the committee's Google Group (round 64: the link the pages show is the page it reads) and
    # its switch (its show is the page's own)
    "group_emails": ("links.google_group", "sources.group_emails.read"),
}
# Files a full-update-only source reads while it syncs (repository paths) — and each one's own script,
# scripts/sync/<source>.py: a push that changes how a source reads its pages (a parser fixed, a new field) shows it
# at once instead of after the next full update (October 2026: Grapevine's suggested topics, editorial.py). Only
# its own module: a change to a shared helper (common.py, build_data.py) waits for the full update.
FILES: dict[str, str] = {
    "content/instagram.yml": "instagram",          # instagram.MANUAL_FILE: the posts listed by hand
    "data/geo/texas_places.json": "meetings",      # geo.gazetteer(): a meeting's city → its county (in our Area?)
    **{f"scripts/sync/{m}.py": m for m in SETTINGS},
}
SHA = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
LISTS = ("added", "modified", "removed")          # a commit's files, in a payload that lists them


def read_text(path: str | Path | None) -> str | None:
    if not path:
        return None
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def load_event(path: str | Path | None) -> dict:
    """The push payload GitHub wrote for the run ({} when there is none, or it is not JSON)."""
    try:
        doc = json.loads(read_text(path) or "{}")
    except ValueError:
        return {}
    return doc if isinstance(doc, dict) else {}


def commit_id(value: Any) -> str | None:
    """A full commit id (40 hex digits; 64 in a SHA-256 repository), in lower case — None for anything else, and
    for the 000…0 of a new branch (no commit before the push)."""
    v = str(value or "").strip().lower()
    return v if SHA.fullmatch(v) and v.strip("0") else None


def commits(event: dict) -> list[dict]:
    """The commits of the push, as the payload has them."""
    c = event.get("commits")
    return [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []


def changed_files(event: dict) -> list[str]:
    """Every file a commit of the push added, changed or deleted, as the payload lists them (repository paths,
    sorted). The event file of a workflow run has no such lists — on GitHub the files come from git (push_changes)."""
    out: set[str] = set()
    for c in commits(event):
        for key in LISTS:
            v = c.get(key)
            out.update(str(p).strip() for p in (v if isinstance(v, list) else []) if str(p or "").strip())
    return sorted(out)


class Git:
    """git in the checkout (`run`: subprocess.run; tests: a stand-in), never with a password prompt, never waiting
    for ever. The checkout has only the newest commit: a commit it lacks is fetched, one commit deep, once."""

    def __init__(self, root: str | Path = ROOT, run: Callable[..., Any] = subprocess.run):
        self.root, self.run = Path(root), run
        self.env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        self.known: dict[str, bool] = {}

    def __call__(self, *args: str, timeout: float = 60) -> Any:
        return self.run(["git", *args], cwd=str(self.root), env=self.env, capture_output=True, timeout=timeout)

    def have(self, commit: str) -> bool:
        """The commit is in the checkout (fetched first when it was not)."""
        if commit not in self.known:
            self.known[commit] = False         # a fetch that fails, or never ends (an error), is not tried again
            ok = self("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
            if not ok:
                ok = self("fetch", "--quiet", "--no-tags", "--depth=1", "origin", commit, timeout=120).returncode == 0
            self.known[commit] = ok
        return self.known[commit]


def git_changes(before: str | None, after: str | None, git: Git,
                first: str = "the commit before it") -> tuple[list[str] | None, str]:
    """The files that differ between the commit the push started from (or another one: `first` names it in the
    answer) and its last commit, as GitHub's `paths:` filter sees the push (a renamed file counts with both names)
    → (the paths, sorted; "") — or (None, why git cannot say)."""
    if not before:
        return None, "there is no commit before it (a new branch)"
    if not after:
        return None, "its last commit is not named"
    try:
        for commit, what in ((before, first), (after, "its last commit")):
            if not git.have(commit):
                return None, f"{what} ({commit[:7]}) could not be fetched"
        r = git("diff", "--name-only", "--no-renames", "-z", before, after)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"git did not answer ({type(e).__name__})"
    if r.returncode != 0:
        return None, f"git could not compare {before[:7]} with {after[:7]}"
    out = r.stdout.decode("utf-8", "replace") if isinstance(r.stdout, bytes) else str(r.stdout or "")
    return sorted({p for p in out.split("\0") if p.strip()}), ""


class Changes(NamedTuple):
    files: list[str]                  # the paths, sorted
    source: str                       # where they come from ("" when nowhere)
    notices: list[str]
    base: str | None                  # the commit git compared from (SEEN or `before`) — None when git did not say
    last: str | None                  # the push's last commit when git said what changed: what to --record, else None


def push_changes(event: dict, git: Git, head: str | None = None, seen: str | None = None) -> Changes:
    """The files the push changed → Changes. From git (git_changes): from `seen` (SEEN: the last commit the
    full-update sources ran with — so a push whose run GitHub replaced in the queue counts too), else — no SEEN, or
    git cannot compare from it — from the payload's `before`; to its `after` (`head`, i.e. $GITHUB_SHA, when it
    names no `after`); plus the payload's own lists. When git cannot say, those lists alone — and without any, none
    (a notice says so)."""
    listed = changed_files(event)
    before, after = commit_id(event.get("before")), commit_id(event.get("after")) or commit_id(head)
    seen = commit_id(seen)
    notices: list[str] = []
    if not event:
        found, why, base = None, "GitHub's event file could not be read", before
    else:
        found, why, base = None, "", before
        if seen and seen != before and after:
            found, why = git_changes(seen, after, git, "that commit")
            if found is not None:
                base = seen
            else:
                notices.append(f"Could not compare this push with the last commit the sources only the full update "
                               f"reads ran with ({SEEN}) — {why} —, so only its own changes count.")
        if found is None:
            found, why = git_changes(before, after, git)
    if found is not None:
        source = f"git diff {base[:7]}..{after[:7]}"
        if base != before:
            source += f", from the last commit the full-update sources ran with ({SEEN})"
        return Changes(sorted(set(found) | set(listed)), source, notices, base, after)
    if any(key in c for c in commits(event) for key in LISTS):
        return Changes(listed, "the files its event file lists", notices + [
            f"Could not compare this push in git — {why} —, so the files its event file lists were used."], None, None)
    return Changes([], "", notices + [
        f"Could not tell which files this push changed — {why} —, so no other source was added for it: a source only "
        "the full daily update reads shows its changes after the next one."], None, None)


def owed_changes(git: Git, head: str | None, seen: str | None) -> Changes:
    """For a quick run that is not a push (the midday or evening refresh, a quick refresh by hand — run with
    --since-seen): the files that differ between SEEN and the run's own commit (`head`), i.e. what a push whose own
    run GitHub replaced in the queue with this one still owes the sources only the full update reads. No SEEN yet, the
    same commit (nothing owed) or no commit → no files; git cannot compare → no files, and a notice says so."""
    head, seen = commit_id(head), commit_id(seen)
    if not seen or not head:
        return Changes([], "", [], None, None)
    if seen == head:
        return Changes([], "", [], seen, None)
    found, why = git_changes(seen, head, git, "that commit")
    if found is None:
        return Changes([], "", [f"Could not compare this run's commit with the last commit the sources only the full "
                                f"update reads ran with ({SEEN}) — {why} —, so none of them was added: they read the "
                                "change at the next full daily update."], None, None)
    return Changes(found, f"git diff {seen[:7]}..{head[:7]}, from the last commit the full-update sources ran with ({SEEN})",
                   [], seen, head)


def read_seen(path: str | Path = ROOT / SEEN) -> str | None:
    """The commit in the SEEN file (None: no file yet, not readable, or not a commit id)."""
    try:
        doc = json.loads(read_text(path) or "{}")
    except ValueError:
        return None
    return commit_id(doc.get("commit")) if isinstance(doc, dict) else None


def record_seen(commit: str | None, by: str = "", path: str | Path = ROOT / SEEN,
                now: datetime | None = None) -> str | None:
    """Writes the SEEN file (atomically): the full-update sources have run with `commit` → the commit written, or
    None when it is not a commit id (nothing is written)."""
    c = commit_id(commit)
    if not c:
        return None
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    when = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"commit": c, "by": str(by or ""), "recorded": when}, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return c


def parse(text: str | None) -> dict | None:
    """A copy of config/site.yml → its settings (None: no copy, or not readable as YAML)."""
    if text is None:
        return None
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    return doc if isinstance(doc, dict) else {} if doc is None else None


def value_at(doc: Any, path: str) -> Any:
    """doc["sources"]["lavina"]["base"] for "sources.lavina.base" — None when a part is missing."""
    for part in path.split("."):
        if not isinstance(doc, dict):
            return None
        doc = doc.get(part)
    return doc


def changed_settings(old: dict, new: dict) -> list[str]:
    """The SETTINGS paths whose value differs between the two copies (each once, in the table's order)."""
    paths = dict.fromkeys(p for ps in SETTINGS.values() for p in ps)
    return [p for p in paths if value_at(old, p) != value_at(new, p)]


def previous_config(before: str | None, git: Git) -> str | None:
    """config/site.yml as it was at `before`, the commit the push started from — None when it cannot be read (no
    commit before it: a new branch's 000…0; the fetch failed; no such file then). Git.have fetches that commit
    when the checkout lacks it (mostly done already, to compare the two commits)."""
    before = commit_id(before)
    if not before:
        return None
    try:
        if not git.have(before):
            return None
        r = git("show", f"{before}:{CONFIG}")
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    out = r.stdout
    return out.decode("utf-8", "replace") if isinstance(out, bytes) else str(out)


def decide(changed: list[str], old_text: str | None, new_text: str | None,
           earlier: str = "its copy from before the push") -> tuple[list[str], dict[str, list[str]], list[str]]:
    """The push's changed files (and both copies of config/site.yml, when it is one of them) → (the sources to
    add, in run_all's order; {source: what brought it}; notices). `earlier` names the older copy in a notice."""
    why: dict[str, list[str]] = {}
    notices: list[str] = []
    for f in changed:
        if f in FILES:
            why.setdefault(FILES[f], []).append(f)
    if CONFIG in changed:
        old, new = parse(old_text), parse(new_text)
        if old is None or new is None:
            which = earlier if old is None else "it"
            notices.append(f"{CONFIG} changed, but {which} could not be read, so no other source was added for it: a "
                           "source only the full daily update reads shows the change after the next one.")
        else:
            for path in changed_settings(old, new):
                for module, paths in SETTINGS.items():
                    if path in paths:
                        why.setdefault(module, []).append(f"{CONFIG}: {path}")
    also = [m for m in SETTINGS if m in why]
    return also, {m: why[m] for m in also}, notices


def reason(items: list[str]) -> str:
    """["content/instagram.yml", "config/site.yml: meetings", "config/site.yml: spotlight.neta65_counties"] →
    "content/instagram.yml, config/site.yml: meetings, spotlight.neta65_counties"."""
    files = [i for i in items if not i.startswith(f"{CONFIG}: ")]
    parts = [i.split(": ", 1)[1] for i in items if i.startswith(f"{CONFIG}: ")]
    return ", ".join(files + ([f"{CONFIG}: " + ", ".join(parts)] if parts else []))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.ops.push_modules", description=__doc__.split("\n\n")[0])
    ap.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH"),
                    help="the push payload (default: $GITHUB_EVENT_PATH)")
    ap.add_argument("--repo", default=str(ROOT), help="the git checkout of the push (default: this one)")
    ap.add_argument("--config", help=f"{CONFIG} after the push (default: the checkout's)")
    ap.add_argument("--previous-config", metavar="FILE",
                    help=f"{CONFIG} as it was before the push (default: from git, the commit the comparison starts "
                         f"from — {SEEN}'s, else the one before the push)")
    ap.add_argument("--output", metavar="FILE", help="append also=…, also_why=… and processed=… to this file")
    ap.add_argument("--record", metavar="COMMIT",
                    help=f"only write {SEEN}: the sources only the full update reads have run with this commit")
    ap.add_argument("--by", default="", help="with --record: what ran them (\"full update\", \"push\", \"quick refresh\")")
    ap.add_argument("--since-seen", action="store_true",
                    help=f"a quick run that is not a push: the sources owed since {SEEN}'s commit (owed_changes), "
                         "not the push's — no event file is read")
    ap.add_argument("--head", metavar="COMMIT",
                    help="with --since-seen: the run's own commit (default: git rev-parse HEAD in --repo)")
    # (the tests point it elsewhere: the checkout they run in has the bot's own copy)
    ap.add_argument("--seen", metavar="FILE", default=os.environ.get("GV_SOURCES_SEEN") or None,
                    help=f"the file of the last commit the full-update sources ran with (default: {SEEN} in --repo; "
                         "env GV_SOURCES_SEEN)")
    a = ap.parse_args(argv)
    seen_file = Path(a.seen) if a.seen else Path(a.repo) / SEEN
    if a.record is not None:
        try:
            done = record_seen(a.record, a.by, seen_file)
        except OSError as e:
            done, why = None, f"{type(e).__name__}: {e}"
        else:
            why = f"{a.record!r} is not a commit id"
        if done:
            print(f"The sources only the full update reads have run with {done[:7]} ({a.by or 'a run'}): {SEEN}.", flush=True)
        else:
            print(f"::notice title=Push run::Could not write {SEEN} ({why}) — the next push compares from an older "
                  "commit (at worst a source runs once more).", flush=True)
        return 0
    if a.since_seen:
        return owed(a, seen_file)
    processed = None
    try:
        event = load_event(a.event)
        git = Git(a.repo)
        # the push's last commit, when its payload does not name it: the commit the run is for
        found = push_changes(event, git, os.environ.get("GITHUB_SHA"), read_seen(seen_file))
        changed, notices, processed = found.files, list(found.notices), found.last
        if found.source:
            print(f"Files this push changed: {len(changed)} ({found.source}).", flush=True)
        old_text = None
        if CONFIG in changed:
            # as it was where the comparison started: SEEN, or the commit before the push
            old_text = (read_text(a.previous_config) if a.previous_config
                        else previous_config(found.base or event.get("before"), git))
        also, why, more = decide(changed, old_text, read_text(a.config or Path(a.repo) / CONFIG))
        notices += more
    except Exception as e:  # noqa: BLE001 — never stops the run: the sources then wait for the full daily update
        also, why, processed = [], {}, None
        notices = [f"Could not work out which other sources this push needs ({type(e).__name__}: {e}) — they show "
                   "its changes after the next full daily update."]
    for n in notices:
        print(f"::notice title=Push run::{n}", flush=True)
    line = "; ".join(f"{m} ({reason(why[m])})" for m in also)
    print(f"Also run for this push: {line}" if also else "No other source needs to run for this push.", flush=True)
    if a.output:
        try:
            with open(a.output, "a", encoding="utf-8", newline="\n") as f:
                f.write(f"also={','.join(also)}\nalso_why={line}\nprocessed={processed or ''}\n")
        except OSError as e:
            print(f"::notice title=Push run::Could not write {a.output}: {e}", flush=True)
    return 0


def owed(a: argparse.Namespace, seen_file: Path) -> int:
    """main() with --since-seen: the sources a quick run that is not a push also runs — those whose input changed since
    SEEN's commit (a push whose own run GitHub replaced with this one in the queue: update.yml's concurrency keeps ONE
    run waiting) — written to --output as for a push (`processed`: this run's commit, to --record once they ran; ""
    when nothing was owed). Never stops the step (exit 0)."""
    processed = None
    try:
        git = Git(a.repo)
        head = a.head
        if not head:
            r = git("rev-parse", "HEAD")
            head = r.stdout.decode("utf-8", "replace").strip() if isinstance(r.stdout, bytes) else str(r.stdout or "").strip()
        seen = read_seen(seen_file)
        found = owed_changes(git, head, seen)
        changed, notices, processed = found.files, list(found.notices), found.last
        if not commit_id(seen):
            print(f"No commit the sources only the full update reads ran with is known yet ({SEEN}): none is owed.",
                  flush=True)
        elif found.last is None and not notices:
            print(f"The sources only the full update reads have run with this commit ({seen[:7]}): none is owed.",
                  flush=True)
        if found.source:
            print(f"Files changed since they last ran: {len(changed)} ({found.source}).", flush=True)
        old_text = previous_config(found.base, git) if CONFIG in changed else None
        also, why, more = decide(changed, old_text, read_text(a.config or Path(a.repo) / CONFIG),
                                 earlier=f"its copy at that commit ({found.base[:7] if found.base else '?'})")
        notices += more
        # recorded only when sources ran: every run's own data commit moves HEAD, so a run that owed nothing leaves SEEN
        # as it is (no new data/state/sources-seen.json in every midday and evening commit; the next full update
        # records its own commit anyway)
        processed = processed if also else None
    except Exception as e:  # noqa: BLE001 — never stops the run: the sources then wait for the full daily update
        also, why, processed = [], {}, None
        notices = [f"Could not work out which sources only the full update reads this run owes ({type(e).__name__}: "
                   f"{e}) — they read the change at the next full daily update."]
    for n in notices:
        print(f"::notice title=Sources owed::{n}", flush=True)
    line = "; ".join(f"{m} ({reason(why[m])})" for m in also)
    print(f"Also run, owed since they last ran: {line}" if also else "No other source is owed.", flush=True)
    if a.output:
        try:
            with open(a.output, "a", encoding="utf-8", newline="\n") as f:
                f.write(f"also={','.join(also)}\nalso_why={line}\nprocessed={processed or ''}\n")
        except OSError as e:
            print(f"::notice title=Sources owed::Could not write {a.output}: {e}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
