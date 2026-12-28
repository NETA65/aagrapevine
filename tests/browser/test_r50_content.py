"""Round 50 · the content unit's second pass in a real browser (tests/browser/__init__.py says how to run these; the site
server, the browser and the helpers are test_site_in_browser.py's; the data and the built files on their own:
tests/test_r50_content.py). On the day's build:

  * OlderCovers — (uiux-12) "Load older issues" on /read/ and /es/read/: an older issue's cover from the committee's
                  Drive (an https address in /read-archive.json: the filter cmDriveCovers) is drawn from that
                  address as it is — never with the site's folder before it ("/https://lh3…", a broken picture) — and
                  sends no referrer, as /photos/ does; a cover kept on the site gets the site's folder (read.js
                  assetUrl). The file the page fetches is the build's own; when none of its older issues has a Drive
                  cover (the day's data), one of them is given one (a route), so the check never goes quiet. A Drive
                  cover that does not load loses its words and hides, as on the rows the page holds itself (read.njk
                  miniCover); a site cover that does not load loses its words only.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r50_content -v     (from the tests folder)
"""
from __future__ import annotations

import json
import unittest

from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

DRIVE_COVER = "https://lh3.googleusercontent.com/d/1TestCoverOfTheBrowserCheckxxxxxx=w120"


def answer(body: str):
    """A route handler that answers with this JSON (Playwright passes the route alone to a one-argument handler)."""
    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=body)
    return handler


class OlderCovers(unittest.TestCase):
    def test_a_drive_cover_is_drawn_from_its_own_address(self):
        ran = 0
        for pre, lang in (("", "en"), ("es/", "es")):
            f = S["site"] / pre / "read-archive.json"
            if not f.exists() or not (S["site"] / pre / "read" / "index.html").exists():
                continue
            data = json.loads(f.read_text(encoding="utf-8"))
            issues = data.get("issues") or []
            if not issues:
                continue
            if not any(str(i.get("c") or "").startswith("https://") for i in issues):
                issues[0]["c"] = DRIVE_COVER
            body = json.dumps(data)
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_page(ctx, pre + "read/")
                page.route("**/read-archive.json*", answer(body))
                before = page.evaluate("() => document.querySelectorAll('details.read-past').length")
                page.evaluate("""() => [...document.querySelectorAll('button')]
                    .find((b) => b.getAttribute('@click') === 'loadOlder()').click()""")
                page.wait_for_function("n => document.querySelectorAll('details.read-past').length >= n",
                                       arg=before + len(issues), timeout=15_000)
                rows = page.evaluate("""(n) => [...document.querySelectorAll('details.read-past')].slice(-n).map((d) => {
                    const img = d.querySelector('summary img.read-mini-cover');
                    return img ? { src: img.getAttribute('src'), ref: img.getAttribute('referrerpolicy') } : null; })""",
                                     len(issues))
                for it, row in zip(issues, rows):
                    c = str(it.get("c") or "")
                    with self.subTest(lang=lang, issue=it["id"]):
                        if not c:
                            self.assertIsNone(row)                                  # the coloured bar
                            continue
                        self.assertIsNotNone(row, "the issue's cover")
                        want = c if c.startswith("https://") else page.evaluate("p => GV.url(p)", c)
                        self.assertEqual(row["src"], want)
                        self.assertEqual(row["ref"], "no-referrer")
                self.assertTrue(any(str(i.get("c") or "").startswith("https://") for i in issues))
                ran += 1
            finally:
                ctx.close()
        if not ran:
            self.skipTest("no /read/ page with older issues in this build")

    def test_a_drive_cover_that_fails_hides_itself(self):
        # (round-50 review) as on the rows the page holds itself (read.njk miniCover's onerror): a Drive cover that
        # does not load loses its words and hides; a site cover that does not load loses its words only
        if not (S["site"] / "read" / "index.html").exists() or not (S["site"] / "read-archive.json").exists():
            self.skipTest("no /read/ page in this build")
        data = json.loads((S["site"] / "read-archive.json").read_text(encoding="utf-8"))
        issues = data.get("issues") or []
        if len(issues) < 2:
            self.skipTest("fewer than two older issues in this build")
        broken = "https://lh3.googleusercontent.com/d/1TestBrokenCoverOfTheCheckxxxxxxx=w120"
        issues[0]["c"], issues[1]["c"] = broken, "/assets/cache/articles/no-such-cover-of-the-check.webp"
        ctx = new_context(1280, 900, lang="en")
        try:
            page = open_page(ctx, "read/")
            page.route("**/read-archive.json*", answer(json.dumps(data)))
            page.route("https://lh3.googleusercontent.com/**", lambda route: route.fulfill(status=404, body=""))
            before = page.evaluate("() => document.querySelectorAll('details.read-past').length")
            page.evaluate("""() => [...document.querySelectorAll('button')]
                .find((b) => b.getAttribute('@click') === 'loadOlder()').click()""")
            page.wait_for_function("n => document.querySelectorAll('details.read-past').length >= n",
                                   arg=before + len(issues), timeout=15_000)
            page.evaluate("n => document.querySelectorAll('details.read-past')[n].scrollIntoView({ block: 'center' })", before)
            page.wait_for_function("""(n) => { const rows = document.querySelectorAll('details.read-past');
                const a = rows[n].querySelector('img.read-mini-cover'), b = rows[n + 1].querySelector('img.read-mini-cover');
                return a && b && a.style.visibility === 'hidden' && b.getAttribute('alt') === ''; }""",
                                   arg=before, timeout=15_000)
            got = page.evaluate("""(n) => [n, n + 1].map((i) => {
                const img = document.querySelectorAll('details.read-past')[i].querySelector('img.read-mini-cover');
                return { src: img.getAttribute('src'), alt: img.getAttribute('alt'), hidden: img.style.visibility === 'hidden' }; })""",
                                before)
            self.assertEqual(got[0], {"src": broken, "alt": "", "hidden": True})
            self.assertEqual((got[1]["alt"], got[1]["hidden"]), ("", False))
            self.assertTrue(got[1]["src"].endswith("/assets/cache/articles/no-such-cover-of-the-check.webp"))
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
