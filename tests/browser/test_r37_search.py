"""Round 37 · the site search's new kinds on the built /search/ page, in a real browser (tests/browser/__init__.py says
how to run these; they share test_site_in_browser.py's site server and browser). The index's logic is in
tests/test_r37_search.py.

  * NewKinds — "presentation" (English) lists every presentation (one per deck file), each labelled "Presentation" with its own icon
               (never the page's fall-back icon), its result opening its card on /orientation/ and, beside it (never
               inside its link), "Start the presentation" — the player's address, in the same tab; "volante" (Spanish)
               lists the flyers ("Volante"); "faq" lists the FAQ's sections, counted under the Pages filter; no script
               error. On a 360px phone with text at 150 %, the presentations' results (and their second link) never
               scroll the page sideways, in both languages. "meeting" / "reunión" on a phone: four jump links and "See
               all N pages" (review N8-1), which opens the Pages filter with them all and the keyboard on its chip.
  * DecksByTheirFormat (round 41 review) — "slides" and "diapositivas" find every one of the committee's decks (the
               built index's `slides` entries, whose type reads "Presentations") under the Documents filter, on /search/
               and on /es/search/: their format's words in both languages (eleventy/filters/library.js searchIndex).
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from .test_site_in_browser import S, SIDEWAYS, answered, new_context, open_page, url, setUpModule, tearDownModule  # noqa: F401 (its site server)

# the decks the site is built with (config/presentations, one file each)
N_DECKS = len(list((Path(__file__).resolve().parents[2] / "config" / "presentations").glob("*.yml")))
RESULTS = """() => [...document.querySelectorAll('#ss-results li')].map((li) => {
  const a = li.querySelector('a[data-nav]'), alt = li.querySelector('a.ss-alt'), kind = li.querySelector('.ss-kind');
  return { href: a.getAttribute('href'), kind: kind ? kind.textContent.trim() : '', icon: !!(kind && kind.querySelector('svg')),
           title: li.querySelector('.ss-title').textContent, alt: alt && alt.getAttribute('href'), altText: alt && alt.textContent.trim(),
           altTab: alt && alt.getAttribute('target'), inside: !!li.querySelector('a[data-nav] .ss-alt') };
})"""


class NewKinds(unittest.TestCase):
    def run_query(self, path: str, lang: str = "en"):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, service_workers="block",
                                       locale="es-US" if lang == "es" else "en-US", timezone_id="America/Chicago")
        errors: list[str] = []
        try:
            page = ctx.new_page()
            # (a script error; a picture from another site the test server cannot reach is no fault of the page's)
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
            page.wait_for_selector("#ss-results li", timeout=20_000)
            pages_chip = page.evaluate("() => { const c = document.querySelector('[data-kind=\"pages\"] [data-n]'); return c ? c.textContent.trim() : ''; }")
            return page.evaluate(RESULTS), pages_chip, errors
        finally:
            ctx.close()

    def test_presentations(self):
        rows, _, errors = self.run_query("search/?q=presentation")
        decks = [r for r in rows if r["kind"] == "Presentation"]
        self.assertEqual(len(decks), N_DECKS, rows[:N_DECKS + 3])
        prefix = S["server"].prefix
        for r in decks:
            self.assertTrue(r["href"].startswith(prefix + "orientation/#pres-"), r["href"])
            self.assertTrue(r["alt"].startswith(prefix + "orientation/?present="), r["alt"])
            self.assertEqual(r["alt"].split("=", 1)[1], r["href"].split("#pres-", 1)[1], "the same deck")
            self.assertIn("Start the presentation", r["altText"])
            self.assertIsNone(r["altTab"], "our own page: the same tab")
            self.assertFalse(r["inside"], "never a link inside the result's link")
            self.assertTrue(r["icon"])
        self.assertEqual(errors, [])

    def test_flyers_in_spanish(self):
        rows, _, errors = self.run_query("es/search/?q=volante", "es")
        flyers = [r for r in rows if r["kind"] == "Volante"]
        self.assertGreaterEqual(len(flyers), 3, rows[:6])
        self.assertEqual(rows[0]["kind"], "Volante")
        self.assertTrue(all(r["icon"] for r in flyers))
        self.assertEqual(errors, [])

    def test_a_presentations_second_link_fits_a_phone_with_large_text(self):
        problems = []
        for lang, path in (("en", "search/?q=presentation"), ("es", "es/search/?q=presentaci%C3%B3n")):
            ctx = new_context(360, 780, lang=lang, prefs={"text": 150})
            try:
                page = open_page(ctx, path)
                page.wait_for_selector("#ss-results a.ss-alt", timeout=20_000)
                page.wait_for_timeout(300)
                r = page.evaluate(SIDEWAYS)
                if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                    problems.append(f"/{path}: scrolls {r['moved']} px sideways ({r['scrollWidth']} px in {r['width']}): {r['wide']}")
                h = page.evaluate("() => document.querySelector('#ss-results a.ss-alt').getBoundingClientRect().height")
                if h < 24:
                    problems.append(f"/{path}: the second link is {h:.0f} px tall")
            finally:
                ctx.close()
        self.assertEqual(problems, [])

    def test_the_faq_is_counted_with_the_pages(self):
        rows, chip, errors = self.run_query("search/?q=faq")
        sections = [r for r in rows if r["kind"] == "Section"]
        self.assertGreaterEqual(len(sections), 7)
        self.assertTrue(all("contribute/#faq" in r["href"] for r in sections[:7]), sections[:7])
        self.assertGreaterEqual(int(chip.replace(",", "") or 0), 7, "the Pages filter counts them")
        self.assertEqual(errors, [])

    def test_see_all_the_pages(self):
        """(review N8-1) "meeting" / "reunión" match more of the site's pages than the four jump links of the All view:
        "See all N pages" (the Pages chip's N) opens the Pages filter with every one of them, on a phone. The button has a
        line of its own, so it is a tap-link: 44 px tall on a phone, as the chip it opens is."""
        for lang, path, words in (("en", "search/?q=meeting", "See all {n} pages"), ("es", "es/search/?q=reuni%C3%B3n", "Ver las {n} páginas")):
            with self.subTest(lang=lang):
                errors: list[str] = []
                ctx = new_context(390, 844, lang=lang)
                try:
                    page = open_page(ctx, path, errors)
                    page.wait_for_selector("#ss-results li", timeout=20_000)
                    got = page.evaluate("""() => ({ jump: document.querySelectorAll('#ss-jump a').length,
                      more: !document.getElementById('ss-jump-more').hidden, text: document.querySelector('#ss-jump-more button').textContent,
                      chip: document.querySelector('[data-kind="pages"] [data-n]').textContent.trim(),
                      height: document.querySelector('#ss-jump-more button').getBoundingClientRect().height })""")
                    self.assertEqual(got["jump"], 4)
                    self.assertGreaterEqual(got["height"], 44, "a tap target of its own (tap-link)")
                    self.assertTrue(got["more"], got)
                    n = int(got["chip"].replace(",", ""))
                    self.assertGreater(n, 4)
                    self.assertEqual(got["text"], words.format(n=got["chip"]))
                    page.locator("#ss-jump-more button").click()
                    page.wait_for_function("() => document.querySelector('[data-kind=\"pages\"]').getAttribute('aria-pressed') === 'true'", timeout=5000)
                    shown = page.evaluate("""() => ({ rows: document.querySelectorAll('#ss-results li').length, more: !document.getElementById('ss-more').hidden,
                      focus: document.activeElement && document.activeElement.getAttribute('data-kind'), jumpHidden: document.getElementById('ss-jump-wrap').hidden })""")
                    self.assertEqual(shown["rows"], min(n, 20), "the Pages filter's first 20 (then Show more)")
                    self.assertEqual(shown["more"], n > 20)
                    self.assertEqual(shown["focus"], "pages")
                    self.assertTrue(shown["jumpHidden"])
                    r = page.evaluate(SIDEWAYS)
                    self.assertLessEqual(r["scrollWidth"], r["width"], r["wide"])
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class DecksByTheirFormat(unittest.TestCase):
    """(round 41 review) The committee's decks (the built index's `slides` entries: the Documents page's Presentations)
    are found by their format in both languages — "slides" and "diapositivas", on /search/ and on /es/search/ — every
    one of them under the Documents filter, "Show more" pressed until it hides (each time waiting for the list to
    grow); no script error."""

    def test_slides_and_diapositivas_on_both_pages(self):
        decks = {}
        for lang, rel in (("en", "search-index.json"), ("es", "es/search-index.json")):
            items = json.loads((S["site"] / rel).read_text(encoding="utf-8"))["items"]
            decks[lang] = sorted({e["u"] for e in items if e.get("k") == "slides"})
        if not decks["en"]:
            self.skipTest("no deck among the committee's files today")
        for lang, path in (("en", "search/?q=slides&type=docs"), ("en", "search/?q=diapositivas&type=docs"),
                           ("es", "es/search/?q=slides&type=docs"), ("es", "es/search/?q=diapositivas&type=docs")):
            with self.subTest(path=path):
                errors: list[str] = []
                ctx = new_context(1280, 900, lang=lang)
                try:
                    page = open_page(ctx, path, errors)
                    page.wait_for_selector("#ss-results li", timeout=20_000)
                    while page.is_visible("#ss-more"):
                        n = page.locator("#ss-results li").count()
                        page.locator("#ss-more").click()
                        page.wait_for_function("(n) => document.querySelectorAll('#ss-results li').length > n", arg=n, timeout=10_000)
                    hrefs = set(page.evaluate("() => [...document.querySelectorAll('#ss-results li a[data-nav]')].map((a) => a.getAttribute('href'))"))
                    self.assertEqual([u for u in decks[lang] if u not in hrefs], [], f"{len(decks[lang])} decks, {len(hrefs)} results")
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
