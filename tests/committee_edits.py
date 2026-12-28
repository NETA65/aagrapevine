"""Edits the committee makes to its own files — the kind content/**/README.md, the notes in config/ and the how-to
guides describe, and the slips a hand edit on github.com makes — applied to a COPY of the repository
(tests/test_automation.py, GateLists).

Website update's tests before publishing (scripts/ops/gate_tests.py) test the code. What the committee edits —
content/, config/, data/translations/glossary.yml and overrides.yml — and the documentation (README.md, docs/,
how-to/, the READMEs in content/ and config/) are left out of the tests' fingerprint, so an edit there never makes
them run again: a test of the gate that judged those files would fail only later, on somebody else's change of the
code, and stop every run from publishing until then. So with every edit below made, every test the gate runs must
still pass; the tests that judge the committee's files are left to the Code check (CONTENT_TESTS).

    copy_repository(ROOT, dest)          the files git knows (and new ones it does not ignore), node_modules linked
    apply_committee_edits(dest)          → what was done, one line each (an edit that finds nothing to change —
                                           the files changed since — is simply not listed)
    sync_copy(dest)                      the copy's data/ as Website update's sync leaves it after those edits
                                         → the events cancelled while still ahead, by their ids
    remove_copy(dest)

Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path


# ----------------------------------------------------------------------------------------------- the copy
def copy_repository(root: Path, dest: Path) -> None:
    """The working tree's files git knows, and the new ones it does not ignore, copied to `dest` (no .git: a test
    that needs a git checkout skips there); node_modules linked, not copied."""
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root,
                         capture_output=True, check=True, timeout=120).stdout
    for rel in filter(None, out.decode("utf-8").split("\0")):
        src = root / rel
        if src.is_file() and not src.is_symlink():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / rel)
    modules = root / "node_modules"
    if modules.is_dir():
        if os.name == "nt":                        # a junction: no administrator's right needed, unlike a symlink
            import _winapi
            _winapi.CreateJunction(str(modules.resolve()), str(dest / "node_modules"))
        else:
            os.symlink(modules.resolve(), dest / "node_modules", target_is_directory=True)


def remove_copy(dest: Path) -> None:
    """Delete the copy — the node_modules link first, by itself (never what it points to)."""
    link = dest / "node_modules"
    if os.path.islink(link):
        os.unlink(link)
    elif link.exists():
        os.rmdir(link)                              # a junction: removes the link only
    shutil.rmtree(dest, ignore_errors=True)


def sync_copy(dest: Path) -> list[str]:
    """What Website update's sync makes of the edits, in the copy's data/ (round 55): the gate tests the commit the
    sync job has just pushed (update.yml: `needs: sync`), so the data it reads has the edits in it. Without this the
    copies kept the data of before them, and the build learns of a new file's cancelled event, and of a series' date
    in `cancelled_dates`, from data/site/events.json alone: the edits below that call one off reached no page. The
    sync of a push, but only what reads the committee's files, offline and without the translation model: seconds.
    → the ids of the events in events.json's `cancelled` list whose day is still ahead."""
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT")}
    env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    for step in (["scripts.sync.run_all", "--only", "announcements", "--no-build"],
                 ["scripts.sync.build_data", "--offline", "--no-translate", "--no-prune", "--keep-full-update"]):
        r = subprocess.run([sys.executable, "-m", *step], cwd=dest, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600)
        if r.returncode:
            raise RuntimeError(f"the sync failed on the edited copy: {' '.join(step)} (exit code {r.returncode}):\n"
                               + (r.stderr or r.stdout)[-1500:])
    events = json.loads((dest / "data" / "site" / "events.json").read_text(encoding="utf-8"))
    return [ev["id"] for ev in events["cancelled"] if ev["extra"]["start"][:10] > date.today().isoformat()]


# ----------------------------------------------------------------------------------------------- the edits
def _edit(path: Path, change) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    new = change(text)
    if new == text:
        return False
    path.write_text(new, encoding="utf-8", newline="\n")
    return True


def _sub(pattern: str, repl, count: int = 0, flags: int = re.M):
    return lambda text: re.sub(pattern, repl, text, count=count, flags=flags)


def _dated(folder: Path) -> list[Path]:
    """The events / posts of a content folder: its dated .md files (not README.md, not "_example.md")."""
    return sorted(p for p in folder.glob("*.md") if re.match(r"\d{4}-\d{2}-\d{2}-", p.name)) if folder.is_dir() else []


def _cancel_next(key: str, after: str, note: bool):
    """A monthly series' first day after `after` (YYYY-MM-DD) in its `cancelled_dates:`, worked out from the week and
    the weekday its settings give by now; whatever the list held before is replaced (a key written twice is a file the
    build cannot read)."""
    days = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

    def change(text: str) -> str:
        m = re.search(rf'^  - key:\s*"{re.escape(key)}".*\n(?:(?!  - key:|\S).*\n)*', text, re.M)
        entry = m.group(0) if m else ""
        week = re.search(r"^    week_of_month:\s*([1-5])\b", entry, re.M)
        weekday = re.search(r'^    weekday:\s*"(\w+)"', entry, re.M)
        if not (week and weekday and weekday.group(1) in days):
            return text
        # (from the day after `after`: the first day of the right weekday in the right seven days of its month)
        day = next(d for d in (date.fromisoformat(after) + timedelta(days=i) for i in range(1, 400))
                   if days[d.weekday()] == weekday.group(1) and (d.day + 6) // 7 == int(week.group(1)))
        value = (f'{{ date: "{day}", note: "Not this month. See you at the next one!", '
                 f'note_es: "Este mes no hay. ¡Nos vemos en la próxima!" }}' if note else f'"{day}"')
        entry = re.sub(r"^    cancelled_dates:.*\n(?:      .*\n)*", "", entry, flags=re.M)
        first, rest = entry.split("\n", 1)
        return f"{text[:m.start()]}{first}\n    cancelled_dates: [{value}]\n{rest}{text[m.end():]}"
    return change


def _later(m: re.Match) -> str:
    return m.group(1) + f"{(int(m.group(2)) + 1) % 24:02d}"


def apply_committee_edits(root: Path) -> list[str]:
    """Make the edits in the repository copy at `root` → what was done, one line each."""
    done: list[str] = []

    def did(ok: bool, what: str) -> None:
        if ok:
            done.append(what)

    # ------------------------------------------------------------------ content/events (content/events/README.md)
    events = root / "content" / "events"
    files = _dated(events)
    if files:                                                   # an event that is over: its file deleted
        files[0].unlink()
        did(True, f"content/events: {files[0].name} deleted")
    for p in _dated(events):
        name = f"content/events/{p.name}"
        did(_edit(p, _sub(r"^confirmed:.*\n", "")), f"{name}: the confirmed: line deleted (the event is over)")
        did(_edit(p, _sub(r"^# .*\n", "")), f"{name}: the notes (# lines) deleted")
        if _edit(p, _sub(r"^tentative:\s*true.*\n", "")):        # "when the details are final"
            _edit(p, _sub(r"^location_es:.*\n", ""))
            _edit(p, _sub(r"^location:.*$", 'location: "Tyler Civic Center, 1530 South Southwest Loop 323, Tyler, TX 75701"'))
            did(True, f"{name}: the venue announced")
        did(_edit(p, _sub(r'^(title(?:_es)?:\s*"?)(.+?)("?\s*)$', r"\1\2 (updated)\3")), f"{name}: the title changed")
        did(_edit(p, _sub(r"^(start:\s*\d{4}-\d{2}-\d{2}T)(\d{2})", _later)), f"{name}: it starts an hour later")
        did(_edit(p, _sub(r"^(end:\s*\d{4}-\d{2}-\d{2}T)(\d{2})", _later)), f"{name}: it ends an hour later")
        # (round 54) a Zoom passcode's quotes left out: YAML reads a number, the line is refused and listed on /status/
        did(_edit(p, _sub(r'^(passcode:\s*)"([^"\n]*)"', r"\1\2")), f"{name}: the passcode's quotes left out (a slip)")
    if events.is_dir():
        (events / "2027-02-13-gvr-workshop-tyler.md").write_text(
            '---\ntitle: "GVR Workshop — Tyler"\nstart: 2027-02-13T10:00:00-06:00\nend: 2027-02-13T12:00:00-06:00\n'
            'location: "Tyler, TX"\nurl: www.neta65.org/events\nonline_url: zoom.us/j/123456789\ntags: [workshop]\n'
            "lang: en\n---\nA new workshop.\n", encoding="utf-8", newline="\n")
        did(True, "content/events: a new event, its links written without https://")
        (events / "2026-11-14-open-house.md").write_text(
            '---\ntitle: "Open House"\nstart: "November 14 7:00 PM"\nlocation: "Tyler, TX"\n---\nx\n',
            encoding="utf-8", newline="\n")
        did(True, "content/events: a new event whose date has no year (a slip)")
        (events / "2027-03-06-talk-on-zoom.md").write_text(
            '---\ntitle: "A Talk on Zoom"\nstart: 2027-03-06T19:00:00-06:00\nend: 2027-03-06T20:00:00-06:00\n'
            'online_url: "https://us02web.zoom.us/j/1234567890"\nmeeting_id: "123 456 7890"\npasscode: 012345\nlang: en\n'
            "---\nA talk on Zoom.\n\nMeeting ID 123 456 7890, passcode 012345.\n", encoding="utf-8", newline="\n")
        did(True, "content/events: a new event on Zoom whose passcode has no quotes (a slip)")
        # (round 55) events called off while still ahead ("Cancelled" in content/events/README.md), which no edit here
        # ever did, so nobody saw that a gated test failed over it (test_r30_events_list: the site's own cancelled event
        # came into its made-up months). The next of today's files, with a note, and the last one, without — and a new
        # one five weeks from today, so that one is ahead when today's files are all over (no page knows a new file's
        # event before the sync has read it: sync_copy)
        ahead = [p for p in files if p.is_file() and p.name[:10] > date.today().isoformat()
                 and not re.search(r"^(?:cancel|status:)", p.read_text(encoding="utf-8"), re.M | re.I)]
        for p, note in zip(ahead[:1] + ahead[1:][-1:],
                           ('cancelled_note: "It could not be held. See you at the next one!"\n', "")):
            did(_edit(p, _sub(r"\A---\n", f"---\ncancelled: true\n{note}", count=1)),
                f"content/events/{p.name}: cancelled, {'with' if note else 'without'} a note")
        day = (date.today() + timedelta(days=35)).isoformat()
        (events / f"{day}-day-of-sharing.md").write_text(
            f'---\ntitle: "A Day of Sharing"\ntitle_es: "Un día para compartir"\nstart: {day}\nlocation: "Tyler, TX"\n'
            'cancelled: yes\ncancelled_note_en: "The hall is closed."\ncancelled_note_es: "El salón está cerrado."\n'
            "lang: en\n---\nA day of sharing.\n", encoding="utf-8", newline="\n")
        did(True, "content/events: a new event, cancelled before its day")

    # ------------------------------------------------------------------ content/bulletin (content/bulletin/README.md)
    bulletin = root / "content" / "bulletin"
    for p in _dated(bulletin) + [bulletin / "_example.md"]:
        name = f"content/bulletin/{p.name}"
        did(_edit(p, _sub(r'^(title(?:_es)?:\s*"?)(.+?)("?\s*(?:#.*)?)$', r"\1Update: \2\3")), f"{name}: the title changed")
        did(_edit(p, _sub(r"^(date:\s*\d{4}-\d{2}-)(\d{2})", lambda m: m.group(1) + f"{max(1, int(m.group(2)) - 1):02d}")),
            f"{name}: the date changed")
        did(_edit(p, _sub(r"^(pinned:\s*)true", r"\1false")), f"{name}: no longer pinned")
    if bulletin.is_dir():
        (bulletin / "2026-12-01-holiday-meetings.md").write_text(
            '---\ntitle: "Holiday meetings"\ndate: 2026-12-01\nurl: www.neta65.org/events\nimage: www.neta65.org/x.jpg\n'
            "pinned: true\n---\nMeetings over the holidays.\n", encoding="utf-8", newline="\n")
        did(True, "content/bulletin: a new post, its links written without https://")

    # ------------------------------------------------------------------ content/booth, content/archive, instagram.yml
    booth = root / "content" / "booth" / "booth.csv"
    if booth.is_file():                                         # a question taken out, another one switched off
        lines = booth.read_text(encoding="utf-8-sig").splitlines(keepends=True)
        first = next((i for i, ln in enumerate(lines[1:], 1)
                      if ln.strip() and not ln.startswith("#") and ln.count('"') % 2 == 0), None)
        if first is not None:
            del lines[first]
            text = re.sub(r"^([a-z][^,\n]*),yes,", r"\1,no,", "".join(lines), count=1, flags=re.M)
            booth.write_text(text, encoding="utf-8-sig", newline="")
            did(True, "content/booth/booth.csv: a row deleted, another switched off")
        with booth.open("a", encoding="utf-8", newline="") as f:
            f.write("quiz-new-tag-row,yes,quiz,gv,brand-new-tag,,,,,,,A new question?,Yes|No,1,,Yes.,,,"
                    "¿Una pregunta nueva?,Sí|No,,Sí.,,,,,,,\n")
            f.write("bad row without its columns,maybe\n")
        did(True, "content/booth/booth.csv: a new row with a new tag, and a row with a mistake")
    # content/bingo/bingo.csv (content/bingo/README.md): saved again from Excel ("CSV UTF-8": a BOM, CRLF, its own
    # quotes) with a square deleted and another switched off (never one of the squares pinned on every card, nor an
    # information square), a new square, one in a category src/_i18n/bingo.json has no words for (left out, named)
    # and a row with a mistake
    bingo = root / "content" / "bingo" / "bingo.csv"
    if bingo.is_file():
        rows = list(csv.reader(io.StringIO(bingo.read_text(encoding="utf-8-sig"), newline="")))
        head = [h.strip().lower() for h in rows[0]] if rows else []
        col = {h: head.index(h) for h in ("id", "on", "type", "pin") if h in head}
        if len(col) == 4:
            def plain(r: list[str]) -> bool:
                cell = lambda k: r[col[k]].strip().lower() if col[k] < len(r) else ""  # noqa: E731
                return (len(r) == len(head) and bool(cell("id")) and not cell("id").startswith("#")
                        and cell("on") != "no" and cell("pin") != "yes" and cell("type") != "info")
            first = next((i for i, r in enumerate(rows) if i and plain(r)), None)
            if first is not None:
                del rows[first]
                other = next((i for i, r in enumerate(rows) if i and plain(r)), None)
                if other is not None:
                    rows[other][col["on"]] = "no"

            def row(**cells: str) -> list[str]:
                return [cells.get(h, "") for h in head]
            rows.append(row(id="fun-new-square", type="check", cat="fun", text_en="Share a laugh with someone new",
                            text_es="Ríete con alguien nuevo"))
            rows.append(row(id="games-new-category", type="check", cat="games", text_en="A game in a new category",
                            text_es="Un juego en otra categoría"))
            rows.append(["bad row without its columns", "maybe"])
            out = io.StringIO()
            csv.writer(out, lineterminator="\r\n").writerows(rows)
            bingo.write_text(out.getvalue(), encoding="utf-8-sig", newline="")
            did(True, "content/bingo/bingo.csv: saved from Excel — a square deleted, another switched off, a new one, "
                      "one in a category without its words, and a row with a mistake")
    # content/games/word-search.csv (content/games/README.md "Word Search", round 40): saved again from Excel (a BOM,
    # CRLF) with a word deleted and another switched off, a new word, one in a theme src/_i18n/word-search.json has no
    # name for (left out, named) and a row with a mistake
    words = root / "content" / "games" / "word-search.csv"
    if words.is_file():
        rows = list(csv.reader(io.StringIO(words.read_text(encoding="utf-8-sig"), newline="")))
        head = [h.strip().lower() for h in rows[0]] if rows else []
        if all(h in head for h in ("id", "on", "theme", "level", "en", "es")):
            ids = [i for i, r in enumerate(rows) if i and len(r) == len(head) and r[head.index("id")].strip()
                   and not r[head.index("id")].startswith("#") and r[head.index("on")].strip().lower() != "no"]
            if len(ids) > 2:
                rows[ids[1]][head.index("on")] = "no"
                del rows[ids[0]]

            def wrow(**cells: str) -> list[str]:
                return [cells.get(h, "") for h in head]
            rows.append(wrow(id="fn-new-word", theme="fun", level="1", en="teamwork", es="trabajo en equipo"))
            rows.append(wrow(id="gm-new-theme", theme="games", level="2", en="riddle", es="adivinanza"))
            rows.append(["bad row without its columns", "maybe"])
            out = io.StringIO()
            csv.writer(out, lineterminator="\r\n").writerows(rows)
            words.write_text(out.getvalue(), encoding="utf-8-sig", newline="")
            did(True, "content/games/word-search.csv: saved from Excel — a word deleted, another switched off, a new "
                      "one, one in a theme without its name, and a row with a mistake")
    archive = root / "content" / "archive"
    for old in sorted(archive.glob("*_archive_*.csv")) if archive.is_dir() else []:
        lines = old.read_text(encoding="utf-8-sig").splitlines()
        new = archive / re.sub(r"\d{4}-\d{2}-\d{2}", "2099-01-01", old.name)
        new.write_text("\n".join(ln.rsplit(",", 1)[0] for ln in lines[:3]) + "\n", encoding="utf-8")
        did(True, f"content/archive: {new.name}, a newer export with a column missing")
    did(_edit(root / "content" / "instagram.yml",
              _sub(r"^posts: \[\]", "posts:\n  - url: https://www.instagram.com/p/ABCdef12345/\n    account: gv")),
        "content/instagram.yml: a post added")

    # ------------------------------------------------------------------ config/site.yml (its own notes)
    site = root / "config" / "site.yml"
    for pattern, repl, count, what in (
            (r'^(  platform:\s*)"[^"]*"', r'\1"Microsoft Teams"', 1, "meeting.platform: another platform"),
            (r'^(  note:\s*)"[^"]*"', r'\1"Everyone is welcome."', 1, "meeting.note"),
            (r'^(  note_es:\s*)"[^"]*"', r'\1"Todos son bienvenidos."', 1, "meeting.note_es"),
            (r'^(  start:\s*)"19:00"', r'\1"18:30"', 1, "meeting.start"),
            (r'^(  end:\s*)"20:00"', r'\1"20:15"', 1, "meeting.end"),
            (r'^(  week_of_month:\s*)\d', r"\g<1>2", 1, "meeting.week_of_month: the committee meets in another week"),
            (r'^(  weekday:\s*)"wednesday"', r'\1"thursday"', 1, "meeting.weekday: … and on another day"),
            (r'^(  skip_dates:\s*)\[\]', r'\1["2026-12-10"]', 1, "meeting.skip_dates: a holiday skipped"),
            (r'^(  online_url:\s*)"[^"]*"', r'\1"https://meet.google.com/abc-defg-hij"', 1,
             "meeting.online_url: a new Google Meet room"),
            (r'^(  meeting_id:\s*)"[^"]*"', r'\1"abc-defg-hij"', 1, "meeting.meeting_id"),
            (r'^(  meeting_id:\s*"[^"]*"\n)', r'\1  passcode: "grape2027"\n', 1, "meeting.passcode: one added"),
            # (round 46) our listing in OIAA's meeting directory turned off (no link on /meetings/)
            (r'^(  oiaa_listing:\s*)"[^"]*"', r'\1""', 1, "meeting.oiaa_listing: the OIAA link turned off"),
            (r'^(  speaker_until:\s*)"[^"]*"', r'\1"21:00"', 1, "meeting.speaker_until: after the meeting's end"),
            (r'^(    - date:\s*)"(\d{4}-\d{2})-\d{2}"', r'\1"\2-01"', 1, "meeting.speakers: a speaker on another day"),
            (r'^(      name:\s*)"(\w+) \w\."', r'\1"\2 Fullname"', 1, "meeting.speakers: a full last name (a slip)"),
            (r'^(      confirmed:\s*)true', r"\1false", 1, "meeting.speakers: a speaker not confirmed any more"),
            (r'^(    starts:\s*)"[^"]*"', r'\1"2026-12-03"', 1, "recurring_events: a first date that is no meeting day"),
            # (round 54's second review) a monthly series moved to another week of the month, as the settings' own
            # note invites ("which weekday of the month (1-5 …)"): the booth a week earlier, the Grapevine Meeting to
            # the third week (each found by its key, whatever its week is today). Two gated tests of the event pages
            # took the booth's next date for January's and the meeting's for February's — true only for the second
            # Saturday and the first Wednesday —, and no edit here ever moved a series' week, so this check could not
            # see it. (La Viña's monthly workshop joined them in round 55: test_r33c_seriesflyer and test_r50_content
            # MovedDateFlyer read the real settings' fourth Thursday until then; they have days of their own now.)
            (r'^(  - key:\s*"citywide-dallas".*\n(?:(?!  - key:).*\n)*?    week_of_month:\s*)([1-5])\b',
             lambda m: m.group(1) + {"1": "3", "2": "1"}.get(m.group(2), "2"), 1, "recurring_events: the booth moved to another week of the month"),
            (r'^(  - key:\s*"grapevine-meeting".*\n(?:(?!  - key:).*\n)*?    week_of_month:\s*)([1-5])\b',
             lambda m: m.group(1) + {"1": "3", "2": "1"}.get(m.group(2), "2"), 1, "recurring_events: the Grapevine Meeting moved to another week of the month"),
            (r'^(  - key:\s*"lv-monthly-workshop".*\n(?:(?!  - key:).*\n)*?    week_of_month:\s*)([1-5])\b',
             lambda m: m.group(1) + {"1": "3", "2": "1"}.get(m.group(2), "2"), 1, "recurring_events: La Viña's workshop moved to another week of the month"),
            (r'^(  committee:\s*)"[^"]*"', r'\1"NETA 65 Grapevine and La Viña Committee"', 1, "site.committee reworded"),
            (r'^(  contact_email:\s*)"[^"]*"', r'\1"gvlv-chair@neta65.org"', 1, "site.contact_email"),
            (r'^(  gv_store:\s*)"[^"]*"', r'\1"https://store.aagrapevine.org/"', 1, "links.gv_store: the store moved"),
            (r'^(    start:\s*)"17:30"', r'\1"18:00"', 1, "recurring_events: the booth starts half an hour later"),
            (r'^(    skip_dates:\s*)\[\]', r'\1["2026-12-12"]', 1, "recurring_events: a month with no booth"),
            (r"^(    months_ahead:\s*)\d+", r"\g<1>4", 1, "recurring_events: fewer dates listed ahead"),
            (r'^(events_until:\s*)"[^"]*"', r'\1"end of Panel 77"', 1,
             "events_until: words, not a date (a slip: ignored, the run summary says so)"),
            (r'^(  morning_goal:\s*)"[^"]*"', r'\1"06:00"', 1, "site.morning_goal"),
            (r"^  (?:listen|watch):\n(?:    .*\n)+", "", 0, "the /listen/ and /watch/ videos deleted (to hide them)"),
            (r'^(    title_es:\s*)"Taller Mensual y Virtual de La Viña"', r'\1"Taller Mensual de La Viña"', 1,
             "La Viña's workshop renamed"),
            (r'^(    record_story:\s*)"[^"]*"', r'\1"/graba-tu-historia-nueva"', 1, "sources.lavina.record_story"),
            (r'^(    themes_page:\s*)"[^"]*"', r'\1"/recursos-nuevos"', 1, "sources.lavina.themes_page"),
            (r"^(    minutes_per_run:\s*)\d+", r"\g<1>25", 1, "sources.crawler.minutes_per_run"),
            (r"^(    keep_per_account:\s*)\d+", r"\g<1>100", 1, "sources.instagram.keep_per_account"),
            # (round 46) the Area's e-mails: fewer before "Show all", written in quotes; the sign-up form pasted without
            # its https:// (the page takes both in its stride: committee.js areaEmails)
            (r"^(    show:\s*)\d+", r'\g<1>"5"', 1, 'sources.area_emails.show: "5" (in quotes)'),
            (r'^(    subscribe_url:\s*)"https://([^"]*)"', r'\1"\2"', 1, "sources.area_emails.subscribe_url pasted without https://"),
            (r'^(  area_label: \{ en: )"[^"]*"', r'\1"Our Area"', 1, "meetings.area_label"),
            (r"^(    - )Wichita$", r"\1Wichta", 1, "a county misspelled in spotlight.neta65_counties"),
            (r"^(  highlights:\s*)\d+", r"\g<1>4", 1, "digest.highlights"),
            (r"^(  numbers:\n)", '\\1    - number: "+52 55 8659 9002"\n      city: "Mexico City"\n', 1,
             "phone_access: a number abroad"),
            (r"^(links:\n)", '\\1  committee_flyers: "https://example.org/flyers"\n  gv_store_es: "https://example.org/tienda"\n',
             1, "links: a new link nobody reads yet, and a Spanish twin no page shows yet"),
            (r"^  lv_apps:.*\n", "", 1, "links.lv_apps deleted, a link a page reads (a slip)"),
            # (round 51) both groups to join taken off every page, as the settings' note invites ("Leave one empty to
            # take it off every page"): no /stay-updated/#groups, no footer or GVR link, "Two lists: …" over the digest,
            # the description, Home's tile and the page's search result in the words from before round 51
            (r'^(  google_group:\s*)"[^"]*"', r'\1""', 1, "links.google_group emptied (the e-mail group off every page)"),
            (r'^(  lv_whatsapp:\s*)"[^"]*"', r'\1""', 1, "links.lv_whatsapp emptied (La Viña's WhatsApp group too)"),
            (r"^(price_changes:\n)", '\\1  - key: "2028-01"\n    effective: "someday"\n', 1, "a price change with a mistake"),
            # the committee's videos and recordings (site.media): a key renamed where the About page names it too, a
            # recording's key renamed, a video's length changed (a longer file put in its place)
            (r'^(    )lv-su-historia:$', r"\1lv-historia:", 1, "site.media: a video's key renamed"),
            (r'^(      media:\s*)"lv-su-historia"', r'\1"lv-historia"', 1, "about_videos: … and renamed where it is named"),
            (r'^(    )lv-carrito-chocon:$', r"\1lv-carrito-chocon-2020:", 1, "site.media: a recording's key renamed"),
            (r'^(      seconds:\s*)316$', r"\g<1>330", 1, "site.media: a video's length changed"),
            # (round 44) the owner lets visitors print without the games' Meetings & contact strip again
            (r'^(  contact_optional:\s*)false$', r"\1true", 1, "games.contact_optional: the strip a visitor may leave off")):
        did(_edit(site, _sub(pattern, repl, count=count)), f"config/site.yml: {what}")
    # (round 55) one date of each monthly series called off (its own note above recurring_events), from the week it was
    # just moved to: the next one of ours, with a note and without; La Viña's a month later
    today = date.today()
    for key, after, note in (("citywide-dallas", today, True), ("grapevine-meeting", today, False),
                             ("lv-monthly-workshop", today + timedelta(days=30), False)):
        did(_edit(site, _cancel_next(key, after.isoformat(), note)), f"config/site.yml: a date of {key} cancelled")

    # ------------------------------------------------------------------ the other settings files
    for p in sorted((root / "config").rglob("*.yml")):
        if p.name != "site.yml":                    # some English and Spanish texts reworded
            did(_edit(p, _sub(r'^(\s+(?:en|es):\s+)"([^"\n]+)"', r'\1"\2 (updated)"', count=3)),
                f"{p.relative_to(root).as_posix()}: texts reworded")
    did(_edit(root / "config" / "history.yml", lambda t: t.rstrip("\n") + (
        '\n\n  - year: "2026"\n    type: both\n    title:\n      en: "A new milestone"\n      es: "Un nuevo hito"\n'
        '    desc:\n      en: "Something that happened."\n      es: "Algo que pasó."\n')),
        "config/history.yml: a milestone added")
    did(_edit(root / "config" / "expenses.yml", _sub(
        r"^(  - id: other\n    type: expense\n(?:    .*\n)+)",
        r"\1  - id: banners\n    type: expense\n    template: general\n    icon: shapes\n    color: slate\n"
        r'    label: { en: "Banners", es: "Pancartas" }' "\n", count=1)),
        "config/expenses.yml: a category added")
    did(_edit(root / "config" / "expenses.yml", _sub(r"^(icons: \[)", r"\1flag, ", count=1)),
        "config/expenses.yml: an icon added to the picker's set")
    did(_edit(root / "config" / "carry.yml", lambda t: t.rstrip("\n") + (
        '\n  "2028-01":   # a new month\n    - way: newcomer\n      text:\n        en: "A new tip."\n'
        '        es: "Un consejo nuevo."\n')),
        "config/carry.yml: a month of tips added")

    # ------------------------------------------------------------------ config/presentations, config/orientation.yml
    # (the deck writers' guide, config/presentations/README.md; the sessions' notes in config/orientation.yml): a deck
    # made longer, and the slips the deck and wording checks report — a card that says its length again, Spanish
    # that names Grapevine first, a classroom word
    for p in sorted((root / "config" / "presentations").glob("*.yml")):
        name = f"config/presentations/{p.name}"
        # (a fifth more, as a deck writer would lengthen it and the checker still takes it: its slides' minutes stay
        # within a quarter of the deck's — 15 minutes more would be a slip for the 10-minute booth visit)
        did(_edit(p, _sub(r"^(minutes:\s*)(\d+)", lambda m: m.group(1) + str(round(int(m.group(2)) * 1.2)), count=1)),
            f"{name}: the deck takes a fifth longer")
        did(_edit(p, _sub(r'^(  summary:\n    en: ")', r"\1In about an hour: ", count=1)),
            f"{name}: the card's summary says its length again (a slip)")
        did(_edit(p, _sub(r'^(  audience:\n    en: "[^"\n]*"\n    es: ")', r"\1Grapevine y La Viña: ", count=1)),
            f"{name}: the card's Spanish names Grapevine first (a slip)")
        # the video's and the recording's keys renamed in config/site.yml site.media (above), renamed where a deck
        # plays them too, as the committee would rename them (a `video` or `audio` slide's `media:`)
        did(_edit(p, _sub(r'''^([ \t]+media:[ \t]*)(["']?)(lv-su-historia|lv-carrito-chocon)\2([ \t]*(?:#.*)?)$''',
                          lambda m: m.group(1) + '"' + {"lv-su-historia": "lv-historia",
                                                        "lv-carrito-chocon": "lv-carrito-chocon-2020"}[m.group(3)]
                          + '"' + m.group(4))),
            f"{name}: … and renamed where a deck plays it")
    orientation = root / "config" / "orientation.yml"
    did(_edit(orientation, _sub(r"^(lessons:\n(?:.*\n)*?\s+minutes:\s*)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1),
                                count=1)), "config/orientation.yml: a session takes a minute more")
    did(_edit(orientation, _sub(r'^(lessons:\n(?:.*\n)*?\s+en: ")', r"\1We teach: ", count=1)),
        "config/orientation.yml: a session's English with a classroom word (a slip)")

    # ------------------------------------------------------------------ the translations the committee writes
    tr = root / "data" / "translations"
    did(_edit(tr / "glossary.yml", lambda t: t + '\nkeep:\n  - { en: "sponsee", es: "ahijado"\n'),
        "data/translations/glossary.yml: a line with a mistake (the file cannot be read)")
    did(_edit(tr / "overrides.yml", lambda t: t + '\n"The Joy of Living": { es: "La alegría de vivir"\n'),
        "data/translations/overrides.yml: a line with a mistake (the file cannot be read)")

    # ------------------------------------------------------------------ the documentation
    for doc in sorted([*root.glob("*.md"), *(root / "content").rglob("README.md"), *(root / "config").rglob("README.md")]):
        doc.unlink()
        did(True, f"{doc.relative_to(root).as_posix()} deleted")
    for folder in ("docs", "how-to"):
        if (root / folder).is_dir():
            shutil.rmtree(root / folder)
            did(True, f"{folder}/ deleted")
    return done
