"""Round 43 · the Prize Wheel and the Raffle number picker in a real browser: the Meetings & contact strip and "© <the
current year> grapevine.neta65.org" on what they print and in their presentation views (tests/browser/__init__.py says how
to run these; the site server, the browser and the helpers are test_site_in_browser.py's; the wheel's core and the built
pages: tests/test_r43_wheel.py; the strip itself: tests/browser/test_r43_games.py).

  * Sheets      — the wheel, the wheel + pointer, the prize sign: both languages, Letter and A4, upright and on its side,
                  2, 4 and 8 prizes, colour and black & white, relaxed spacing, a title of 60 wide letters, the strip on
                  and off — on paper: the 0.4 in margin kept, nothing over anything, one strip a page (where its plan
                  says), its words the longest that fit and saying where we meet, the QR code 0.6 in and drawn, nothing
                  under 7 pt, the small print (the game, which page, "© …") on one row, exactly the pages expected; the
                  preview is the page that prints; upright the wheel as wide as the paper's margins leave, its line of
                  instructions on one line under it; on its side the strip in its column has Large print's words and code; the
                  pointer's four steps a line each.
  * NothingToSay — settings with nothing for the strip (no meeting, no address): no strip, the margins kept all the same.
  * Switch      — "Meetings & contact" in the Print group: off → no strip in the preview and on paper, kept in this
                  browser and in the link (info=0); a link from before the round, or with junk, has it on; Start over too.
                  The checks that turn it off (these, the sheets with info=0, the raffle's switch) run on the pages built
                  with games.contactOptional true (fixture_pages.optional_games); the site's own, greyed out:
                  tests/browser/test_r44_games.py.
  * Fonts       — a font that arrives in the middle of a spin: the wheel's labels are fitted again, the spin goes on to the
                  segment it chose.
  * Sample      — without JavaScript: the strip fits its box on the sample, which prints as one page on Letter and on A4.
  * Present     — the © line of both games' presentation views: phones upright and on their side, a tablet, a laptop, a
                  TV, light, dark and high contrast, 150 % text: there, never over anything, on the screen wherever the
                  view fits, 4.5:1 or more; not on the page outside the view; the year of the moment the view opens, by
                  Central time.
  * RaffleList  — the printed list: the strip and the small print at the foot of EACH page (the PDF's own text), the rows
                  all there, 0.4 in of margin, the QR code 0.6 in and drawn without <use> (Chrome shrinks one in a
                  repeated foot), no strip with the switch off — remembered, back on with "Clear everything", free
                  while the setup is locked —, "No numbers drawn yet" with its foot; the year of the moment it prints.
  * Controls    — both pages at 320 and 342 px, 100 %, 130 % and 150 % text, relaxed spacing, both languages: no control
                  runs out of its box (the raffle's draw order in Spanish did), never sideways.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_wheel -v     (from the tests folder; under 2 minutes)
"""
from __future__ import annotations

import json
import re
import time
import unittest
from pathlib import Path
from urllib.parse import quote

from browser.fixture_pages import optional_games, serving
from browser.test_site_in_browser import (S, answered, contrast, new_context, setUpModule, tearDownModule,  # noqa: F401
                                          url)

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("prize-wheel.json", "raffle.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
NB = " "
LONG = "W" * 60
NO_PRINT = "window.print = () => { window.__printed = (window.__printed || 0) + 1; };"
NO_FULL = "Element.prototype.requestFullscreen = undefined; Element.prototype.webkitRequestFullscreen = undefined;"


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def errors_of(page, into: list) -> None:
    page.on("pageerror", lambda e: into.append(str(e).splitlines()[0][:200]))


def frames(page) -> None:
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")


def pages_of(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf))


def text_of(pdf: bytes) -> list[str]:
    """Each page's words (pypdfium2: scripts/ops/requirements-browser.txt), no-break spaces as spaces."""
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(pdf)
    try:
        return [d[i].get_textpage().get_text_range().replace(NB, " ") for i in range(len(d))]
    finally:
        d.close()


def open_wheel(ctx, lang: str, hash_: str, errors: list):
    page = ctx.new_page()
    errors_of(page, errors)
    answered(page.goto(url(pre(lang) + "games/prize-wheel/" + hash_), wait_until="load", timeout=60_000), "games/prize-wheel/")
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(".whl-stage .gm-sheet", timeout=20_000)
    frames(page)
    return page


# the settings are a link's, drawn — and the address the page's own again: it writes it 150 ms after every change, and one
# still to come would undo the next link set here
SETTLED = """(h) => { const s = Alpine.$data(document.querySelector('.whl-app')).s, o = { presets: JSON.parse(document.getElementById('wheel-data').textContent).presets, lang: 'en' };
  const want = GVWheel.encode(GVWheel.decode(h, o)); return GVWheel.encode(s) === want && location.hash === want; }"""


def follow(page, hash_: str) -> None:
    """A link pasted into the wheel page's address (an English page's)."""
    page.evaluate("(h) => { location.hash = h; }", hash_)
    page.wait_for_function(SETTLED, arg=hash_, timeout=10_000)
    frames(page)


# one sheet (a printed page, or the preview's): its parts in inches from the page's corner, what is over what, what sticks
# out of the margins, its smallest words, its strip and its small print. (The wheel's round: the column's words beside it
# are outside its square too.)
SHEET = r"""(root) => [...document.querySelectorAll(root + ' > .gm-sheet')].map((a) => {
  const sb = a.getBoundingClientRect(), k = sb.width / a.offsetWidth * 96, cs = getComputedStyle(a), q = (s) => a.querySelector(s);
  const at = (e) => { const r = e.getBoundingClientRect(); return { l: (r.left - sb.left) / k, t: (r.top - sb.top) / k, r: (r.right - sb.left) / k, b: (r.bottom - sb.top) / k }; };
  const m = parseFloat(cs.paddingLeft) / 96, W = a.offsetWidth / 96, H = a.offsetHeight / 96;
  const parts = { head: '.gm-sheet-head', cut: '.whl-cut', how: '.whl-sheet-how', art: '.whl-pointer-svg', steps: '.whl-steps', list: '.whl-sign-list', strip: '.gm-sheet-info', foot: '.gm-sheet-foot' };
  const box = {};
  for (const n in parts) { const e = q(parts[n]); if (e) box[n] = at(e); }
  const over = [], names = Object.keys(box), out = [], small = [];
  for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) {
    const A = box[names[i]], B = box[names[j]], x = Math.min(A.r, B.r) - Math.max(A.l, B.l), y = Math.min(A.b, B.b) - Math.max(A.t, B.t);
    if (x > 0.01 && y > 0.01) over.push(names[i] + '/' + names[j] + ' ' + x.toFixed(2) + '×' + y.toFixed(2));
  }
  for (const e of a.querySelectorAll('.gm-sheet-head *, .whl-cut, .whl-sheet-how, .whl-pointer-svg *, .whl-steps, .whl-sign-item, .whl-sign-t, .gm-sheet-info, .gm-sheet-info *, .gm-sheet-foot *')) {
    const b = at(e);
    if (b.r > b.l && (b.l < m - 0.012 || b.r > W - m + 0.012 || b.t < m - 0.012 || b.b > H - m + 0.012)) out.push((e.getAttribute('class') || e.tagName) + ' ' + [b.l, b.t, b.r, b.b].map((x) => x.toFixed(2)));
  }
  const strip = q('.gm-sheet-info');
  if (strip) for (const e of strip.querySelectorAll('*')) { const b = at(e), s = box.strip; if (b.r > b.l && (b.l < s.l - 0.01 || b.r > s.r + 0.01 || b.t < s.t - 0.01 || b.b > s.b + 0.01)) out.push('strip ' + (e.getAttribute('class') || e.tagName)); }
  for (const e of a.querySelectorAll('p, b, span, li, figcaption')) {
    if (e.closest('svg') || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const pt = parseFloat(getComputedStyle(e).fontSize) * 0.75;
    if (pt < 6.99) small.push(e.textContent.slice(0, 30) + ' ' + pt.toFixed(2));
  }
  const svg = strip && strip.querySelector('svg'), draw = svg && svg.firstElementChild.getBBox();
  const lines = (e) => e ? Math.round(e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)) : 0;
  return { kind: a.dataset.kind, layout: a.dataset.layout || '', margin: m, over, out, small, scroll: Math.max(a.scrollWidth - a.clientWidth, a.scrollHeight - a.clientHeight),
    strips: a.querySelectorAll('.gm-sheet-info').length, form: strip ? strip.dataset.form : '', words: strip ? strip.querySelector('.gm-sheet-info-txt').textContent : '',
    ink: strip ? getComputedStyle(strip.querySelector('.gm-sheet-info-h')).color : '', qr: svg ? at(svg).r - at(svg).l : 0, stripPt: strip ? Math.min(...[...strip.querySelectorAll('p, b, figcaption')].map((e) => parseFloat(getComputedStyle(e).fontSize) * 0.75)) : 0, steps: lines(q('.whl-steps')), drawn: !!(draw && draw.width > 0),
    cut: box.cut ? box.cut.r - box.cut.l : 0, area: W - 2 * m, how: lines(q('.whl-sheet-how')), title: lines(q('.whl-sheet-title')), titleText: q('.whl-sheet-title').textContent,
    foot: [...a.querySelectorAll('.gm-sheet-foot > p')].map((p) => p.textContent), footRows: new Set([...a.querySelectorAll('.gm-sheet-foot > p')].map((p) => Math.round(p.getBoundingClientRect().top))).size,
    pt: q('.whl-sign-list') ? parseFloat(getComputedStyle(q('.whl-sign-list')).getPropertyValue('--pt')) : 0 };
})"""


class Sheets(unittest.TestCase):
    maxDiff = None

    def cases(self) -> list[tuple]:
        out = []
        for lang in ("en", "es"):
            for paper in ("letter", "a4"):
                for orient in ("portrait", "landscape"):
                    for fmt in ("wheel", "pointer", "sign"):
                        out.append((lang, f"n=8&fmt={fmt}&paper={paper}&orient={orient}", True))
        out += [("en", "n=2&fmt=sign&orient=landscape", True), ("es", "n=4&fmt=sign&orient=landscape&paper=a4&ink=bw", True),
                ("es", "n=4&fmt=wheel&orient=landscape&ink=bw", True), ("en", "n=2&fmt=pointer&ink=bw&paper=a4", True),
                ("en", "n=8&fmt=wheel&title=" + LONG, True), ("es", "n=2&fmt=wheel&orient=landscape&paper=a4&title=" + LONG, True),
                ("en", "n=8&fmt=sign&title=" + quote("A long title for our table at the assembly of November"), True),
                ("es", "n=8&fmt=sign&orient=landscape&title=" + LONG, True),
                ("en", "n=8&fmt=sign&orient=landscape&p=,,,,,,,&t=" + ",".join(["W" * 28] * 8), True),
                ("en", "n=8&fmt=sign&orient=landscape&p=,,,,,,,&t=" + ",".join(["Pen"] * 8), True)]
        for fmt in ("wheel", "pointer", "sign"):
            for orient in ("portrait", "landscape"):
                out.append(("es" if orient == "portrait" else "en", f"n=8&fmt={fmt}&orient={orient}&info=0", False))
        return out

    def check(self, page, lang: str, q: str, info: bool, problems: list) -> None:
        where = f"{lang} {q[:70]}"
        fmt = re.search(r"fmt=(\w+)", q).group(1)
        kinds = {"wheel": ["wheel"], "pointer": ["wheel", "pointer"], "sign": ["sign"]}[fmt]
        prev = page.evaluate(SHEET, ".whl-stage")[0]
        page.evaluate("() => { window.__printed = 0; }")
        page.click(".gm-print-btn")
        page.wait_for_function("window.__printed > 0", timeout=15_000)
        page.emulate_media(media="print")
        sheets = page.evaluate(SHEET, "#whl-print")
        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        self.assertEqual([s["kind"] for s in sheets], kinds, where)
        if pages_of(pdf) != len(kinds):
            problems.append(f"{where}: {pages_of(pdf)} pages in the PDF")
        for i, s in enumerate(sheets):
            at = f"{where} page {i + 1}"
            if s["over"] or s["out"] or s["small"] or s["scroll"] > 1:
                problems.append(f"{at}: over each other {s['over']}, out {s['out'][:4]}, small {s['small']}, scrolls {s['scroll']}")
            if abs(s["margin"] - 0.4) > 0.001:
                problems.append(f"{at}: a margin of {s['margin']}")
            if s["strips"] != (1 if info else 0):
                problems.append(f"{at}: {s['strips']} strips")
            if info and (s["form"] != "long" or s["qr"] < 0.595 or not s["drawn"]):
                problems.append(f"{at}: the strip {s['form']}, the QR code {s['qr']:.3f} in, drawn {s['drawn']}, {s['words'][:80]}")
            # (a column beside the wheel or the list has the room: Large print's strip — 9 pt or more, a code of 0.8 in)
            if info and s["layout"] == "side" and (s["stripPt"] < 8.99 or s["qr"] < 0.795):
                problems.append(f"{at}: the strip in the column {s['form']}, {s['stripPt']:.2f} pt, the code {s['qr']:.3f} in")
            if s["kind"] == "pointer" and s["steps"] != 4:
                problems.append(f"{at}: the four steps on {s['steps']} lines")
            if info and "ink=bw" in q and s["ink"] != "rgb(29, 26, 38)":
                problems.append(f"{at}: the strip in {s['ink']}")
            name = WORDS["wheel.title"][lang]
            meta = name if len(kinds) == 1 else name + " · " + WORDS["games.sheet.page_of"][lang].replace("{n}", str(i + 1)).replace("{total}", "2")
            if len(s["foot"]) != 2 or s["foot"][0] != meta or not re.fullmatch(rf"©{NB}\d{{4}} \S+", s["foot"][1]) or s["footRows"] != 1:
                problems.append(f"{at}: the small print {s['foot']} on {s['footRows']} rows")
            if s["title"] > 2 or (LONG in q and s["kind"] != "pointer" and s["titleText"] != LONG):
                problems.append(f"{at}: a title of {s['title']} lines: {s['titleText']}")
            if s["kind"] == "wheel":
                if "landscape" not in q and (abs(s["cut"] - s["area"]) > 0.04 or s["how"] != 1):
                    problems.append(f"{at}: the wheel {s['cut']:.2f} in of {s['area']:.2f}, its instructions on {s['how']} lines")
                if "landscape" in q and (s["layout"] != "side" or s["cut"] < (6.1 if "a4" in q else 6.3)):
                    problems.append(f"{at}: the wheel {s['cut']:.2f} in, {s['layout']}")
        # the preview is the page that prints
        same = [(s["kind"], s["layout"], s["form"], s["words"], s["foot"], s["how"], s["title"], s["pt"]) for s in (prev, sheets[0])]
        if same[0] != same[1]:
            problems.append(f"{where}: in the preview {same[0]}, on paper {same[1]}")

    def test_every_format_on_every_paper(self):
        problems: list[str] = []
        errors: list[str] = []
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        try:
            page = open_wheel(ctx, "en", "#lang=en&n=8", errors)
            for lang, q, info in self.cases():
                if info:
                    follow(page, f"#lang={lang}&{q}")
                    self.check(page, lang, q, info, problems)
            # (the strip off: where a visitor may — the pages built with games.contactOptional true)
            with serving(optional_games(self)):
                page = open_wheel(ctx, "en", "#lang=en&n=8", errors)
                for lang, q, info in self.cases():
                    if not info:
                        follow(page, f"#lang={lang}&{q}")
                        self.check(page, lang, q, info, problems)
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])

    def test_relaxed_spacing_and_large_text_change_nothing_on_paper(self):
        problems: list[str] = []
        errors: list[str] = []
        ctx = new_context(1280, 900, prefs={"text": 150, "spacing": "relaxed"}, theme="dark")
        ctx.add_init_script(NO_PRINT)
        try:
            page = open_wheel(ctx, "en", "#lang=en&n=8", errors)
            for lang, q in (("es", "n=8&fmt=wheel"), ("en", "n=8&fmt=wheel&orient=landscape&title=" + LONG), ("es", "n=8&fmt=pointer&paper=a4&orient=landscape"),
                            ("en", "n=8&fmt=sign&orient=landscape")):
                follow(page, f"#lang={lang}&{q}")
                self.check(page, lang, q, True, problems)
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems, [])


class NothingToSay(unittest.TestCase):
    def test_settings_with_nothing_for_the_strip(self):
        # (no meeting, no address in the settings: no strip — and the sheet planned with one keeps to its margins all the same)
        def emptied(route):
            got = route.fetch()
            route.fulfill(response=got, body=re.sub(r'(<script type="application/json" id="gm-info">).*?(</script>)',
                                                    lambda m: m.group(1) + "{}" + m.group(2), got.text(), flags=re.S))
        errors: list[str] = []
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        ctx.route("**/games/prize-wheel/", emptied)
        try:
            page = open_wheel(ctx, "en", "#lang=en&n=8", errors)
            for q in ("fmt=wheel&orient=landscape", "fmt=pointer", "fmt=sign&orient=landscape"):
                follow(page, "#lang=en&n=8&" + q)
                s = page.evaluate(SHEET, ".whl-stage")[0]
                self.assertEqual((s["strips"], s["over"], s["out"], s["scroll"] <= 1), (0, [], [], True), q)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Switch(unittest.TestCase):
    """Where a visitor may turn the strip off (the pages built with games.contactOptional true)."""

    def setUp(self):
        self.serving = serving(optional_games(self))
        self.serving.__enter__()

    def tearDown(self):
        self.serving.__exit__(None, None, None)

    def test_the_switch_the_link_and_the_memory(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        ctx.add_init_script(NO_PRINT)
        strips = "document.querySelectorAll('.whl-stage .gm-sheet-info').length"
        size = "document.querySelector('.whl-stage .whl-sheet-svg').style.width"
        try:
            page = open_wheel(ctx, "en", "", errors)
            switch = page.locator(".whl-app .gm-info-switch")
            self.assertTrue(switch.is_checked(), "on at first")
            self.assertEqual(page.evaluate(strips), 1)
            before = page.evaluate(size)
            switch.uncheck()
            frames(page)
            self.assertEqual((page.evaluate(strips), page.evaluate(size)), (0, before), "no strip; the wheel as it was")
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(page.evaluate("[document.querySelectorAll('#whl-print .gm-sheet').length, document.querySelectorAll('#whl-print .gm-sheet-info').length]"), [1, 0])
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            page.locator(".gm-actions .btn-secondary").click()
            page.wait_for_function("() => location.hash.includes('info=0')")
            page.wait_for_timeout(400)
            page.evaluate("() => { history.replaceState(null, '', location.pathname); }")
            page.reload(wait_until="load")
            page.wait_for_selector(".whl-stage .gm-sheet")
            self.assertFalse(switch.is_checked(), "kept in this browser")
            # a link from before the round (no info in it), and one with junk
            for h in ("#lang=en&n=8&ink=color&fmt=wheel&paper=letter&orient=portrait", "#lang=en&n=8&info=maybe"):
                follow(page, h)
                self.assertTrue(switch.is_checked(), h)
                self.assertEqual(page.evaluate(strips), 1, h)
            switch.uncheck()
            frames(page)
            page.locator(".gm-actions .btn-ghost").click()
            page.locator(".gm-aside .gm-confirm .text-danger").click()
            frames(page)
            self.assertTrue(switch.is_checked(), "Start over: on again")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Fonts(unittest.TestCase):
    def test_a_font_that_arrives_in_the_middle_of_a_spin(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        try:
            page = open_wheel(ctx, "en", "#lang=en&n=8", errors)
            page.emulate_media(reduced_motion="no-preference")
            page.click(".whl-spin-btn")
            page.wait_for_timeout(700)
            r = page.evaluate("""() => { const was = document.querySelector('.whl-svg .whl-rotor'), at = was.getAttribute('transform');
              document.fonts.dispatchEvent(new Event('loadingdone'));
              return new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => { const now = document.querySelector('.whl-svg .whl-rotor');
                ok({ spins: Alpine.$data(document.querySelector('.whl-app')).spinning, same: now === was, at, now: now.getAttribute('transform') }); }))); }""")
            self.assertTrue(r["spins"], "still turning")
            self.assertFalse(r["same"], "drawn again: its words measured with the new font")
            turn = [float(re.search(r"rotate\((-?[\d.]+)", r[k]).group(1)) for k in ("at", "now")]
            self.assertGreater(turn[1], turn[0], "from where it was, never from its start")
            page.wait_for_function("document.querySelector('.whl-banner').classList.contains('has-result')", timeout=15_000)
            end = page.evaluate("""() => { const d = Alpine.$data(document.querySelector('.whl-app')); return [d.result, GVWheel.indexAt(d.rot, d.s.n),
              document.querySelector('.whl-svg .whl-rotor').getAttribute('transform')]; }""")
            self.assertEqual(end[0], end[1])
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Sample(unittest.TestCase):
    def test_without_javascript(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(pre(lang) + "games/prize-wheel/"), wait_until="load", timeout=60_000), "prize-wheel")
                    page.emulate_media(media="print")
                    sheet = page.locator(".gm-sample .gm-sheet")
                    sb, strip = sheet.bounding_box(), page.locator(".gm-sample .gm-sheet-info").bounding_box()
                    self.assertAlmostEqual(sb["width"] / 96, 8.5, delta=0.02, msg="at its real size")
                    self.assertAlmostEqual(strip["width"] / 96, 7.7, delta=0.02)
                    self.assertAlmostEqual(strip["height"] / 96, 0.86, delta=0.02)
                    for p in page.locator(".gm-sample .gm-sheet-info p, .gm-sample .gm-sheet-info figure, .gm-sample .gm-sheet-info figcaption").all():
                        b = p.bounding_box()
                        self.assertLessEqual(b["y"] + b["height"], strip["y"] + strip["height"] + 0.6)
                        self.assertGreaterEqual(b["y"], strip["y"] - 0.6)
                    how, foot = page.locator(".gm-sample .whl-sheet-how").bounding_box(), page.locator(".gm-sample .gm-sheet-foot").bounding_box()
                    self.assertLessEqual(how["y"] + how["height"], strip["y"] + 1)
                    self.assertLessEqual(strip["y"] + strip["height"], foot["y"] + 1)
                    self.assertLessEqual(how["height"] / 96, 0.2, "one line")
                    for paper in ("Letter", "A4"):
                        self.assertEqual(pages_of(page.pdf(format=paper, print_background=True)), 1, paper)
                finally:
                    ctx.close()


# ---------------------------------------------------------------------------------------------------- presentation mode
OVER = r"""([root, copy, parts]) => { const view = document.querySelector(root), c = view.querySelector(copy), R = (e) => e.getBoundingClientRect(), r = R(c), hits = [];
  for (const s of parts) { const e = view.querySelector(s); if (!e || !e.getClientRects().length) continue; const b = R(e);
    if (Math.min(b.right, r.right) - Math.max(b.left, r.left) > 0.5 && Math.min(b.bottom, r.bottom) - Math.max(b.top, r.top) > 0.5) hits.push(s); }
  const cs = getComputedStyle(c), vs = getComputedStyle(view);
  return { text: c.textContent, hits, px: parseFloat(cs.fontSize), color: cs.color, back: vs.backgroundColor, scrolls: view.scrollHeight > view.clientHeight + 2,
    sideways: view.scrollWidth - view.clientWidth, row: ((k) => k && Math.min(R(k).bottom, r.bottom) - Math.max(R(k).top, r.top) > 0 ? 'same' : 'own')(view.querySelector('.rfl-present-keys')),
    on: r.width > 0 && r.left >= 0 && r.right <= innerWidth + 0.5 && r.top >= 0 && r.bottom <= innerHeight + 0.5, wide: c.scrollWidth - c.clientWidth }; }"""
# a game: the button that opens its view, the view, its © line, what the line must never cover
VIEWS = {
    "prize-wheel": (".whl-present-btn", ".whl-play", ".whl-copy", [".whl-title", ".whl-svg", ".whl-banner", ".whl-spin-btn", ".whl-leave"]),
    "raffle": (".rfl-draw-head button", ".rfl-present", ".rfl-present-copy",
               [".rfl-present-top", ".rfl-present-num", ".rfl-present-for", ".rfl-present-btns", ".rfl-present-keys > span"]),
}


# …and the line on the page itself, out of the view
PAGE_LINE = {"prize-wheel": ".whl-copy", "raffle": ".rfl-site"}


def settled(page) -> None:
    """The page as it stays: with reduced motion main.css's transitions take 0.01 ms, but hold the start's padding,
    background and visibility till they are over — on a page just opened, later than any fixed wait."""
    for _ in range(2):
        page.wait_for_function("() => !document.getAnimations().some((a) => a.playState === 'running' || a.pending)", timeout=10_000)
        frames(page)


def raffle_state(n: int, waiting: bool = False) -> dict:
    t = int(time.time() * 1000)
    draws = [[i * 3 + 1, "a" if i % 5 == 0 else "c", t + i * 1000, ""] for i in range(n)]
    if waiting and draws:
        draws[-1][1] = "p"
    return {"v": 1, "setup": {"ranges": "1-900", "out": "", "show": {"mode": "plain", "digits": 3, "prefix": "A-"},
                              "prizes": [{"name": "Libro de La Viña", "qty": 2}, {"name": "Candy", "qty": 3}], "order": "top"}, "draws": draws}


def seed(ctx, state: dict) -> None:
    ctx.add_init_script("(s => { try { if (localStorage.getItem('gv-games:raffle') === null) localStorage.setItem('gv-games:raffle', s); } catch (e) {} })(%s);"
                        % json.dumps(json.dumps(state)))


class Sign(unittest.TestCase):
    def test_the_numbers_read_without_background_graphics(self):
        # (the browser's print without "Background graphics": the dark segments' white numbers came out pale grey on white)
        import pypdfium2 as pdfium
        ctx = new_context(1280, 900)
        try:
            page = ctx.new_page()
            answered(page.goto(url("games/prize-wheel/#n=8&fmt=sign"), wait_until="load", timeout=60_000), "prize-wheel")
            page.wait_for_function("() => document.querySelectorAll('.gm-stage .whl-sign-sw').length === 8", timeout=20_000)
            doc = pdfium.PdfDocument(page.pdf(prefer_css_page_size=True, print_background=False))
            try:
                pic = doc[0].render(scale=2).to_pil().convert("RGB")
            finally:
                doc.close()
            # the first circle's purple is there (0.5 in across: about 4,000 of these dots, and the page's own words in it
            # make 900 more) — its white number is drawn on it
            purple = sum(c for c, (r, g, b) in pic.getcolors(1 << 24) if abs(r - 91) < 8 and abs(g - 42) < 8 and abs(b - 134) < 8)
            self.assertGreater(purple, 2500, "a circle of 0.5 in in its segment's purple")
        finally:
            ctx.close()


class Present(unittest.TestCase):
    maxDiff = None
    # (width, height, text, theme, other prefs, the whole view fits this screen)
    SCREENS = ((390, 844, None, None, {}, True), (320, 800, 150, "dark", {}, False), (844, 390, None, "dark", {}, False), (740, 360, 150, None, {}, False),
               (768, 1024, None, None, {"contrast": "high"}, True), (1366, 768, None, "dark", {"contrast": "high"}, True),
               (1920, 1080, None, "dark", {}, True), (1920, 1080, 150, None, {}, True), (2560, 1440, None, None, {"spacing": "relaxed"}, True))

    def test_the_copyright_line_covers_nothing(self):
        problems: list[str] = []
        errors: list[str] = []
        for n, (w, h, text, theme, extra, fits) in enumerate(self.SCREENS):
            for slug, (button, view, copy, parts) in VIEWS.items():
                lang = "es" if (n + (slug == "raffle")) % 2 else "en"
                prefs = dict(extra, **({"text": text} if text else {}))
                ctx = new_context(w, h, lang=lang, theme=theme, prefs=prefs or None)
                ctx.add_init_script(NO_FULL)
                seed(ctx, raffle_state(4, True))
                try:
                    page = ctx.new_page()
                    errors_of(page, errors)
                    tail = "#lang=es&n=8&p=" + ",".join(["blind-date"] * 8) if slug == "prize-wheel" else ""
                    answered(page.goto(url(pre(lang) + f"games/{slug}/" + tail), wait_until="load", timeout=60_000), slug)
                    page.wait_for_function("(s) => { const b = document.querySelector(s); return b && b.offsetParent !== null && !b.disabled; }", arg=button, timeout=20_000)
                    where = f"{slug} {w}×{h} {lang} {text or 100} % {theme or 'light'} {extra}"
                    settled(page)       # (the builder just shown: its words' visibility, held by a transition too)
                    # (on the page: the line under the wheel, under the raffle's drawing — small, and nothing over it)
                    own = page.evaluate("""(s) => { const e = document.querySelector(s), r = e.getBoundingClientRect(); e.scrollIntoView({ block: 'center' });
                      const q = e.getBoundingClientRect(), at = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
                      return [e.textContent, r.height > 0 && r.left >= 0 && r.right <= innerWidth + 0.5, at === e]; }""", PAGE_LINE[slug])
                    if not re.fullmatch(rf"©{NB}\d{{4}} \S+", own[0]) or own[1:] != [True, True]:
                        problems.append(f"{where}: on the page {own}")
                    page.evaluate("(s) => document.querySelector(s).click()", button)
                    page.wait_for_function("(s) => document.querySelector(s).textContent.startsWith('©') && document.querySelector(s).getClientRects().length > 0", arg=copy, timeout=8_000)
                    if slug == "prize-wheel":
                        page.keyboard.press("Space")
                        page.wait_for_function("document.querySelector('.whl-banner').classList.contains('has-result')", timeout=10_000)
                    settled(page)
                    r = page.evaluate(OVER, [view, copy, parts])
                    if not re.fullmatch(rf"©{NB}\d{{4}} \S+", r["text"]):
                        problems.append(f"{where}: {r['text']!r}")
                    if r["hits"] or r["sideways"] > 0 or r["wide"] > 0:
                        problems.append(f"{where}: over {r['hits']}, sideways {r['sideways']}, wide {r['wide']}")
                    if fits and (r["scrolls"] or not r["on"]):
                        problems.append(f"{where}: scrolls {r['scrolls']}, on the screen {r['on']}")
                    # (the raffle's on a phone on its side: beside the keys, no row of its own where there is no height to spare)
                    if slug == "raffle" and (w, h) == (844, 390) and r["row"] != "same":
                        problems.append(f"{where}: a row of its own")
                    if not 10.9 <= r["px"] <= 20:
                        problems.append(f"{where}: {r['px']}px")
                    rgb = [[float(x) for x in re.findall(r"[\d.]+", s)[:3]] for s in (r["color"], r["back"])]
                    # (the raffle's stage is a gradient: its lightest purple)
                    back = rgb[1] if slug == "prize-wheel" else [0x3b, 0x1d, 0x5e]
                    if contrast(rgb[0], back) < 4.5:
                        problems.append(f"{where}: {r['color']} on {back}")
                finally:
                    ctx.close()
        self.assertEqual(errors, [])
        self.assertEqual(problems, [])

    def test_the_year_of_the_moment_it_opens(self):
        # (New Year's Eve at 11:30 PM in Texas — already January in UTC — and 40 minutes later, the same tab)
        for slug, (button, _view, copy, _parts) in VIEWS.items():
            with self.subTest(game=slug):
                ctx = new_context(1280, 800)
                ctx.add_init_script(NO_FULL)
                seed(ctx, raffle_state(2))
                try:
                    page = ctx.new_page()
                    page.clock.install(time="2027-01-01T05:30:00Z")
                    answered(page.goto(url(f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                    page.clock.run_for(1500)
                    click = "(s) => document.querySelector(s).click()"
                    line = "(s) => document.querySelector(s).textContent"
                    page.evaluate(click, button)
                    page.clock.run_for(1000)
                    self.assertTrue(page.evaluate(line, copy).startswith(f"©{NB}2026 "), page.evaluate(line, copy))
                    page.evaluate(click, ".whl-leave" if slug == "prize-wheel" else ".rfl-pbtn-close")
                    page.clock.run_for(1000)
                    self.assertTrue(page.evaluate(line, PAGE_LINE[slug]).startswith(f"©{NB}2026 "), "on the page itself")
                    page.clock.run_for(40 * 60 * 1000)
                    page.evaluate(click, button)
                    page.clock.run_for(1000)
                    self.assertTrue(page.evaluate(line, copy).startswith(f"©{NB}2027 "), page.evaluate(line, copy))
                finally:
                    ctx.close()


# ---------------------------------------------------------------------------------------------------- the raffle's list
class RaffleList(unittest.TestCase):
    maxDiff = None
    FOOT = r"""() => { const f = document.querySelector('.rfl-print-foot'), strip = f.querySelector('.gm-sheet-info'), svg = strip && strip.querySelector('figure > svg');
      const R = (e) => e.getBoundingClientRect(), list = R(document.querySelector('.rfl-table')), out = [];
      if (strip) for (const e of strip.querySelectorAll('*')) { const a = R(e), b = R(strip); if (a.width && (a.left < b.left - 1 || a.right > b.right + 1 || a.top < b.top - 1 || a.bottom > b.bottom + 1)) out.push(e.className || e.tagName); }
      const pts = [...f.querySelectorAll('p, b, figcaption')].map((e) => parseFloat(getComputedStyle(e).fontSize) * 0.75);
      return { shown: getComputedStyle(f).display, strips: f.querySelectorAll('.gm-sheet-info').length, form: strip ? strip.dataset.form : '', qr: svg ? R(svg).width / 96 : 0,
        uses: f.querySelectorAll('use').length, drawn: svg ? svg.firstElementChild.getBBox().width : 0, out, min: Math.min(...pts),
        wide: strip ? Math.abs(R(strip).width - list.width) : 0, left: list.left, foot: [...f.querySelectorAll('.gm-sheet-foot p')].map((p) => p.textContent),
        under: R(f.querySelector('td')).bottom - R(f.querySelector('.gm-sheet-copy')).bottom }; }"""

    def opened(self, ctx, lang: str, errors: list):
        page = ctx.new_page()
        errors_of(page, errors)
        answered(page.goto(url(pre(lang) + "games/raffle/"), wait_until="load", timeout=60_000), "games/raffle/")
        page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
        page.wait_for_function("() => document.querySelector('.rfl-paper-info .gm-sheet-info')", timeout=20_000)
        frames(page)
        return page

    def test_each_page_has_the_strip_and_the_small_print(self):
        errors: list[str] = []
        for lang, n, paper, landscape, least in (("en", 0, "Letter", False, 1), ("es", 6, "A4", False, 1), ("en", 60, "Letter", False, 2),
                                                 ("es", 60, "A4", True, 3), ("en", 230, "Letter", False, 7)):
            with self.subTest(lang=lang, numbers=n, paper=paper, landscape=landscape):
                ctx = new_context(1280, 900, lang=lang, theme="dark")
                seed(ctx, raffle_state(n))
                try:
                    page = self.opened(ctx, lang, errors)
                    self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.rfl-print-foot')).display"), "none", "on paper only")
                    pdf = page.pdf(format=paper, landscape=landscape, prefer_css_page_size=True, print_background=True)
                    text = text_of(pdf)
                    self.assertGreaterEqual(len(text), least)
                    strip, qr, copy = (page.evaluate("(s) => document.querySelector(s).textContent", s) for s in
                                       (".rfl-paper-info .gm-sheet-info-h", ".rfl-paper-info figcaption", ".rfl-paper .gm-sheet-copy"))
                    self.assertRegex(copy, rf"^©{NB}\d{{4}} \S+$")
                    for i, t in enumerate(text):
                        self.assertIn(strip.upper(), t.upper(), f"the strip on page {i + 1}")
                        self.assertIn(qr, t)
                        self.assertIn(copy.replace(NB, " "), t, f"the small print on page {i + 1}")
                        if n:
                            self.assertIn(WORDS["raffle.col_prize"][lang].upper(), t.upper(), "the column names on each page")
                    words = [WORDS["raffle.ui.s_claimed"][lang], WORDS["raffle.ui.s_absent"][lang]]
                    self.assertEqual(sum(t.count(w) for t in text for w in words), n, "every row, none cut")
                    if not n:
                        self.assertIn(WORDS["raffle.ui.history_none"][lang], text[0])
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    def test_the_foot_on_paper(self):
        # (at the paper's width: 7.7 in of a Letter page, A4's 7.47)
        errors: list[str] = []
        for lang, inches, prefs in (("en", 7.7, None), ("es", 7.7, None), ("es", 7.47, {"spacing": "relaxed"}), ("en", 7.47, {"text": 150})):
            with self.subTest(lang=lang, inches=inches, prefs=prefs):
                ctx = new_context(round(inches * 96), 1000, lang=lang, prefs=prefs)
                seed(ctx, raffle_state(6))
                try:
                    page = self.opened(ctx, lang, errors)
                    # (with a notice at the bottom of the screen, the body keeps room under it: never on paper)
                    page.evaluate("() => document.documentElement.classList.add('pwa-toast-on')")
                    page.emulate_media(media="print")
                    frames(page)        # (reduced motion: main.css's 0.01 ms transitions hold the screen's gutter one frame)
                    self.assertEqual(page.evaluate("getComputedStyle(document.body).paddingBottom"), "0px")
                    r = page.evaluate(self.FOOT)
                    self.assertEqual((r["shown"], r["strips"], r["uses"], r["out"]), ("table-footer-group", 1, 0, []))
                    self.assertEqual(r["form"], "long")
                    self.assertGreaterEqual(r["qr"], 0.595)
                    self.assertGreater(r["drawn"], 0)
                    self.assertGreaterEqual(r["min"], 6.99)
                    self.assertLessEqual(r["wide"], 1, "as wide as the list")
                    self.assertLessEqual(abs(r["left"]), 1, "the list from margin to margin: @page rfl-list's 0.4 in, no gutter")
                    self.assertEqual(r["foot"][0], page.locator(".rfl-print-head").inner_text())
                    # (a page that ends right under it cut the tails of its letters off, and the next page began with them)
                    self.assertGreaterEqual(r["under"], 3, "room under the © line")
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    def test_the_switch(self):
        # (where a visitor may turn it off: the pages built with games.contactOptional true)
        with serving(optional_games(self)):
            self.raffle_switch()

    def raffle_switch(self):
        errors: list[str] = []
        ctx = new_context(1280, 900)
        seed(ctx, raffle_state(3))
        try:
            page = self.opened(ctx, "en", errors)
            switch = page.locator(".rfl-print-opt .gm-info-switch")
            self.assertTrue(switch.is_checked(), "on at first")
            self.assertTrue(page.evaluate("document.querySelector('#rfl-ranges').matches(':disabled')"), "the setup is locked")
            kept = page.evaluate("localStorage.getItem('gv-games:raffle')")
            switch.uncheck()
            self.assertEqual(page.locator(".rfl-paper-info .gm-sheet-info").count(), 0)
            self.assertNotIn(WORDS["games.ui.info"]["en"].upper(), text_of(page.pdf(print_background=True))[0].upper())
            self.assertEqual(page.evaluate("localStorage.getItem('gv-games:raffle:print')"), '{"v":1,"info":false}')
            self.assertEqual(page.evaluate("localStorage.getItem('gv-games:raffle')"), kept, "no part of the drawing")
            page.reload(wait_until="load")
            page.wait_for_function("() => document.querySelectorAll('.rfl-table tbody tr').length === 3", timeout=20_000)
            self.assertFalse(switch.is_checked(), "remembered")
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            self.assertEqual(page.locator(".rfl-paper-info .gm-sheet-info").count(), 0)
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
            # what was kept is junk: on
            for junk in ("5", "null", '{"info":0}', "nope"):
                page.evaluate("(v) => localStorage.setItem('gv-games:raffle:print', v)", junk)
                page.reload(wait_until="load")
                page.wait_for_function("() => document.querySelectorAll('.rfl-table tbody tr').length === 3", timeout=20_000)
                self.assertTrue(switch.is_checked(), junk)
            switch.uncheck()
            page.locator(".rfl-over").click()
            page.locator(".rfl-over-all").click()
            frames(page)
            self.assertTrue(switch.is_checked(), "Clear everything: as on a first visit")
            self.assertEqual((page.evaluate("localStorage.getItem('gv-games:raffle:print')"), page.locator(".rfl-paper-info .gm-sheet-info").count()), (None, 1))
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_the_year_of_the_moment_it_prints(self):
        ctx = new_context(1280, 900)
        seed(ctx, raffle_state(2))
        try:
            page = ctx.new_page()
            page.clock.install(time="2027-01-01T05:30:00Z")
            answered(page.goto(url("games/raffle/"), wait_until="load", timeout=60_000), "games/raffle/")
            page.clock.run_for(1500)
            line = "document.querySelector('.rfl-paper .gm-sheet-copy').textContent"
            self.assertTrue(page.evaluate(line).startswith(f"©{NB}2026 "), page.evaluate(line))
            page.clock.run_for(40 * 60 * 1000)
            page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
            page.clock.run_for(100)
            self.assertTrue(page.evaluate(line).startswith(f"©{NB}2027 "), page.evaluate(line))
            page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        finally:
            ctx.close()


# ---------------------------------------------------------------------------------------------------- the controls
OUT = r"""() => { const out = [], W = document.documentElement.clientWidth;
  for (const e of document.querySelectorAll('main :is(button, a[class*="btn"], input, select, textarea, label, .gm-seg, .chip, .gm-legend)')) {
    if (!e.getClientRects().length || e.closest('.sr-only, .cm-subnav-scroll')) continue;
    const r = e.getBoundingClientRect(), box = e.closest('.card, .panel-muted, section'), b = box.getBoundingClientRect(), p = e.parentElement.getBoundingClientRect(), cs = getComputedStyle(box), why = [];
    if (r.right > W + 0.5 || r.left < -0.5) why.push('out of the window');
    if (r.right > b.right - parseFloat(cs.paddingRight) + 1 || r.left < b.left + parseFloat(cs.paddingLeft) - 1) why.push('out of its card');
    if (r.right > p.right + 1 || r.left < p.left - 1) why.push('out of its box by ' + Math.round(r.right - p.right) + 'px');
    if (e.scrollWidth > e.clientWidth + 1 && !/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName)) why.push('its words are wider: ' + e.scrollWidth + ' > ' + e.clientWidth);
    if (why.length) out.push(e.tagName + ' "' + (e.textContent || '').trim().slice(0, 40) + '" ' + why.join(', '));
  }
  return { out, sideways: document.documentElement.scrollWidth - W }; }"""


class Controls(unittest.TestCase):
    def test_no_control_runs_out_of_its_box_on_a_small_phone(self):
        # (SEM-13: on /es/games/raffle/ at 320–342 px "De abajo arriba (el premio mayor al final)" ran out of its bar)
        problems: list[str] = []
        for width, prefs in ((320, None), (342, None), (320, {"text": 130}), (320, {"text": 150}), (320, {"spacing": "relaxed"}), (320, {"text": 150, "spacing": "relaxed"})):
            for lang in ("en", "es"):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                state = raffle_state(0)
                state["setup"].update(show={"mode": "prefix", "digits": 3, "prefix": "A-"}, order="bottom")
                seed(ctx, state)
                try:
                    for slug in ("raffle", "prize-wheel"):
                        page = ctx.new_page()
                        answered(page.goto(url(pre(lang) + f"games/{slug}/"), wait_until="load", timeout=60_000), slug)
                        page.wait_for_function("() => !!window.Alpine && !!document.querySelector('.rfl-app, .whl-app')._x_dataStack", timeout=20_000)
                        if slug == "raffle":
                            page.locator(".rfl-over").click()
                        else:
                            page.evaluate("() => { const d = Alpine.$data(document.querySelector('.whl-app')); d.set('fmt', 'pointer'); d.asking = true; }")
                        page.wait_for_timeout(120)
                        r = page.evaluate(OUT)
                        if r["out"] or r["sideways"] > 0:
                            problems.append(f"{slug} {lang} {width}px {prefs}: sideways {r['sideways']}, {r['out']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
