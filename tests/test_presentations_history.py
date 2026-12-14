"""The history of AA Grapevine and La Viña (round 39): config/presentations/history-grapevine-la-vina.yml (English) and
historia-grapevine-la-vina.yml (Spanish, written separately by hand) — the whole story of the two magazines, from the
six volunteers of 1944 to the apps and podcasts of 2026, told from the committee's verified fact base.

  * Files      — both decks pass the checker (tests/test_presentations.py), say their language, have their own place
                 among the cards (12 and 13), a card in both languages and their PowerPoint copy's name; their two versions
                 ("full" 60, "short" 30) add up EXACTLY; every slide shown in a version has notes of at least 25
                 words with a SAY / DO line (DI / HAZ in Spanish) and a SOURCES line (FUENTES) for that version; the
                 agenda's times are the ones the player works out (the full version's).
  * Quotations — word for word: the AA Grapevine Statement of Purpose (aagrapevine.org/about-us, read November 28,
                 2026) and the Enunciado de Propósito del Grapevine (SP-52, p. 3), each over two slides, La Viña's
                 (P-52, p. 4 / SP-52, p. 4), each with the credit "© AA Grapevine, Inc.; reprinted with permission" (reimpreso con permiso); the
                 Preamble and the Responsibility Statement as the other decks give them.
  * Facts      — the conflicts' resolutions as the fact base words them ("four women and two men", "by January
                 1949", La Viña's first issue (July/August 1996) "came off the press in June 1996", "cassettes from
                 the 1980s; members' recorded stories since 2012"); no member named but Bill W., Dr. Bob and Lois W.
                 (and the cartoon's Victor E.); no restricted figure; none of the dropped claims on a slide.
  * Media      — the committee's videos, in Google Drive's own player: the English deck plays two parts of AA
                 Grapevine's video (0:00–1:25 and 2:30–4:39, which leave out the two members it names and the Bill W.
                 quotation whose issue is an open question), the Spanish deck two parts of La Viña's; the newest
                 issues' covers on one slide of each; the build gives each video slide its part, its Drive page and
                 Drive's player for it (never the Drive's download address), and each cover slide its covers; Drive's
                 player never stops by itself, so each part's notes say where to pause it (and where it starts, for a
                 part that starts later).

These read the committee's files (config/presentations, config/site.yml site.media): scripts/ops/gate_tests.py lists
the module in CONTENT_TESTS.

    python -m unittest tests.test_presentations_history -v
"""
from __future__ import annotations

import json
import math
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
from test_presentations import FOLDER, check_deck, slide_minutes  # noqa: E402

EN, ES = "history-grapevine-la-vina", "historia-grapevine-la-vina"
DECKS = {EN: ("en", 12), ES: ("es", 13)}
VERSIONS = {"full": 60, "short": 30}
VERSION_MARK = re.compile(r"^\{(only|not):([^}]*)\}\s*")
LABEL = re.compile(r"^(?:\{lang:es\})?([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ()'’,.&/-]*?)(?:\s*\([^)\n]{1,90}\))?:\s")
SAY = {"en": {"SAY", "DO"}, "es": {"DI", "HAZ"}}
SOURCES = {"en": "SOURCES", "es": "FUENTES"}
CREDIT = "© AA Grapevine, Inc."
PERMISSION_EN, PERMISSION_ES = "; reprinted with permission", "; reimpreso con permiso"

# The statements word for word, as the committee's fact base gives them (round 39, research/factbase-verified):
# aagrapevine.org/about-us (read 2026-11-28) and P-52 (2026), p. 4 in English; SP-52, pp. 3–4 in Spanish.
GV_SOP = [
    "The AA Grapevine is the international journal of Alcoholics Anonymous. Written, edited, illustrated, and read by AA "
    "members and others interested in the AA program of recovery from alcoholism, the Grapevine is a lifeline linking "
    "one alcoholic to another.",
    "Often referred to as our \"meeting in print,\" the AA Grapevine communicates the experience, strength, and hope of "
    "its contributors and reflects a broad geographic spectrum of current AA experience with recovery, unity, and "
    "service. Founded in 1944, the Grapevine does not receive group contributions, but is supported entirely through "
    "magazine subscription sales and additional income derived from the sale of Grapevine items.",
    "The awareness that every AA member has an individual way of working the program permeates the pages of the "
    "Grapevine, and throughout its history the magazine has been a forum for the varied and often divergent opinions "
    "of AAs around the world. As such, articles are not intended to be statements of AA policy, nor does publication "
    "of any article imply endorsement by either AA or the Grapevine.",
    "As Bill W. expressed it in 1946, \"The Grapevine will be the voice of the Alcoholics Anonymous movement. Its "
    "editors and staff will be primarily accountable to the AA movement as a whole. . . . Within the bounds of "
    "friendliness and good taste, the Grapevine will enjoy perfect freedom of speech on all matters directly "
    "pertaining to Alcoholics Anonymous. . . . Like the Alcoholics Anonymous movement it is to mirror, there will be "
    "but one central purpose: The Grapevine will try to carry the AA message to alcoholics and practice the AA "
    "principles in all its affairs.\"",
]
GV_SOP_ES = [
    "El Grapevine es la revista internacional de Alcohólicos Anónimos. Redactada, revisada, ilustrada y leída por los "
    "miembros de AA y otras personas interesadas en el programa de AA de recuperación del alcoholismo, el Grapevine es "
    "una cuerda salvavidas que vincula a un alcohólico con otro.",
    "Conocida generalmente como una «reunión impresa», la revista Grapevine comunica la experiencia, fortaleza y "
    "esperanza de sus colaboradores y refleja un amplio espectro geográfico de la experiencia actual de Alcohólicos "
    "Anónimos con la recuperación, la unidad y el servicio. Fundado en 1944, el Grapevine no recibe contribuciones de "
    "los grupos sino que se mantiene por medio de las suscripciones a la revista e ingresos adicionales procedentes de "
    "las ventas de libros y artículos relacionados.",
    "La conciencia de que cada miembro tiene una manera particular de practicar su programa se ve reflejada en las "
    "páginas del Grapevine, y, a lo largo de su historia, la revista ha sido un foro para las variadas —y a menudo "
    "divergentes— opiniones de los AA de todo el mundo. Los artículos no pretenden ser comunicados oficiales de la "
    "política de AA, y la publicación de cualquier artículo no implica que AA, o AA Grapevine, Inc. estén de acuerdo "
    "con las opiniones expresadas.",
    "Como dijo Bill en 1946: «El Grapevine será la voz del movimiento de Alcohólicos Anónimos. La redacción y el resto "
    "del personal serán responsables principalmente ante el movimiento de Alcohólicos Anónimos en su totalidad… Dentro "
    "de los límites de la amabilidad y del buen gusto, el Grapevine tendrá perfecta libertad de expresión en todos los "
    "asuntos relacionados directamente con Alcohólicos Anónimos… Al igual que el movimiento de Alcohólicos Anónimos del "
    "cual va a servir como reflejo, tendrá un solo objetivo primordial: el Grapevine tratará de llevar el mensaje de AA "
    "a los alcohólicos y practicar los principios de AA en todos sus asuntos».",
]
LV_SOP = [
    "La Viña is often referred to as \"our meeting in print\" for Spanish-speaking members of A.A. and contains "
    "stories, interviews and articles written in Spanish, as well as some writings translated from Grapevine. Written, "
    "edited, illustrated and read by A.A. members and others interested in the A.A. program of recovery from "
    "alcoholism, La Viña is a lifeline linking one alcoholic to another.",
    "La Viña communicates the experience, strength and hope of its contributors and reflects a broad geographic "
    "spectrum of current A.A. experience with recovery, unity and service.",
    "The awareness that every A.A. member has an individual way of working his or her A.A. program permeates the pages "
    "of La Viña and the magazine is a forum for the varied and often divergent opinions of A.A.s around the world. "
    "Articles are not intended to be statements of A.A. policy, nor does publication of any article imply endorsement "
    "by either A.A. or AA Grapevine, Inc.",
]
LV_SOP_ES = [
    "La Viña suele ser llamada «nuestra reunión impresa» por los miembros hispanohablantes de AA, y contiene historias, "
    "entrevistas y artículos escritos en español, así como algunos textos traducidos del Grapevine. Redactada, "
    "revisada, ilustrada y leída por los miembros de AA y otras personas interesadas en el programa de AA de "
    "recuperación del alcoholismo, La Viña es una cuerda salvavidas que vincula a un alcohólico con otro.",
    "La Viña comunica la experiencia fortaleza y esperanza de sus colaboradores y refleja una amplia gama geográfica de "
    "la experiencia actual de Alcohólicos Anónimos con la recuperación, la unidad y el servicio.",
    "Todas las páginas de La Viña reflejan un reconocimiento de que cada miembro de AA tiene una manera individual de "
    "practicar su programa de AA, y es un foro para las variadas —y a menudo divergentes— opiniones de los AA de todo "
    "el mundo. Los artículos no pretenden ser comunicados oficiales de la política de AA, y la publicación de cualquier "
    "artículo no implica que AA o AA Grapevine Inc. estén de acuerdo con las opiniones expresadas.",
]
STATEMENTS = {EN: (GV_SOP, LV_SOP), ES: (GV_SOP_ES, LV_SOP_ES)}

# The fact base's conflict resolutions, in each deck's words (slide_wording_en / _es, or the resolution's phrase)
RESOLUTIONS = {
    EN: ["four women and two men", "By January 1949", "La Viña's first issue (July/August 1996) came off the press in June 1996",
         "Cassettes from the 1980s; members' recorded stories since 2012", "La Viña continues", "A small staff",
         "Every AA group: about 300 at the time"],
    ES: ["cuatro mujeres y dos hombres", "Para enero de 1949",
         "El primer número de La Viña (julio/agosto de 1996) salió de la prensa en junio de 1996",
         "Casetes desde los años ochenta; historias grabadas por los miembros desde 2012", "La Viña sigue",
         "Un personal pequeño", "Cada grupo de AA: unos 300 en ese momento"],
}
# Never on a slide: dropped or unverified claims, and words the resolutions rule out (the notes may name them, to say
# not to use them)
# (the 1959 action's "permanent area Grapevine representative" is the action's own word; La Viña "continues")
NOT_ON_SLIDES = re.compile(r"(?i)La Viña[^.\n]{0,40}permanen|permanen\w*[^.\n]{0,40}La Viña|first published|"
                           r"stock corporation|spiritual streaks|\b2008\b[^.\n]{0,40}(?:archive|archivo)|"
                           r"\b1961\b[^.\n]{0,40}AA Today|Audio Grapevine|Greenwich Village|\$125|\$187|"
                           r"always to serve|siempre servir|16 (?:AA )?Grapevine stories|first AA Grapevine editor")
# Figures from reports for use within AA only (the fact base's restricted facts)
RESTRICTED = ("68,645", "5,913", "59,189", "7,492", "59,032", "14,142", "20,148")
# A member named the way AA names them: only these (Victor E. is the Grapevine's cartoon character)
NAMES_OK = {"Bill W.", "Lois W.", "Victor E."}
NAME = re.compile(r"\b([A-Z][a-z]+ [A-Z]\.)(?=[\s,;:)»”'’.]|$)")


def deck(name: str) -> dict:
    return yaml.safe_load((FOLDER / f"{name}.yml").read_text(encoding="utf-8"))


def shown(d: dict, preset: dict) -> list[dict]:
    """The slides a version shows (dates aside), in the deck's order."""
    hide = set(preset.get("hide") or [])
    return [s for s in d["slides"] if not s.get("facilitator") and not s.get("starts_off") and s["id"] not in hide]


def note_lines(notes: str, version: str) -> list[str]:
    """The notes' lines a version shows (presentations-core.js noteLines: {only:…} / {not:…} at a line's start)."""
    out = []
    for line in (notes or "").split("\n"):
        line = line.strip()
        m = VERSION_MARK.match(line)
        if m:
            ids = [x.strip() for x in m.group(2).split(",")]
            if (m.group(1) == "only") != (version in ids):
                continue
            line = line[m.end():]
        if line:
            out.append(line)
    return out


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for x in node:
            yield from strings(x)
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)


def on_slide(s: dict) -> str:
    """Every text a slide shows (its notes, version notes and comments aside)."""
    return "\n".join(strings({k: v for k, v in s.items() if k not in ("notes", "version_notes", "id", "media", "layout")}))


def paragraphs(text: str) -> list[str]:
    return [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def clock(m: float) -> str:
    m = max(0, math.floor(m + 0.5))
    return f"{m // 60}:{m % 60:02d}"


class Files(unittest.TestCase):
    def test_they_pass_the_checker(self):
        for name in DECKS:
            with self.subTest(deck=name):
                problems = check_deck(FOLDER / f"{name}.yml")
                self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_their_language_place_and_card(self):
        orders = [yaml.safe_load(f.read_text(encoding="utf-8"))["order"] for f in FOLDER.glob("*.yml")]
        for name, (lang, order) in DECKS.items():
            d = deck(name)
            with self.subTest(deck=name):
                self.assertEqual((d["id"], d["lang"], d["order"]), (name, lang, order))
                self.assertEqual(orders.count(order), 1, "its own place among the cards")
                # its PowerPoint copy in the Drive `slides` folder (November 29, 2026): the file's name, in the deck's language
                self.assertEqual(d.get("drive_title"), {"en": "The History of AA Grapevine and La Viña",
                                                        "es": "La historia de AA Grapevine y La Viña"}[lang])
                self.assertNotIn("lang", {k for s in d["slides"] for k in s}, "the deck's lang covers every slide")
                for k in ("title", "summary", "audience"):
                    self.assertTrue(d["card"][k]["en"].strip() and d["card"][k]["es"].strip())
        # each card names its own language where the other deck's page lists it (the site's "(en inglés)" / "(in Spanish)"),
        # so the two cards and /es/'s "Print or save a copy" list never show the same name twice
        self.assertEqual(deck(EN)["card"]["title"]["es"], deck(ES)["title"] + " (en inglés)", "the English card: its Spanish twin's title, in English")
        self.assertEqual(deck(ES)["card"]["title"]["en"], deck(EN)["title"] + " (in Spanish)", "the Spanish card: its English twin's title, in Spanish")
        for lang in ("en", "es"):
            self.assertNotEqual(deck(EN)["card"]["title"][lang], deck(ES)["card"]["title"][lang], lang)

    def test_the_versions_add_up_exactly(self):
        for name in DECKS:
            d = deck(name)
            with self.subTest(deck=name):
                self.assertEqual({p["id"]: p["minutes"] for p in d["presets"]}, VERSIONS)
                self.assertEqual(d["minutes"], 60)
            for p in d["presets"]:
                with self.subTest(deck=name, version=p["id"]):
                    total = sum(slide_minutes(s, p["id"]) for s in shown(d, p))
                    self.assertAlmostEqual(total, p["minutes"], places=6)
                    self.assertGreater(len(shown(d, p)), 30 if p["id"] == "full" else 20)

    def test_notes_say_what_to_say_and_where_it_comes_from(self):
        for name, (lang, _) in DECKS.items():
            d = deck(name)
            for p in d["presets"]:
                for s in shown(d, p):
                    with self.subTest(deck=name, version=p["id"], slide=s["id"]):
                        lines = note_lines(s.get("notes", ""), p["id"])
                        self.assertGreaterEqual(len(" ".join(lines).split()), 25)
                        labels = {LABEL.match(x).group(1).strip() for x in lines if LABEL.match(x)}
                        self.assertTrue(labels & SAY[lang], f"a {'/'.join(sorted(SAY[lang]))} line: {sorted(labels)}")
                        src = [x for x in lines if x.startswith(SOURCES[lang] + ":")]
                        self.assertEqual(len(src), 1, f"one {SOURCES[lang]} line")
                        self.assertGreater(len(src[0].split()), 3)
            for s in d["slides"]:
                if s.get("facilitator"):
                    with self.subTest(deck=name, page=s["id"]):
                        self.assertTrue(s.get("notes", "").strip())

    def test_the_agenda_says_the_times_the_player_works_out(self):
        for name in DECKS:
            d = deck(name)
            full = shown(d, d["presets"][0])
            start, t = {}, 0.0
            for s in full:
                start[s["id"]] = t
                t += slide_minutes(s, "full")
            ag = next(s for s in full if s["layout"] == "agenda" and any("from" in i for i in s["items"]))
            rows = [i for i in ag["items"] if i.get("from")]
            self.assertEqual(len(rows), 8, "the welcome and the seven parts")
            for it in rows:
                with self.subTest(deck=name, row=it["title"]):
                    self.assertEqual(it["time"], clock(start[it["from"]]))
            self.assertFalse([s["id"] for s in full if s.get("show_from") or s.get("show_until") or s.get("when")])

    def test_the_two_decks_keep_the_same_parts_and_slide_ids(self):
        """Written separately, with the same seven parts and, where a slide matches, the same id (a presenter's own
        changes are kept by id; the README's "Changing a presentation")."""
        en, es = deck(EN), deck(ES)
        parts = lambda d: [s["id"] for s in d["slides"] if s["layout"] == "section"]  # noqa: E731
        self.assertEqual(parts(en), [f"part-{i}" for i in range(1, 8)])
        self.assertEqual(parts(es), parts(en))
        shared = {s["id"] for s in en["slides"]} & {s["id"] for s in es["slides"]}
        self.assertGreater(len(shared), 40)


class Quotations(unittest.TestCase):
    def test_the_statements_of_purpose_word_for_word(self):
        for name, (gv, lv) in STATEMENTS.items():
            slides = {s["id"]: s for s in deck(name)["slides"]}
            with self.subTest(deck=name):
                self.assertEqual(paragraphs(slides["statement-of-purpose"]["quote"]) + paragraphs(slides["statement-of-purpose-2"]["quote"]), gv)
                self.assertEqual(paragraphs(slides["la-vina-statement"]["quote"]), lv)
                for sid in ("statement-of-purpose", "statement-of-purpose-2", "la-vina-statement"):
                    s = slides[sid]
                    self.assertEqual(s["layout"], "quote")
                    # the committee holds AA Grapevine's written permission (the owner, November 28, 2026)
                    self.assertTrue(s["credit"].endswith(CREDIT + (PERMISSION_ES if name == ES else PERMISSION_EN)), s["credit"])

    def test_the_preamble_and_the_responsibility_statement(self):
        info = {s["id"]: s for s in deck("information-workshop")["slides"]}
        en = {s["id"]: s for s in deck(EN)["slides"]}
        for mine, theirs in (("preamble-1947", "preamble"), ("responsibility", "responsibility")):
            with self.subTest(slide=mine):
                self.assertEqual(en[mine]["quote"], info[theirs]["quote"])
                self.assertEqual(en[mine]["credit"], info[theirs]["credit"])
        # (the Spanish deck's: tests/test_presentations_spanish.py, SpanishDecks.test_the_history_quotes_the_repositorys_spanish)
        quotes = {s["id"] for s in deck(EN)["slides"] if s["layout"] == "quote"}
        self.assertEqual(quotes, {"preamble-1947", "statement-of-purpose", "statement-of-purpose-2", "la-vina-statement",
                                  "responsibility"}, "nothing else quoted at length")


class Facts(unittest.TestCase):
    def test_the_conflicts_as_resolved(self):
        for name, phrases in RESOLUTIONS.items():
            text = json.dumps(deck(name), ensure_ascii=False)
            for p in phrases:
                with self.subTest(deck=name, phrase=p):
                    self.assertIn(p, text)

    def test_no_dropped_claim_on_a_slide(self):
        for name in DECKS:
            for s in deck(name)["slides"]:
                with self.subTest(deck=name, slide=s["id"]):
                    self.assertIsNone(NOT_ON_SLIDES.search(on_slide(s)))

    def test_no_restricted_figure_and_no_member_named(self):
        for name in DECKS:
            text = (FOLDER / f"{name}.yml").read_text(encoding="utf-8")
            body = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            with self.subTest(deck=name):
                self.assertEqual([x for x in RESTRICTED if x in body], [])
                self.assertLessEqual(set(NAME.findall(body)), NAMES_OK)
                self.assertNotRegex(body, r"\bTom Y\b|\bJack M\b")


# Both decks built at a fixed clock with the committee's own media registry (config/site.yml site.media) and
# made-up covers: each video slide's part and Drive page, each cover slide's covers
BUILD_JS = r"""
const P = await imp("eleventy/filters/presentations.js");
const now = new Date(input.now);
const { decks, problems } = P.loadDecks("config/presentations", { now, shop: {} });
const by = Object.fromEntries(decks.map((d) => [d.id, d]));
const out1 = {};
for (const id of input.ids) {
  const d = by[id];
  const j = P.deckJson(d, { site: { url: "https://grapevine.neta65.org/" }, db: {}, media: input.media, now });
  out1[id] = { lang: j.lang, count: d.count, kinds: d.kinds,
    media: j.slides.filter((s) => s.layout === "video" || s.layout === "audio")
      .map((s) => [s.id, s.layout, s.data && s.data.kind, s.data && s.data.start, s.data && s.data.end,
                   !!(s.data && s.data.view && /^https:\/\/drive\.google\.com\//.test(s.data.view)),
                   !!(s.data && /^https:\/\/drive\.google\.com\/file\/d\/[\w-]{20,}\/preview$/.test(s.data.embed || "") && !("src" in s.data)),
                   s.starts_off === true]),
    covers: j.slides.filter((s) => s.cover).map((s) => [s.id, s.cover, Array.isArray(s.covers)]) };
}
out({ problems, decks: out1 });
"""


class Media(unittest.TestCase):
    def test_the_committees_videos_streamed_and_the_newest_covers(self):
        site = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
        r = run_js(self, BUILD_JS, data={"now": "2026-11-28T18:00:00Z", "ids": list(DECKS), "media": site["site"]["media"]},
                   now="2026-11-28T18:00:00Z")
        self.assertEqual(r["problems"], [])
        en, es = r["decks"][EN], r["decks"][ES]
        self.assertEqual((en["lang"], es["lang"]), ("en", "es"))
        # [id, layout, kind, start, end, Drive page, Drive's own player (no download address), starts off]
        self.assertEqual(en["media"], [
            ["watch-beginnings", "video", "video", 0, 85, True, True, False],
            ["watch-la-vina", "video", "video", 0, 132, True, True, True],
            ["watch-today", "video", "video", 150, 279, True, True, False]])
        self.assertEqual(es["media"], [
            ["watch-la-vina", "video", "video", 0, 132, True, True, False],
            ["listen-la-vina", "audio", "audio", 0, 60, True, True, True],
            ["watch-la-vina-help", "video", "video", 401, None, True, True, False]])
        for d in (en, es):
            self.assertEqual(d["covers"], [["newest-issues", "both", True]])
            self.assertIn("issues", d["kinds"], "the newest covers stay current with the issues")

    def test_which_videos_each_deck_plays(self):
        """The English deck plays AA Grapevine's video (two parts that leave out the two members it names: they speak
        at about 1:29 and 2:22; the second part ends at 4:39, before the Bill W. quotation whose issue the fact base
        does not know yet) and, switched off, La Viña's; the Spanish deck La Viña's and its audio story."""
        keys = lambda d: [(s["id"], s["media"], s.get("start", 0), s.get("end")) for s in d["slides"] if "media" in s]  # noqa: E731
        self.assertEqual(keys(deck(EN)), [("watch-beginnings", "gv-twelfth-step-tools", 0, 85),
                                          ("watch-la-vina", "lv-su-historia", 0, 132),
                                          ("watch-today", "gv-twelfth-step-tools", 150, 279)])
        self.assertEqual(keys(deck(ES)), [("watch-la-vina", "lv-su-historia", 0, 132),
                                          ("listen-la-vina", "lv-carrito-chocon", 0, 60),
                                          ("watch-la-vina-help", "lv-su-historia", 401, None)])


if __name__ == "__main__":
    unittest.main()
