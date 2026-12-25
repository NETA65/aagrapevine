"""Round 50 · the site search and the Documents page's pictures on the built site, in a real browser
(tests/browser/__init__.py says how to run these; they share test_site_in_browser.py's site server and browser). The
search's logic is in tests/test_r50_search.py.

  * IndexWithoutFreezing — (perf-4 / search-13) /search/?q=assembly on a phone at 4× CPU: the index is built a chunk at a
               time (search.js siteIndexAsync), so no task holds the page for long — the one ~0.8–2 s task of the
               build in one go is gone: the longest task is under 0.7 of what building the same index in one go
               takes in the same page (measured there: a limit for any machine) — and the results come. And a word
               typed while the index is on its way (its download held back here) shows "Loading…", then its results.
  * WithoutJavaScript — (search-12) /search/?q=… and /es/search/?q=… with JavaScript off: the start state, and a note
               in the page's language that the search needs JavaScript, with the browse tiles and site:<the site>.
  * SmallerPictures — (perf-1) /documents/ on a 390px phone at 3× (its list view): the Drive pictures come as their
               240- or 400-pixel files, never the 600-pixel one; the grid view (?view=grid), as wide as the phone,
               takes the 600-pixel one. (Drive's answers are made up here: the test server reaches no other site.)
  The second pass of round 50:
  * FocusInForcedColours — (a11y-2) /search/?q=meeting in Windows High Contrast (forced colours), on a phone and a
               desktop: the result the keyboard is on shows it — the pixels round its box change (its ring was a
               box-shadow alone, which forced colours drop: a focused result looked like every other).
  * PreviewKeyboard — (a11y-1) /documents/: a card's Preview opened with Enter; Tab and Shift+Tab (15 each) go round
               the dialog's own controls — never into Drive's frame, whose viewer keeps a keyboard that Tabs in (made
               up here with controls of its own, as Drive's) —, and Escape closes it, the keyboard back on the button.
  * CollectionCounts — (finders-8) /documents/ with a search, then a filter too: each quick collection's number is
               what it shows when pressed, a 0 dimmed (data-zero); with the search cleared, the numbers it was built
               with.
  * OldPrices — (content-12) /documents/ and /es/documents/ with the day's old price sheets (the sync's `op` in their
               list) and two more documents the test marks the same way: after every other document, each with its
               "Earlier prices" / "Precios anteriores" badge.
"""
from __future__ import annotations

import base64
import io
import json
import re
import unittest

from .test_site_in_browser import S, answered, new_context, url, setUpModule, tearDownModule  # noqa: F401 (its site server)

LONG_TASKS = ("window.__lt = []; new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lt.push(Math.round(e.duration)); })"
              ".observe({ type: 'longtask', buffered: true });")
# The page's index built in one go (kit.siteIndex, as before round 50) in the page itself: its time in ms
SYNC_BUILD = """async () => {
  const cfg = JSON.parse(document.getElementById("ss-config").textContent);
  const items = (await (await fetch(GV.searchKit.href(cfg.index))).json()).items;
  const t0 = performance.now();
  GV.searchKit.siteIndex(items);
  return performance.now() - t0;
}"""
# a 1×1 PNG, Drive's answer for every picture
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=")


def phone(dpr: int = 3, js: bool = True, lang: str = "en"):
    return S["browser"].new_context(viewport={"width": 390, "height": 844}, device_scale_factor=dpr, is_mobile=True, has_touch=True,
                                    service_workers="block", reduced_motion="reduce", java_script_enabled=js,
                                    timezone_id="America/Chicago", locale="es-US" if lang == "es" else "en-US")


class IndexWithoutFreezing(unittest.TestCase):
    def test_no_long_freeze_while_the_index_is_built(self):
        ctx = phone()
        errors: list[str] = []
        try:
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.add_init_script(LONG_TASKS)
            cdp = ctx.new_cdp_session(page)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            answered(page.goto(url("search/?q=assembly"), wait_until="load", timeout=120_000), "search/")
            page.wait_for_selector("#ss-results li", timeout=60_000)
            page.wait_for_timeout(500)
            tasks = page.evaluate("window.__lt")
            # The same index built in one go, in this page at this CPU (the way before round 50: one task of 0.7–2 s
            # at 4×, round 50's audit) — a limit that holds on a fast PC and a slow runner alike (since the review of
            # round 50: a fixed 700 ms was barely under a quiet PC's one-go build). In chunks the longest task is the
            # first results' drawing, about a third of it (0.31–0.33 on a quiet PC, 0.56 at worst with the whole test
            # suite running beside it); built in one go it is 1.3–1.5 times it (the first build is the slower one): 0.7
            # is twice away from both.
            whole = page.evaluate(SYNC_BUILD)
            self.assertGreater(whole, 0)
            self.assertLess(max(tasks or [0]), 0.7 * whole,
                            f"long tasks (ms): {sorted(tasks, reverse=True)[:5]}; the index in one go: {round(whole)} ms")
            self.assertTrue(page.locator("#ss-loading").is_hidden())
            # a word typed after the build: results at once
            page.fill("#ss-q", "orientation")
            page.wait_for_function("document.getElementById('ss-status').textContent.length > 0", timeout=20_000)
            self.assertGreater(page.locator("#ss-results li").count(), 0)
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_a_word_typed_while_the_index_loads_waits_for_it(self):
        ctx = phone()
        errors: list[str] = []
        held: list = []
        try:
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            # the index's download held back until the word is typed (search.js load(): `loading` stays true)
            page.route(re.compile(r"/search-index\.json(?:\?|$)"), lambda route: held.append(route))
            answered(page.goto(url("search/"), wait_until="load", timeout=60_000), "search/")
            page.fill("#ss-q", "assembly")
            for _ in range(100):                                   # (the page asks for it when idle, or on the word)
                if held:
                    break
                page.wait_for_timeout(100)
            self.assertTrue(held, "the page asked for its index")
            page.wait_for_selector("#ss-loading", state="visible", timeout=10_000)
            self.assertEqual(page.locator("#ss-results li").count(), 0, "no results before the index")
            held[0].continue_()
            page.wait_for_selector("#ss-results li", timeout=60_000)
            self.assertTrue(page.locator("#ss-loading").is_hidden())
            self.assertIn("assembly", page.locator("#ss-status").inner_text())
            self.assertIn("q=assembly", page.url)
        finally:
            ctx.close()
        self.assertEqual(errors, [])


class WithoutJavaScript(unittest.TestCase):
    def test_the_search_says_it_needs_javascript(self):
        for lang, path, words in (("en", "search/?q=assembly", "needs JavaScript"), ("es", "es/search/?q=asamblea", "necesita JavaScript")):
            with self.subTest(lang=lang):
                ctx = phone(dpr=2, js=False, lang=lang)
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
                    # (with scripting off, the browser draws a <noscript>'s content as the page's own)
                    text = page.locator(".lib-find").inner_text()
                    self.assertIn(words, text)
                    self.assertRegex(text, r"site:\S+")
                    self.assertTrue(page.locator("#ss-start").is_visible(), "the browse tiles: what works without it")
                    self.assertTrue(page.locator("#ss-layout").is_hidden())
                finally:
                    ctx.close()


class SmallerPictures(unittest.TestCase):
    def drive_files(self, path: str) -> list[str]:
        ctx = phone()
        asked: list[str] = []
        try:
            page = ctx.new_page()

            def drive(route):
                asked.append(route.request.url)
                route.fulfill(status=200, content_type="image/png", body=PNG)
            page.route(re.compile(r"^https://lh3\.googleusercontent\.com/"), drive)
            answered(page.goto(url(path), wait_until="load", timeout=60_000), path.split("?")[0])
            page.wait_for_selector("#lib-results .lib-card", timeout=30_000)
            for _ in range(10):                                   # a few screens down: the lazy pictures come
                page.mouse.wheel(0, 900)
                page.wait_for_timeout(150)
            page.wait_for_timeout(500)
            view = page.get_attribute("#lib-results", "data-view")
        finally:
            ctx.close()
        return view, asked

    def test_the_list_view_takes_the_small_files(self):
        view, asked = self.drive_files("documents/")
        self.assertEqual(view, "list", "a phone's own view")
        if not asked:
            self.skipTest("the day's Documents page has no Drive picture")
        widths = {re.search(r"=w(\d+)$", u).group(1) for u in asked if re.search(r"=w\d+$", u)}
        self.assertTrue(widths)
        self.assertNotIn("600", widths, f"the 600-pixel file for a 76-pixel picture: {sorted(asked)[:3]}")
        self.assertLessEqual(widths, {"240", "400"})

    def test_the_grid_view_takes_the_full_one(self):
        view, asked = self.drive_files("documents/?view=grid")
        self.assertEqual(view, "grid")
        if not asked:
            self.skipTest("the day's Documents page has no Drive picture")
        self.assertIn("600", {re.search(r"=w(\d+)$", u).group(1) for u in asked if re.search(r"=w\d+$", u)},
                      "a card as wide as the phone: its full picture")


# ----------------------------------------------------------------------------------------------- the second pass
class FocusInForcedColours(unittest.TestCase):
    BAND = 6     # px round the result's box: its 3-pixel outline and some page around it

    def test_a_focused_result_shows_it(self):
        from PIL import Image, ImageChops
        for width, height in ((390, 844), (1366, 800)):
            with self.subTest(width=width):
                ctx = S["browser"].new_context(viewport={"width": width, "height": height}, forced_colors="active",
                                               reduced_motion="reduce", service_workers="block", timezone_id="America/Chicago")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url("search/?q=meeting"), wait_until="load", timeout=60_000), "search/")
                    page.wait_for_selector("#ss-results li a[data-nav]", timeout=60_000)
                    for _ in range(200):                                 # the keyboard's way to the first result
                        page.keyboard.press("Tab")
                        if page.evaluate("document.activeElement.matches('.ss-result > a[data-nav]')"):
                            break
                    else:
                        self.fail("Tab never reached a result")
                    page.wait_for_timeout(250)
                    x, y, w, h = page.evaluate("(() => { const r = document.activeElement.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()")
                    b = self.BAND
                    clip = {"x": max(0, x - b), "y": max(0, y - b), "width": min(width, x + w + b) - max(0, x - b), "height": h + 2 * b}
                    focused = Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB")
                    page.evaluate("document.activeElement.blur()")
                    page.wait_for_timeout(250)
                    blurred = Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB")
                    diff = ImageChops.difference(focused, blurred)
                    # only the band round the box: what is drawn for the focus outside it (the outline)
                    ox, oy = x - clip["x"], y - clip["y"]
                    pixels = getattr(diff, "get_flattened_data", diff.getdata)()
                    changed = sum(1 for (i, px) in enumerate(pixels) if px != (0, 0, 0)
                                  and not (ox <= i % diff.width < ox + w and oy <= i // diff.width < oy + h))
                    # (the outline round a ~350 × 90 box: some 2,500 pixels; antialiasing alone: a few dozen)
                    self.assertGreater(changed, (w + h) * 2, "a11y-2: the focused result looks like the others in forced colours")
                finally:
                    ctx.close()


DRIVE_STUB = ("<!doctype html><title>Drive</title><button>Drive A</button><button>Drive B</button><a href='#x'>Drive C</a>"
              # (Drive's viewer keeps a Tab that has come in: round its own controls)
              "<script>addEventListener('keydown', (e) => { if (e.key !== 'Tab') return; e.preventDefault();"
              " const b = [...document.querySelectorAll('button, a')]; b[(b.indexOf(document.activeElement) + 1) % b.length].focus(); });</script>")
WHERE = """() => { const a = document.activeElement; if (!a || a === document.body) return 'body'; if (a.tagName === 'IFRAME') return 'IFRAME';
  return document.getElementById('lib-preview').contains(a) ? 'dialog' : 'page:' + a.tagName; }"""


class PreviewKeyboard(unittest.TestCase):
    def test_tab_goes_round_the_dialog_and_escape_closes(self):
        ctx = new_context(1366, 900)
        errors: list[str] = []
        try:
            ctx.route("https://drive.google.com/**", lambda r: r.fulfill(content_type="text/html", body=DRIVE_STUB))
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            answered(page.goto(url("documents/"), wait_until="load", timeout=60_000), "documents/")
            btn = page.locator("#lib-results [data-lib-preview]:visible").first
            if not btn.count():
                self.skipTest("the day's Documents page has no file with a preview")
            want = btn.get_attribute("data-lib-preview")
            btn.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("document.getElementById('lib-preview').open", timeout=5000)
            page.frame_locator("#lib-preview-frame").get_by_text("Drive A").wait_for(timeout=10_000)
            for key in ("Tab", "Shift+Tab"):
                seen = []
                for _ in range(15):
                    page.keyboard.press(key)
                    page.wait_for_timeout(40)
                    seen.append(page.evaluate(WHERE))
                with self.subTest(key=key):
                    self.assertNotIn("IFRAME", seen, "a11y-1: into Drive's frame, which keeps the keyboard")
                    self.assertIn("dialog", seen)
                    # (a modal dialog's Tab goes round its controls and the browser's own: never the page under it)
                    self.assertEqual({s for s in seen if s not in ("dialog", "body")}, set(), seen)
            page.locator("#lib-preview [data-lib-close]").focus()
            page.keyboard.press("Escape")
            page.wait_for_function("!document.getElementById('lib-preview').open", timeout=5000)
            page.wait_for_function("(u) => document.activeElement && document.activeElement.getAttribute('data-lib-preview') === u", arg=want, timeout=5000)
        finally:
            ctx.close()
        self.assertEqual(errors, [])


def status_n(page) -> int:
    t = page.locator("#lib-status").inner_text()
    m = re.search(r"\d[\d,.]*", t)
    return int(re.sub(r"\D", "", m.group(0))) if m else 0


def built_index(lang: str) -> dict:
    return json.loads((S["site"] / ("es" if lang == "es" else "") / "library-index.json").read_text(encoding="utf-8"))


class CollectionCounts(unittest.TestCase):
    def numbers(self, page) -> dict:
        return page.eval_on_selector_all(".lib-col", "(bs) => Object.fromEntries(bs.map((b) => [b.dataset.col, [b.querySelector('.lib-col-n').textContent.trim(), b.hasAttribute('data-zero')]]))")

    def shows(self, page) -> dict:
        out = {}
        for col in page.eval_on_selector_all(".lib-col", "(bs) => bs.map((b) => b.dataset.col)"):
            tile = page.locator(f'.lib-col[data-col="{col}"]')
            tile.click()
            page.wait_for_function("(c) => document.querySelector('.lib-col[data-col=\"' + c + '\"]').getAttribute('aria-pressed') === 'true'", arg=col)
            out[col] = status_n(page)
            tile.click()
            page.wait_for_function("(c) => document.querySelector('.lib-col[data-col=\"' + c + '\"]').getAttribute('aria-pressed') === 'false'", arg=col)
        return out

    def test_each_collection_counts_what_it_shows(self):
        items = built_index("en")["items"]
        # a word of the newest document's title: some documents, not all
        word = next((w for d in items for w in re.findall(r"[A-Za-z]{5,}", d["t"])), "")
        if not word or not any(d.get("co") for d in items):
            self.skipTest("the day's Documents page has no collection")
        ctx = new_context(1366, 900)
        errors: list[str] = []
        try:
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            answered(page.goto(url("documents/"), wait_until="load", timeout=60_000), "documents/")
            page.wait_for_function("(n) => /\\d/.test(document.getElementById('lib-status').textContent) && !document.getElementById('lib-results').hasAttribute('aria-busy')", arg=None, timeout=20_000)
            built = self.numbers(page)
            page.fill("#lib-q", word)
            page.wait_for_function("(w) => new URLSearchParams(location.search).get('q') === w", arg=word, timeout=20_000)
            for case in ("search", "search and a filter"):
                if case != "search":
                    chip = page.locator('.lib-chip[data-f="src"]:not([data-zero])').first
                    chip.click()
                    page.wait_for_function("() => /[?&]src=/.test(location.search)", timeout=10_000)
                with self.subTest(case=case, q=word):
                    now = self.numbers(page)
                    shows = self.shows(page)
                    self.assertEqual({k: int(re.sub(r"\D", "", n)) for k, (n, _) in now.items()}, shows, "finders-8")
                    self.assertEqual({k for k, (_, z) in now.items() if z}, {k for k, n in shows.items() if not n}, "a 0: dimmed")
            self.assertNotEqual(now, built, "the numbers follow the search and the filters")
            page.click("#lib-clear-all")
            page.wait_for_function("() => !location.search", timeout=10_000)
            self.assertEqual(self.numbers(page), built, "no search, no filter: the numbers it was built with")
        finally:
            ctx.close()
        self.assertEqual(errors, [])


class OldPrices(unittest.TestCase):
    def test_old_price_sheets_last_with_their_badge(self):
        for lang, word, pre in (("en", "Earlier prices", ""), ("es", "Precios anteriores", "es/")):
            idx = built_index(lang)
            # the two newest documents of the magazines not marked yet; the sync marks real old price sheets itself
            # (`op`: since round 50 the day's list has some), so the marked ones are these two and every one it marked
            picks = [d["id"] for d in idx["items"] if d["s"] in ("gv", "lv") and not d.get("op")][:2]
            if len(picks) < 2:
                self.skipTest("the day's list has fewer than two unmarked documents of the magazines")
            old = set(picks) | {d["id"] for d in idx["items"] if d["s"] in ("gv", "lv") and d.get("op")}
            for d in idx["items"]:
                if d["id"] in picks:
                    d["op"] = "2027-01-01"
                    # (a list that also says it is new — the build never does since the review of round 50's second
                    # pass; the page shows no "New" on an old price sheet whatever its list says: library.js isNew)
                    d["n"] = 1
            # (the page's own list — its `h` — with the mark the next sync gives them; left in their place in it: the
            # page puts them last, whatever order a list has)
            body = json.dumps(idx)
            mags = [d["id"] for d in idx["items"] if d["s"] in ("gv", "lv")]
            with self.subTest(lang=lang):
                ctx = new_context(1366, 900, lang=lang)
                errors: list[str] = []
                try:
                    ctx.route(re.compile(r"/library-index\.json(?:\?|$)"), lambda r: r.fulfill(content_type="application/json", body=body))
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
                    # (the magazines' documents — a filter: the list drawn by the script, never the page's own first cards)
                    answered(page.goto(url(pre + "documents/?src=gv,lv"), wait_until="load", timeout=60_000), pre + "documents/")
                    page.wait_for_function("() => document.querySelector('#lib-results .lib-card') && !document.getElementById('lib-results').hasAttribute('aria-busy')", timeout=20_000)
                    for _ in range(40):                                   # every card: "Load more" to the end
                        if not page.locator("#lib-more").is_visible():
                            break
                        page.click("#lib-more")
                        page.wait_for_timeout(100)
                    cards = page.eval_on_selector_all("#lib-results .lib-card", "(cs) => cs.map((c) => c.id.slice(4).replace('-', ':'))")
                    self.assertEqual(set(cards[-len(old):]), old, "content-12: after every other document")
                    self.assertEqual(sorted(cards), sorted(mags))
                    for i in sorted(old):
                        badge = page.locator(f'#doc-{i.replace(":", "-")} .lib-old')
                        self.assertEqual(badge.count(), 1)
                        self.assertTrue(badge.inner_text().strip().startswith(word), badge.inner_text())
                        self.assertEqual(page.locator(f'#doc-{i.replace(":", "-")} .lib-new').count(), 0, "never 'New' and 'Earlier prices' together")
                    self.assertEqual(page.locator("#lib-results .lib-old").count(), len(old))
                finally:
                    ctx.close()
                self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
