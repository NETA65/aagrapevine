"""Tests for the translation engine and the committee content parser.

    python -m unittest tests.test_translate -v        (or: python -m pytest tests)

Model-dependent tests are skipped automatically when the models are not installed
(run `python -m scripts.sync.translate --download` first to include them).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import translate as T  # noqa: E402
from scripts.sync.announcements import markdown_to_text, parse_announcement, parse_event  # noqa: E402

MODELS = T.model_ready("en_es") and T.model_ready("es_en")


class TextHelpers(unittest.TestCase):
    def test_sentence_split_abbreviations(self):
        s = T.split_sentences("Meet Dr. Smith at St. Paul at 7 p.m. tonight. Read A.A. Grapevine. See No. 5 now!")
        self.assertEqual([x for x, _ in s],
                         ["Meet Dr. Smith at St. Paul at 7 p.m. tonight.", "Read A.A. Grapevine.", "See No. 5 now!"])
        es = T.split_sentences("Hola Sra. López. ¿Cómo está? ¡Bienvenida!")
        self.assertEqual(len(es), 3)
        self.assertEqual(len(T.split_sentences("Price is 3.50 today. Thanks.")), 2)

    def test_units_roundtrip(self):
        for text in ["One. Two!\n\n- bullet one\n- bullet two | extra\n  Indented [Season 1, Episode 2]",
                     "  leading and trailing  ", "Title | Sub · Other", "x" * 900 + ", " + "y" * 500]:
            self.assertEqual("".join(p for _, p in T.units(text)), text)

    def test_needs_translation(self):
        for s in ["", "   ", "2026", "https://www.aagrapevine.org/x", "grapevine@neta65.org", "— · —"]:
            self.assertFalse(T.needs_translation(s), s)
        self.assertTrue(T.needs_translation("Dear Grapevine"))

    def test_protect_and_restore(self):
        p = T.Protector(T.Glossary({"keep": ["Grapevine", "AA"], "terms": [{"en": "home group", "es": "grupo base"}]}))
        m = p.mask("Write to grapevine@neta65.org 🎉 or visit https://x.org/a-b, AA home group at 7 PM", "en", "es")
        self.assertNotIn("@", m.text)
        self.assertNotIn("http", m.text)
        self.assertNotIn("🎉", m.text)
        self.assertIn("grupo base", m.slots)
        back = T.Protector.restore(m.text, m)
        self.assertIn("https://x.org/a-b", back)
        self.assertIn("grapevine@neta65.org", back)
        self.assertIn("🎉", back)
        # a lost placeholder is detected
        self.assertIsNone(T.Protector.restore(re.sub(r"XQ1\b", "", m.text), m))

    def test_a_google_meet_code_is_kept(self):
        # our meetings' room (config/site.yml meeting: meeting_id): letters only, so the code rule does not see it
        p = T.Protector(T.Glossary({"keep": ["Google Meet"]}))
        for text, src in (("Join on Google Meet, meeting code rva-tmst-vdb, at 7 PM.", "en"),
                          ("Google Meet: rva-tmst-vdb", "en"),
                          ("Join at https://meet.google.com/rva-tmst-vdb (code rva-tmst-vdb).", "en"),
                          ("Código de la reunión: rva-tmst-vdb. Todos son bienvenidos.", "es")):
            m = p.mask(text, src, "es" if src == "en" else "en")
            self.assertNotIn("rva-tmst-vdb", m.text, text)
            self.assertEqual(T.Protector.restore(m.text, m), text.replace("7 PM", "7 p. m."))
        # the same shape with no word naming a code before it is an ordinary word
        for text in ("Her one-year-old son came along.", "Meet my one-year-old son.",
                     "The code is short. My one-year-old son came."):
            self.assertIn("one-year-old", p.mask(text, "en", "es").text, text)
        self.assertFalse(T.needs_translation("rva-tmst-vdb"))     # a code on its own is never translated
        self.assertTrue(T.needs_translation("Meeting code rva-tmst-vdb"))

    def test_glossary_accent_and_case(self):
        g = T.Glossary({"keep": ["La Viña", "GVR"], "terms": [{"en": "Season", "es": "Temporada", "exact": True}]})
        pat, ents = g.matcher("en", "es")
        self.assertTrue(pat.search("read la vina today"))
        self.assertFalse(pat.search("gvr lowercase"))            # ALL-CAPS entries are case-sensitive
        self.assertTrue(pat.search("the GVR"))
        self.assertFalse(pat.search("holiday season"))           # exact: true
        self.assertTrue(pat.search("Season 11"))

    def test_spanish_article_agreement(self):
        g = T.Glossary({"terms": [{"en": "Checklist", "es": "Lista de verificación"}]})
        m = T.Protector(g).mask("The Checklist", "en", "es")
        self.assertEqual(T.Protector.restore("El XQ1", m, "es"), "La Lista de verificación")

    def test_titlecase_detection(self):
        self.assertTrue(T.is_title_case("Crutches and Casts"))
        self.assertFalse(T.is_title_case("She found sobriety at a young age"))
        self.assertTrue(T.is_all_caps("POLÍTICA EDITORIAL"))
        self.assertEqual(T.decase("Hi Marissa, It's Jack XQ1"), "hi marissa, it's jack XQ1")
        self.assertEqual(T.recase_names("hola marissa, soy jack", "Hi Marissa, It's Jack"), "hola Marissa, soy Jack")

    def test_postprocess(self):
        self.assertEqual(T.postprocess("Is it ready?", "está listo?", "es"), "¿Está listo?")
        self.assertEqual(T.postprocess("New Freedom", "Nueva libertad.", "es"), "Nueva libertad")
        self.assertEqual(T.postprocess("🍇 New issue!", "🍇 Nuevo número!", "es"), "🍇 ¡Nuevo número!")

    def test_no_double_period_after_a_time(self):
        # the time slot "7 p. m." ends with its own period, and the sentence's period followed it
        P = T.postprocess
        self.assertEqual(P("The meeting starts at 7 PM.", "La reunión comienza a las 7 p. m..", "es"),
                         "La reunión comienza a las 7 p. m.")
        self.assertEqual(P("Speaker at 7:00 AM.", "Orador a las 7:00 a. m..", "es"), "Orador a las 7:00 a. m.")
        self.assertEqual(P("Join us at 7 PM!", "Únete a las 7 p. m.!", "es"), "¡Únete a las 7 p. m.!")
        self.assertEqual(P("Doors open at 7 AM...", "Las puertas abren a las 7 a. m....", "es"),
                         "Las puertas abren a las 7 a. m....")                        # an ellipsis stays

    def test_a_date_that_starts_with_the_day_keeps_its_lower_case(self):
        # the source's capital went to the first WORD of the output: "22 De julio de 2026"
        P = T.postprocess
        self.assertEqual(P("July 22, 2026", "22 de julio de 2026", "es"), "22 de julio de 2026")
        self.assertEqual(P("March 14 Workshop", "14 de marzo Workshop", "es"), "14 de marzo Workshop")
        self.assertEqual(P("October 16–18, 2026", "16–18 de octubre de 2026", "es"), "16–18 de octubre de 2026")
        self.assertEqual(P("Join us on March 14, 2027", "el 14 de marzo de 2027 únete", "es"),
                         "El 14 de marzo de 2027 únete")
        self.assertEqual(P("2026 Catalog", "catálogo 2026", "es"), "Catálogo 2026")    # the source starts with one too

    def test_looks_like(self):
        self.assertTrue(T.looks_like("Esta reunión es para todos los miembros de la comunidad.", "es"))
        self.assertFalse(T.looks_like("Dear Grapevine", "es"))


class LocalizedSpans(unittest.TestCase):
    """Rules that never go through the model (no models needed)."""

    def slots(self, text, src="en", tgt="es"):
        m = T.Protector(T.Glossary({})).mask(text, src, tgt)
        return m.slots

    def test_season_episode(self):
        self.assertEqual(T.fix_season_episode("X [Seaon 3. Episdode 1]"), "X [Season 3, Episode 1]")
        self.assertEqual(T.fix_season_episode("X [Session 3, Episode 1]", "es"), "X [Temporada 3, Episodio 1]")
        self.assertIn("[Temporada 11, Episodio 12]", self.slots("Gated Communities [Season 11, Episode 12]"))
        self.assertIn("[Season 2, Episode 4]", self.slots("Algo [Temporada 2, Episodio 4]", "es", "en"))
        self.assertIn("Temporada 3", self.slots("Season 3 starts now"))

    def test_dates(self):
        self.assertIn("22 de julio de 2026", self.slots("Meeting, July 22, 2026"))
        self.assertIn("el 14 de marzo de 2027", self.slots("Join us on March 14, 2027"))
        self.assertIn("octubre de 2026", self.slots("GV News October 2026"))
        self.assertIn("September / October 2026", self.slots("Septiembre / Octubre 2026", "es", "en"))
        self.assertIn("on September 24, 2026", self.slots("Nos vemos el 24 de septiembre de 2026", "es", "en"))
        self.assertIn("September 24", self.slots("desde el 24 de septiembre", "es", "en"))
        self.assertIn("Jan-Feb '19", self.slots("Una silla - Ene-Fe '19", "es", "en"))
        self.assertNotIn("may", " ".join(self.slots("you may 5 times")).lower())   # "may" the verb

    def test_day_ranges_and_month_abbreviations(self):
        # "July 3-6, 2025" became "3 de julio-6, 2025" (live on the Spanish episode pages)
        self.assertEqual(self.slots("The convention is July 3-6, 2025 in Vancouver."), ["3–6 de julio de 2025"])
        self.assertEqual(self.slots("October 16–18, 2026"), ["16–18 de octubre de 2026"])
        self.assertEqual(self.slots("Vancouver, BC July 3—6."), ["3–6 de julio"])
        self.assertEqual(self.slots("Oct. 2nd - 4th in Tyler"), ["2–4 de octubre"])
        self.assertEqual(sorted(self.slots("March 14 - 7 PM")), ["14 de marzo", "7 p. m."])    # a time, not a range
        # "Deadline: Nov. 15." was cut after "Nov." ("Fecha límite: noviembre. 15.")
        S = lambda t: [x for x, _ in T.split_sentences(t)]  # noqa: E731
        self.assertEqual(S("Deadline: Nov. 15. Submit your story!"), ["Deadline: Nov. 15.", "Submit your story!"])
        self.assertIn("15 de noviembre", self.slots("Deadline: Nov. 15."))
        self.assertEqual(S("Vivo cerca del mar. 2 personas vienen."), ["Vivo cerca del mar.", "2 personas vienen."])

    def test_prices_ordinals_times(self):
        self.assertIn("$29.99", self.slots("por $29,99 al año", "es", "en"))
        self.assertIn("75th", self.slots("el 75º aniversario", "es", "en"))
        self.assertIn("7 p. m.", self.slots("Meet at 7 PM"))
        self.assertEqual(T.spanish_time("7:30 pm"), "7:30 p. m.")

    def test_time_ranges_are_not_codes(self):
        # "5-8 PM": the time became XQ1 and then "5-XQ1" looked like a code → a placeholder inside a
        # placeholder, which never restores: the sentence lost its protection ("booth" → "Cabina")
        p = T.Protector(T.Glossary({}))
        for text, slots, back in (("Booth open 5-8 PM today.", ["8 p. m."], "Booth open 5-8 p. m. today."),
                                  ("Meeting 7pm-9pm every Friday.", ["7 p. m.", "9 p. m."],
                                   "Meeting 7 p. m.-9 p. m. every Friday."),
                                  ("Open 6:30-7 p.m. today", ["7 p. m."], "Open 6:30-7 p. m. today")):
            m = p.mask(text, "en", "es")
            self.assertEqual(m.slots, slots, text)
            self.assertEqual(T.Protector.restore(m.text, m, "es"), back, text)
        self.assertIn("v52424", self.slots("Order v52424 at 7 PM"))                   # a real code still is one

    def test_codes_and_hashtag_runs(self):
        s = self.slots("GV ORDER FORM v52424 and Panel77 in the 9th Step of the 1990s at 7pm")
        self.assertIn("v52424", s)
        self.assertIn("Panel77", s)
        self.assertNotIn("9th", s)
        self.assertNotIn("1990s", s)
        run = self.slots("Great talk. #alcoholicsanonymous #aa #12stepprogram #sober…")
        self.assertEqual(run, ["#alcoholicsanonymous #aa #12stepprogram #sober…"])   # ONE placeholder
        self.assertFalse(T.needs_translation("v52424"))
        self.assertFalse(T.needs_translation("GVLV2027"))

    def test_ordinals_and_articles(self):
        self.assertIn("13.º", self.slots("her 13th sober anniversary"))
        m = T.Protector(T.Glossary({})).mask("the 5th edition", "en", "es")
        self.assertEqual(T.Protector.restore("la edición XQ1", m, "es"), "la edición 5.ª")
        self.assertEqual(T.Protector.restore("la XQ1 edición", m, "es"), "la 5.ª edición")
        self.assertEqual(T.Protector.restore("el XQ1 ICYPAA", T.Protector(T.Glossary({})).mask("54th", "en", "es"),
                                             "es"), "el 54.º ICYPAA")
        self.assertIn("Noveno Paso", self.slots("his 9th Step work"))
        self.assertIn("Tercera Tradición", self.slots("the 3rd Tradition"))
        self.assertEqual(T.Protector.restore("XQ1 aniversario", T.Protector(T.Glossary({})).mask("13th", "en", "es"),
                                             "es"), "13.º aniversario")
        g = T.Glossary({"terms": [{"en": "Higher Power", "es": "Poder Superior"}]})
        m = T.Protector(g).mask("un Poder Superior", "es", "en")
        self.assertEqual(T.Protector.restore("an XQ1", m, "en"), "a Higher Power")
        self.assertEqual(T.decase("From Dennis R., GRAPEVINE PHOTO CONTEST"), "from dennis R., grapevine photo contest")

    def test_name_before_dash_kept(self):
        units = T.units("Anselmo M. - Mi mejor amigo")
        self.assertIn((False, "Anselmo M."), units)
        self.assertIn((True, "Mi mejor amigo"), units)
        long = "word " * 30 + "- more"    # long lines are not split at dashes
        self.assertEqual(sum(1 for f, _ in T.units(long) if f), 1)


class OutputGuard(unittest.TestCase):
    def test_rejects_garbage(self):
        P = T.output_problem
        self.assertIsNone(P("Gated Communities", "Comunidades cerradas"))
        self.assertIn("repeats", P("Information Form", "información-información-información-información"))
        self.assertIn("longer", P("Hi there", "Hola " * 12))
        self.assertIn("numbers", P("GV ORDER FORM v52424", "Formulario v524"))
        self.assertIn("numbers", P("$29,99 al año", "$2.99 a year"))
        self.assertIn("numbers", P("Hola", "Hello 12"))
        self.assertIn("HTML entity", P("Love, Coffee & Hot Donuts", "Amor, café &quot; Donuts calientes"))

    def test_allows_spelled_numbers(self):
        P = T.output_problem
        self.assertIsNone(P("working the 9th Step", "trabajando el noveno paso"))
        self.assertIsNone(P("the twelve steps", "los 12 pasos"))
        self.assertIsNone(P("3,500 members", "3.500 miembros"))
        self.assertIsNone(P("no, no, no", "no, no, no"))

    def test_rejects_a_dropped_spanish_month(self):
        # An upper-case "DICIEMBRE DE 1992" is not localized ("DE" is not "de"): the model got it and
        # dropped the month ("MORENO VALLEY, CALIFORNIA, 1992" is live on the site) — the numbers alone
        # did not catch it.
        L = T._lost_month
        seg = "MORENO VALLEY, CALIFORNIA, DICIEMBRE DE 1992"
        self.assertTrue(L(seg, "MORENO VALLEY, CALIFORNIA, 1992"))
        self.assertFalse(L(seg, "Moreno Valley, California, December 1992"))
        self.assertTrue(L("DR. C. G. JUNG, ENERO DE 1963", "DR. C. G. JUNG, JUNG, JERO 1963"))
        self.assertFalse(L("MAYO DEL 2020", "MAY 2020"))
        self.assertFalse(L("Nos vemos el lunes", "See you on Monday"))                 # no month in the source
        # the variant that kept the month wins, even with the worse model score (the real scores)
        tr = T.Translator(cache=False, use_model=False, glossary_path=ROOT / "nonexistent.yml",
                          overrides_path=ROOT / "nonexistent.yml")
        job = tr._plan(seg, "es", "en", 0)
        self.assertEqual(len(job.inputs), 2)                                          # as written + lower-cased
        tr._mt = lambda inputs, src, tgt: [("MORENO VALLEY, CALIFORNIA, 1992", -0.348),
                                           ("moreno valley, california, December 1992", -0.468)]
        tr._run_jobs([job], "es", "en")
        self.assertIn("December 1992", job.result)


class CacheAndOverrides(unittest.TestCase):
    def test_overrides(self):
        o = T.Overrides({"Gated Communities": {"es": "Comunidades privadas"}})
        self.assertEqual(o.get("gated  communities", "es"), "Comunidades privadas")
        self.assertIsNone(o.get("Gated Communities", "en"))

    def test_cache_roundtrip_and_glossary_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "cache.json"
            c = T.TranslationCache(path)
            g1 = T.Glossary({"terms": [{"en": "home group", "es": "grupo base"}]})
            c.sync_glossary(g1)
            c.put("en", "es", "My home group", "Mi grupo base")
            c.put("en", "es", "Hello", "Hola")
            c.save()
            self.assertTrue(json.loads(path.read_text(encoding="utf-8")))
            c2 = T.TranslationCache(path)
            self.assertEqual(c2.get("en", "es", "Hello"), "Hola")
            g2 = T.Glossary({"terms": [{"en": "home group", "es": "grupo hogar"}]})
            self.assertEqual(c2.sync_glossary(g2), 1)           # only the entry with the changed phrase
            self.assertIsNone(c2.get("en", "es", "My home group"))
            self.assertEqual(c2.get("en", "es", "Hello"), "Hola")

    def test_a_typo_in_the_glossary_or_overrides_keeps_the_cache(self):
        # A YAML typo (an unquoted ": ") read as an EMPTY glossary counted every phrase as removed: 1,335
        # of 1,902 cached translations were dropped and redone without the glossary ("Dear Grapevine"
        # became "Querido viñedo"), and fixing the typo redid them all again. Now the cache is kept as it
        # is and nothing new is translated until the file is fixed (build_data reports it).
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            gl, ov, cache = d / "glossary.yml", d / "overrides.yml", d / "cache.json"
            good_gl = 'keep: [Grapevine, Dear Grapevine]\nterms:\n  - { en: "home group", es: "grupo base" }\n'
            good_ov = '"Coming in": { es: "Llegando a AA" }\n'
            gl.write_text(good_gl, encoding="utf-8")
            ov.write_text(good_ov, encoding="utf-8")

            def translator():     # (no model needed: only cached texts are asked for)
                return T.Translator(cache_path=cache, glossary_path=gl, overrides_path=ov, download=False,
                                    models_dir=d / "no-models")
            tr = translator()
            tr.cache.put("en", "es", "Dear Grapevine", "Dear Grapevine")
            tr.cache.put("en", "es", "My home group", "Mi grupo base")
            tr.cache.put("en", "es", "Coming in soon", "Llegando a AA pronto")
            tr.save()
            typo = {"glossary": '  - { en: "Note: Service", es: Nota: Servicio }\n',     # unquoted ": "
                    "overrides": '"Note": { es: Nota: Servicio }\n'}
            for broken, name in ((gl, "glossary"), (ov, "overrides")):
                broken.write_text(broken.read_text(encoding="utf-8") + typo[name], encoding="utf-8")
                tr = translator()
                self.assertEqual(len(tr.cache), 3, name)       # every cached translation is kept …
                self.assertEqual(tr.translate(["Dear Grapevine", "My home group", "Something new"], "en", "es"),
                                 [("Dear Grapevine", False), ("Mi grupo base", True), (None, False)])
                self.assertFalse(tr.use_model)                 # … and nothing new is translated without the file
                self.assertEqual(list(tr.file_errors), [name])
                self.assertRegex(tr.file_errors[name], r"^\w*Error: ")     # e.g. "ParserError: while parsing …"
                tr.save()
                gl.write_text(good_gl, encoding="utf-8")
                ov.write_text(good_ov, encoding="utf-8")
                tr = translator()                              # fixed: nothing has to be redone
                self.assertEqual((tr.file_errors, tr.use_model, len(tr.cache)), ({}, True, 3))

    def test_a_file_in_the_wrong_form_is_a_file_error_too(self):
        """Review N4-23: valid YAML in the wrong form was read as it was — `keep: Grapevine` gave nine single letters
        (no name protected any more), `terms:` written as a mapping gave no terms, an overrides file that is a list
        no fixes — with no file error, so the cache was synced and re-translated without them. Now each is a file
        error: the cache is kept as it is and nothing new is translated until it is fixed."""
        cases = {
            "glossary": ['keep: Grapevine\n', 'terms: {home group: grupo base}\n', '- Grapevine\n- La Viña\n',
                         'keep: {Grapevine: 1}\n'],
            "overrides": ['- "Coming in": { es: "Llegando a AA" }\n', '"just a text"\n', '42\n'],
        }
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            gl, ov, cache = d / "glossary.yml", d / "overrides.yml", d / "cache.json"
            good_gl = 'keep: [Grapevine, Dear Grapevine]\nterms:\n  - { en: "home group", es: "grupo base" }\n'
            good_ov = '"Coming in": { es: "Llegando a AA" }\n'

            def translator():
                return T.Translator(cache_path=cache, glossary_path=gl, overrides_path=ov, download=False,
                                    models_dir=d / "no-models")
            gl.write_text(good_gl, encoding="utf-8")
            ov.write_text(good_ov, encoding="utf-8")
            tr = translator()
            tr.cache.put("en", "es", "Dear Grapevine", "Dear Grapevine")
            tr.cache.put("en", "es", "My home group", "Mi grupo base")
            tr.save()
            for name, texts in cases.items():
                for text in texts:
                    with self.subTest(file=name, text=text):
                        (gl if name == "glossary" else ov).write_text(text, encoding="utf-8")
                        tr = translator()
                        self.assertEqual(list(tr.file_errors), [name])
                        self.assertRegex(tr.file_errors[name], r"^ValueError: (keep: |terms: |the file must )")
                        self.assertFalse(tr.use_model)
                        self.assertEqual(len(tr.cache), 2, "the cache is kept as it is")
                        gl.write_text(good_gl, encoding="utf-8")
                        ov.write_text(good_ov, encoding="utf-8")
            # an empty file is no error (nothing in it yet)
            for path in (gl, ov):
                path.write_text("# nothing yet\n", encoding="utf-8")
            self.assertEqual(translator().file_errors, {})

    def test_one_entry_in_the_wrong_form_is_left_out_and_named(self):
        # …while the rest of the file still works (a Settings problem and a line on /status/: Translator.file_notes)
        g = T.Glossary({"keep": ["Grapevine", {"name": "La Viña"}, 65, None],
                        "terms": [{"en": "home group", "es": "grupo base"}, "sponsor: padrino", {"en": "sponsor"},
                                  {"en": "GSR", "es": "RSG", "only": "spanish", "exat": True}]})
        self.assertEqual(g.keep, ["Grapevine", "65"])
        self.assertEqual([t["en"] for t in g.terms], ["home group", "GSR"])
        self.assertEqual(g.problems, [
            "keep: entry 2 is a mapping (key: value lines), not a name — left out",
            "terms: entry 2 is a single text, not a term (“- en: … es: …”) — left out",
            "terms: entry “sponsor” has no es text — left out",
            "terms: entry “GSR” has an unknown key exat; only: spanish (it must be en or es — the term is used for "
            "neither)"])
        o = T.Overrides({"Coming in": {"es": "Llegando a AA"}, "Hola": "Hello", "Gracias": {"en": ["Thanks"]},
                         "Buenos días": {"en": "Good morning", "fr": "Bonjour"}})
        self.assertEqual(o.get("Coming in", "es"), "Llegando a AA")
        self.assertIsNone(o.get("Gracias", "en"), "never the text \"['Thanks']\"")
        self.assertEqual(o.get("Buenos días", "en"), "Good morning")
        self.assertEqual(o.problems, [
            "“Hola”: the fix must be written { es: \"…\" } or { en: \"…\" }, not as a single text — left out",
            "“Gracias”: en — not an en or es text, left out",
            "“Buenos días”: fr — not an en or es text, left out"])
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "glossary.yml").write_text("keep:\n  - Grapevine\n  - [La Viña]\n", encoding="utf-8")
            (d / "overrides.yml").write_text("{}\n", encoding="utf-8")
            tr = T.Translator(cache_path=d / "cache.json", glossary_path=d / "glossary.yml",
                              overrides_path=d / "overrides.yml", download=False, models_dir=d / "no-models")
            self.assertEqual((tr.file_errors, tr.use_model), ({}, True), "one entry never pauses the translations")
            self.assertEqual(tr.file_notes, ["data/translations/glossary.yml: keep: entry 2 is a list, not a name — "
                                             "left out"])

    def test_a_fix_left_empty_says_so(self):
        """Review of round 39 (N4-23 repair): a fix whose translation is empty or missing — what the ready line /status/
        offers (`"…": { en: "" }`) becomes when it is pasted without filling it in — was named "en — not an en or es
        text" (en IS a language: its text is empty). Now it says the translation is empty and how to finish it; the
        fix is still left out, so the site never shows an empty text."""
        import yaml
        o = T.Overrides(yaml.safe_load('"La Viña esta presente": { en: "" }\n"Hola": { en: }\n"Gracias": { es: "  " }\n'
                                       '"Buenos días": { en: "Good morning", es: "" }\n'))
        self.assertIsNone(o.get("La Viña esta presente", "en"), "an empty fix is never used")
        self.assertIsNone(o.get("Hola", "en"))
        self.assertEqual(o.get("Buenos días", "en"), "Good morning", "the filled-in half still works")
        self.assertEqual(o.problems, [
            "“La Viña esta presente”: the en translation is empty — write it between the quotes, or delete the line",
            "“Hola”: the en translation is empty — write it between the quotes, or delete the line",
            "“Gracias”: the es translation is empty — write it between the quotes, or delete the line",
            "“Buenos días”: the es translation is empty — write it between the quotes, or delete the line"])
        with tempfile.TemporaryDirectory() as d:      # → a Settings problem and the /status/ line (file_notes)
            d = Path(d)
            (d / "glossary.yml").write_text("keep:\n  - Grapevine\n", encoding="utf-8")
            (d / "overrides.yml").write_text('"Hola": { en: "" }\n', encoding="utf-8")
            tr = T.Translator(cache_path=d / "cache.json", glossary_path=d / "glossary.yml",
                              overrides_path=d / "overrides.yml", download=False, models_dir=d / "no-models")
            self.assertEqual((tr.file_errors, tr.file_notes), ({}, [
                "data/translations/overrides.yml: “Hola”: the en translation is empty — write it between the quotes, "
                "or delete the line"]))


class KeptOriginals(unittest.TestCase):
    """Review N4-24: a translation that kept its original text — the guard refused the model's version of a sentence,
    or the model gave a Spanish text back unchanged — was cached as it was, forever, never tried again and never
    reported ('La Viña esta presente este fin de semana…' on the English pages). Now it is cached marked "k" (its
    day), served as before, tried again after KEPT_RETRY_DAYS (at most KEPT_RETRY_MAX a run) and listed with a ready
    overrides.yml line (Translator.kept_original → status.json → /status/). A fake model, no download."""

    ES = "Este fin de semana empieza la convención de nuestra área en la ciudad"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-kept-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "glossary.yml").write_text("keep: [Grapevine, La Viña]\n", encoding="utf-8")
        (self.tmp / "overrides.yml").write_text("{}\n", encoding="utf-8")
        self.calls: list[list[str]] = []

    def translator(self, answer, day: str = "2026-11-28") -> "T.Translator":
        tr = T.Translator(cache_path=self.tmp / "cache.json", glossary_path=self.tmp / "glossary.yml",
                          overrides_path=self.tmp / "overrides.yml", download=False, models_dir=self.tmp / "none")
        tr.available = lambda src, tgt: True

        def mt(inputs, src, tgt):
            self.calls.append(list(inputs))
            return [(answer(i), -0.1) for i in inputs]
        tr._mt = mt
        p = mock.patch.object(T, "_utc_day", return_value=day)
        p.start()
        self.addCleanup(p.stop)
        return tr

    def entry(self, text: str, d: str = "es>en") -> dict:
        data = json.loads((self.tmp / "cache.json").read_text(encoding="utf-8"))
        return data[T.TranslationCache.key(*d.split(">"), text)]

    def test_a_sentence_the_guard_kept_is_marked_and_tried_again_weekly(self):
        tr = self.translator(lambda i: "palabra " * 60)                    # garbage: the guard refuses it
        self.assertEqual(tr.translate([self.ES], "es", "en"), [(self.ES, False)])
        tr.save()
        self.assertEqual(self.entry(self.ES)["k"], "2026-11-28")
        self.assertEqual(self.entry(self.ES)["t"], self.ES)
        # the same day, and six days later: served from the cache, the model is not asked
        for day in ("2026-11-28", "2026-12-04"):
            self.calls.clear()
            tr = self.translator(lambda i: self.fail("the model must not be asked"), day)
            self.assertEqual(tr.translate([self.ES], "es", "en"), [(self.ES, False)])
            self.assertEqual(self.calls, [])
        # a week later: tried again — the model gives a good answer now
        tr = self.translator(lambda i: "This weekend our area's convention begins in the city", "2026-12-05")
        self.assertEqual(tr.translate([self.ES], "es", "en"),
                         [("This weekend our area's convention begins in the city", True)])
        self.assertEqual(tr.stats["kept_retried"], 1)
        tr.save()
        self.assertNotIn("k", self.entry(self.ES))

    def test_a_retry_that_fails_again_or_cannot_run_keeps_the_cached_text(self):
        tr = self.translator(lambda i: "palabra " * 60)
        tr.translate([self.ES], "es", "en")
        tr.save()
        tr = self.translator(lambda i: "palabra " * 60, "2026-12-06")       # tried again, refused again
        self.assertEqual(tr.translate([self.ES], "es", "en"), [(self.ES, False)])
        tr.save()
        self.assertEqual(self.entry(self.ES)["k"], "2026-12-06", "the next try a week after this one")
        tr = self.translator(lambda i: "x", "2026-12-20")
        tr.available = lambda src, tgt: False                                  # no model this run
        self.assertEqual(tr.translate([self.ES], "es", "en"), [(self.ES, False)], "never None: the cached text")
        tr = self.translator(lambda i: "x", "2026-12-20")
        tr.out_of_time = lambda: True
        self.assertEqual(tr.translate([self.ES], "es", "en"), [(self.ES, False)])
        self.assertEqual(tr.translate_markdown(self.ES, "es", "en"), (self.ES, False))

    def test_at_most_kept_retry_max_a_run(self):
        texts = [f"{self.ES} número {n}" for n in range(T.KEPT_RETRY_MAX + 5)]
        tr = self.translator(lambda i: "palabra " * 60)
        tr.translate(texts, "es", "en")
        tr.save()
        self.calls.clear()
        tr = self.translator(lambda i: "palabra " * 60, "2026-12-30")
        tr.translate(texts, "es", "en")
        self.assertEqual(tr.stats["kept_retried"], T.KEPT_RETRY_MAX)
        self.assertEqual(tr.kept_retries, T.KEPT_RETRY_MAX)

    def test_a_text_the_model_gave_back_unchanged_is_marked_but_a_name_is_not(self):
        tr = self.translator(lambda i: i)                                    # the model copies its input
        tr.translate([self.ES, "Grapevine y La Viña"], "es", "en")
        tr.save()
        self.assertEqual(self.entry(self.ES).get("k"), "2026-11-28")
        self.assertNotIn("k", self.entry("Grapevine y La Viña"), "names only: nothing to translate")

    def test_the_older_cache_is_looked_at_once(self):
        old = {"_meta": {"engine": T.ENGINE_VERSION},
               T.TranslationCache.key("es", "en", self.ES): {"s": self.ES, "t": self.ES, "v": T.ENGINE_VERSION, "d": "es>en"},
               T.TranslationCache.key("en", "es", "Grapevine"): {"s": "Grapevine", "t": "Grapevine", "v": T.ENGINE_VERSION,
                                                                 "d": "en>es"},
               T.TranslationCache.key("en", "es", "Hello"): {"s": "Hello", "t": "Hola", "v": T.ENGINE_VERSION, "d": "en>es"}}
        (self.tmp / "cache.json").write_text(json.dumps(old), encoding="utf-8")
        tr = self.translator(lambda i: "This weekend our area's convention begins in the city")
        tr.save()
        self.assertEqual(self.entry(self.ES)["k"], "2000-01-01", "marked: tried again by the next run that can")
        self.assertNotIn("k", self.entry("Grapevine", "en>es"))
        self.assertNotIn("k", self.entry("Hello", "en>es"))
        data = json.loads((self.tmp / "cache.json").read_text(encoding="utf-8"))
        self.assertEqual(data["_meta"]["kept_checked"], T.KEPT_CHECKED)
        self.assertEqual(tr.translate([self.ES], "es", "en"),
                         [("This weekend our area's convention begins in the city", True)])

    def test_the_report_gives_a_ready_overrides_line(self):
        quoted = 'El "Taller" de este fin de semana empieza en nuestra área y la ciudad'
        tr = self.translator(lambda i: "palabra " * 60)
        tr.translate([self.ES, quoted], "es", "en")
        report = tr.kept_original()
        self.assertEqual([r["text"] for r in report], [quoted, self.ES])
        self.assertEqual(report[1], {"text": self.ES, "from": "es", "to": "en", "since": "2026-11-28",
                                     "line": f'"{self.ES}": {{ en: "" }}'})
        self.assertEqual(report[0]["line"], '"El \\"Taller\\" de este fin de semana empieza en nuestra área y la '
                                            'ciudad": { en: "" }')
        import yaml
        self.assertEqual(yaml.safe_load(report[0]["line"]), {quoted: {"en": ""}}, "valid YAML, as pasted")
        # a line pasted but left empty is only a note (never an empty translation on the site)
        self.assertIsNone(T.Overrides(yaml.safe_load(report[0]["line"])).get(quoted, "en"))
        # once an override fixes it, it is not listed any more
        (self.tmp / "overrides.yml").write_text(f'"{self.ES}": {{ en: "Our convention starts this weekend" }}\n',
                                                encoding="utf-8")
        tr.save()
        tr = self.translator(lambda i: "palabra " * 60)
        tr.translate([self.ES, quoted], "es", "en")
        self.assertEqual([r["text"] for r in tr.kept_original()], [quoted])


class QualityRules(unittest.TestCase):
    """Fixes for defects found in the real data (no models needed)."""

    def slots(self, text, src="en", tgt="es", glossary=None, names=True):
        return T.Protector(glossary or T.Glossary({})).mask(text, src, tgt, names=names).slots

    # 1. single words are translated; only real codes are skipped
    def test_single_words_are_not_codes(self):
        for word in ("Loneliness", "Hope", "Publisher", "loneliness", "Writing_Workshop_Guidelines", "9th"):
            self.assertTrue(T.needs_translation(word), word)
            self.assertFalse(T.is_code_token(word), word)
        for code in ("v52424", "Panel77", "GV_LV", "A65_GV", "GVLV2027", "2026-27"):
            self.assertTrue(T.is_code_token(code), code)
            self.assertFalse(T.needs_translation(code), code)

    def test_single_word_also_tried_lower_cased(self):
        tr = T.Translator(cache=False, use_model=False, glossary_path=ROOT / "nonexistent.yml",
                          overrides_path=ROOT / "nonexistent.yml")
        self.assertTrue(T.is_single_word("Loneliness"))
        self.assertFalse(T.is_single_word("loneliness"))
        self.assertEqual(tr._plan("Loneliness", "en", "es", 0).inputs, ["Loneliness", "loneliness"])
        self.assertTrue(T._roundtrip_ok("loneliness", "Loneliness"))
        self.assertTrue(T._roundtrip_ok("resentments", "resentment"))
        self.assertFalse(T._roundtrip_ok("gripevine", "flu"))     # a pun is not a word: kept as written

    def test_place_names_stay_names_in_the_lower_cased_variant(self):
        # The lower-cased variant made "Tyler" "tirador", and the model read "dallas, texas" as ordinary
        # words: a word the vocabulary only knows Capitalized keeps its capital there ("DALLAS" →
        # "Dallas"); every other word is lower-cased as before.
        proper = {"Tyler": "proper", "DALLAS": "proper", "TEXAS": "proper", "NELSON": "proper",
                  "HAMPSHIRE": "proper", "Monday": "proper", "October": "proper"}.get
        keep = lambda w: proper(w) == "proper"  # noqa: E731
        self.assertEqual(T.decase("Fall Assembly in Tyler", keep), "fall assembly in Tyler")
        self.assertEqual(T.decase("NELSON, NUEVO HAMPSHIRE", keep), "Nelson, nuevo Hampshire")
        self.assertEqual(T.decase_caps_runs("Nos reunimos en DALLAS, TEXAS cada semana.", keep),
                         "Nos reunimos en Dallas, Texas cada semana.")
        self.assertEqual(T.decase("Fall Assembly in Tyler"), "fall assembly in tyler")     # no hint: as before
        tr = T.Translator(cache=False, use_model=False, glossary_path=ROOT / "nonexistent.yml",
                          overrides_path=ROOT / "nonexistent.yml")
        tr.engine.case_hint = lambda src, tgt: proper    # (the model's vocabulary, without the model)
        self.assertEqual(tr._plan("Fall Assembly in Tyler", "en", "es", 0).inputs,
                         ["Fall Assembly in Tyler", "fall assembly in Tyler"])
        self.assertEqual(tr._plan("Nos reunimos en DALLAS, TEXAS cada semana.", "es", "en", 0).inputs,
                         ["Nos reunimos en DALLAS, TEXAS cada semana.", "Nos reunimos en Dallas, Texas cada semana."])
        # weekday and month names are "proper" in the vocabulary too, but with them kept capitalized the
        # model dropped the meeting ("Monday Night Meeting" → "Lunes por la noche")
        self.assertEqual(tr._plan("Monday Night Meeting", "en", "es", 0).inputs,
                         ["Monday Night Meeting", "monday night meeting"])
        self.assertEqual(tr._plan("October Issue Now Available", "en", "es", 0).inputs[1],
                         "october issue now available")
        self.assertEqual(tr._plan("Tyler", "en", "es", 0).inputs, ["Tyler", "tyler"])    # one word: round trip decides

    def test_quoted_single_word(self):
        m = T._QUOTED.search("October’s special section is about “Loneliness.” AA members share")
        self.assertEqual(m.group(2), "Loneliness")
        self.assertIsNone(T._QUOTED.search('the phrase "Stump the Thumper" again'))   # only ONE word
        p = T.Protector(T.Glossary({}))
        p.quote_labels = {"Loneliness": "Soledad"}
        self.assertIn("Soledad", p.mask("It is about “Loneliness.” Share", "en", "es").slots)

    # 2. "coger" is vulgar in Mexico: never in the Spanish
    def test_catch_is_rewritten_before_the_model(self):
        self.assertEqual(T.pre_edit("Catch the meeting on our new podcast and on YouTube.", "en", "es"),
                         "Don't miss the meeting on our new podcast and on YouTube.")
        self.assertEqual(T.pre_edit("You can catch every episode of XQ1.", "en", "es"),
                         "You can listen to every episode of XQ1.")
        self.assertEqual(T.pre_edit("Watch live and catch the replay later.", "en", "es"),
                         "Watch live and listen to the replay later.")
        self.assertEqual(T.pre_edit("Catch up on past episodes.", "en", "es"), "Get caught up on past episodes.")
        self.assertEqual(T.pre_edit("Missed it? Catch it on YouTube.", "en", "es"), "Missed it? Find it on YouTube.")
        self.assertEqual(T.pre_edit("Catch the meeting", "es", "en"), "Catch the meeting")   # EN→ES only

    def test_coger_guard(self):
        F = T.fix_vulgar_es
        self.assertEqual(F("Coge la reunión en nuestro podcast.", "Catch the meeting"), "Agarra la reunión en nuestro podcast.")
        self.assertEqual(F("Cogió el autobús.", "He caught the bus."), "Tomó el autobús.")
        self.assertEqual(F("cógelo ahora y cogerla después", "catch it"), "agárralo ahora y agarrarla después")
        self.assertEqual(F("cogiendo fuerza; los cogí", "catching"), "agarrando fuerza; los agarré")
        self.assertEqual(F("COGER", "catch"), "AGARRAR")
        for ok in ("recoger un bolígrafo", "escoger", "acoger a los recién llegados", "encoger", "un cojín", "cogollo"):
            self.assertEqual(F(ok, "catch"), ok)
        self.assertEqual(F("una excusa coja", "a lame excuse"), "una excusa coja")   # adjective "lame"
        self.assertEqual(T.postprocess("Catch it!", "¡Cógelo!", "es"), "¡Agárralo!")

    # 3. ¿…? and ¡…! per sentence
    def test_spanish_marks_per_sentence(self):
        M = T.spanish_marks
        self.assertEqual(M("Para unirse use la contraseña 238047 Miércoles no es un buen momento?"),
                         "Para unirse use la contraseña 238047 ¿Miércoles no es un buen momento?")
        self.assertEqual(M("Bienvenidos. Cómo estás? Bien."), "Bienvenidos. ¿Cómo estás? Bien.")
        self.assertEqual(M("¿Cuáles son las herramientas que usas."), "¿Cuáles son las herramientas que usas?")
        self.assertEqual(M("Si no puedes venir, por qué no escuchas el pódcast?"),
                         "Si no puedes venir, ¿por qué no escuchas el pódcast?")
        self.assertEqual(M("20% de descuento!"), "¡20% de descuento!")
        self.assertEqual(M("¡Hola! ¿Qué tal?"), "¡Hola! ¿Qué tal?")
        self.assertEqual(M("Visita https://x.org/?a=1 hoy."), "Visita https://x.org/?a=1 hoy.")

    def test_runon_question_is_split_in_the_source(self):
        s = T.split_sentences("To join live, use Zoom code 871 2036 8287 with password 238047 "
                              "Wednesday's not a good time? Catch the meeting on our podcast.")
        self.assertEqual([x for x, _ in s], ["To join live, use Zoom code 871 2036 8287 with password 238047",
                                             "Wednesday's not a good time?", "Catch the meeting on our podcast."])
        self.assertEqual(len(T.split_sentences("Did you attend the 2026 Spring Assembly in Tyler?")), 1)
        self.assertEqual("".join(p for _, p in T.units("Use 238047 Wednesday's not a good time? Yes.")),
                         "Use 238047 Wednesday's not a good time? Yes.")

    # 4./5. names, Traditions, anniversaries, percentages, sizes
    def test_names_with_an_initial_are_protected(self):
        self.assertIn("Ginger S.", self.slots("Photo Credit: Ginger S."))
        self.assertIn("Victor E.", self.slots("Victor E. is back"))
        self.assertIn("Laura R.", self.slots("De Laura R., en Milwaukee", "es", "en"))
        self.assertNotIn("De Laura R.", self.slots("De Laura R., en Milwaukee", "es", "en"))
        self.assertEqual(self.slots("Read A.A. Grapevine"), [])
        self.assertEqual(self.slots("Study Tradition X. today"), [])
        self.assertEqual(self.slots("Victor E. is back", names=False), [])
        self.assertTrue(T._lost_names("Photo: Ginger S.", "Foto: jengibre S."))
        self.assertFalse(T._lost_names("Photo: Ginger S.", "Foto: Ginger S."))

    def test_traditions_areas_anniversaries_percentages(self):
        self.assertIn("Décima Tradición", self.slots("Tradition Ten"))
        self.assertIn("Décima Tradición", self.slots("the Tenth Tradition"))
        self.assertIn("Primera Tradición", self.slots("Tradition One says"))
        self.assertIn("Asamblea del Área 51", self.slots("Straight from the Area 51 Assembly"))
        self.assertIn("Área 51", self.slots("Secretary for Area 51"))
        self.assertEqual(self.slots("October 20% off"), [])                   # not "20 de octubre% …"
        self.assertIn("20 de octubre", self.slots("See you October 20 in Tyler"))
        self.assertIn("30th", self.slots("30 Aniversario de La Viña", "es", "en"))
        self.assertIn("8.5 x 11", self.slots("Print the 8.5 x 11 poster"))
        self.assertEqual(T.postprocess("30 Aniversario de La Viña", "30th Anniversary of La Viña", "en"),
                         "30th Anniversary of La Viña")                          # never "30Th"
        self.assertEqual(T.postprocess("It is about “Loneliness.”", "Es sobre “Soledad”", "es"), "Es sobre “Soledad”.")
        self.assertEqual(T.postprocess("Es sobre “Soledad.”", "It is about “Loneliness”", "en"), "It is about “Loneliness.”")
        self.assertEqual(T._gender_number("lemas"), ("m", "p"))
        self.assertEqual(T._gender_number("mano"), ("f", "s"))
        self.assertEqual(T._indefinite_en("unique Fellowship"), "a")
        self.assertEqual(T._indefinite_en("hour"), "an")

    # 6. casing
    def test_spanish_sentence_case(self):
        S = T.sentence_case_es
        self.assertEqual(S("Riendo Nuestro camino a la cárcel", "Laughing Our Way to Jail"), "Riendo nuestro camino a la cárcel")
        self.assertEqual(S("Tercer Aniversario Especial", "Third Anniversary Special"), "Tercer aniversario especial")
        self.assertEqual(S("Un viaje a Vancouver con Marissa", "A Trip to Vancouver with Marissa"),
                         "Un viaje a Vancouver con Marissa")
        self.assertEqual(S("El Dios de Nuestra XQ1", "The God of Our XQ1"), "El Dios de nuestra XQ1")
        self.assertEqual(S("Viaje a Nueva York", "Trip to New York"), "Viaje a Nueva York")
        hint = {"Dimensión": "common", "Yukón": None}.get
        self.assertEqual(S("La cuarta Dimensión", "The Fourth Dimension", hint), "La cuarta dimensión")
        self.assertEqual(S("De Yukón a Texas", "From Yukon to Texas", hint), "De Yukón a Texas")

    def test_english_title_case(self):
        C = T.title_case_en
        self.assertEqual(C("The emptiness behind the party"), "The Emptiness Behind the Party")
        self.assertEqual(C("Holidays in sobriety (choose one)"), "Holidays in Sobriety (Choose One)")
        self.assertEqual(C("A unique Fellowship"), "A Unique Fellowship")
        self.assertEqual(C("Poster of the app (8.5 x 11)"), "Poster of the App (8.5 x 11)")
        self.assertEqual(C("How to buy and/or exchange a self-help book"), "How to Buy and/or Exchange a Self-Help Book")
        self.assertEqual(C("30th anniversary of La Viña"), "30th Anniversary of La Viña")
        long = "This is a sentence. And another one"
        self.assertEqual(C(long), long)                                       # not a title: unchanged

    def test_conjunction_between_names(self):
        self.assertEqual(T._translate_conjunctions("XQ1 - XQ2 y XQ3", "es", "en"), "XQ1 - XQ2 and XQ3")
        self.assertEqual(T._translate_conjunctions("XQ1 AND XQ2", "en", "es"), "XQ1 Y XQ2")

    def test_post_edits(self):
        self.assertEqual(T.post_edit_es("durante las vacaciones", "during the holidays"), "durante las fiestas")
        self.assertEqual(T.post_edit_es("vacaciones sobrias", "sober vacations"), "vacaciones sobrias")
        self.assertEqual(T.post_edit_es("De el Foro y a el grupo", ""), "Del Foro y al grupo")
        self.assertEqual(T.post_edit_es("de El Paso", ""), "de El Paso")


class RealGlossary(unittest.TestCase):
    """The committee's glossary.yml / overrides.yml: only their STRUCTURE is checked here. The chair edits
    the wording on github.com, and a better translation must never turn a test (and with it every
    Dependabot pull request) red. How terms are applied is tested with the small glossary below."""

    def load(self, name):
        import yaml
        with open(ROOT / "data" / "translations" / name, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def test_glossary_is_well_formed(self):
        data = self.load("glossary.yml")
        self.assertIsInstance(data, dict)
        keep, terms = data.get("keep") or [], data.get("terms") or []
        self.assertTrue(keep and terms)
        for k in keep:
            self.assertTrue(isinstance(k, str) and k.strip(), f"keep: {k!r}")
        for t in terms:
            self.assertIsInstance(t, dict, t)
            for lang in ("en", "es"):
                self.assertTrue(isinstance(t.get(lang), str) and t[lang].strip(), f"term without {lang}: {t}")
            self.assertIn(t.get("only"), (None, "en", "es"), t)
            self.assertIn(t.get("exact", False), (True, False), t)
            self.assertLessEqual(set(t), {"en", "es", "only", "exact"}, t)
        self.assertTrue(T.Glossary.load().entries("en", "es"))

    def test_overrides_are_well_formed(self):
        data = self.load("overrides.yml")
        self.assertIsInstance(data, dict)
        seen: dict[str, dict] = {}
        for k, v in data.items():
            self.assertTrue(isinstance(k, str) and k.strip(), k)
            self.assertIsInstance(v, dict, k)
            self.assertTrue(v and set(v) <= {"en", "es"}, k)
            for lang, text in v.items():
                self.assertTrue(isinstance(text, str) and text.strip(), f"{k!r} → {lang}")
            folded = T.fold(T._norm_key(k)).lower()
            self.assertEqual(seen.setdefault(folded, v), v, f"two different fixes for {k!r}")
        self.assertEqual(len(T.Overrides(data).exact), len({T._norm_key(k) for k in data}), "an unusable entry")

    def test_the_titles_the_machine_garbled_have_spanish_of_their_own(self):
        """(round 50, audit content-4) The machine's Spanish of these left English words in or read as nonsense
        ("A través de los ojos de alguien else", "Dios disparó - hacer mi doble", "Mantenerse conectado abajo",
        "¡ON THE UP Y UP!", "Creciendo Sober", "Flexione su hueso gracioso", "De las raíces de la hierba"): each
        has a hand-written Spanish line — whatever its words, none of the English the machine left (a better wording
        never fails this)."""
        ov = T.Overrides(self.load("overrides.yml"))
        caption_end = ("Flex your funny bone If a great caption springs to mind when you look at our following cartoon "
                       "pictures. www.aagrapevine.org/submit-caption")
        for en in ("Through Someone Else’s Eyes", "Through Someone Else's Eyes", "God Shot—Make Mine a Double",
                   "Meeting Makers Make it", "Staying Connected Down Under", "ON THE UP AND UP!", "Growing up Sober",
                   "From the Grass Roots",
                   "Beat the price increase. Free shipping in December.", "Beat the Price + Free Shipping on all products!",
                   "While heading home from a meeting on a snowy Christmas Eve, a mom is gifted an unexpected burst of "
                   "gratitude", caption_end):
            with self.subTest(en=en):
                es = ov.get(en, "es")
                self.assertTrue(es and es.strip())
                words = re.sub(r"\S+\.org\S*", "", es)              # (an address stays as written)
                self.assertNotRegex(words, r"(?i)\b(?:else|the|up|and|my|sober|beat|flex|your|bone|caption|shot)\b")
                self.assertNotIn("hierba", es)                     # ("De las raíces de la hierba": roots of the grass)
        # (the caption's last sentence is what the sync cuts each month's post into: translate.units)
        caption = "At Wit's End of December 2026 “Hello? … I was wrong!” —A. B., Somewhere. " + caption_end
        self.assertEqual([u for ok, u in T.units(caption) if ok][-1], caption_end)


class GlossaryRules(unittest.TestCase):
    """How glossary terms and overrides are applied (a small glossary written here)."""

    @classmethod
    def setUpClass(cls):
        cls.g = T.Glossary({
            "keep": ["Grapevine", "La Viña", "AA"],
            "terms": [
                {"en": "Publisher", "es": "editor", "only": "es"},
                {"en": "Grapevine Publisher", "es": "editor de Grapevine", "only": "es"},
                {"en": "American Sign Language (ASL)", "es": "Lengua de señas americana (ASL)"},
                {"en": "American Sign Language", "es": "Lengua de señas americana (ASL)", "only": "es"},
                {"en": "Sober Holidays", "es": "fiestas sobrias", "only": "es"},
                {"en": "Carry the Message Project", "es": "Proyecto Lleva el Mensaje"},
                {"en": "Carry the Message Project", "es": "Proyecto Lleve el Mensaje", "only": "en"},
                {"en": "reach out", "es": "tender la mano", "only": "en"},
                {"en": "by reaching out", "es": "al tender la mano", "only": "en"},
                {"en": "We're not a glum lot", "es": "No somos un grupo sombrío", "only": "es"},
            ]})
        cls.o = T.Overrides({"Tocaron Fondo": {"en": "Hitting Bottom"}, "Coming in": {"es": "Llegando a AA"},
                             "Cómo rezo": {"en": "How I Pray"}})

    def slots(self, text, src="en", tgt="es"):
        return T.Protector(self.g).mask(text, src, tgt).slots

    def test_longest_phrase_direction_and_accents(self):
        self.assertIn("editor de Grapevine", self.slots("New Grapevine Publisher"))     # longest phrase wins
        self.assertIn("editor", self.slots("Letter from our Publisher"))
        self.assertNotIn("editor", " ".join(self.slots("the publisher", "es", "en")))  # `only: es`
        self.assertIn("fiestas sobrias", self.slots("Sober Holidays!"))                  # any capitalization
        self.assertIn("No somos un grupo sombrío", self.slots("We’re not a glum lot."))  # ’ matches '
        self.assertEqual(self.slots("American Sign Language (ASL)").count("Lengua de señas americana (ASL)"), 1)
        self.assertIn("Carry the Message Project", self.slots("PROYECTO LLEVE EL MENSAJE", "es", "en"))
        self.assertIn("by reaching out", self.slots("Porque al tender la mano", "es", "en"))
        self.assertIn("La Viña", self.slots("Lea La Vina", "es", "en"))                   # accent-insensitive

    def test_overrides(self):
        self.assertEqual(self.o.get("Tocaron Fondo", "en"), "Hitting Bottom")
        self.assertEqual(self.o.get("Coming in", "es"), "Llegando a AA")
        self.assertEqual(self.o.get("Como rezo", "en"), "How I Pray")                     # accent-insensitive
        self.assertIsNone(self.o.get("Coming in", "en"))

    def test_whole_title_override_wins_over_the_dash_split(self):
        # a short title is cut at " — " before translation; an override for the WHOLE title (with or
        # without a "[Season …]" tail) must still win, and the tail is still translated on its own
        with tempfile.TemporaryDirectory() as d:
            ov = Path(d) / "o.yml"
            ov.write_text('"Widening the Doorway — The Plain Language Big Book": { es: "Ampliar la puerta" }\n'
                          '"(English)": { es: "(inglés)" }\n', encoding="utf-8")
            tr = T.Translator(cache=False, use_model=False, glossary_path=Path(d) / "none.yml", overrides_path=ov)
            title = "Widening the Doorway — The Plain Language Big Book"
            for text in (title, title + " [Season 10, Episode 20]"):
                plan = tr._units(T.fix_season_episode(text, "en"), "es")
                self.assertEqual("".join(p for _, p in plan), T.fix_season_episode(text, "en"))
                self.assertIn((True, title), plan)
            # (no model here: _translate_new is what translate() calls for a text not in the cache)
            self.assertEqual(tr._translate_new([title + " (English)"], "en", "es"), ["Ampliar la puerta (inglés)"])
            self.assertEqual(tr._units("New Publisher (English)", "es")[-1], (True, "(English)"))
            # without an override the title is still cut at the dash
            self.assertEqual([p for f, p in tr._units("Eloy E. - De la oscuridad", "en") if f], ["De la oscuridad"])

    def test_override_fixes_a_cached_longer_text(self):
        # An override for a title must also fix the cached translation of a text that contains it
        # ("Bottle to Throttle [Season 5, Episode 8]"): the cache entry is dropped so it is redone.
        with tempfile.TemporaryDirectory() as d:
            c = T.TranslationCache(Path(d) / "c.json")
            c.put("en", "es", "Bottle to Throttle [Season 5, Episode 8]", "Botella para hervidor [Temporada 5, Episodio 8]")
            c.put("en", "es", "Something else", "Otra cosa")
            c.put("es", "en", "Bottle to Throttle", "unchanged direction")
            self.assertEqual(c.sync_overrides(T.Overrides({"Bottle to Throttle": {"es": "De la botella al volante"}})), 1)
            self.assertIsNone(c.get("en", "es", "Bottle to Throttle [Season 5, Episode 8]"))
            self.assertEqual(c.get("en", "es", "Something else"), "Otra cosa")
            self.assertEqual(c.get("es", "en", "Bottle to Throttle"), "unchanged direction")
            c.put("en", "es", "Bottle to Throttle [Season 5, Episode 8]", "De la botella al volante [Temporada 5, Episodio 8]")
            # unchanged overrides next time → nothing is redone
            self.assertEqual(c.sync_overrides(T.Overrides({"Bottle to Throttle": {"es": "De la botella al volante"}})), 0)
            self.assertIsNotNone(c.get("en", "es", "Bottle to Throttle [Season 5, Episode 8]"))


# A small glossary for the end-to-end tests, so they do not depend on the chair's wording.
E2E_GLOSSARY = """
keep: [AA Grapevine, A.A. Grapevine, Grapevine, La Viña, Dear Grapevine, Grapevine Weekly Open AA Meeting,
       Grapevine Weekly Open, AA Grapevine Podcast, AA, A.A., NETA 65, GVR, RLV, Zoom, YouTube]
terms:
  - { en: "Big Book", es: "Libro Grande" }
  - { en: "home group", es: "grupo base" }
  - { en: "sponsor", es: "padrino" }
  - { en: "sponsor", es: "madrina", only: en }
  - { en: "Twelve Steps", es: "Doce Pasos" }
  - { en: "DCM", es: "MCD" }
  - { en: "Season", es: "Temporada", exact: true }
  - { en: "Episode", es: "Episodio", exact: true }
  - { en: "Noon Eastern", es: "mediodía (hora del Este)", only: es }
"""


@unittest.skipUnless(MODELS, "translation models not installed")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls.tmp.name)
        (tmp / "glossary.yml").write_text(E2E_GLOSSARY, encoding="utf-8")
        (tmp / "overrides.yml").write_text("{}\n", encoding="utf-8")
        cls.tr = T.Translator(cache_path=tmp / "c.json", glossary_path=tmp / "glossary.yml",
                              overrides_path=tmp / "overrides.yml", download=False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def es(self, text):
        return self.tr.translate([text], "en", "es")[0][0]

    def en(self, text):
        return self.tr.translate([text], "es", "en")[0][0]

    def test_brands_kept(self):
        self.assertEqual(self.es("Dear Grapevine"), "Dear Grapevine")
        self.assertIn("La Viña", self.es("Read La Viña every month."))

    def test_no_dropped_sentence(self):
        out = self.es("Join us at the Spring Assembly. Volunteers welcome!")
        self.assertIn("Asamblea", out)
        self.assertIn("voluntarios", out.lower())

    def test_season_episode(self):
        self.assertTrue(self.es("Gated Communities [Season 11, Episode 12]").endswith("[Temporada 11, Episodio 12]"))
        out = self.es("The Junkyard [Season 5. Episode 10] - AA Grapevine Podcast")
        self.assertIn("[Temporada 5, Episodio 10] - AA Grapevine Podcast", out)
        self.assertTrue(self.en("Algo [Temporada 2, Episodio 4]").endswith("[Season 2, Episode 4]"))

    def test_brands_everywhere(self):
        out = self.es("Read Dear Grapevine in AA Grapevine and La Viña; ask your GVR or RLV at NETA 65 "
                      "about the Grapevine Weekly Open AA Meeting.")
        for w in ("Dear Grapevine", "AA Grapevine", "La Viña", "GVR", "RLV", "NETA 65", "Grapevine Weekly Open"):
            self.assertIn(w, out)

    def test_ampersand_and_issue_month(self):
        self.assertEqual(self.es("Love, Coffee & Hot Donuts").count("&"), 0)     # no "&quot;" leak
        self.assertIn("número de junio de 2026", self.es("Her story appears in the June 2026 issue of Grapevine."))

    def test_numbers_never_change(self):
        for text in ("GV ORDER FORM GIFT v52424", "Grapevine Weekly Open AA Meeting, July 22, 2026 [Season 2, Episode 4]",
                     "Join us on March 14, 2027 at 9 AM for the Spring Assembly."):
            self.assertIsNone(T.output_problem(text, self.es(text)), text)

    def test_glossary_terms(self):
        out = self.es("Ask your DCM how to become a GVR, and bring the Big Book to your home group.")
        for w in ("MCD", "GVR", "Libro Grande", "grupo base"):
            self.assertIn(w, out)
        self.assertIn("sponsor", self.en("Mi madrina me enseñó los Doce Pasos.").lower())

    def test_urls_emails_emoji_intact(self):
        out = self.es("🍇 Write to grapevine@neta65.org or visit https://www.aagrapevine.org/gvr-resources today!")
        for w in ("🍇", "grapevine@neta65.org", "https://www.aagrapevine.org/gvr-resources"):
            self.assertIn(w, out)

    def test_markdown_structure(self):
        md = "## Welcome!\n\n- Read the [Grapevine](https://www.aagrapevine.org) every **month**.\n\n```\ncode\n```"
        out, machine = self.tr.translate_markdown(md, "en", "es")
        self.assertTrue(machine)
        self.assertTrue(out.startswith("## "))
        self.assertIn("](https://www.aagrapevine.org)", out)
        self.assertIn("\n```\ncode\n```", out)
        self.assertEqual(out.count("**"), 2)

    def test_passthrough(self):
        self.assertEqual(self.tr.translate(["https://x.org", "2026", ""], "en", "es"),
                         [("https://x.org", False), ("2026", False), ("", False)])

    def test_single_word_translated(self):
        self.assertEqual(self.es("Loneliness"), "Soledad")                   # was left in English
        out = self.es("October’s special section is about “Loneliness.” AA members share touching stories.")
        self.assertIn("Soledad", out)
        self.assertNotIn("Lonabilidad", out)
        self.assertEqual(self.es("Gripevine"), "Gripevine")                  # a pun, not "Gripe" (flu)

    def test_no_coger_and_marks_per_sentence(self):
        out = self.es("To join the meeting live on Wednesdays at Noon Eastern, use Zoom code 871 2036 8287 with "
                      "password 238047 Wednesday's not a good time? Catch the meeting on our new podcast and on YouTube.")
        self.assertNotRegex(out, r"(?i)\bc[oó][gj]")
        self.assertFalse(out.startswith("¿"))
        self.assertRegex(out, r"238047 ¿[^?]+\?")
        self.assertRegex(out, r"No te pierdas|Escucha")
        self.assertNotRegex(self.es("He caught the bus."), r"(?i)\bc[oó][gj]")

    def test_names_traditions_titles(self):
        self.assertEqual(self.es("Tradition Ten"), "Décima Tradición")
        self.assertIn("Ginger S.", self.es("He received so much more. Photo Credit: Ginger S."))
        self.assertTrue(self.es("Victor E. is back").startswith("Victor E. "))
        self.assertEqual(self.es("Third Anniversary Special"), "Tercer aniversario especial")
        self.assertEqual(self.en("30 Aniversario de La Viña"), "30th Anniversary of La Viña")
        self.assertEqual(self.es("October 20% off"), "Octubre 20% de descuento")

    def test_place_names_keep_their_capital(self):
        out = self.es("Fall Assembly in Tyler")
        self.assertIn("Tyler", out)                                      # was "Montaje de caída en tirador"
        self.assertNotIn("tirador", out.lower())
        self.assertIn("Dallas, Texas", self.en("Nos reunimos en DALLAS, TEXAS cada semana."))   # not "dallas, texas"
        self.assertIn("Reunión", self.es("Monday Night Meeting"))        # (not "Lunes por la noche": no meeting)

    def test_times_and_date_ranges(self):
        out = self.es("The meeting starts at 7 PM.")
        self.assertTrue(out.endswith(" 7 p. m."), out)                    # not "7 p. m.."
        before = self.tr.stats["fallbacks"]
        self.assertIn("7 p. m.-9 p. m.", self.es("Meeting 7pm-9pm every Friday."))
        self.assertEqual(self.tr.stats["fallbacks"], before)             # the time range kept its protection
        self.assertEqual(self.es("October 16–18, 2026"), "16–18 de octubre de 2026")
        self.assertIn("3–6 de julio de 2025", self.es("The convention is July 3-6, 2025 in Vancouver."))
        self.assertIn("15 de noviembre.", self.es("Deadline: Nov. 15. Submit your story!"))
        self.assertEqual(self.es("July 22, 2026"), "22 de julio de 2026")


class CommitteeContent(unittest.TestCase):
    def test_front_matter(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "2027-01-10-welcome.md"
            p.write_text("---\ntitle: Welcome!\nexpires: 2027-03-31\npinned: yes\n---\nHello **all** "
                         "[link](https://x.org).\n", encoding="utf-8")
            it = parse_announcement(p)
            self.assertEqual((it["id"], it["date"], it["extra"]["expires"], it["extra"]["pinned"]),
                             ("ann:2027-01-10-welcome", "2027-01-10", "2027-03-31", True))
            self.assertEqual(it["summary"], "Hello all link.")
            bad = Path(d) / "bad.md"
            bad.write_text('---\ntitle: "unclosed\n---\nx', encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_announcement(bad)

    def test_event_times(self):
        from zoneinfo import ZoneInfo
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "booth.md"
            p.write_text("---\ntitle: Booth\nstart: 2027-09-18 09:00\nlocation: Tyler, TX\n---\n", encoding="utf-8")
            it = parse_event(p, ZoneInfo("America/Chicago"))
            self.assertEqual(it["extra"]["start"], "2027-09-18T14:00:00Z")
            self.assertEqual((it["extra"]["city"], it["extra"]["state"]), ("Tyler", "TX"))

    def test_markdown_to_text(self):
        self.assertEqual(markdown_to_text("## Hi\n- **Bold** [x](http://a) `c`"), "Hi. Bold x c")


class BuildRules(unittest.TestCase):
    """build_data.py rules that need no network and no models."""

    @classmethod
    def setUpClass(cls):
        from scripts.sync import build_data as B
        cls.B = B

    def test_issue_labels(self):
        L = self.B.issue_label
        self.assertEqual(L("gv", "2026-10", "October 2026"), {"en": "October 2026", "es": "Octubre 2026"})
        self.assertEqual(L("lv", "2026-09", "Septiembre / Octubre 2026"),
                         {"en": "September / October 2026", "es": "Septiembre / Octubre 2026"})
        self.assertEqual(L("lv", "2026-11", None)["en"], "November / December 2026")
        self.assertIsNone(L("gv", "2026-13", None))

    def test_weekly_open_labels(self):
        it = {"kind": "meeting", "extra": {"weekday": "wednesday", "start_local": "12:00",
                                           "timezone": "America/New_York", "next_start": "2026-09-30T16:00:00Z",
                                           "zoom_id": "871 2036 8287", "passcode": "238047"}}
        lab = self.B.weekly_open_labels(it)
        self.assertEqual(lab["when"], {"en": "Wednesdays at 11:00 AM Central",
                                       "es": "Los miércoles a las 11:00 a. m. (hora del Centro)"})
        self.assertEqual(lab["time"]["en"], "Noon Eastern")
        self.assertIn("871 2036 8287", lab["sentence"]["es"])
        self.assertEqual(self.B.weekly_open_labels({"kind": "meeting", "extra": {}}), {})

    def test_hashtag_wall_and_last_seen(self):
        it = self.B.prep({"id": "x", "title": "T [Seaon 1, Episode 2]", "lang": "en", "last_seen": "2026-01-01",
                          "summary": "Great talk. #aa #sober #podcast #twelvesteps…"})
        self.assertEqual(it["summary"], "Great talk.")
        self.assertNotIn("last_seen", it)
        self.assertEqual(it["title"], "T [Season 1, Episode 2]")

    def test_never_new_and_closed_forms(self):
        ctx = self.B.Ctx(offline=True)
        now = ctx.now.strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertFalse(ctx.is_new({"kind": "topic", "date": now, "first_seen": now}, "editorial"))
        self.assertFalse(ctx.is_new({"kind": "meeting", "date": now, "first_seen": now}, "weekly_open"))
        self.assertTrue(ctx.is_new({"kind": "video", "date": now, "first_seen": now}, "youtube"))
        self.assertTrue(self.B.closed_form({"kind": "form", "extra": {"form_closed": True}}))
        self.assertFalse(self.B.closed_form({"kind": "form", "extra": {"form_closed": False}}))

    def test_photo_group_links_to_its_album(self):
        B = self.B
        self.assertEqual(B.album_slug("Panel 76 / Assembly Photos"), "panel-76-assembly-photos")
        self.assertEqual(B.album_slug("Asamblea de Área — Fotos"), "asamblea-de-area-fotos")
        self.assertIsNone(B.album_slug(""))                  # no album → the page has no such anchor
        self.assertIsNone(B.album_slug("Albums"))            # an id the page already uses
        ctx = B.Ctx(offline=True)
        found = ctx.now.strftime("%Y-%m-%dT%H:%M:%SZ")
        photos = [{"id": f"drive:p{i}", "source": "drive", "kind": "photo", "title": f"p{i}", "date": None,
                   "first_seen": found, "image": None, "extra": {"album": "Fall Assembly 2026"}} for i in range(3)]
        groups = [it for _, it in B.plan_whatsnew(ctx, {"drive": photos}) if it.get("extra", {}).get("is_group")]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["url"], "/photos/#fall-assembly-2026")
        self.assertEqual(groups[0]["extra"]["album_slug"], "fall-assembly-2026")
        # images in the "flyers" folder are Portfolio files, not an album: listed one by one, never grouped
        flyers = [{"id": f"drive:f{i}", "source": "drive", "kind": "photo", "title": f"f{i}", "date": None,
                   "first_seen": found, "image": None, "category": "flyers",
                   "extra": {"album": None, "path": ["flyers"]}} for i in range(2)]
        plan = [it for _, it in B.plan_whatsnew(ctx, {"drive": flyers})]
        self.assertEqual(sorted(it["id"] for it in plan), ["drive:f0", "drive:f1"])

    def test_magazine_covers_are_one_whats_new_entry_per_magazine_and_day(self):
        """The magazine covers (drive.py extra.cover) are never grouped per album in What's New: the covers of one
        magazine the site first had on one day (Central) are ONE entry — "131 Grapevine covers added" / "Se
        agregaron 131 portadas de Grapevine"; one cover names its issue —, linking to that magazine's covers on
        /photos/, with the newest issue's cover as its picture, written by rule in both languages (nothing to
        translate). The owner's first upload (every year folder at once) is exactly 2 entries; the first harvest
        none."""
        from datetime import timedelta
        from scripts.sync import drive as D
        B = self.B
        ctx = B.Ctx(offline=True)
        ctx.births["drive"] = ctx.now_ts - 60 * 86400              # the Drive source's first harvest: 2 months ago
        stamp = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")       # noqa: E731
        now, before = stamp(ctx.now), stamp(ctx.now - timedelta(days=3))

        def cov(folder: str, name: str, first_seen: str) -> dict:
            c, _ = D.cover_of("photos", "photo", ["photos", folder, name[name.index("_") + 1:][:4]], name)
            fid = name.split(".")[0]
            return {"id": f"drive:{fid}", "source": "drive", "kind": "photo", "title": D.cover_title(c, "en"), "lang": "en",
                    "date": f"{c['key']}-01", "first_seen": first_seen, "image": f"https://lh3.googleusercontent.com/d/{fid}=w600",
                    "category": "photos", "extra": {"album": D.cover_album(c, "en"), "cover": c,
                                                    "thumb_url": f"https://lh3.googleusercontent.com/d/{fid}=w600"}}
        gv = [cov("AAGrapevine_covers", f"GV_{y}-{m:02d}_x.jpg", now) for y in (2015, 2019, 2026) for m in (7, 10, 11)]
        lv = [cov("AALavina_covers", f"LaVina_{y}-{n:02d}_x.jpg", now) for y in (2016, 2026) for n in (5, 6)]
        later = [cov("AAGrapevine_covers", "GV_2026-09_September.jpg", before)]
        album = [{"id": f"drive:p{i}", "source": "drive", "kind": "photo", "title": f"p{i}", "date": None, "first_seen": now,
                  "image": None, "category": "photos", "extra": {"album": "Fall Assembly 2026"}} for i in range(2)]
        plan = [it for _, it in B.plan_whatsnew(ctx, {"drive": gv + lv + later + album})]
        day = lambda s: B.datetime.fromtimestamp(B.ts(s), ctx.tz).date().isoformat()   # noqa: E731
        entries = {it["id"]: it for it in plan if (it.get("extra") or {}).get("covers")}
        self.assertEqual(sorted(entries), sorted([f"drive:covers:gv:{day(now)}", f"drive:covers:lv:{day(now)}",
                                                  f"drive:covers:gv:{day(before)}"]))
        self.assertFalse([it for it in plan if (it.get("extra") or {}).get("cover")], "no cover is listed on its own")
        self.assertEqual(len([it for it in plan if (it.get("extra") or {}).get("is_group")]), 1)   # the album as before
        g = entries[f"drive:covers:gv:{day(now)}"]
        self.assertEqual(g["i18n"]["title"], {"en": "9 Grapevine covers added", "es": "Se agregaron 9 portadas de Grapevine"})
        self.assertEqual((g["title"], g["lang"], g["url"], g["machine"], g["is_new"], g["kind"], g["source"]),
                         ("9 Grapevine covers added", "en", "/photos/?mag=gv#covers", [], True, "photo", "drive"))
        self.assertEqual(g["image"], "https://lh3.googleusercontent.com/d/GV_2026-11_x=w600")     # the newest issue
        self.assertEqual((g["extra"]["count"], g["extra"]["cover_key"], g["extra"]["cover_ids"][0]), (9, "2026-11", "drive:GV_2026-11_x"))
        self.assertEqual(g["date"], day(now))
        v = entries[f"drive:covers:lv:{day(now)}"]
        self.assertEqual((v["i18n"]["title"], v["lang"], v["url"]),
                         ({"en": "4 La Viña covers added", "es": "Se agregaron 4 portadas de La Viña"}, "es", "/photos/?mag=lv#covers"))
        one = entries[f"drive:covers:gv:{day(before)}"]
        self.assertEqual(one["i18n"]["title"], {"en": "1 Grapevine cover added (September 2026)",
                                                "es": "Se agregó 1 portada de Grapevine (Septiembre 2026)"})
        lone_lv = B.cover_news("lv", "2026-11-13", [lv[-1]])
        self.assertEqual(lone_lv["i18n"]["title"], {"en": "1 La Viña cover added (November–December 2026)",
                                                    "es": "Se agregó 1 portada de La Viña (Noviembre–Diciembre 2026)"})
        # nothing of these entries is asked of the translator (no "_album"), nothing is private
        self.assertFalse([k for e in entries.values() for k in e if k.startswith("_")])
        # the owner's first upload, all on one day: 2 entries; on the source's first harvest: none
        self.assertEqual(len([it for _, it in B.plan_whatsnew(ctx, {"drive": gv + lv})]), 2)
        ctx.births["drive"] = ctx.now_ts - 3600
        self.assertEqual([it for _, it in B.plan_whatsnew(ctx, {"drive": gv + lv})], [])

    def test_spanish_titles_get_english_title_case(self):
        pair = {"en": "The emptiness behind the party", "es": "El vacío detrás de la fiesta"}
        self.assertEqual(self.B.en_title_case(dict(pair), "es")["en"], "The Emptiness Behind the Party")
        self.assertEqual(self.B.en_title_case(dict(pair), "en")["en"], pair["en"])     # English originals untouched

    def test_first_harvest_is_not_news(self):
        ctx = self.B.Ctx(offline=True)
        ctx.births["pdfs"] = ctx.births["youtube"] = ctx.now_ts - 86400        # first harvest yesterday
        found = (ctx.now.replace(microsecond=0)).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = {"kind": "video", "date": "2019-05-01", "first_seen": found}
        undated = {"kind": "video", "date": None, "first_seen": found}
        self.assertFalse(ctx.is_new(old, "youtube"))
        self.assertFalse(ctx.is_new(undated, "youtube"))             # found in the first harvest
        self.assertIsNone(ctx.effective_ts({"kind": "pdf", "date": None, "first_seen": found}, "pdfs"))
        ctx.births["youtube"] = ctx.now_ts - 10 * 86400              # a week after the first harvest
        self.assertTrue(ctx.is_new(undated, "youtube"))


class RunAllFlags(unittest.TestCase):
    def test_help_has_workflow_flags(self):
        import contextlib
        import io
        from scripts.sync import run_all
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
            run_all.main(["--help"])
        self.assertIn("--crawl-minutes", buf.getvalue())
        self.assertIn("--quick", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
