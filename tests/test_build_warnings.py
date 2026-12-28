"""Build warnings (eleventy/build-warnings.js): a missing icon, a page missing from the sitemap, a link in the
data that had to be repaired or hidden.

  * Each is printed as before ("[icon] missing icon: x", "[sitemap] missing page(s): …", "[links] …") and
    remembered; at the end of the build: STRICT_BUILD=1 fails it, listing them; BUILD_WARNINGS=<file> gets them,
    one per line (empty: none); on GitHub Actions each is an annotation (an error when strict, else a warning).
    The same warning on many pages is listed once, with its count ("(×245)").
  * Where they come from: the {% icon %} shortcode, committee.js's own icons and the area sprites ({% micon %} …),
    the sitemap's required pages, src/_data/db.js's link cleaning.
  * The real command line: a strict build with the booth display's expected `[booth]` notes (a Drive file it cannot
    show) passes; one with a bad link in the data fails (exit code ≠ 0); without STRICT_BUILD it passes and
    writes the list.
  * The workflows: the Code check (check.yml) builds with STRICT_BUILD=1; Website update (update.yml) builds
    without it, hands BUILD_WARNINGS to "Check the build", which lists the warnings in the run's summary and
    still passes. Both "Check the build" steps require every stylesheet — main.css and the page-area ones — and
    fail, naming it, when one is missing (their bash, run here against a stand-in _site).

Skipped without Node.js / the site's npm packages (tests/nodejs.py) or bash.

    python -m unittest tests.test_build_warnings -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import node_path, run_js  # noqa: E402
from test_morning import bash_path, step_of  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
BOOTH_FIX = "tests/fixtures/booth_csv/"
AREA_SHEETS = ["bingo.css", "booth.css", "expenses.css", "monthly.css", "orientation.css", "presentations.css", "report.css"]
SHEETS = sorted(p.name for p in (ROOT / "src" / "assets" / "css").glob("*.css"))   # what the build makes: each one


def workflow(name: str) -> dict:
    return yaml.safe_load((WF / name).read_text(encoding="utf-8"))


# ============================================================================ the module
class Module(unittest.TestCase):
    def test_strict_fails_listing_them_and_the_list_goes_to_the_file(self):
        r = run_js(self, r"""
          const W = await imp("eleventy/build-warnings.js");
          const said = [], logged = [], files = {};
          const warn = console.warn, log = console.log;
          console.warn = (s) => said.push(s); console.log = (s) => logged.push(s);
          const write = (f, t) => { files[f] = t; };
          const res = {};
          try {
            W.buildWarning("icon", "missing icon: nope");
            W.buildWarning("links", "events.json ev:x: url \"www.x.org\" → https://www.x.org");
            res.soFar = W.buildWarnings();
            res.lenient = W.finishBuild({ BUILD_WARNINGS: "w.txt" }, write);
            res.afterLenient = W.buildWarnings();
            W.buildWarning("sitemap", "missing page(s): /offline/, /es/offline/");
            try { W.finishBuild({ STRICT_BUILD: "1", BUILD_WARNINGS: "s.txt", GITHUB_ACTIONS: "true" }, write); res.threw = null; }
            catch (e) { res.threw = e.message; }
            res.annotations = logged.splice(0);
            res.clean = W.finishBuild({ STRICT_BUILD: "1", BUILD_WARNINGS: "c.txt" }, write);   // none: no failure
            W.buildWarning("icon", "missing icon: 100%\nsure");
            res.zero = W.finishBuild({ STRICT_BUILD: "0", GITHUB_ACTIONS: "true" }, write);       // "0" is not strict
            res.annotations2 = logged.splice(0);
            // the same warning on every page (an icon missing from the layout): printed each time, listed once
            for (let i = 0; i < 245; i++) W.buildWarning("icon", "missing icon: in-the-layout");
            W.buildWarning("sitemap", "missing page(s): /digest/");
            W.buildWarning("icon", "missing icon: in-the-layout");
            res.printedRepeats = said.filter((s) => s === "[icon] missing icon: in-the-layout").length;
            try { W.finishBuild({ STRICT_BUILD: "1", BUILD_WARNINGS: "r.txt" }, write); res.threwRepeats = null; }
            catch (e) { res.threwRepeats = e.message; }
            res.strictValues = Object.fromEntries(["1", "true", "yes", "", "0", "false", "no", "off", " 0 ", "FALSE"]
              .map((v) => [v, W.isStrict({ STRICT_BUILD: v })]));
            res.strictUnset = W.isStrict({});
          } finally { console.warn = warn; console.log = log; }
          out({ ...res, said, files });""", needs_modules=False)
        self.assertEqual(r["said"][:3], ["[icon] missing icon: nope", '[links] events.json ev:x: url "www.x.org" → https://www.x.org',
                                         "[sitemap] missing page(s): /offline/, /es/offline/"], "printed as before")
        self.assertEqual(r["soFar"], r["said"][:2])
        self.assertEqual(r["lenient"], r["said"][:2], "without STRICT_BUILD: listed, no failure")
        self.assertEqual(r["afterLenient"], [], "a build summed up starts the next one clean")
        self.assertEqual(r["files"]["w.txt"], "\n".join(r["said"][:2]) + "\n")
        self.assertIn("STRICT_BUILD: 1 build warning(s)", r["threw"])
        self.assertIn("[sitemap] missing page(s): /offline/, /es/offline/", r["threw"])
        self.assertEqual(r["files"]["s.txt"], "[sitemap] missing page(s): /offline/, /es/offline/\n", "the list is written before failing")
        self.assertEqual(r["annotations"], ["::error title=Build warning::[sitemap] missing page(s): /offline/, /es/offline/"])
        self.assertEqual((r["clean"], r["files"]["c.txt"]), ([], ""), "no warning: an empty file, no failure")
        self.assertEqual(r["zero"], ["[icon] missing icon: 100%\nsure"])
        self.assertEqual(r["annotations2"], ["::warning title=Build warning::[icon] missing icon: 100%25%0Asure"])
        # a warning that comes on every page: printed each time (as before), listed once with its count
        self.assertEqual(r["printedRepeats"], 246)
        self.assertEqual(r["files"]["r.txt"], "[icon] missing icon: in-the-layout (×246)\n[sitemap] missing page(s): /digest/\n")
        self.assertIn("STRICT_BUILD: 2 build warning(s)", r["threwRepeats"])
        # STRICT_BUILD: on for any value but "", 0, false, no, off
        self.assertEqual(r["strictValues"], {"1": True, "true": True, "yes": True, "": False, "0": False, "false": False,
                                             "no": False, "off": False, " 0 ": False, "FALSE": False})
        self.assertFalse(r["strictUnset"])


# ============================================================================ where they come from
class Sources(unittest.TestCase):
    def test_sitemap_and_data_links(self):
        tmp = Path(tempfile.mkdtemp(prefix="gv-build-warnings-"))
        try:
            archive = tmp / "writers_archive.json"
            archive.write_text(json.dumps({"updated": None, "items": [
                {"id": "wa:bad", "kind": "article", "title": "Bad", "url": "javascript:alert(1)"},
                {"id": "wa:www", "kind": "article", "title": "Repaired", "url": "www.example.org/story"},
                {"id": "wa:zoom", "kind": "article", "title": "Zoom", "url": " zoom.us/j/123 ", "image": "//cdn.example.org/a.png"},
                {"id": "wa:tab", "kind": "article", "title": "Tab", "url": "www.exam\tple.org/x"},
            ]}), encoding="utf-8")
            r = run_js(self, r"""
              const W = await imp("eleventy/build-warnings.js");
              const S = await imp("src/pages/sitemap.11ty.js");
              const D = await imp("src/_data/db.js");
              const warn = console.warn, log = console.log, logged = [];
              console.warn = () => {}; console.log = (s) => logged.push(s);
              try {
                S.render({ site: { url: "https://x.example/aagrapevine" }, collections: { all: [] } });
                const sitemap = W.buildWarnings(); W.clearBuildWarnings();
                const db = D.default();
                out({ sitemap, links: W.buildWarnings(), logged, kept: db.writers_archive.items.map((i) => [i.url, i.image || ""]),
                      problems: db.status.link_problems.filter((p) => p.where.startsWith("writers_archive")).length });
              } finally { console.warn = warn; console.log = log; }""",
                       env={"ONLY": "", "WRITERS_ARCHIVE": str(archive), "SITE_DATA": str(tmp / "no-data")})   # (not the day's data)
        finally:
            shutil.rmtree(tmp, True)
        self.assertEqual(r["sitemap"], ["[sitemap] missing page(s): /, /es/, /whats-new/, /es/whats-new/, /published/, /es/published/, "
                                        "/read/, /es/read/, /monthly/, /es/monthly/, /digest/, /es/digest/, /offline/, /es/offline/"])
        self.assertEqual(r["kept"], [["https://www.example.org/story", ""], ["https://zoom.us/j/123", "https://cdn.example.org/a.png"],
                                     ["https://www.example.org/x", ""]])
        # a value hidden, an item left out, a repair that changed more than the scheme: build warnings …
        self.assertEqual(r["links"][0], "[links] 3 link value(s) in data/site repaired or hidden:")
        self.assertEqual(r["links"][1:], [
            '[links] writers_archive.json wa:bad: url "javascript:alert(1)" is not a usable link — hidden',
            '[links] writers_archive.json wa:tab: url "www.exam\\tple.org/x" → https://www.example.org/x',
            "[links] writers_archive.json wa:bad: left out — its link is not usable"])
        # … a link that only lacked its https:// ("www.…", "zoom.us/j/…", "//host", as the committee's guides allow):
        # a plain note, never a warning (a strict build passes) — still in db.status.link_problems
        notes = [s for s in r["logged"] if str(s).startswith("[links]")]
        self.assertEqual(notes, [
            '[links] note: writers_archive.json wa:www: url "www.example.org/story" → https://www.example.org/story',
            '[links] note: writers_archive.json wa:zoom: url " zoom.us/j/123 " → https://zoom.us/j/123',
            '[links] note: writers_archive.json wa:zoom: image "//cdn.example.org/a.png" → https://cdn.example.org/a.png'])
        self.assertEqual(r["problems"], 6)

    def test_only_links_written_without_https_build_strictly(self):
        """A build whose data holds only links that lacked their https:// (a bulletin post's `url: www.…`, as
        how-to/bulletin.md allows) has no build warning: a strict build (the Code check) passes."""
        tmp = Path(tempfile.mkdtemp(prefix="gv-build-warnings-"))
        try:
            archive = tmp / "writers_archive.json"
            archive.write_text(json.dumps({"updated": None, "items": [
                {"id": "ann:x", "kind": "article", "title": "Post", "url": "www.neta65.org/events", "image": "neta65.org/x.jpg"},
            ]}), encoding="utf-8")
            r = run_js(self, r"""
              const W = await imp("eleventy/build-warnings.js");
              const D = await imp("src/_data/db.js");
              const warn = console.warn, log = console.log;
              console.warn = () => {}; console.log = () => {};
              try {
                W.clearBuildWarnings();
                const db = D.default();
                const mine = W.buildWarnings().filter((w) => w.includes("writers_archive"));
                let threw = null;
                W.clearBuildWarnings();
                for (const w of mine) W.buildWarning("x", w);
                try { W.finishBuild({ STRICT_BUILD: "1" }); } catch (e) { threw = e.message; }
                out({ mine, threw, kept: db.writers_archive.items.map((i) => [i.url, i.image]) });
              } finally { console.warn = warn; console.log = log; }""",
                       env={"ONLY": "", "WRITERS_ARCHIVE": str(archive), "SITE_DATA": str(tmp / "no-data")})
        finally:
            shutil.rmtree(tmp, True)
        self.assertEqual(r["kept"], [["https://www.neta65.org/events", "https://neta65.org/x.jpg"]])
        self.assertEqual((r["mine"], r["threw"]), ([], None))

    def test_the_committee_pages_own_icons(self):
        """committee.js draws icons in its own markup (a shortcode can't call the {% icon %} shortcode): an unknown
        name is a build warning there too."""
        r = run_js(self, r"""
          const W = await imp("eleventy/build-warnings.js");
          const C = await imp("eleventy/filters/committee.js");
          const warn = console.warn; console.warn = () => {};
          try {
            W.clearBuildWarnings();
            const known = C.icon("calendar", "size-4"), unknown = C.icon("no-such-icon-anywhere");
            out({ known, unknown, warnings: W.buildWarnings() });
          } finally { console.warn = warn; }""")
        self.assertIn('<use href="#i-calendar"/>', r["known"])
        self.assertEqual(r["unknown"], "")
        self.assertEqual(r["warnings"], ["[icon] missing icon: no-such-icon-anywhere"])

    def test_icons_in_a_build(self):
        """An Eleventy build (no files written) of one page with an unknown icon and an icon outside its sprite."""
        tmp = Path(tempfile.mkdtemp(prefix="gv-build-warnings-"))
        listed = tmp / "warnings.txt"
        script = r"""
          process.env.ONLY = "no-page-of-the-site";
          const os = await import("node:os");
          const { Eleventy } = await import("@11ty/eleventy");
          const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-build-warnings-"));
          try {
            const elev = new Eleventy("src", dir, {
              quietMode: true, configPath: "eleventy.config.js",
              config(cfg) {
                cfg.addTemplate("warn-test.njk", '<p>{% icon "no-such-icon-anywhere" %}{% icon "calendar-days" %}{% micon "not-in-the-sprite" %}</p>',
                                { permalink: "/warn-test/index.html", sitemap: false, eleventyExcludeFromCollections: true });
              },
            });
            try { const pages = await elev.toJSON(); out({ ok: true, page: (pages.find((p) => p.url === "/warn-test/") || {}).content || "" }); }
            catch (e) { out({ ok: false, error: String(e && e.message || e) }); }
          } finally { fs.rmSync(dir, { recursive: true, force: true }); }"""
        try:
            strict = run_js(self, script, env={"STRICT_BUILD": "1", "BUILD_WARNINGS": str(listed), "GITHUB_ACTIONS": ""})
            strict_list = listed.read_text(encoding="utf-8")
            lenient = run_js(self, script, env={"STRICT_BUILD": "", "BUILD_WARNINGS": str(listed), "GITHUB_ACTIONS": ""})
            lenient_list = listed.read_text(encoding="utf-8")
        finally:
            shutil.rmtree(tmp, True)
        want = ["[icon] missing icon: no-such-icon-anywhere", '[media] micon: "not-in-the-sprite" is not in SPRITE_ICONS']
        self.assertFalse(strict["ok"], "STRICT_BUILD=1 fails the build")
        self.assertIn("STRICT_BUILD: 2 build warning(s)", strict["error"])
        for w in want:
            self.assertIn(w, strict["error"])
        self.assertEqual(strict_list.splitlines(), want)
        self.assertTrue(lenient["ok"], "without STRICT_BUILD the build goes on")
        self.assertIn("<svg", lenient["page"], "the known icon is drawn")
        self.assertEqual(lenient_list.splitlines(), want, "… and the warnings are listed for the run's summary")


# ============================================================================ the real command line
class CommandLine(unittest.TestCase):
    """`eleventy` as the workflows run it (only the sitemap page: ONLY=sitemap), with the booth's video and sound
    files not downloaded (BOOTH_MANIFEST: none) — the Code check's expected notes. The data is the test's own
    (SITE_DATA), never the day's data/site: this tests the build, and a link the day's data needed repaired must not
    fail it (the Code check's strict build of the real data says so)."""

    def run_build(self, out: Path, data: Path, **env_extra) -> subprocess.CompletedProcess:
        if not node_path() or not (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir():
            self.skipTest("Node.js or the site's npm packages are missing")
        env = {**os.environ, "PATH_PREFIX": "/aagrapevine/", "I18N_STRICT": "1", "ONLY": "sitemap", "NODE_NO_WARNINGS": "1",
               "BOOTH_DRIVE": BOOTH_FIX + "drive-booth.json", "BOOTH_MANIFEST": BOOTH_FIX + "no-such-manifest.json",
               "GITHUB_ACTIONS": "", "SITE_DATA": str(data), **env_extra}
        for k in ("STRICT_BUILD", "BUILD_WARNINGS", "WRITERS_ARCHIVE"):
            if k not in env_extra:
                env.pop(k, None)
        return subprocess.run([node_path(), str(ROOT / "node_modules" / "@11ty" / "eleventy" / "cmd.cjs"), "--output", str(out)],
                              cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)

    def test_strict_passes_with_the_expected_notes_and_fails_on_a_warning(self):
        tmp = Path(tempfile.mkdtemp(prefix="gv-cli-warnings-"))
        try:
            # links written without their https:// (a bulletin post's `url: www.…`, an event's `online_url:
            # zoom.us/j/…`, as the committee's guides allow): repaired, a note — never a warning
            data = tmp / "data"
            data.mkdir()
            (data / "events.json").write_text(json.dumps({"updated": None, "items": [
                {"id": "ev:manual:2099-01-02-x", "kind": "event", "title": "X", "url": "www.neta65.org/events",
                 "date": "2099-01-02T18:00:00Z", "extra": {"slug": "2099-01-02-x", "start": "2099-01-02T18:00:00Z",
                                                          "online_url": "zoom.us/j/123456789"}}]}), encoding="utf-8")
            ok = self.run_build(tmp / "a", data, STRICT_BUILD="1")
            self.assertEqual(ok.returncode, 0, ok.stderr[-3000:])
            self.assertIn("no picture to show: the sync gave no address for it", ok.stdout + ok.stderr, "the booth's notes are there …")
            self.assertIn('[links] note: events.json ev:manual:2099-01-02-x: url "www.neta65.org/events" → https://www.neta65.org/events',
                          ok.stdout + ok.stderr)
            self.assertNotIn("STRICT_BUILD", ok.stdout + ok.stderr, "… and do not count")
            self.assertTrue((tmp / "a" / "sitemap.xml").is_file())

            archive = tmp / "writers_archive.json"
            archive.write_text(json.dumps({"updated": None, "items": [{"id": "wa:bad", "kind": "article", "title": "Bad", "url": "javascript:x"}]}),
                               encoding="utf-8")
            bad = self.run_build(tmp / "b", data, STRICT_BUILD="1", WRITERS_ARCHIVE=str(archive))
            self.assertNotEqual(bad.returncode, 0, "a build warning fails a strict build")
            self.assertIn("STRICT_BUILD: 3 build warning(s)", bad.stdout + bad.stderr)
            self.assertIn("[links] writers_archive.json wa:bad: left out — its link is not usable", bad.stdout + bad.stderr)

            listed = tmp / "warnings.txt"
            lenient = self.run_build(tmp / "c", data, WRITERS_ARCHIVE=str(archive), BUILD_WARNINGS=str(listed))
            self.assertEqual(lenient.returncode, 0, lenient.stderr[-3000:])
            self.assertEqual(listed.read_text(encoding="utf-8").splitlines(),
                             ["[links] 2 link value(s) in data/site repaired or hidden:",
                              '[links] writers_archive.json wa:bad: url "javascript:x" is not a usable link — hidden',
                              "[links] writers_archive.json wa:bad: left out — its link is not usable"])
            self.assertFalse((tmp / "c" / "build-warnings.txt").exists(), "the list is never published with the site")
        finally:
            shutil.rmtree(tmp, True)


# ============================================================================ the committee's files (round 39, N6-3)
DATA_FILES = ("carry", "orientation", "history", "expenses", "presentations")


class CommitteeFiles(unittest.TestCase):
    """(Round 39, N6-3) A problem in one of the committee's own files that the build can work around (config/carry.yml,
    orientation.yml, history.yml, expenses.yml, a presentation deck: src/_data/*.js → configProblem) stops a build
    under I18N_STRICT — both workflows, the tests — as before; with CONFIG_LENIENT=1 beside it, it is a "[config]"
    build warning instead (listed in Website update's run summary, the site built all the same) — a switch no workflow
    sets yet (the owner's call). A file the YAML reader cannot get past is said with its line (yamlProblem), and the
    loader goes on as without the file when it may; config/site.yml (no build without it) stops every build, in
    words. Without I18N_STRICT (Link check's build, `npm start`): a log line — as before for a problem the loader works
    around; a YAML typo, which before round 39 stopped every build, now goes on there as without the file too."""

    def test_config_problem(self):
        r = run_js(self, r"""
          const W = await imp("eleventy/build-warnings.js");
          const said = [], warn = console.warn;
          console.warn = (s) => said.push(String(s));
          const res = {};
          try {
            for (const [k, env] of Object.entries({ strict: { I18N_STRICT: "1" }, lenient: { I18N_STRICT: "1", CONFIG_LENIENT: "1" },
                                                    off: { I18N_STRICT: "1", CONFIG_LENIENT: "0" }, plain: {} })) {
              W.clearBuildWarnings(); said.length = 0;
              try { W.configProblem('[carry] config/carry.yml: tips 2026-12 #4 text: missing "es"', env); res[k] = { threw: null }; }
              catch (e) { res[k] = { threw: e.message }; }
              res[k].warnings = W.buildWarnings(); res[k].said = said.slice();
            }
          } finally { console.warn = warn; }
          out(res);""", needs_modules=False)
        msg = '[carry] config/carry.yml: tips 2026-12 #4 text: missing "es"'
        self.assertEqual(r["strict"]["threw"], msg, "the Code check and the tests: the build stops, as before")
        self.assertEqual(r["off"]["threw"], msg, "CONFIG_LENIENT=0 is not lenient")
        self.assertIsNone(r["lenient"]["threw"])
        self.assertEqual(r["lenient"]["warnings"], ['[config] config/carry.yml: tips 2026-12 #4 text: missing "es"'],
                         "with CONFIG_LENIENT=1: a build warning (Website update's run summary would list it)")
        self.assertEqual((r["plain"]["threw"], r["plain"]["warnings"], r["plain"]["said"]), (None, [], [msg]),
                         "without I18N_STRICT: a log line, as before")

    def test_a_broken_deck_with_config_lenient(self):
        # the real src/_data/presentations.js on a deck with mistakes (PRESENTATIONS_DIR): strict stops; with
        # CONFIG_LENIENT=1 (no workflow sets it: the owner's call) it keeps the decks it can use and says what is wrong
        # as a [config] warning
        from test_presentations_build import broken_deck, dump
        tmp = Path(tempfile.mkdtemp(prefix="gv-config-problem-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "broken.yml").write_text(dump(broken_deck()), encoding="utf-8")
        script = r"""
          const W = await imp("eleventy/build-warnings.js");
          const data = await imp("src/_data/presentations.js");
          const warn = console.warn; console.warn = () => {};
          try { const r = data.default(); out({ threw: false, decks: r.decks.map((d) => d.id), warnings: W.buildWarnings() }); }
          catch (e) { out({ threw: true, message: String(e.message) }); }
          finally { console.warn = warn; }"""
        strict = run_js(self, script, env={"PRESENTATIONS_DIR": str(tmp)})
        self.assertTrue(strict["threw"])
        lenient = run_js(self, script, env={"PRESENTATIONS_DIR": str(tmp), "CONFIG_LENIENT": "1"})
        self.assertFalse(lenient["threw"])
        self.assertEqual(lenient["decks"], ["broken"])
        self.assertEqual(len(lenient["warnings"]), 1)
        self.assertTrue(lenient["warnings"][0].startswith(f"[config] {tmp}: "), lenient["warnings"][0][:120])

    def test_a_yaml_typo(self):
        # a committee file the YAML reader cannot get past: said with its line; it stops a strict build, and with
        # CONFIG_LENIENT=1 (no workflow sets it) or without I18N_STRICT the build goes on as without the file (a
        # [config] warning; a log line) — config/site.yml (no build without it) stops every build, in words
        tmp = Path(tempfile.mkdtemp(prefix="gv-config-typo-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "config").mkdir()
        (tmp / "config" / "carry.yml").write_text('intro:\n  en: "Carry it"\n   es: "Llévalo"\n', encoding="utf-8")
        (tmp / "config" / "site.yml").write_text('site:\n  title: "x\n  url: y\n', encoding="utf-8")
        script = r"""

          const W = await import(pathToFileURL(path.join(input.root, "eleventy/build-warnings.js")).href);
          const res = {};
          process.chdir(input.dir);                                   // (the loaders read config/… from the folder they run in)
          const warn = console.warn; console.warn = () => {};
          try {
            for (const name of ["carry", "site"]) {
              const m = await import(pathToFileURL(path.join(input.root, `src/_data/${name}.js`)).href);
              try { const r = m.default(); res[name] = { threw: null, empty: name === "carry" ? r.ways.length === 0 && r.intro === null : null }; }
              catch (e) { res[name] = { threw: String(e.message) }; }
            }
            res.warnings = W.buildWarnings();
            try { W.yamlProblem(new TypeError("a bug")); res.bug = null; } catch (e) { res.bug = e.name; }
          } finally { console.warn = warn; process.chdir(input.root); }
          out(res);"""
        strict = run_js(self, script, {"dir": str(tmp), "root": str(ROOT)})
        self.assertRegex(strict["carry"]["threw"], r"^\[carry\] config/carry\.yml line 3: .+ — the file cannot be read")
        self.assertRegex(strict["site"]["threw"], r"^\[config\] config/site\.yml line \d+: .+ — the site keeps the version "
                                                  r"before until it is fixed$")
        self.assertEqual(strict["bug"], "TypeError", "any other error is the code's: thrown as it is")
        lenient = run_js(self, script, {"dir": str(tmp), "root": str(ROOT)}, env={"CONFIG_LENIENT": "1"})
        self.assertEqual(lenient["carry"], {"threw": None, "empty": True}, "with CONFIG_LENIENT=1: as without the file")
        self.assertEqual(len(lenient["warnings"]), 1)
        self.assertRegex(lenient["warnings"][0], r"^\[config\] config/carry\.yml line 3: ")
        self.assertIsNotNone(lenient["site"]["threw"], "no build without the site's settings")
        # without I18N_STRICT (Link check's build, `npm start`): as without the file and a log line — before round 39
        # a YAML typo stopped this build too
        plain = run_js(self, script, {"dir": str(tmp), "root": str(ROOT)}, env={"I18N_STRICT": ""})
        self.assertEqual((plain["carry"], plain["warnings"]), ({"threw": None, "empty": True}, []))
        self.assertIsNotNone(plain["site"]["threw"], "no build without the site's settings")
        # the sync's reader (scripts/sync/common.py load_config): the same words, as its last line
        sys.path.insert(0, str(ROOT))
        from scripts.sync import common as C
        with mock.patch.object(C, "CONFIG_PATH", tmp / "config" / "site.yml"), mock.patch.object(C, "_CONFIG", None):
            with self.assertRaises(C.ConfigError) as cm:
                C.load_config()
        self.assertRegex(str(cm.exception), r"^\[config\] config/site\.yml line \d+: .+ — the file cannot be read")
        self.assertIsInstance(cm.exception, ValueError)

    def test_every_committee_file_goes_through_config_problem(self):
        for name in DATA_FILES:
            src = (ROOT / "src" / "_data" / f"{name}.js").read_text(encoding="utf-8")
            with self.subTest(file=name):
                self.assertTrue(re.search(r'import \{ configProblem(?:, yamlProblem)? \} from "\.\./\.\./eleventy/build-warnings\.js";', src),
                                "it imports configProblem")
                self.assertTrue("configProblem(msg);" in src, "its problems go through configProblem")
                self.assertFalse("I18N_STRICT) throw" in src, "never a stop of its own")

    def test_the_code_check_is_never_lenient(self):
        # CONFIG_LENIENT would turn the Code check's red ✗ on a committee file's mistake into a warning: never there
        # (STRICT_BUILD fails on a [config] warning too). Whether Website update's live builds set it is the owner's
        # call (update.yml says where) — they keep I18N_STRICT either way (a text missing from src/_i18n stops them)
        check = step_of(workflow("check.yml")["jobs"]["build"], "Build the website (as for GitHub Pages)")["env"]
        self.assertEqual((check.get("I18N_STRICT"), check.get("STRICT_BUILD")), ("1", "1"))
        self.assertNotIn("CONFIG_LENIENT", (WF / "check.yml").read_text(encoding="utf-8"))
        update = workflow("update.yml")["jobs"]["build-deploy"]
        for name in ("Build the website", "Build the website again without the share pictures (only when they could not be made)"):
            with self.subTest(step=name):
                self.assertEqual(step_of(update, name)["env"].get("I18N_STRICT"), "1")


# ============================================================================ the workflows
class Workflows(unittest.TestCase):
    def test_the_code_check_is_strict_and_website_update_is_not(self):
        check = step_of(workflow("check.yml")["jobs"]["build"], "Build the website (as for GitHub Pages)")
        self.assertEqual(check["env"].get("STRICT_BUILD"), "1")
        self.assertEqual(check["run"].strip(), "npx @11ty/eleventy")
        update = workflow("update.yml")["jobs"]["build-deploy"]
        build = step_of(update, "Build the website")
        self.assertNotIn("STRICT_BUILD", build["env"], "a warning never stops publishing")
        self.assertEqual(build["env"].get("BUILD_WARNINGS"), "${{ runner.temp }}/build-warnings.txt")
        self.assertEqual(step_of(update, "Check the build")["env"].get("BUILD_WARNINGS"), build["env"]["BUILD_WARNINGS"],
                         "Check the build reads the list the build wrote")

    def stand_in_site(self, root: Path, missing: str = "") -> None:
        (root / "src" / "assets" / "css").mkdir(parents=True)
        for f in SHEETS:
            (root / "src" / "assets" / "css" / f).write_text("@import 'x';", encoding="utf-8")
        (root / "_site" / "es").mkdir(parents=True)
        (root / "_site" / "assets" / "css").mkdir(parents=True)
        for f in ("index.html", "es/index.html", "build.json"):
            (root / "_site" / f).write_text("x", encoding="utf-8")
        for f in SHEETS:
            if f != missing:
                (root / "_site" / "assets" / "css" / f).write_text("body{}", encoding="utf-8")

    def run_check(self, wf: str, job: str, missing: str = "", warnings: str | None = None) -> tuple[subprocess.CompletedProcess, str]:
        bash = bash_path()
        if not bash:
            self.skipTest("bash is not installed")
        script = step_of(workflow(wf)["jobs"][job], "Check the build")["run"]
        tmp = Path(tempfile.mkdtemp(prefix="gv-check-build-"))
        try:
            self.stand_in_site(tmp, missing)
            summary = tmp / "summary.md"
            summary.write_text("", encoding="utf-8")
            env = {**os.environ, "GITHUB_STEP_SUMMARY": str(summary), "BUILD_WARNINGS": str(tmp / "warnings.txt")}
            if warnings is not None:
                (tmp / "warnings.txt").write_text(warnings, encoding="utf-8")
            r = subprocess.run([bash, "-c", script], cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
            return r, summary.read_text(encoding="utf-8")
        finally:
            shutil.rmtree(tmp, True)

    def test_check_the_build_requires_every_stylesheet(self):
        for wf, job in (("check.yml", "build"), ("update.yml", "build-deploy")):
            with self.subTest(wf):
                ok, _ = self.run_check(wf, job)
                self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
                for sheet in SHEETS:
                    bad, _ = self.run_check(wf, job, missing=sheet)
                    self.assertEqual(bad.returncode, 1, f"{sheet} missing")
                    self.assertIn(f"::error::The stylesheet {sheet} was not built.", bad.stdout)
        # every stylesheet the site has, the seven page-area ones among them
        self.assertLessEqual({"main.css", *AREA_SHEETS}, set(SHEETS), "main.css and the seven page-area stylesheets are among them")

    def test_website_update_lists_the_warnings_in_the_summary(self):
        lines = "[icon] missing icon: nope\n[links] events.json ev:x: url \"www.x.org\" → https://www.x.org\n"
        r, summary = self.run_check("update.yml", "build-deploy", warnings=lines)
        self.assertEqual(r.returncode, 0, "a warning never stops publishing")
        self.assertIn("**Build warnings (2)**", summary)
        self.assertIn("~~~~\n" + lines + "~~~~", summary)
        self.assertIn("The build printed 2 warning(s):", r.stdout)
        for none in ("", None):
            with self.subTest(warnings=none):
                r, summary = self.run_check("update.yml", "build-deploy", warnings=none)
                self.assertEqual(r.returncode, 0)
                self.assertNotIn("Build warnings", summary)
                self.assertIn("**Website:**", summary)


if __name__ == "__main__":
    unittest.main()
