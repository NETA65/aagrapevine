"""Round 39 · the workshop presentations on /orientation/: AA Grapevine's and La Viña's videos in the information and
writing workshops, the newest issues' covers on their slides about the newest issues, and La Viña's mailing address
as the site gives it (the deck files in config/presentations; the checker's own rules are tests/test_presentations.py):

  * Videos      — the information workshop plays the first three minutes of AA Grapevine's video where it introduces
                  the magazines (after Part 1's section slide, in the full and Running late versions, not in the
                  20-minute visit), and La Viña's video as an optional slide that starts switched off, after "Two
                  magazines, one message"; the writing workshop plays three minutes of AA Grapevine's after "Our meeting
                  in print", and La Viña's Spanish writing workshop three of La Viña's in the same place, for the same
                  minutes in every version. Each part ends where the video's captions end a sentence and the next one
                  starts, a little before it. They play in Google Drive's own player, which never stops by itself:
                  their notes say how to play them (Play on the slide, K, the presenter view), where to pause them —
                  the part's end, as the presenter view shows it ("3:10") —, and that they need internet, ask the room
                  nothing but an "if time" question (the part and its short introduction fill the slide's minutes),
                  and point only to slides of the version shown; the slide before an optional video hands off to it,
                  with a line for when it is switched off (or on).
  * Covers      — the slides about the newest issues carry `cover:` (the information workshop's two issue tours and
                  "This month", both writing workshops' "Two magazines, one message": La Viña's alone in the Spanish
                  one, which puts La Viña first everywhere), their notes call them the newest issues, and those decks
                  no longer say that no cover is ever shown.
  * LaVinaMail  — no deck gives La Viña's mailing address a suite (N4-17: the decks said "Suite 1100", the site and La
                  Viña's guidelines give none); every La Viña postal line of the decks is config/site.yml links.lv_mail.
  * Timing      — the writing workshops' timing pages name the versions' own lengths.

They judge what the committee edits (config/presentations, config/site.yml) and the captions files: the Code check
runs them, Website update's gate leaves them out (scripts/ops/gate_tests.py CONTENT_TESTS).

    python -m unittest tests.test_presentations_workshops -v
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "config" / "presentations"
SITE_YML = ROOT / "config" / "site.yml"
CAPTIONS = ROOT / "src" / "assets" / "captions"
WORKSHOPS = ("information-workshop", "writing-workshop", "taller-de-escritura")
# the decks that give La Viña's postal address (N4-17)
MAIL_DECKS = ("orientation-workshop", "orientacion-rlv", "writing-workshop", "taller-de-escritura")
# a postal line that names La Viña: "La Viña, 475 Riverside Drive, …, NY 10115" (a table cell's lines read as ", ")
LV_POSTAL = re.compile(r"La Viña, 475 Riverside Drive[^.;)\"]*?NY \d{5}")
VERSION_MARK = re.compile(r"^\{(only|not):([^}]*)\}\s*")
# a question for the room in the notes: "ASK:", "ASK THE ROOM:", "PREGUNTA:" — not "IF TIME, ASK:" or
# "PREGUNTA (opcional, si hay tiempo):"
ASKS = re.compile(r"^(?:ASK\b|PREGUNTA\b(?! \(opcional, si hay tiempo\)))[^:]*:")
TRANSITION = re.compile(r"^TRANSICI[OÓ]N:|^TRANSITION:")
CUE = re.compile(r"(\d+):(\d{2}):(\d{2})\.(\d{3}) --> (\d+):(\d{2}):(\d{2})\.(\d{3})[^\n]*\n(.*?)(?:\n\n|\Z)", re.S)


def load(stem: str) -> dict:
    return yaml.safe_load((FOLDER / f"{stem}.yml").read_text(encoding="utf-8"))


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for x in node:
            yield from strings(x)
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)


def shown(deck: dict, version: str, switched_on: bool = False) -> list[str]:
    """The ids of the slides a version shows, in order (facilitator pages left out, and slides that start off unless
    the presenter has `switched_on` every one of them)."""
    p = next(p for p in deck["presets"] if p["id"] == version)
    if "only" in p:
        return [s["id"] for s in deck["slides"] if s["id"] in p["only"]]
    return [s["id"] for s in deck["slides"]
            if not s.get("facilitator") and (switched_on or not s.get("starts_off"))
            and s["id"] not in set(p.get("hide", []))]


def kept(notes: str, version: str) -> list[str]:
    """The notes lines a version keeps, their marks taken off: a line that starts with {only:a,b} is kept in those
    versions only, one with {not:a,b} in every other one (src/assets/js/presentations-core.js, VERSION_MARK)."""
    out = []
    for line in notes.splitlines():
        m = VERSION_MARK.match(line)
        if m:
            ids = {x.strip() for x in m.group(2).split(",") if x.strip()}
            if (version in ids) != (m.group(1) == "only"):
                continue
            line = line[m.end():]
        out.append(line)
    return out


def videos(deck: dict) -> list[dict]:
    return [s for s in deck["slides"] if s.get("layout") == "video"]


def clock(sec: float) -> str:
    """Seconds as the player's clock writes them (presentations-core.js mediaClock): 190.4 → "3:10", 188.5 → "3:09"."""
    n = int(sec + 0.5)
    return f"{n // 60}:{n % 60:02d}"


def cues(media: dict) -> list[tuple[float, float, str]]:
    """A video's captions (its first captions file): (start, end, text) in seconds."""
    src = media["captions"][0]["src"]
    text = (CAPTIONS / Path(src).name).read_text(encoding="utf-8").replace("\r\n", "\n")
    out = []
    for m in CUE.finditer(text):
        g = [int(x) for x in m.groups()[:8]]
        out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                    " ".join(m.group(9).split())))
    return out


class Videos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media = yaml.safe_load(SITE_YML.read_text(encoding="utf-8"))["site"]["media"]
        cls.decks = {stem: load(stem) for stem in WORKSHOPS}

    def test_the_information_workshop(self):
        d = self.decks["information-workshop"]
        by = {s["media"]: s for s in videos(d)}
        self.assertEqual(set(by), {"gv-twelfth-step-tools", "lv-su-historia"})
        gv, lv = by["gv-twelfth-step-tools"], by["lv-su-historia"]
        # AA Grapevine's: where the deck introduces the magazines, in the full and Running late versions
        for version in ("full", "late"):
            ids = shown(d, version)
            self.assertEqual(ids[ids.index("part-1") + 1:ids.index("part-1") + 3], [gv["id"], "meeting-in-print"], version)
        self.assertNotIn(gv["id"], shown(d, "visit"), "the 20-minute visit has no video")
        self.assertFalse(gv.get("optional") or gv.get("starts_off"))
        # La Viña's: for a room with Spanish speakers, switched on by the presenter
        self.assertTrue(lv.get("optional") and lv.get("starts_off"))
        ids = [s["id"] for s in d["slides"]]
        self.assertEqual(ids[ids.index("two-magazines") + 1], lv["id"])
        # the questions gave AA Grapevine's video their three minutes: the hour stays an hour
        self.assertEqual(next(s for s in d["slides"] if s["id"] == "questions")["minutes"], 5)

    def test_the_writing_workshops(self):
        en, es = self.decks["writing-workshop"], self.decks["taller-de-escritura"]
        (gv,), (lv,) = videos(en), videos(es)
        self.assertEqual((gv["media"], lv["media"]), ("gv-twelfth-step-tools", "lv-su-historia"))
        for deck, v in ((en, gv), (es, lv)):
            for p in deck["presets"]:
                ids = shown(deck, p["id"])
                self.assertEqual(ids[ids.index("meeting-in-print") + 1], v["id"], f"{deck['id']} {p['id']}")
        # the same place and the same minutes in every version, so the two decks' plans stay the same
        self.assertEqual((gv["minutes"], gv.get("version_minutes")), (lv["minutes"], lv.get("version_minutes")))
        self.assertTrue(gv.get("optional") and lv.get("optional"))
        self.assertFalse(gv.get("starts_off") or lv.get("starts_off"))

    def test_each_part_ends_with_a_sentence(self):
        for stem, d in self.decks.items():
            for s in videos(d):
                with self.subTest(deck=stem, slide=s["id"]):
                    m = self.media[s["media"]]
                    self.assertNotIn("start", s, "each part plays from the beginning")
                    end = s["end"]
                    # the next cue starts a sentence; the one before it ends one
                    nxt = [i for i, c in enumerate(cues(m)) if c[0] > end][0]
                    before, after = cues(m)[nxt - 1], cues(m)[nxt]
                    self.assertRegex(before[2], r"[.?!»”]$", f"the part ends after {before[2]!r}")
                    self.assertRegex(after[2], r"^[¿¡«“]?[A-ZÁÉÍÓÚÑ]", f"the next cue {after[2]!r} starts a sentence")
                    self.assertLessEqual(end, after[0] - 0.25, "it stops before the next sentence, also a quarter "
                                                               "of a second late")
                    self.assertGreaterEqual(end, after[0] - 0.6, "and not much earlier")
                    # minutes: at least the part, less half a minute — and no more than a minute over it
                    self.assertTrue(end / 60 - 0.5 <= s["minutes"] <= end / 60 + 1, s["minutes"])

    def test_the_notes_say_how_to_play_it(self):
        for stem, d in self.decks.items():
            for s in videos(d):
                with self.subTest(deck=stem, slide=s["id"]):
                    self.assertIn("{ui:presenter_view}", s["notes"])
                    self.assertRegex(s["notes"], r"\bK\b")
                    self.assertIn("internet", s["notes"])
                    self.assertIn("Google Drive", s["notes"])
                    # Play on the slide, and where to pause it — the part's end as the presenter view shows it: Drive's
                    # player never stops by itself
                    at = re.escape(clock(s["end"]))
                    self.assertRegex(s["notes"], r"Play|Reproducir")
                    self.assertRegex(s["notes"], (r"Ponlo en pausa en el " if d.get("lang") == "es" else r"Pause it at ") + at + r"\b")
                    self.assertNotRegex(s["notes"], r"stops by itself at|se detiene sol[oa] en")

    def test_the_notes_ask_the_room_only_if_there_is_time(self):
        # a video slide's minutes are its part's (the minutes rule): its short introduction fits them, a question for
        # the room doesn't
        for stem, d in self.decks.items():
            for s in videos(d):
                with self.subTest(deck=stem, slide=s["id"]):
                    asks = [line for line in (VERSION_MARK.sub("", x) for x in s["notes"].splitlines())
                            if ASKS.match(line)]
                    self.assertEqual(asks, [])

    def test_the_notes_point_only_to_slides_of_the_version(self):
        # e.g. "switch off the activity ({slide:story-reach})" is the full workshop's line: Running late leaves the
        # activity out, so its own line says where the minutes come from there
        for stem, d in self.decks.items():
            for s in videos(d):
                for p in d["presets"]:
                    ids = shown(d, p["id"], switched_on=True)
                    if s["id"] not in ids:
                        continue
                    for line in kept(s["notes"], p["id"]):
                        for ref in re.findall(r"\{slide:([\w-]+)\}", line):
                            with self.subTest(deck=stem, slide=s["id"], version=p["id"], ref=ref):
                                self.assertIn(ref, ids, line)

    def test_the_slide_before_an_optional_video_hands_off_to_it(self):
        # one TRANSITION in every version that can show the video: to the video, with a line for when it is off (or,
        # when it starts off, for when it is on)
        for stem, d in self.decks.items():
            slides = d["slides"]
            for s in videos(d):
                if not s.get("optional"):
                    continue
                before = slides[[x["id"] for x in slides].index(s["id"]) - 1]
                for p in d["presets"]:
                    if s["id"] not in shown(d, p["id"], switched_on=True):
                        continue
                    with self.subTest(deck=stem, slide=s["id"], version=p["id"]):
                        lines = [x for x in kept(before["notes"], p["id"]) if TRANSITION.match(x)]
                        self.assertEqual(len(lines), 1, lines)
                        self.assertIn("video", lines[0])
                        self.assertRegex(lines[0], r"\((?:If you|Si )[^)]*video")

    def test_the_videos_are_in_the_credits(self):
        def plain(t: str) -> str:
            return re.sub(r"\{/?lang[^}]*\}|_", "", t).replace("’", "'").lower()

        for stem, d in self.decks.items():
            credits = plain(" ".join(strings(next(s for s in d["slides"] if s["layout"] == "credits"))))
            for s in videos(d):
                with self.subTest(deck=stem, slide=s["id"]):
                    # the video's own title (in either language) and its publisher, on the Credits slide
                    self.assertTrue(any(plain(t) in credits for t in self.media[s["media"]]["title"].values()))
                    self.assertIn("aa grapevine, inc.", credits)


class Covers(unittest.TestCase):
    WANT = {"information-workshop": {"inside-grapevine": "gv", "inside-la-vina": "lv", "this-month": "both"},
            "writing-workshop": {"two-magazines": "both"},
            "taller-de-escritura": {"two-magazines": "lv"}}
    NO_COVERS = re.compile(r"(?i)no logos, covers|covers on slides|magazine covers on slides|showing a cover on screen|"
                           r"covers are AA Grapevine's artwork|logotipos, portadas|portada en pantalla|"
                           r"portadas son obra|never add audio or video")

    def test_the_slides_about_the_newest_issues(self):
        for stem, want in self.WANT.items():
            d = load(stem)
            got = {s["id"]: s["cover"] for s in d["slides"] if "cover" in s}
            self.assertEqual(got, want, stem)
            for s in d["slides"]:
                if "cover" in s:
                    with self.subTest(deck=stem, slide=s["id"]):
                        # the cover is the newest issue's (it can be a month ahead of {live:gv_issue})
                        self.assertRegex(s["notes"], r"newest|más reciente")
                        self.assertNotRegex(s["notes"], r"(?i)this month's covers?|portada de este mes")

    def test_no_deck_says_there_are_no_covers(self):
        for stem in self.WANT:
            text = "\n".join(strings(load(stem)))
            with self.subTest(deck=stem):
                self.assertEqual(self.NO_COVERS.findall(text), [])


class LaVinaMail(unittest.TestCase):
    def test_no_suite(self):
        # La Viña's and Grapevine's office (475 Riverside Drive) with no suite or floor of the decks' own (a venue's
        # address elsewhere may have one)
        for f in sorted(FOLDER.glob("*.yml")):
            text = f.read_text(encoding="utf-8")
            with self.subTest(deck=f.stem):
                self.assertNotIn("Suite 1100", text)
                self.assertNotRegex(text, r"(?i)475 Riverside Drive,?\s*(?:\\n)?\s*(?:Suite|Ste\.?|Floor|Piso)\b")

    def test_every_la_vina_postal_line_is_the_sites(self):
        lv_mail = yaml.safe_load(SITE_YML.read_text(encoding="utf-8"))["links"]["lv_mail"]
        self.assertEqual(lv_mail, "La Viña, 475 Riverside Drive, New York, NY 10115")
        for stem in MAIL_DECKS:
            lines = [m.group(0) for t in strings(load(stem)) for m in LV_POSTAL.finditer(t.replace("\n", ", "))]
            with self.subTest(deck=stem):
                self.assertTrue(lines, "the deck gives La Viña's postal address")
                self.assertEqual(set(lines), {lv_mail})


class Timing(unittest.TestCase):
    def test_the_timing_pages_name_the_versions_lengths(self):
        for stem in ("writing-workshop", "taller-de-escritura"):
            d = load(stem)
            page = next(s for s in d["slides"] if s["id"] == "timing")
            lengths = {p["id"]: p["minutes"] for p in d["presets"]}
            with self.subTest(deck=stem):
                self.assertEqual(lengths["full"], d["minutes"])
                self.assertEqual([int(re.search(r"\d+", h).group(0)) for h in page["header"][1:]],
                                 [lengths["full"], lengths["short"]])
                self.assertIn(f"{lengths['full']} minut", page["notes"])
                # each row adds up to its segment's minutes, and the rows to the versions' lengths
                full = sum(int(r[1]) for r in page["rows"])
                short = sum(int(re.match(r"\d+", r[2]).group(0)) for r in page["rows"])
                self.assertEqual((full, short), (lengths["full"], lengths["short"]))


if __name__ == "__main__":
    unittest.main()
