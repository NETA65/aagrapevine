"""Round 51 · the footer's two groups to join at larger text, in a real browser (tests/browser/__init__.py says how to
run these; the site server, the browser and the helpers are test_site_in_browser.py's; the footer's markup and the
groups' other places: tests/test_r51_connect.py).

  * FooterJoinArrow — (round 51 review, ac-1) the footer's "Stay updated" column lists the committee's e-mail group and
                      La Viña's WhatsApp group (config/site.yml links.google_group / links.lv_whatsapp), each label's
                      last word and its small "↗" in one no-wrap run (src/_includes/partials/footer.njk) so the arrow
                      stays at the words' end. Below 768px, at 115–150 % text or with relaxed spacing, main.css lets
                      every other no-wrap run wrap (a long one would push the page sideways) — not this one
                      (.site-footer-join is among that rule's exceptions): the run is one word and a 14px arrow, and
                      the column is wider than that. At 390px/115 % on /es/ ("Grupo de correo" then the arrow alone on
                      the next line, before the fix), 680px/115 % and 600px/150 % on / and 500px/150 % on /es/, each
                      arrow the browser shows overlaps, top to bottom, the last line of its word — and the page never
                      scrolls sideways. A build whose settings set neither group skips.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r51_connect -v     (from the tests folder)
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import yaml

from browser.test_site_in_browser import SIDEWAYS, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
LINKS = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8")).get("links") or {}
GROUPS = [k for k in ("google_group", "lv_whatsapp") if str(LINKS.get(k) or "").strip()]

# (path, window width, the Aa panel's saved settings — localStorage "gvlv-prefs", read before the first paint)
CASES = (("es/", 390, {"v": 2, "text": 115}), ("", 680, {"v": 2, "text": 115}),
         ("", 600, {"v": 2, "text": 150}), ("es/", 500, {"v": 2, "text": 150}))

# Each footer group link's arrow the browser shows: does it overlap, top to bottom, the last line its word was drawn on
# (the word: the text right before the arrow, in the same no-wrap run)?
ARROWS = r"""() => [...document.querySelectorAll('footer .site-footer-join .whitespace-nowrap > svg')]
  .filter((svg) => getComputedStyle(svg).display !== 'none' && svg.getClientRects().length)
  .map((svg) => {
    const text = [...svg.parentElement.childNodes].find((n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
    if (!text) return { word: '', together: false, why: 'no word before the arrow' };
    const rg = document.createRange();
    rg.selectNodeContents(text);
    const lines = [...rg.getClientRects()].filter((r) => r.width > 0.5);
    const last = lines[lines.length - 1], a = svg.getBoundingClientRect();
    return { word: text.textContent.trim(), together: !!last && a.top < last.bottom && a.bottom > last.top,
             why: last ? `arrow at ${Math.round(a.top)} to ${Math.round(a.bottom)}px, its word's last line at ${Math.round(last.top)} to ${Math.round(last.bottom)}px` : 'the word is not drawn' };
  })"""


class FooterJoinArrow(unittest.TestCase):
    def test_the_arrow_stays_with_its_word(self):
        if not GROUPS:
            self.skipTest("config/site.yml sets neither links.google_group nor links.lv_whatsapp: no group in the footer")
        problems = []
        for path, width, prefs in CASES:
            where = f"/{path} {width}px {json.dumps(prefs)}"
            ctx = new_context(width, 900, lang="es" if path.startswith("es/") else "en", prefs=prefs)
            try:
                page = open_page(ctx, path)
                self.assertEqual(page.evaluate("() => document.documentElement.dataset.text"), str(prefs["text"]),
                                 f"{where}: the saved text size is applied")
                arrows = page.evaluate(ARROWS)
                if len(arrows) != len(GROUPS):
                    problems.append(f"{where}: {len(arrows)} arrows shown in the footer's groups, not {len(GROUPS)}")
                for a in arrows:
                    if not a["together"]:
                        problems.append(f"{where}: the arrow after {a['word']!r} is not on its word's line ({a['why']})")
                r = page.evaluate(SIDEWAYS)
                if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                    problems.append(f"{where}: scrolls {r['moved']} px sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
