"""Round 39 · the presentations' videos, recordings and covers, around the player (the checker's rules:
tests/test_presentations.py; the deck files: tests/test_presentations_build.py; the player's logic:
tests/test_presentations_core.py; in a real browser: tests/browser/test_r39_media_slides.py):

  * StreamedNeverCopied — the committee's videos and recordings (config/site.yml site.media) are only ever played from
                          its shared Drive folder (the owner: "make sure you do not put the audio file on github but
                          rather play it directly from google share"), in Google Drive's own player since 2026-11-29
                          (the owner's choice: Drive refuses its files to a <video> / <audio> on another site): no
                          recording is a file of the repository — no video or sound file at all, not even a test's
                          (the browser checks answer Drive's player with a small page of their own) — nor of the
                          site's source,
                          nothing copies one into the site, and every entry of the registry names a Drive file (its
                          id), the site's own poster and captions files, and Google Drive's player for it
                          (https://drive.google.com/file/d/<id>/preview); the tests' own registry
                          (tests/fixtures/presentations-media.yml) names none of the committee's Drive files.
  * MediaNotes          — every video and audio slide of the decks tells the presenter how to play it in Drive's
                          player (Play on the slide, K, the presenter view) and where to pause it (its end as the
                          presenter view shows it, "3:10": Drive's player never stops by itself) — where it starts,
                          for a part that starts later (Drive's video player starts there by itself; its audio player
                          does not: "drag") —, that it needs internet, and never the old player's words ("stops by
                          itself", captions or 10-second steps in the presenter view).
  * NewestCover         — the cover a slide's `cover:` shows is the one Home shows (eleventy/latest-issue.js, shared
                          with homeLatestIssue): the newest issue's own cover, never an older issue's when the newest
                          has none.
Offline. The Node.js parts are skipped without Node.js or without node_modules (npm ci). The checks of the site's
registry and of the repository's files judge what the committee edits: the Code check runs them, Website update's gate
leaves them out (scripts/ops/gate_tests.py CONTENT_TESTS); the check of the tests' own registry is the gate's.

    python -m unittest tests.test_presentations_media -v
"""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE_YML = ROOT / "config" / "site.yml"
# a sound or a video, by its file name
MEDIA_FILE = re.compile(r"\.(?:mp4|m4v|mov|webm|mkv|avi|mp3|m4a|aac|wav|ogg|oga|ogv|opus|flac)$", re.I)
SOUND_FILE = re.compile(r"\.(?:mp3|m4a|aac|wav|ogg|oga|opus|flac)$", re.I)
FIXTURES = ROOT / "tests" / "fixtures" / "media"
# the tests' own videos and recordings (the sample decks', the checker's samples): site.media's shape, made-up ids
TEST_MEDIA = ROOT / "tests" / "fixtures" / "presentations-media.yml"
DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")


def site_media() -> dict:
    """config/site.yml site.media (read in the tests that judge it, never at import)."""
    return yaml.safe_load(SITE_YML.read_text(encoding="utf-8"))["site"]["media"]


class StreamedNeverCopied(unittest.TestCase):
    def test_no_recording_is_a_file_of_the_repository(self):
        try:
            files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                                   check=True).stdout.splitlines()
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a git checkout")
        media = [f for f in files if MEDIA_FILE.search(f)]
        self.assertEqual(media, [], "the committee's videos and recordings play in Google Drive's player: never committed;"
                                    " no test needs a clip of its own either")
        self.assertEqual([f for f in files if SOUND_FILE.search(f)], [])
        self.assertFalse(FIXTURES.exists(), "no folder of the tests' own clips")

    def test_nothing_copies_a_recording_into_the_site(self):
        found = [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*") if p.is_file() and MEDIA_FILE.search(p.name)]
        self.assertEqual(found, [], "no recording in the site's source")
        config = (ROOT / "eleventy.config.js").read_text(encoding="utf-8")
        for m in re.finditer(r"addPassthroughCopy\(([^)]*)\)", config):
            with self.subTest(passthrough=m.group(1)):
                self.assertNotRegex(m.group(1), r"(?i)\.(mp4|m4v|mov|webm|mp3|m4a|aac|wav|ogg|opus|flac)\b")

    def test_the_registry_streams_from_the_drive(self):
        media = site_media()
        self.assertLessEqual({"gv-twelfth-step-tools", "lv-carrito-chocon", "lv-su-historia"}, set(media), "round 39's three")
        self.assertEqual({k: media[k]["kind"] for k in ("gv-twelfth-step-tools", "lv-su-historia", "lv-carrito-chocon")},
                         {"gv-twelfth-step-tools": "video", "lv-su-historia": "video", "lv-carrito-chocon": "audio"})
        # the tests' own registry names none of the committee's Drive files (nothing a test plays ever reaches them)
        self.assertFalse({str(m["drive"]) for m in media.values()} & {str(m["drive"]) for m in yaml.safe_load(
            TEST_MEDIA.read_text(encoding="utf-8")).values()})
        for key, m in media.items():
            with self.subTest(media=key):
                self.assertRegex(str(m["drive"]), r"^[A-Za-z0-9_-]{20,}$", "the Drive file's id")
                self.assertIn(m["kind"], ("video", "audio"))
                self.assertGreater(m["seconds"], 0)
                self.assertFalse({"file", "src", "path", "url"} & set(m), "never a file of its own")
                self.assertRegex(m["poster"], r"^/assets/img/media/[\w.-]+\.webp$")
                self.assertTrue((ROOT / "src" / m["poster"].lstrip("/")).is_file(), m["poster"])
                for c in m.get("captions") or []:
                    self.assertRegex(c["src"], r"^/assets/captions/[\w.-]+\.vtt$")
                    self.assertTrue((ROOT / "src" / c["src"].lstrip("/")).is_file(), c["src"])
                    self.assertTrue((ROOT / "src" / c["src"].lstrip("/")).read_text(encoding="utf-8").startswith("WEBVTT"))
        r = run_js(self, """
          const M = await imp("eleventy/site-media.js");
          out(M.allSiteMedia(input.media, "es").map((m) => [m.key, m.kind, m.embed, m.view]));
        """, data={"media": media})
        for key, kind, embed, view in r:
            d = media[key]["drive"]
            self.assertEqual(kind, media[key]["kind"])
            self.assertEqual(embed, f"https://drive.google.com/file/d/{d}/preview", "Google Drive's own player")
            self.assertEqual(view, f"https://drive.google.com/file/d/{d}/view")

    def test_the_tests_own_registry(self):
        """tests/fixtures/presentations-media.yml — what the sample decks and the checker's samples play: site.media's
        shape (a video in English, one in Spanish with English subtitles in the picture, a recording), made-up Drive
        ids, the site's own poster and captions files."""
        media = yaml.safe_load(TEST_MEDIA.read_text(encoding="utf-8"))
        self.assertEqual({k: m["kind"] for k, m in media.items()},
                         {"sample-video": "video", "sample-video-es": "video", "sample-audio": "audio"})
        for key, m in media.items():
            with self.subTest(media=key):
                self.assertRegex(str(m["drive"]), DRIVE_ID)
                self.assertTrue(str(m["drive"]).startswith("SAMPLE"), "made up: no Drive file has it")
                self.assertGreater(m["seconds"], 0)
                self.assertTrue((ROOT / "src" / m["poster"].lstrip("/")).is_file(), m["poster"])
                for c in m.get("captions") or []:
                    self.assertTrue((ROOT / "src" / c["src"].lstrip("/")).is_file(), c["src"])
        self.assertEqual(media["sample-video-es"]["burned_in"], "en")


def clock(sec: float) -> str:
    """Seconds as the player's clock writes them (presentations-core.js mediaClock): 84.4 → "1:24", 188.5 → "3:09"."""
    n = int(sec + 0.5)
    return f"{n // 3600}:{n % 3600 // 60:02d}:{n % 60:02d}" if n >= 3600 else f"{n // 60}:{n % 60:02d}"


class MediaNotes(unittest.TestCase):
    """The committee's decks (config/presentations): each video or audio slide's notes, for Google Drive's own player."""
    OLD = re.compile(r"(?i)stops by itself at|se detiene sol[oa] (?:en|a los|al)|10 seconds|10 segundos|"
                     r"captions (?:are|stay) off|turn (?:on )?the captions|turn them on in|subtítulos en español se encienden|"
                     r"press play in the \{ui:presenter_view\}|presiona reproducir en la \{ui:presenter_view\}")

    def media_slides(self):
        for f in sorted((ROOT / "config" / "presentations").glob("*.yml")):
            d = yaml.safe_load(f.read_text(encoding="utf-8"))
            if not isinstance(d, dict):
                continue
            for s in d.get("slides") or []:
                if isinstance(s, dict) and s.get("layout") in ("video", "audio"):
                    yield f.stem, d.get("lang") or "en", s

    def test_how_to_play_it_and_where_to_pause_it(self):
        reg = site_media()
        seen = cuts = 0
        for stem, lang, s in self.media_slides():
            seen += 1
            with self.subTest(deck=stem, slide=s["id"]):
                notes = s.get("notes") or ""
                m = reg[s["media"]]
                self.assertRegex(notes, r"\bPlay\b|\bReproducir\b", "Play on the slide")
                self.assertRegex(notes, r"\bK\b")
                self.assertIn("{ui:presenter_view}", notes)
                self.assertIn("Google Drive", notes)
                self.assertIn("internet", notes)
                self.assertNotRegex(notes, self.OLD, "the old player's words")
                start, end = s.get("start") or 0, s.get("end")
                if end and end < m["seconds"]:
                    # where to pause it: Drive's player never stops by itself
                    self.assertIn(clock(end), notes)
                    self.assertRegex(notes, r"(?i)\bpause\b|\bpausa\b")
                else:
                    self.assertIn(clock(m["seconds"]), notes, "where it ends: the presenter goes on then")
                if start:
                    self.assertIn(clock(start), notes, "where it starts")
                    # Drive's audio player always starts at 0:00: the presenter drags it there
                    if s["layout"] == "audio":
                        self.assertRegex(notes, r"(?i)\bdrag\b|arrástr")
                if "cut" in s:
                    # the room screen takes Drive's player away by itself then (counted from when Drive's page has
                    # loaded): the presenter knows when, and that a pause in the middle does not stop the count
                    self.assertIn(clock(s["cut"]), notes, "when the slide takes the player away")
                    self.assertRegex(notes, r"(?i)by itself at about|sol[oa] hacia")
                    self.assertRegex(notes, r"(?i)doesn't stop that count|no detiene esa cuenta")
                    cuts += 1
        self.assertGreaterEqual(seen, 13, "round 39's media slides")
        self.assertGreaterEqual(cuts, 2, "the two parts that stop just before the video names the Preamble's writer")


class NewestCover(unittest.TestCase):
    """eleventy/latest-issue.js: Home's magazine columns and a slide's `cover:` choose the same issue and cover."""

    def test_the_cover_home_shows(self):
        r = run_js(self, """
          const L = await imp("eleventy/latest-issue.js");
          const story = (id, pub, key) => ({ id, kind: "article", title: "A good long title " + id, extra: { publication: pub, issue_key: key } });
          const cases = {
            // the newest issue has its record and its cover
            plain: { items: [story("a", "gv", "2026-11")], issues: [
              { id: "gv:2026-11", publication: "gv", key: "2026-11", cover: "/assets/cache/articles/nov.webp" },
              { id: "gv:2026-12", publication: "gv", key: "2026-12", cover: "/assets/cache/articles/dec.webp" }] },
            // the newest issue's stories are out, its record (and cover) not yet: no cover — never November's
            noRecord: { items: [story("a", "gv", "2026-12")], issues: [
              { id: "gv:2026-11", publication: "gv", key: "2026-11", cover: "/assets/cache/articles/nov.webp" }] },
            // La Viña's, among Grapevine's
            lv: { items: [story("a", "gv", "2027-01"), story("b", "lv", "2026-11")], issues: [
              { id: "lv:2026-11", publication: "lv", key: "2026-11", cover: "/assets/cache/articles/lv.webp" }] },
            none: { items: [], issues: [] },
          };
          const res = {};
          for (const [name, c] of Object.entries(cases)) {
            res[name] = ["gv", "lv"].map((pub) => [L.latestCover(c.items, c.issues, pub),
              filters.homeLatestIssue(c.items, pub, 3, c.issues, "en").cover]);
          }
          out(res);""")
        for name, pubs in r.items():
            for (mine, home) in pubs:
                with self.subTest(case=name):
                    self.assertEqual(mine["cover"], home, "the cover Home shows")
        self.assertEqual(r["plain"][0][0], {"key": "2026-12", "cover": "/assets/cache/articles/dec.webp"})
        self.assertEqual(r["noRecord"][0][0], {"key": "2026-12", "cover": ""})
        self.assertEqual(r["lv"][1][0], {"key": "2026-11", "cover": "/assets/cache/articles/lv.webp"})
        self.assertEqual(r["lv"][0][0], {"key": "2027-01", "cover": ""})
        self.assertEqual(r["none"][0][0], {"key": "", "cover": ""})


if __name__ == "__main__":
    unittest.main()
