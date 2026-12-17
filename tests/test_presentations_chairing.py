"""The chairing workshop (round 52, December 2026): config/presentations/chairing-workshop.yml, "How to Chair a
Grapevine or La Viña Meeting" — a thorough workshop built from the committee's round-52 fact base, faithful to the
Twelve Traditions and to AA Grapevine's and La Viña's own guidance (every idea a suggestion: Tradition Four).

What these tests keep:
  * Files    — the checker passes; its place among the cards (order 14), English, its PowerPoint copy
               in the Drive (`drive_title`, December 17, 2026); its four versions add up EXACTLY (75, 60, 30, 15 minutes); every slide shown has
               notes with a SAY line and a SOURCES line; the facilitator pages and handouts are there (a one-page
               summary to leave with a group, the worksheet, three sample scripts — the La Viña one in Spanish —, the
               quick card, the online checklist, the tough-moment cards, the credits); the timing page adds up to the
               versions' slides, part by part.
  * Quotes   — only four quotations: one sentence of P-16 and Tradition Two (A.A.W.S., each with its credit line, as
               the decks write them), the AA Preamble word for word as committee-meeting.yml has it, and the
               Responsibility Statement as the other decks have it. Nothing of AA Grapevine's but the Preamble: the
               AA Grapevine Statement of Purpose is named and linked, never quoted; the Grapevine Meeting's own deck is
               pointed to, not repeated.
  * Claims   — what the fact base says no source supports never appears as AA's: a discontinued pamphlet (SMF-209,
               "Our Common Welfare"), P-47's old English title, AA Grapevine "entirely self-supporting", June as an
               official observance, a basket "for Grapevine" offered as a way to support it.
  * Review   — what the round-52 review asked for stays: every version answers "Is Grapevine Conference-approved?"
               (P-52, pp. 6–7); the safety table names unwanted advances and the everyday one another addiction;
               AA Grapevine's licensing address as its policy page gives it; the run of show's columns add up and
               match the sample scripts' clock; the worksheet's prompts fit one printed line; the 30-minute version
               numbers its parts 1 to 6 and keeps La Viña's slide; the visit has its own questions.
  * SpanishTwin — taller-de-coordinacion.yml, "Cómo coordinar una reunión de La Viña", written by hand for La Viña:
               the English deck's versions, left-out slides, agenda times and minutes part by part (its timing page
               the same), the same slide ids in the same order where a slide matches, La Viña's own slide and its
               bilingual sample script in place of the English deck's Spanish one; every slide shown with a DI and a
               FUENTE line and one TRANSICIÓN in each version; only the Spanish Preamble and the Declaración de la
               Responsabilidad quoted, as orientacion-rlv.yml has them; La Viña first; the Conference question in
               every version; no unsupported claim; the Spanish review's points (the weekly open meetings' days on
               lines of their own; AA's Spanish texts — SP-16, SMG-25, SP-47 — cited before any English one; no
               slogan as AA's words; English titles marked English; La Viña's postcard in our own words); and the
               English deck's notes link it.

    .venv\\Scripts\\python.exe -m unittest tests.test_presentations_chairing -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_presentations import DECKS, FOLDER, check_deck, slide_minutes, strings  # noqa: E402

NAME = "chairing-workshop"
VERSIONS = {"full": 75, "hour": 60, "short": 30, "visit": 15}
# the A.A.W.S. credit line of a Tradition's short form, as information-workshop.yml writes Tradition Eleven's
P52_CREDIT = "Reprinted from AA Grapevine and La Viña: Our Meetings in Print (P-52), p. 17, with permission of Alcoholics Anonymous World Services, Inc."
TRADITION_TWO = ("For our group purpose there is but one ultimate authority — a loving God as He may express Himself in "
                 "our group conscience. Our leaders are but trusted servants; they do not govern.")
P16_SENTENCE = "AA Grapevine/La Viña. These are meetings where A.A. topics from the AA Grapevine or La Viña may be discussed."
HANDOUTS = {"leave-behind": "portrait", "worksheet-1": "portrait", "worksheet-2": "portrait",
            "script-discussion": "portrait", "script-speaker": "portrait", "guion-la-vina": "portrait",
            "quick-card": "landscape", "online-checklist": "portrait", "tough-moments-1": "landscape",
            "tough-moments-2": "landscape", "tough-moments-3": "landscape"}


def load(name: str) -> dict:
    return yaml.safe_load((FOLDER / f"{name}.yml").read_text(encoding="utf-8"))


def shown(d: dict, version: str) -> list[dict]:
    """The slides a version shows (switched-off ones only when its `only` lists them), in the deck's order."""
    p = next(x for x in d["presets"] if x["id"] == version)
    if "only" in p:
        return [s for s in d["slides"] if s["id"] in p["only"]]
    hide = set(p.get("hide", []))
    return [s for s in d["slides"] if not s.get("facilitator") and not s.get("starts_off") and s["id"] not in hide]


def kept(notes: str, version: str) -> list[str]:
    """The notes' lines a version shows ({only:…} / {not:…} at a line's start), without the marks."""
    out = []
    for line in notes.splitlines():
        m = re.match(r"\{(only|not):([^}]*)\}\s*", line)
        if m:
            ids = [x.strip() for x in m.group(2).split(",")]
            if (m.group(1) == "only") != (version in ids):
                continue
            line = line[m.end():]
        out.append(line)
    return out


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = load(NAME)
        cls.by = {s["id"]: s for s in cls.d["slides"]}

    def test_the_checker_and_the_card(self):
        self.assertEqual(check_deck(FOLDER / f"{NAME}.yml"), [])
        self.assertIn(NAME, DECKS)
        d = self.d
        self.assertEqual((d["id"], d["lang"], d["order"], d["minutes"], d["icon"], d["tone"]),
                         (NAME, "en", 14, 75, "armchair", "grape"))
        # its PowerPoint copy in the Drive `slides` folder (December 17, 2026): the file's name
        self.assertEqual(d.get("drive_title"), "How to Chair a Grapevine or La Viña Meeting")
        self.assertEqual(d["title"], "How to Chair a Grapevine or La Viña Meeting")
        # La Viña first in the Spanish card's title
        self.assertLess(d["card"]["title"]["es"].index("La Viña"), d["card"]["title"]["es"].index("Grapevine"))

    def test_the_versions_add_up_exactly(self):
        self.assertEqual({p["id"]: p["minutes"] for p in self.d["presets"]}, VERSIONS)
        for version, minutes in VERSIONS.items():
            with self.subTest(version=version):
                self.assertEqual(sum(slide_minutes(s, version) for s in shown(self.d, version)), minutes)
        # the role-play starts off: a longer slot switches it on
        self.assertTrue(self.by["role-play"].get("starts_off"))

    def test_every_slide_shown_has_say_and_sources(self):
        ids = {s["id"] for v in VERSIONS for s in shown(self.d, v)}
        for s in self.d["slides"]:
            if s["id"] not in ids and not s.get("starts_off"):
                continue
            with self.subTest(slide=s["id"]):
                self.assertRegex(s["notes"], r"(?m)^(?:\{(?:only|not):[^}]*\}\s*)?SAY\b[^:\n]*:")
                self.assertRegex(s["notes"], r"(?m)^SOURCES:")
                self.assertNotRegex(s["notes"], r"(?m)^\s*TIME:")

    def test_each_version_has_a_transition_on_every_slide(self):
        for version in VERSIONS:
            for s in shown(self.d, version):
                with self.subTest(version=version, slide=s["id"]):
                    lines = [x for x in kept(s["notes"], version) if x.startswith("TRANSITION")]
                    self.assertEqual(len(lines), 1, lines)

    def test_the_handouts_and_pages_for_the_facilitator(self):
        fac = [s["id"] for s in self.d["slides"] if s.get("facilitator")]
        self.assertEqual(fac, ["facilitators", "before-the-workshop", "timing", *HANDOUTS, "credits"])
        for sid, how in HANDOUTS.items():
            with self.subTest(handout=sid):
                self.assertTrue(self.by[sid].get("handout"))
                self.assertEqual(self.by[sid].get("print", "landscape"), how)
        self.assertEqual(self.by["guion-la-vina"]["lang"], "es")
        self.assertTrue(self.by["before-the-workshop"].get("checklist") and self.by["online-checklist"].get("checklist"))
        self.assertTrue(self.by["credits"].get("disclaimer"))

    def test_the_timing_page_adds_up(self):
        page = self.by["timing"]
        self.assertEqual([int(re.search(r"\d+", h).group(0)) for h in page["header"][1:]], list(VERSIONS.values()))
        frac = {"": 0, "¼": 0.25, "½": 0.5, "¾": 0.75}

        def num(cell: str) -> float:
            if cell == "–":
                return 0.0
            m = re.fullmatch(r"(\d*)([¼½¾]?)", cell)
            return float(m.group(1) or 0) + frac[m.group(2)]

        # each row is a part of the deck: from its section slide (the first row: the title) to the next one
        starts = ["title"] + [f"part-{n}" for n in range(1, 9)]
        self.assertEqual(len(page["rows"]), len(starts))
        order = [s["id"] for s in self.d["slides"] if not s.get("facilitator")]
        bounds = [order.index(x) for x in starts] + [len(order)]
        for k, row in enumerate(page["rows"]):
            part = set(order[bounds[k]:bounds[k + 1]])
            for j, version in enumerate(VERSIONS):
                with self.subTest(row=row[0], version=version):
                    want = sum(slide_minutes(s, version) for s in shown(self.d, version) if s["id"] in part)
                    self.assertEqual(num(row[j + 1]), want)
        for j, (version, minutes) in enumerate(VERSIONS.items()):
            self.assertEqual(sum(num(r[j + 1]) for r in page["rows"]), minutes, version)


class Quotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = load(NAME)
        cls.by = {s["id"]: s for s in cls.d["slides"]}

    def test_only_four_quotations(self):
        self.assertEqual([s["id"] for s in self.d["slides"] if s["layout"] == "quote"],
                         ["aa-names-it", "tradition-two", "preamble", "responsibility"])

    def test_the_preamble_and_the_responsibility_statement_as_the_decks_have_them(self):
        cm = {s["id"]: s for s in load("committee-meeting")["slides"]}
        self.assertEqual((self.by["preamble"]["quote"], self.by["preamble"]["credit"]),
                         (cm["preamble"]["quote"], cm["preamble"]["credit"]))
        self.assertTrue(self.by["preamble"]["credit"].endswith("Revised per 2021 General Service Conference."))
        for other in ("committee-meeting", "writing-workshop", "grapevine-meeting"):
            r = {s["id"]: s for s in load(other)["slides"]}["responsibility"]
            with self.subTest(deck=other):
                self.assertEqual((self.by["responsibility"]["quote"], self.by["responsibility"]["credit"]),
                                 (r["quote"], r["credit"]))

    def test_the_aaws_quotations_with_their_credit_lines(self):
        self.assertEqual(self.by["tradition-two"]["quote"], TRADITION_TWO)
        self.assertEqual(self.by["tradition-two"]["credit"], "— Tradition Two (short form)\n" + P52_CREDIT)
        # the same credit as information-workshop.yml gives Tradition Eleven's short form
        info = {s["id"]: s for s in load("information-workshop")["slides"]}
        self.assertTrue(any(s.get("credit", "").endswith(P52_CREDIT) for s in info.values()))
        self.assertEqual(self.by["aa-names-it"]["quote"], P16_SENTENCE)
        self.assertIn("(P-16), p. 15, with permission of Alcoholics Anonymous World Services, Inc.",
                      self.by["aa-names-it"]["credit"])

    def test_nothing_else_of_aa_grapevines_is_quoted(self):
        text = "\n".join(t for _, t in strings(self.d))
        # the Statement of Purpose: named and linked, never quoted (its first words, as grapevine-meeting.yml has them)
        self.assertNotIn("The AA Grapevine is the international journal of Alcoholics Anonymous", text)
        self.assertIn("https://www.aagrapevine.org/about-us", text)
        # the Grapevine Meeting is pointed to, not repeated
        self.assertIn("/orientation/?present=grapevine-meeting", text)
        for s in self.d["slides"]:
            if s["layout"] in ("video", "audio"):
                self.fail(f"{s['id']}: no recording or video in this deck")


class Claims(unittest.TestCase):
    def test_what_no_source_supports_is_never_said(self):
        text = "\n".join(t for _, t in strings(load(NAME)))
        for bad in (r"SMF-209\b(?![^.\n]*discontinued)", r"Our Common Welfare(?![^.\n]*discontinued)",
                    r"Understanding Anonymity", r"entirely self-supporting", r"(?i)(?<!not )an official (?:AA )?observance",
                    r"(?i)basket (?:is )?(?:passed )?for (?:the )?Grapevine(?![”\"'])", r"(?i)AA (?:forbids|prohibits)",
                    r"(?i)Grapevine meetings"):
            with self.subTest(phrase=bad):
                hits = [line for line in text.splitlines() if re.search(bad, line)]
                self.assertEqual(hits, [], bad)

    def test_customs_are_called_customs(self):
        by = {s["id"]: s for s in load(NAME)["slides"]}
        sharing = by["sharing"]
        self.assertIn("your group's custom", " ".join(sharing["items"]))
        self.assertRegex(sharing["notes"], r"customs each group chooses, not AA rules")
        self.assertRegex(sharing["notes"], r"practical tip, not a rule")
        self.assertIn("our suggestion", " ".join(by["the-reading"]["items"]).lower())


class Review(unittest.TestCase):
    """The round-52 review's fixes (aagrapevine-ops/r52/notes/deck-en-repair.md)."""

    @classmethod
    def setUpClass(cls):
        cls.d = load(NAME)
        cls.by = {s["id"]: s for s in cls.d["slides"]}

    def test_every_version_answers_the_conference_question(self):
        for version in VERSIONS:
            with self.subTest(version=version):
                ids = {s["id"] for s in shown(self.d, version)}
                self.assertIn("why-grapevine", ids)
                notes = "\n".join(kept(self.by["why-grapevine"]["notes"], version))
                self.assertIn("international journal", notes)
                self.assertIn("P-52 (2026), pp. 6–7", self.by["why-grapevine"]["notes"])
        self.assertTrue(any("Conference-approved" in x for x in self.by["why-grapevine"]["items"]))
        # (its label in brackets, so the player draws it bold: presentations-core.js LABEL — round 52's final review)
        self.assertIn("IF ASKED ('Is Grapevine Conference-approved?'):", self.by["questions"]["notes"])

    def test_the_toolbox_names_the_hard_moments_the_sources_name(self):
        safety = [r[0] for r in self.by["toolbox-safety"]["rows"]]
        self.assertTrue(any("Unwanted advances" in x for x in safety), safety)
        crisis = next(r for r in self.by["toolbox-safety"]["rows"] if r[0] == "A newcomer in crisis")
        self.assertIn("911", crisis[1])
        self.assertTrue(any("another addiction" in r[0] for r in self.by["toolbox-room"]["rows"]))

    def test_copyright_words_as_the_policy_says_them(self):
        text = "\n".join(t for _, t in strings(self.d))
        self.assertNotIn("GVLicensing", text)
        self.assertIn("licensing@aagrapevine.org", text)
        self.assertNotRegex(text, r"(?i)never download")
        donts = self.by["copyright-anonymity"]["columns"][1]["items"]
        self.assertTrue(any("(our practice)" in x for x in donts), donts)
        # the newest covers show on the slide of this month's issues only
        self.assertEqual([s["id"] for s in self.d["slides"] if s.get("cover")], [])

    def test_the_run_of_show_adds_up_and_matches_the_scripts(self):
        rows = self.by["run-of-show"]["rows"]
        for j, total in enumerate((30, 60, 90), start=1):
            with self.subTest(minutes=total):
                self.assertEqual(sum(int(r[j]) for r in rows), total)
        closing = next(r for r in rows if r[0] == "Closing")
        for sid in ("script-discussion", "script-speaker", "guion-la-vina"):
            with self.subTest(script=sid):
                self.assertIn(f"**0:{60 - int(closing[2]):02d} ·", self.by[sid]["body"])

    def test_the_worksheet_prompts_fit_one_printed_line(self):
        for sid in ("worksheet-1", "worksheet-2"):
            for c in self.by[sid]["columns"]:
                with self.subTest(card=c["heading"]):
                    self.assertLessEqual(len(c["text"]), 30, c["text"])

    def test_the_short_version_numbers_its_parts_and_keeps_la_vina(self):
        sh = shown(self.d, "short")
        nums = [(s.get("version_fields") or {}).get("short", {}).get("number", s.get("number"))
                for s in sh if s["layout"] == "section"]
        self.assertEqual(nums, [1, 2, 3, 4, 5, 6])
        self.assertIn("fmt-la-vina-bilingual", [s["id"] for s in sh])

    def test_the_visit_has_its_own_questions(self):
        vf = self.by["questions"]["version_fields"]["visit"]
        self.assertNotIn("Which hard moment still worries you?", vf["prompts"])
        self.assertEqual(self.by["start-one"]["version_fields"]["visit"]["title"], "If your group decides to try it")


ES = "taller-de-coordinacion"
ES_HANDOUTS = {"leave-behind": "portrait", "worksheet-1": "portrait", "worksheet-2": "portrait",
               "script-discussion": "portrait", "script-speaker": "portrait", "script-bilingual": "portrait",
               "quick-card": "landscape", "online-checklist": "portrait", "tough-moments-1": "landscape",
               "tough-moments-2": "landscape", "tough-moments-3": "landscape"}


def part_minutes(d: dict) -> list[list[float]]:
    """Each part's minutes in each version (the welcome, then Parts 1 to 8): what the timing page's rows say."""
    order = [s["id"] for s in d["slides"] if not s.get("facilitator")]
    starts = ["title"] + [f"part-{n}" for n in range(1, 9)]
    bounds = [order.index(x) for x in starts] + [len(order)]
    return [[sum(slide_minutes(s, v) for s in shown(d, v) if s["id"] in set(order[bounds[k]:bounds[k + 1]])) for v in VERSIONS]
            for k in range(len(starts))]


class SpanishTwin(unittest.TestCase):
    """taller-de-coordinacion.yml, "Cómo coordinar una reunión de La Viña": the Spanish twin written by hand for La
    Viña (tests/test_presentations_spanish.py also checks it, with the other Spanish decks)."""

    @classmethod
    def setUpClass(cls):
        cls.d = load(ES)
        cls.en = load(NAME)
        cls.by = {s["id"]: s for s in cls.d["slides"]}
        cls.en_by = {s["id"]: s for s in cls.en["slides"]}

    def test_the_checker_and_the_card(self):
        self.assertEqual(check_deck(FOLDER / f"{ES}.yml"), [])
        self.assertIn(ES, DECKS)
        d = self.d
        self.assertEqual((d["id"], d["lang"], d["order"], d["minutes"], d["icon"], d["tone"]), (ES, "es", 15, 75, "armchair", "lv"))
        # its PowerPoint copy in the Drive `slides` folder (December 17, 2026): the file's name, in Spanish
        self.assertEqual(d.get("drive_title"), "Cómo coordinar una reunión de La Viña")
        self.assertEqual((d["title"], d["eyebrow"]), ("Cómo coordinar una reunión de La Viña", "Taller de coordinación"))

    def test_the_english_decks_versions_and_timing(self):
        self.assertEqual({p["id"]: p["minutes"] for p in self.d["presets"]}, VERSIONS)
        self.assertEqual([(p["id"], p.get("hide"), p.get("only")) for p in self.d["presets"]],
                         [(p["id"], p.get("hide"), p.get("only")) for p in self.en["presets"]])
        for version, minutes in VERSIONS.items():
            with self.subTest(version=version):
                self.assertEqual(sum(slide_minutes(s, version) for s in shown(self.d, version)), minutes)
        # the same minutes part by part (La Viña's own slide takes its time from Part 1's others): the same timing page
        self.assertEqual(part_minutes(self.d), part_minutes(self.en))
        self.assertEqual([r[1:] for r in self.by["timing"]["rows"]], [r[1:] for r in self.en_by["timing"]["rows"]])
        self.assertEqual([int(re.search(r"\d+", h).group(0)) for h in self.by["timing"]["header"][1:]], list(VERSIONS.values()))
        # the agenda's written times (and the short version's own rows) are the English deck's
        for f in (lambda s: s["items"], lambda s: s["version_fields"]["short"]["items"]):
            self.assertEqual([(i["time"], i["from"]) for i in f(self.by["agenda"])], [(i["time"], i["from"]) for i in f(self.en_by["agenda"])])
        self.assertTrue(self.by["role-play"].get("starts_off"))

    def test_the_same_slide_ids_and_la_vinas_own(self):
        en_ids = [s["id"] for s in self.en["slides"]]
        es_ids = [s["id"] for s in self.d["slides"]]
        self.assertEqual(set(en_ids) - set(es_ids), {"guion-la-vina"}, "its Spanish sample is this deck's own script")
        self.assertEqual(set(es_ids) - set(en_ids), {"la-vina-cada-edicion", "script-bilingual"})
        self.assertEqual([i for i in es_ids if i in en_ids], [i for i in en_ids if i in es_ids], "in the same order")
        self.assertNotIn("lang", {k for s in self.d["slides"] for k in s}, "the deck's lang covers every slide")

    def test_every_slide_shown_has_di_fuente_and_one_transition(self):
        ids = {s["id"] for v in VERSIONS for s in shown(self.d, v)}
        for s in self.d["slides"]:
            if s["id"] not in ids and not s.get("starts_off"):
                continue
            with self.subTest(slide=s["id"]):
                self.assertRegex(s["notes"], r"(?m)^(?:\{(?:only|not):[^}]*\}\s*)?DI\b[^:\n]*:")
                self.assertRegex(s["notes"], r"(?m)^FUENTE:")
        for version in VERSIONS:
            for s in shown(self.d, version):
                with self.subTest(version=version, slide=s["id"]):
                    self.assertEqual(len([x for x in kept(s["notes"], version) if x.startswith("TRANSICIÓN")]), 1)

    def test_the_handouts(self):
        fac = [s["id"] for s in self.d["slides"] if s.get("facilitator")]
        self.assertEqual(fac, ["facilitators", "before-the-workshop", "timing", *ES_HANDOUTS, "credits"])
        for sid, how in ES_HANDOUTS.items():
            with self.subTest(handout=sid):
                self.assertTrue(self.by[sid].get("handout"))
                self.assertEqual(self.by[sid].get("print", "landscape"), how)
        self.assertTrue(self.by["credits"].get("disclaimer"))
        self.assertTrue(self.by["before-the-workshop"].get("checklist") and self.by["online-checklist"].get("checklist"))
        # the bilingual sample: Spanish first, its English lines marked as English
        body = self.by["script-bilingual"]["body"]
        self.assertLess(body.index("Bienvenidos"), body.index("{lang:en}"))
        self.assertEqual(body.count("{lang:en}"), body.count("{/lang}"))
        # the worksheet's prompts fit one printed line
        for c in self.by["worksheet-1"]["columns"] + self.by["worksheet-2"]["columns"]:
            with self.subTest(card=c["heading"]):
                self.assertLessEqual(len(c["text"]), 30, c["text"])

    def test_only_la_vinas_spanish_readings_are_quoted(self):
        rlv = {s["id"]: s for s in load("orientacion-rlv")["slides"]}
        self.assertEqual([s["id"] for s in self.d["slides"] if s["layout"] == "quote"], ["preamble", "responsibility"])
        for sid in ("preamble", "responsibility"):
            with self.subTest(slide=sid):
                self.assertEqual(self.by[sid]["quote"].strip(), rlv[sid]["quote"].strip())
                self.assertEqual(self.by[sid]["credit"], rlv[sid]["credit"])
        # the English deck's A.A.W.S. quotations: their point in our own words, with the source named
        for sid in ("aa-names-it", "tradition-two"):
            with self.subTest(slide=sid):
                self.assertIn("en nuestras palabras", self.by[sid]["source"])
        text = "\n".join(t for _, t in strings(self.d))
        # La Viña's Statement of Purpose is named (SP-52, p. 4), never quoted; Grapevine's is linked
        self.assertNotIn("contiene historias, entrevistas y artículos", text)
        self.assertIn("SP-52, p. 4", text)
        self.assertIn("/orientation/?present=grapevine-meeting", text)

    def test_la_vina_first_and_the_review_points(self):
        # every version answers "is it Conference-approved?"
        for version in VERSIONS:
            with self.subTest(version=version):
                self.assertIn("why-grapevine", {s["id"] for s in shown(self.d, version)})
                self.assertIn("revista internacional", "\n".join(kept(self.by["why-grapevine"]["notes"], version)))
        # La Viña's money as its manual says it, and Lleva el Mensaje described
        basket = " ".join(self.by["seventh-tradition"]["items"])
        self.assertIn("Junta de Servicios Generales", basket)
        self.assertIn("Lleva el Mensaje", basket)
        self.assertTrue(self.by["seventh-tradition"]["takeaway"].startswith("Nunca una canasta"))
        # La Viña first: its open meeting, its issue in the announcement, its Tema de discusión
        first = self.by["come-and-see"]["items"][0]
        self.assertIn("{live:lv_open_meeting}", first if isinstance(first, str) else " ".join([first["text"], *first["items"]]))
        script = self.by["announcement-script"]["body"]
        self.assertLess(script.index("lv_issue"), script.index("gv_issue"))
        self.assertIn("Tema de discusión", self.by["fmt-discussion-topic"]["items"][0])
        # the run of show adds up, and the three scripts close on its clock
        rows = self.by["run-of-show"]["rows"]
        for j, total in enumerate((30, 60, 90), start=1):
            self.assertEqual(sum(int(r[j]) for r in rows), total)
        for sid in ("script-discussion", "script-speaker", "script-bilingual"):
            self.assertIn(f"**0:{60 - int(rows[-1][2]):02d} ·", self.by[sid]["body"])
        # the safety rows the sources name, and the 30-minute version's parts 1 to 6
        safety = [r[0] for r in self.by["toolbox-safety"]["rows"]]
        self.assertTrue(any("Insinuaciones no deseadas" in x for x in safety), safety)
        self.assertIn("911", next(r for r in self.by["toolbox-safety"]["rows"] if r[0] == "Un recién llegado en crisis")[1])
        nums = [(s.get("version_fields") or {}).get("short", {}).get("number", s.get("number"))
                for s in shown(self.d, "short") if s["layout"] == "section"]
        self.assertEqual(nums, [1, 2, 3, 4, 5, 6])

    def test_what_no_source_supports_is_never_said(self):
        text = "\n".join(t for _, t in strings(self.d))
        for bad in (r"SMF-209\b(?![^.\n]*descontinuado)", r"(?i)\b(?:totalmente|completamente) automantenid",
                    r"(?i)julio de 1944", r"(?i)(?<!no es )una celebración oficial", r"(?i)\bAA (?:prohíbe|exige)\b",
                    r"(?i)reuniones del? Grapevine(?!» es el nombre)", r"(?i)aprob\w* (?:La Viña )?en 1996"):
            with self.subTest(phrase=bad):
                self.assertEqual([line for line in text.splitlines() if re.search(bad, line)], [], bad)

    def test_the_spanish_review_points(self):
        """The round-52 Spanish review (aagrapevine-ops/r52/notes/deck-es-repair.md)."""
        pairs = list(strings(self.d))
        text = "\n".join(t for _, t in pairs)
        # ES-2: a weekly open meeting's day ("Jueves, …") on a line of its own, never after a colon mid-sentence
        self.assertEqual([t for t in text.splitlines() if re.search(r":\s*\{live:(?:lv|gv)_open_meeting\}", t)], [])
        for sid in ("fmt-speaker", "come-and-see"):
            with self.subTest(slide=sid):
                nested = [i for i in self.by[sid]["items"] if isinstance(i, dict)]
                self.assertEqual([i["items"] for i in nested], [["{live:lv_open_meeting}"], ["{live:gv_open_meeting}"]])
        # ES-4: AA's Spanish texts cited first — an English P-16, MG-25 or P-47 only after "en inglés" on its line
        for line in text.splitlines():
            for m in re.finditer(r"(?<![\w-])(?:P-16|MG-25|P-47)\b", line):
                with self.subTest(line=line[:80]):
                    self.assertIn("en inglés", line[:m.start()])
        self.assertNotIn("«asunto ajeno»", text)
        # ES-5: P-16's own idea ("leave what you hear here"), never the slogan as AA's words
        self.assertNotIn("aquí se quede", text)
        # ES-6: the English book titles on the slides marked as English
        self.assertIn("{lang:en}_Young & Sober_", " ".join(self.by["fmt-book-study"]["items"]))
        self.assertIn("{lang:en}_The Language of the Heart_{/lang}", " ".join(self.by["accessibility"]["items"]))
        # ES-8: La Viña's postcard said in our own words (a Spanish deck quotes only the Preamble and the Declaración)
        self.assertNotIn("tal y como lo harías", text)

    def test_the_english_deck_links_its_twin(self):
        for sid in ("fmt-la-vina-bilingual", "before-the-workshop", "guion-la-vina"):
            with self.subTest(slide=sid):
                self.assertIn("/orientation/?present=taller-de-coordinacion", self.en_by[sid]["notes"])
        self.assertIn("/orientation/?present=chairing-workshop", self.by["fmt-la-vina-bilingual"]["notes"])


if __name__ == "__main__":
    unittest.main()
