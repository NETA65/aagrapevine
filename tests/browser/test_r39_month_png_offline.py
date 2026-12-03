"""Round 39 (N8-2) · a month page's "Download image (PNG)" when the picture maker (assets/vendor/html-to-image.js,
loaded on first use) cannot be fetched — a page saved for offline use but never used for a picture online, opened
without a connection — in a real browser (tests/browser/__init__.py says how to run these; the site server, the browser
and the helpers are test_site_in_browser.py's):

  * Offline — the picture maker's address fails: the message says the image needs an internet connection the first
              time (monthly.failed_offline), in English and Spanish — never that "this browser" could not make it;
              the button is ready again afterwards.
  * Named   — the button names the file it loads (data-sw-keep), the address the page then asks for: the one the
              offline worker keeps with a saved page (src/_includes/pwa/sw-core.js laterUrls).
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, new_context, url, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
STRINGS = json.loads((ROOT / "src" / "_i18n" / "monthly.json").read_text(encoding="utf-8"))
LIB = re.compile(r"/assets/vendor/html-to-image\.js(\?|$)")


def month_path(lang: str) -> str:
    """A month page of this build (the first one with the Download button)."""
    root = S["site"] / ("es" if lang == "es" else "") / "monthly"
    for f in sorted(root.glob("20??-??/index.html")):
        if "data-mp-download" in f.read_text(encoding="utf-8"):
            return f.parent.relative_to(S["site"]).as_posix() + "/"
    raise unittest.SkipTest("no month page with the Download button in this build")


class PngOffline(unittest.TestCase):
    def test_the_message_says_the_connection(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(lang=lang)
                try:
                    asked: list[str] = []

                    def refuse(route):
                        asked.append(route.request.url)
                        route.abort("internetdisconnected")
                    ctx.route(LIB, refuse)
                    page = ctx.new_page()
                    dialogs: list[str] = []
                    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
                    page.goto(url(month_path(lang)), wait_until="load", timeout=60_000)
                    btn = page.locator("[data-mp-download]")
                    keep = btn.get_attribute("data-sw-keep")
                    self.assertRegex(keep or "", r"/assets/vendor/html-to-image\.js$")
                    btn.click()
                    page.wait_for_function("() => !document.querySelector('[data-mp-download]').disabled "
                                           "&& !document.querySelector('[data-mp-download]').hasAttribute('aria-busy')",
                                           timeout=15_000)
                    page.wait_for_timeout(200)
                    self.assertEqual(dialogs, [STRINGS["monthly.failed_offline"][lang]])
                    self.assertNotIn(STRINGS["monthly.failed"][lang], dialogs)
                    self.assertTrue(asked and asked[0].endswith(keep), asked)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
