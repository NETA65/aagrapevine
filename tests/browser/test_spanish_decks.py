"""La Viña's Spanish presentations in the player, on the built site, in a real browser (tests/browser/__init__.py says
how to run these; they share test_site_in_browser.py's site server and browser):

  * SpanishDeckPlayer — taller-de-escritura opened on the English page and on /es/: every slide marked lang="es"; the
                        player's own words on the slides in Spanish ("Datos al …" on the title slide, "Parte 1 · …"
                        over a part's slides, the live list's head or its "consulta …" line); the notes marked
                        lang="es", with the TIEMPO line; "(in Spanish)" after the deck's name on the English page and
                        no language note on /es/. The English writing workshop on /es/ still says "(en inglés)".
                        No script error.
                        The slide of this month's issues: La Viña first in the Spanish chairing workshop
                        (taller-de-coordinacion), Grapevine first in the English one (chairing-workshop).
"""
from __future__ import annotations

import json
import unittest

from .test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401 (its site server)

DECK = "taller-de-escritura"
# the visible language notes after the deck's name (top bar and control bar): their data-gvp-in and words
NOTES = """() => [...document.querySelectorAll('[data-gvp-in]')].filter((n) => n.getClientRects().length > 0 && !n.closest('[hidden]'))
  .map((n) => n.getAttribute('data-gvp-in') + ':' + n.textContent.trim())"""
STAGE = "() => { const s = document.querySelector('[data-gvp-stage] section.gvp-slide'); return s ? { lang: s.getAttribute('lang'), id: s.getAttribute('data-slide'), text: s.innerText } : null; }"


def number(deck: str, slide: str) -> int:
    """A slide's number in the deck's default version, from the built deck file (a slide added before it, like the
    round-39 video, moves it on)."""
    d = json.loads((S["site"] / "orientation" / "presentations" / f"{deck}.json").read_text(encoding="utf-8"))
    return next(s["n_default"] for s in d["slides"] if s["id"] == slide)


class SpanishDeckPlayer(unittest.TestCase):
    def open(self, ctx, lang: str, deck: str, slide: int, errors: list):
        page = open_page(ctx, ("es/" if lang == "es" else "") + f"orientation/?present={deck}#slide-{slide}", errors)
        page.locator("[data-gvp-stage] section.gvp-slide").first.wait_for(state="visible", timeout=30_000)
        return page

    def test_a_spanish_deck_on_both_pages(self):
        for lang in ("en", "es"):
            errors: list[str] = []
            ctx = new_context(1280, 900, lang=lang)
            try:
                with self.subTest(lang=lang, slide="title"):
                    page = self.open(ctx, lang, DECK, 1, errors)
                    s = page.evaluate(STAGE)
                    self.assertEqual((s["id"], s["lang"]), ("title", "es"))
                    self.assertRegex(page.locator(".gvp-s-asof").first.inner_text(), r"^Datos al \d{1,2} de [a-z]+ de \d{4}$")
                    # "(in Spanish)" on the English page; nothing on /es/ (the deck is in the page's language)
                    notes = page.evaluate(NOTES)
                    if lang == "en":
                        self.assertTrue(notes and all(n == "es:(in Spanish)" for n in notes), notes)
                    else:
                        self.assertEqual(notes, [])
                    # the notes: in Spanish, with the player's TIEMPO line
                    page.locator('[data-gvp-act="notes"]').first.click()
                    body = page.locator("[data-gvp-notes-body]")
                    body.wait_for(state="visible", timeout=10_000)
                    self.assertEqual(body.get_attribute("lang"), "es")
                    self.assertEqual(page.locator("[data-gvp-notes-body] .gvp-timeline strong").first.inner_text().strip(), "TIEMPO:")
                    self.assertIn("DI:", body.inner_text())
                    page.close()
                with self.subTest(lang=lang, slide="a part's slide"):
                    page = self.open(ctx, lang, DECK, number(DECK, "meeting-in-print"), errors)
                    s = page.evaluate(STAGE)
                    self.assertEqual((s["id"], s["lang"]), ("meeting-in-print", "es"))
                    self.assertEqual(page.locator("[data-gvp-stage] .gvp-s-eyebrow").first.inner_text().strip().lower(),
                                     "parte 1 · por qué escribimos")
                    page.close()
                with self.subTest(lang=lang, slide="La Viña's themes"):
                    page = self.open(ctx, lang, DECK, number(DECK, "lv-themes"), errors)
                    s = page.evaluate(STAGE)
                    self.assertEqual((s["id"], s["lang"]), ("lv-themes", "es"))
                    heads = page.locator("[data-gvp-stage] .gvp-live th").all_inner_texts()
                    if heads:
                        self.assertEqual([h.strip().lower() for h in heads], ["edición", "tema", "fecha límite"])
                    else:
                        self.assertIn("consulta aalavina.org/recursos", s["text"])
                    self.assertNotIn("Stories due", s["text"])
                    page.close()
            finally:
                ctx.close()
            self.assertEqual(errors, [], lang)

    def test_an_english_deck_on_the_spanish_page(self):
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="es")
        try:
            page = self.open(ctx, "es", "writing-workshop", 1, errors)
            s = page.evaluate(STAGE)
            self.assertEqual((s["id"], s["lang"]), ("title", "en"))
            notes = page.evaluate(NOTES)
            self.assertTrue(notes and all(n == "en:(en inglés)" for n in notes), notes)
            self.assertRegex(page.locator(".gvp-s-asof").first.inner_text(), r"^Current as of ")
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_la_vina_first_on_this_months_issues(self):
        """The issues slide's two columns: La Viña's first in a Spanish deck, Grapevine's first in an English one (a
        month whose data has only one of them shows one column)."""
        cols = """() => [...document.querySelectorAll('[data-gvp-stage] section.gvp-slide .gvp-s-col')]
          .map((c) => (c.classList.contains('gvp-a-lv') ? 'lv' : c.classList.contains('gvp-a-gv') ? 'gv' : '?') + ':'
            + ((c.querySelector('.gvp-s-colh') || {}).textContent || '').trim())"""
        for lang, deck, first in (("es", "taller-de-coordinacion", "lv"), ("en", "chairing-workshop", "gv")):
            errors: list[str] = []
            ctx = new_context(1280, 900, lang=lang)
            try:
                with self.subTest(deck=deck):
                    page = self.open(ctx, lang, deck, number(deck, "this-months-issues"), errors)
                    self.assertEqual(page.evaluate(STAGE)["id"], "this-months-issues")
                    got = page.evaluate(cols)
                    self.assertTrue(got, "the issues slide shows the month's issues")
                    self.assertEqual(got[0].split(":")[0], first, got)
                    if len(got) == 2:
                        self.assertEqual([g.split(":")[0] for g in got], [first, "gv" if first == "lv" else "lv"], got)
                        self.assertTrue(got[0].split(":", 1)[1].startswith("La Viña" if first == "lv" else "Grapevine"), got)
            finally:
                ctx.close()
            self.assertEqual(errors, [], deck)


if __name__ == "__main__":
    unittest.main()
