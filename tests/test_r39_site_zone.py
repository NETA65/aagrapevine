"""Round 39 (P7-3) · config/site.yml site.timezone is the site's zone everywhere — the build, the sync, the monthly
e-mail, the booth's downloader and the posters' share pictures:

  * OneSetting — no code writes "America/Chicago" as the zone it works in: only as the fallback when the setting is
                 missing or unknown ("|| …", "or …", .get("timezone", …), DEFAULT_ZONE, the fallback in an except), as
                 a name in a table of zones' words (TZ_NAMES, a flyer's "centro" …) or to give that zone its words;
                 an ops tool's browser on this computer may be given it (timezone_id=, scripts/ops/ only: the pages
                 show their times in the site's zone, window.SITE.tz, whatever the browser's own). A comment, a
                 docstring or a page comment that only names the zone is words, not code (tests/code_lines.py).
  * EachPlace  — the places that used to say Chicago themselves follow the setting: the booth downloader's reader of
                 the settings' text (booth-media-core.mjs siteZone), the monthly e-mail (send_digest), the posters'
                 browser (poster_share: the zone build.json says), the weekly open meetings' words (build_data: in
                 another zone, that zone's words), an outside calendar's time without a zone (events_external).

The words the pages write by hand ("Central", "hora del Centro", hundreds of them in src/_i18n) still need changing
with the zone: how-to/settings.md says so. The workflows' TZ=America/Chicago lines are said there too.

    python -m unittest tests.test_r39_site_zone -v
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from code_lines import code_lines, mask  # noqa: E402
from nodejs import run_js  # noqa: E402

CHI = '["\']America/Chicago["\']'
# what may say "America/Chicago": the fallback without a usable setting, a table of zones' words, a zone's own words
ALLOWED = [
    re.compile(r"(?:\|\||\bor|\belse)\s*" + CHI),                            # x || "America/Chicago", x or / else "…"
    re.compile(r"\.get\(\s*[\"']timezone[\"']\s*,\s*" + CHI + r"\s*\)"),       # .get("timezone", "…")
    re.compile(r"\bDEFAULT_ZONE\s*=\s*" + CHI),                               # central-time.js
    re.compile(CHI + ":"), re.compile(r"[\"']:\s*" + CHI),                     # a table's key or value ("centro": "…")
    re.compile(r"==\s*" + CHI),                                               # that zone's own words
    re.compile(r"\btz\s*:\s*str\s*=\s*" + CHI),                               # a parameter's default (poster_share)
]
# an ops tool's browser on this computer (Playwright's timezone_id=, scripts/ops/ only)
OPS_BROWSER = re.compile(r"\btimezone_id\s*=\s*" + CHI)
EXCEPT_FALLBACK = re.compile(r"^\s*(?:return ZoneInfo\(" + CHI + r"\)|\w+ = ZoneInfo\(" + CHI + r"\)|"
                             r"[\w, ]+ = [^=]*" + CHI + r"[^=]*)\s*(?:#.*)?$")
SCAN = ("eleventy", "src", "scripts")
SUFFIXES = (".js", ".mjs", ".py", ".njk")


def zone_lines(rel: str, lines: list[str], code: list[str]) -> list[str]:
    """The lines of one file that name the zone as their own, "path:line: text" (rel: its path from the repository's
    root; lines and code: tests/code_lines.py code_lines — its lines, and the same without comments and docstrings)."""
    allowed = ALLOWED + ([OPS_BROWSER] if rel.startswith("scripts/ops/") else [])
    found = []
    for n, line in enumerate(code):
        if not re.search(CHI, line):
            continue
        rest = line
        for a in allowed:
            rest = a.sub("", rest)
        if not re.search(CHI, rest):
            continue
        before = " ".join(code[max(0, n - 2):n])
        if re.search(r"\bexcept\b", before) and EXCEPT_FALLBACK.match(line):
            continue
        found.append(f"{rel}:{n + 1}: {lines[n].strip()[:120]}")
    return found


class OneSetting(unittest.TestCase):
    def test_only_fallbacks_name_the_zone(self):
        found = []
        for top in SCAN:
            for p in sorted((ROOT / top).rglob("*")):
                if p.suffix not in SUFFIXES or not p.is_file() or "node_modules" in p.parts:
                    continue
                found += zone_lines(p.relative_to(ROOT).as_posix(), *code_lines(p))
        self.assertEqual(found, [], "the site's zone is config/site.yml site.timezone: TZ in the build, site_tz() in "
                                    "the sync (scripts/sync/common.py), window.SITE.tz in the browser; the zone's "
                                    "name only as the fallback (x || \"America/Chicago\", x or \"America/Chicago\")")

    def test_words_are_not_code(self):
        # (round 39 review) a comment, a docstring or a page comment may name the zone; the code beside it may not
        def scan(rel: str, text: str) -> list[int]:
            return [int(x.split(":")[1]) for x in zone_lines(rel, text.split("\n"), mask(text, Path(rel).suffix).split("\n"))]

        py = "\n".join([
            "def zone_or_central(name):",
            '    """A time zone by its name ("America/Chicago"); Central when it is missing."""',
            '    return ZoneInfo(str(name or "America/Chicago"))  # the zone, "America/Chicago"',
            '# the old zone: ZoneInfo("America/Chicago")',
            "def day(v):",
            '    return v.astimezone(ZoneInfo("America/Chicago")).date()',
            "MSG = 'a time zone like \"America/Chicago\"'",
            'URL = "https://x/#a"; TZ = "America/Chicago"',
            ""])
        self.assertEqual(scan("scripts/sync/x.py", py), [6, 7, 8], "the code's own zone: a call, a message's words, a value")
        js = "\n".join([
            '// the zone: "America/Chicago"',
            '/* "America/Chicago"',
            '   "America/Chicago" */',
            'const u = "https://example.org/a"; const z = "America/Chicago";',
            r'const t = x.replace(/\/*$/, "/"); // "America/Chicago"',
            'const tz = opt.tz || "America/Chicago"; // a fallback',
            ""])
        self.assertEqual(scan("eleventy/x.js", js), [4])
        njk = "\n".join([
            '{#- the zone, "America/Chicago" -#}',
            '<!-- "America/Chicago" -->',
            "<p>It's Central time</p>",
            '{{ d | when("America/Chicago") }}',
            ""])
        self.assertEqual(scan("src/x.njk", njk), [4])
        ops = 'ctx = browser.new_context(timezone_id="America/Chicago", locale="en-US")\n'
        self.assertEqual(scan("scripts/ops/app_screenshots.py", ops), [], "an ops tool's browser")
        self.assertEqual(scan("scripts/sync/x.py", ops), [1], "… only there")


class EachPlace(unittest.TestCase):
    def test_the_booth_downloader_reads_the_setting(self):
        r = run_js(self, r"""
          const core = await imp("scripts/build/booth-media-core.mjs");
          out(input.map((t) => core.siteZone(t)));""", data=[
            "site:\n  url: x\n  timezone: \"America/Denver\"\nbooth:\n  timezone: Europe/Madrid\n",
            "site:\n  # the zone\n  timezone: America/New_York   # Eastern\n",
            "site:\n  url: x\nweekly:\n  timezone: America/New_York\n",          # another block's
            "site:\n  media:\n    timezone: Asia/Tokyo\n",                          # deeper down
            "site:\n  timezone: Central\n", "", "no site block at all",
            (ROOT / "config" / "site.yml").read_text(encoding="utf-8")], needs_modules=False)
        self.assertEqual(r[:7], ["America/Denver", "America/New_York", "America/Chicago", "America/Chicago", "America/Chicago",
                                 "America/Chicago", "America/Chicago"])
        self.assertTrue(r[7], "the real settings give a zone")

    def test_the_monthly_email(self):
        from scripts.notify import send_digest as D
        with mock.patch.object(D, "load_config", return_value={"site": {"timezone": "America/Denver"}}):
            self.assertEqual(D._site_zone().key, "America/Denver")
        with mock.patch.object(D, "load_config", return_value={"site": {"timezone": "Central"}}):
            self.assertEqual(D._site_zone().key, "America/Chicago")
        with mock.patch.object(D, "load_config", return_value={}):
            self.assertEqual(D._site_zone().key, "America/Chicago")

    def test_the_posters_browser(self):
        from scripts.ops import poster_share as P
        tmp = Path(tempfile.mkdtemp(prefix="gv-zone-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(P.site_zone(tmp), "America/Chicago", "no build.json")
        (tmp / "build.json").write_text(json.dumps({"tz": "America/Denver"}), encoding="utf-8")
        self.assertEqual(P.site_zone(tmp), "America/Denver")
        (tmp / "build.json").write_text(json.dumps({"tz": "<script>"}), encoding="utf-8")
        self.assertEqual(P.site_zone(tmp), "America/Chicago")
        # … and the browser that takes the pictures is in it (OneSetting lets an ops tool's timezone_id= name Central:
        # this one must not)
        (tmp / "build.json").write_text(json.dumps({"tz": "America/Denver"}), encoding="utf-8")
        browser = mock.MagicMock()
        fake = types.SimpleNamespace(sync_playwright=lambda: contextlib.nullcontext(None))
        with mock.patch.object(P, "SiteServer"), mock.patch.object(P, "launch", return_value=(browser, "chrome")), \
                mock.patch.dict(sys.modules, {"playwright.sync_api": fake}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(P.make(tmp, []), [])
        self.assertEqual(browser.new_context.call_args.kwargs["timezone_id"], "America/Denver")

    def test_the_weekly_open_meetings_words(self):
        from scripts.sync import build_data as B
        it = {"kind": "meeting", "extra": {"weekday": "wednesday", "start_local": "12:00", "timezone": "America/New_York",
                                           "next_start": "2026-09-30T16:00:00Z", "zoom_id": "871 2036 8287", "passcode": "238047"}}
        central = B.weekly_open_labels(it)
        self.assertEqual(central["when"], {"en": "Wednesdays at 11:00 AM Central", "es": "Los miércoles a las 11:00 a. m. (hora del Centro)"})
        with mock.patch.object(B, "site_tz", return_value=ZoneInfo("America/Denver")):
            mountain = B.weekly_open_labels(it)
        self.assertEqual(mountain["when"], {"en": "Wednesdays at 10:00 AM Mountain", "es": "Los miércoles a las 10:00 a. m. (hora de la Montaña)"})
        self.assertNotIn("Central", json.dumps(mountain, ensure_ascii=False))
        self.assertNotIn("hora del Centro", json.dumps(mountain, ensure_ascii=False))

    def test_an_outside_calendars_time_without_a_zone(self):
        from scripts.sync import events_external as E
        self.assertEqual(E._parse_ld_dt("2026-11-20T19:00:00"), datetime(2026, 11, 20, 19, tzinfo=ZoneInfo("America/Chicago")))
        with mock.patch.object(E, "site_tz", return_value=ZoneInfo("America/Denver")):
            self.assertEqual(E._parse_ld_dt("2026-11-20T19:00:00").utcoffset().total_seconds(), -7 * 3600)
            # its last day in the site's zone: 11 PM Mountain on the 20th is the 21st in UTC
            self.assertTrue(E.not_past({"start": "2026-11-21T06:00:00Z"}, datetime(2026, 11, 20).date()))
            self.assertFalse(E.not_past({"start": "2026-11-21T06:00:00Z"}, datetime(2026, 11, 21).date()))


if __name__ == "__main__":
    unittest.main()
