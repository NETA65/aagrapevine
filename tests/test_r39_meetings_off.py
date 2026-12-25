"""Round 39 (N4-20) · the Grapevine meetings' list turned off on purpose (config/site.yml meetings.enabled: false):

  * Sync      — scripts/sync/meetings.py build_site writes no meetings and says so: "disabled": true (docs/DATA_SCHEMA.md);
                a list that is on but empty (never read, every office down) has no such flag.
  * Filter    — eleventy/filters/committee.js gvMeetings passes it on (gvm.disabled).
  * TheDistrictReport — /monthly/'s district report then has no "Grapevine meetings" part (report.js meetingsDefault:
                it linked to /meetings/#grapevine-meetings, a section that is not there then) and no county picker.
  * The page  — a build of /meetings/ and /es/meetings/ alone (ONLY=meetings) from data of the test's own (SITE_DATA):
                turned off, neither page has the section (#grapevine-meetings), its "Find a Grapevine meeting" button,
                the "isn't available right now" words or the "how a group gets on it" panel — the other two buttons
                stay, the weekly open meetings first, in both languages; a list that is on but empty still says it
                is not available, with its button.

    python -m unittest tests.test_r39_meetings_off -v
"""
from __future__ import annotations

import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from scripts.sync import meetings as M  # noqa: E402
from nodejs import node_path, run_js  # noqa: E402

STRINGS = {}
for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    STRINGS.update(json.loads(f.read_text(encoding="utf-8")))


def settings(enabled: bool) -> dict:
    return {"meetings": {"enabled": enabled, "type": "GR", "feeds": []}}


class Sync(unittest.TestCase):
    def test_turned_off_says_so(self):
        s = M.build_site({"items": [{"id": "mtg:1"}], "updated": "2026-11-28T12:00:00Z"}, settings(False))
        self.assertEqual((s["items"], s["groups"], s["sources"], s.get("disabled")), ([], [], [], True))

    def test_on_but_empty_has_no_flag(self):
        self.assertNotIn("disabled", M.build_site({}, settings(True)))
        self.assertNotIn("disabled", M.empty_site())


class Filter(unittest.TestCase):
    def test_gvm_disabled(self):
        r = run_js(self, r"""
          const C = await imp("eleventy/filters/committee.js");
          out([C.gvMeetings({ disabled: true, items: [], sources: [] }, "en", {}).disabled, C.gvMeetings({ items: [] }, "es", {}).disabled,
               C.gvMeetings(null, "en", {}).disabled]);""")
        self.assertEqual(r, [True, False, False])


class TheDistrictReport(unittest.TestCase):
    """(round 39 review) /monthly/'s district report (eleventy/filters/report.js meetingsDefault): turned off, its
    "Grapevine meetings" section is empty — left out of the report — and links to no #grapevine-meetings; on but
    empty, it still points to the list."""

    def test_turned_off_no_paragraph_and_no_link(self):
        r = run_js(self, r"""
          const R = await imp("eleventy/filters/report.js");
          const site = { url: "https://example.org" };
          const res = {};
          for (const [name, meetings] of Object.entries(input)) {
            const m = R.reportModel({ meetings }, {}, { ways: [], tips: {}, wayById: {} }, site, new Date("2026-11-28T18:00:00Z"));
            res[name] = { options: m.meetings.options.length,
                          text: Object.fromEntries(["en", "es"].map((L) => [L, m.langs[L].sections.find((s) => s.id === "meetings").text])),
                          report: Object.fromEntries(["en", "es"].map((L) => [L, R.reportText(m, L)])) };
          }
          out(res);""", data={"off": {**M.empty_site("2026-11-28T12:00:00Z"), "disabled": True},
                              "empty": M.empty_site("2026-11-28T12:00:00Z")})
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertEqual(r["off"]["text"][lang], "")
                self.assertNotIn("#grapevine-meetings", r["off"]["report"][lang])
                self.assertNotIn(STRINGS["report.s.meetings"][lang], r["off"]["report"][lang], "an empty section is left out")
                base = "https://example.org" + ("/es" if lang == "es" else "")
                self.assertEqual(r["empty"]["text"][lang],
                                 STRINGS["report.m_empty"][lang].replace("{url}", f"{base}/meetings/#grapevine-meetings"))
        self.assertEqual((r["off"]["options"], r["empty"]["options"]), (0, 0), "no county to pick: the picker stays out")

    def test_the_picker_only_with_something_to_pick(self):
        page = (ROOT / "src" / "pages" / "monthly.njk").read_text(encoding="utf-8")
        self.assertIn("""<template x-if="s.id === 'meetings' && D.meetings.options.length">""", page)


class ThePage(unittest.TestCase):
    """/meetings/ and /es/meetings/ built alone, from the test's own data."""

    pages: dict = {}

    @classmethod
    def setUpClass(cls):
        cls.tmp = None
        if not node_path() or not (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir():
            return
        cls.tmp = Path(tempfile.mkdtemp(prefix="gv-meetings-off-"))
        for name, meetings in (("off", {**M.empty_site("2026-11-28T12:00:00Z"), "disabled": True}),
                               ("empty", M.empty_site("2026-11-28T12:00:00Z"))):
            data = cls.tmp / name / "data"
            data.mkdir(parents=True)
            (data / "meetings.json").write_text(json.dumps(meetings), encoding="utf-8")
            out = cls.tmp / name / "site"
            env = {**os.environ, "PATH_PREFIX": "/", "I18N_STRICT": "1", "ONLY": "meetings", "NODE_NO_WARNINGS": "1",
                   "SITE_DATA": str(data), "WRITERS_ARCHIVE": "", "GITHUB_ACTIONS": ""}
            env.pop("MONTHLY_NOW", None)
            run = subprocess.run([node_path(), str(ROOT / "node_modules" / "@11ty" / "eleventy" / "cmd.cjs"), "--quiet", "--output", str(out)],
                                 cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
            if run.returncode != 0:
                raise AssertionError(run.stderr[-3000:])
            for lang, rel in (("en", "meetings/index.html"), ("es", "es/meetings/index.html")):
                cls.pages[(name, lang)] = htmllib.unescape((out / rel).read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        if cls.tmp:
            shutil.rmtree(cls.tmp, True)

    def setUp(self):
        if not self.pages:
            self.skipTest("Node.js or the npm packages are missing")

    def jumps(self, html: str) -> list[str]:
        nav = re.search(r'<nav class="hero-actions"[^>]*>(.*?)</nav>', html, re.S)
        self.assertIsNotNone(nav)
        return re.findall(r'<a href="#([\w-]+)" class="(btn-[\w-]+)"', nav.group(1))

    def test_turned_off_the_section_is_not_there(self):
        for lang in ("en", "es"):
            html = self.pages[("off", lang)]
            with self.subTest(lang=lang):
                self.assertNotIn('id="grapevine-meetings"', html)
                self.assertNotIn('href="#grapevine-meetings"', html)
                self.assertNotIn(STRINGS["committee.gvm.empty_title"][lang], html)
                self.assertNotIn(STRINGS["committee.gvm.cta_title"][lang], html)
                self.assertEqual(self.jumps(html), [("weekly-open", "btn-light"), ("committee-meeting", "btn-on-dark")])
                self.assertIn('id="weekly-open"', html)

    def test_on_but_empty_says_so_with_its_button(self):
        want = {"en": [("grapevine-meetings", "btn-light"), ("weekly-open", "btn-on-dark"), ("committee-meeting", "btn-on-dark")],
                "es": [("weekly-open", "btn-light"), ("grapevine-meetings", "btn-on-dark"), ("committee-meeting", "btn-on-dark")]}
        for lang in ("en", "es"):
            html = self.pages[("empty", lang)]
            with self.subTest(lang=lang):
                self.assertIn('id="grapevine-meetings"', html)
                self.assertIn(STRINGS["committee.gvm.empty_title"][lang], html)
                self.assertEqual(self.jumps(html), want[lang])


if __name__ == "__main__":
    unittest.main()
