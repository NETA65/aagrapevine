"""Round 62 · the whole-site review's fixes as a visitor sees them (tests/browser/__init__.py says how to run these):

  * OldForms    — /shop/'s notes beside the order forms and the catalogs, and the "Earlier prices" mark on each old one,
                  are not there on December 31, 2026, and are from the first minute of January 1, 2027, in both languages.
  * WholeNames  — the translated names of the order forms on a phone are never cut.
  * YouTubeOnly — the card of a video that plays on YouTube only opens YouTube, never the page's player.
"""
from __future__ import annotations

import json
import os
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path

from browser.test_site_in_browser import new_context, open_page, setUpModule, tearDownModule  # noqa: F401

BUILT = Path(os.environ.get("GV_BROWSER_SITE", ""))
NOTES = """() => { const all = (sel) => [...document.querySelectorAll(sel)].map((e) => ({ shown: e.offsetParent !== null, text: e.innerText.trim(),
  card: !!e.closest('[aria-labelledby="forms-title"]') })); return { notes: all('.shop-old-prices'), marks: all('.shop-old-mark') }; }"""
CUT = """(sel) => [...document.querySelectorAll(sel)].filter((e) => e.offsetParent !== null && !e.closest(".sr-only") && (e.scrollWidth > e.clientWidth + 1
  || getComputedStyle(e).textOverflow === "ellipsis")).map((e) => e.textContent.trim())"""


class OldForms(unittest.TestCase):
    def at(self, path: str, when: datetime) -> dict:
        ctx = new_context(390, 844)
        try:
            ctx.clock.install(time=when)
            page = open_page(ctx, path)
            page.wait_for_timeout(400)
            return page.evaluate(NOTES)
        finally:
            ctx.close()

    def test_the_note_and_the_marks_come_with_the_new_prices(self):
        for path, words, mark in (("shop/", "January 1, 2027", "Earlier prices"), ("es/shop/", "1 de enero de 2027", "Precios anteriores")):
            html = (BUILT / path / "index.html").read_text(encoding="utf-8")
            if "shop-old-prices" not in html:
                self.skipTest("no order form with earlier prices in this build")
            with self.subTest(path=path):
                after = self.at(path, datetime(2027, 1, 1, 6, 1, tzinfo=timezone.utc))
                self.assertTrue(after["notes"] and all(n["shown"] for n in after["notes"]), after)
                self.assertTrue(after["marks"] and all(m["shown"] for m in after["marks"]), after)
                self.assertTrue(any(n["card"] for n in after["notes"]), "beside the order forms")
                self.assertEqual({m["text"] for m in after["marks"]}, {mark})
                for n in after["notes"]:
                    self.assertIn(words, n["text"])
                    self.assertIn(mark, n["text"])
                # (a page built before that moment holds them hidden; one built after it has nothing left to hide)
                if re.search(r'class="shop-old-prices[^>]*data-gv-from', html):
                    before = self.at(path, datetime(2027, 1, 1, 5, 59, tzinfo=timezone.utc))
                    self.assertFalse(any(n["shown"] for n in before["notes"] + before["marks"]), before)


class WholeNames(unittest.TestCase):
    def test_order_forms_on_a_phone(self):
        ctx = new_context(390, 844)
        try:
            for path in ("shop/", "es/shop/"):
                page = open_page(ctx, path)
                sel = '[aria-labelledby="forms-title"] li a > span:nth-child(2) span'
                self.assertGreater(page.locator(sel).count(), 0)
                self.assertEqual(page.evaluate(CUT, sel), [], path)
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390, path)
                page.close()
        finally:
            ctx.close()


class YouTubeOnly(unittest.TestCase):
    def test_the_card_opens_youtube(self):
        ctx = new_context(1200, 900)
        try:
            page = open_page(ctx, "watch/")
            index = page.evaluate("async () => (await (await fetch(GV.url(document.querySelector('[data-index]').dataset.index))).json()).items")
            only = [v for v in index if v.get("x")]
            if not only:
                self.skipTest("no video that plays on YouTube only in this build")
            opened: list[str] = []
            ctx.route(re.compile(r"youtube"), lambda r: (opened.append(r.request.url), r.fulfill(status=200, content_type="text/html", body="ok")))
            page.goto(page.url.split("?")[0] + "?q=" + re.sub(r"[^\w ]", " ", only[0]["t"])[:40].strip().replace(" ", "+"))
            card = page.locator(f'a[href*="{only[0]["id"]}"]:visible').first
            card.wait_for(timeout=15_000)
            with ctx.expect_page(timeout=15_000) as new:
                card.click()
            self.assertIn("watch?v=" + only[0]["id"], new.value.url)
            self.assertEqual(page.evaluate("document.querySelectorAll('dialog[open]').length"), 0)
            self.assertFalse([u for u in opened if "embed" in u and only[0]["id"] in u], json.dumps(opened))
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
