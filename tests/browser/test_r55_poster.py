"""Round 55 · the poster of QR Post (/share/, /es/share/) in a real browser (tests/browser/__init__.py says how to run
these; the site server, the browser and the helpers are test_site_in_browser.py's). Its words are
tests/test_r20_pages.py's (test_the_poster). The three posters — English, Spanish, bilingual:

  * Layout   — on a phone and on a computer, in both reading settings that move lines (150 % text, relaxed spacing), and
               as printed: every line, icon and picture stays on the sheet and inside its part, no two are on the same
               spot, and a date or a clock time with its "PM" / "p. m." is on one line. With the longest day and times
               the settings can give, too.
  * Printed  — "Print poster" and "Print table tent": one Letter page each.
  * Picture  — "Download PNG" gives the poster of the language picked: its file name, 2550 x 3300 pixels at 300 dpi, the
               same drawing as the preview (its icons and pictures too), the page's QR code module by module, the whole
               sheet to its corners. The same picture whatever the page is set to (a phone's width, dark, 150 % text,
               relaxed spacing, high contrast, data saver, Windows High Contrast). The page does not move meanwhile, the
               button keeps the focus, and what happens is said (the live region).
  * Offline  — when the picture maker cannot be fetched, the message says it needs a connection the first time, in the
               page's language; the button works again afterwards.
"""
from __future__ import annotations

import json
import re
import unittest
from io import BytesIO
from pathlib import Path

from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))
LIB = re.compile(r"/assets/vendor/html-to-image\.js(\?|$)")
VARIANTS = ("en", "es", "bi")
PAGES = {"en": "share/", "es": "es/share/"}
FILES = {"en": "neta65-grapevine-lavina-poster-en.png", "es": "neta65-grapevine-lavina-poster-es.png",
         "bi": "neta65-grapevine-lavina-poster-bilingual.png"}
W, H = 2550, 3300

# The language picked as a visitor picks it (the radio's label), and its sheet on show.
PICK = """(v) => {
  const i = ["en", "es", "bi"].indexOf(v);
  document.querySelectorAll('input[name="poster-lang"]')[i].closest("label").click();
}"""
SHOWN = """(v) => [...document.querySelectorAll('#posters [data-poster]')].every((s) => (s.offsetParent !== null) === (s.dataset.poster === v))"""

# The poster on show, everything it draws in hundredths of its width: each line of text (cut to the middle of its line:
# the boxes of two lines set tight overlap without their letters touching), each icon and picture.
DRAWN = r"""(v) => {
  const p = document.querySelector('#posters [data-poster="' + v + '"]'), P = p.getBoundingClientRect(), u = P.width / 100;
  const box = (r, t = 0) => ({ l: (r.left - P.left) / u, t: (r.top + r.height * t - P.top) / u, r: (r.right - P.left) / u, b: (r.bottom - r.height * t - P.top) / u });
  const parts = [...p.children].map((e) => ({ name: e.className, ...box(e.getBoundingClientRect()) }));
  const partOf = (e) => { while (e.parentElement !== p) e = e.parentElement; return e.className; };
  const all = [];
  const walk = document.createTreeWalker(p, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    if (!n.data.trim() || n.parentElement.closest("svg")) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    for (const r of range.getClientRects()) if (r.width > u * .2) all.push({ what: n.data.trim(), kind: "text", part: partOf(n.parentElement), ...box(r, .22) });
  }
  p.querySelectorAll("img, svg").forEach((e) => all.push({ what: e.getAttribute("class") || e.getAttribute("src"), kind: "picture", part: partOf(e), ...box(e.getBoundingClientRect()) }));
  return { height: P.height / u, parts, all, moving: [p, ...p.querySelectorAll("*")].some((e) => getComputedStyle(e).transitionProperty !== "none"),
    broken: [...p.querySelectorAll(".cm-p-nb")].filter((n) => n.getClientRects().length > 1).map((n) => n.textContent) };
}"""

# Both meetings on "every second Wednesday of the month" (its first date after it, if it has one), 10 AM to noon.
LONGEST = r"""() => {
  const changed = {};
  document.querySelectorAll("#posters [data-poster]").forEach((p) => {
    let n = 0;
    p.querySelectorAll(".cm-p-mt-list > li > span").forEach((line) => {
      const first = line.firstChild, time = line.querySelector(".cm-p-nb");
      if (line.parentElement.matches(".cm-p-mt-when")) {
        const now = first.data.replace(/^(\s*Every )\S+ \S+/, "$1second Wednesday").replace(/^(\s*Cada )\S+ \S+/, "$1segundo miércoles");
        if (/second Wednesday|segundo miércoles/.test(now)) { first.data = now; n++; }
      } else if (time) {
        time.textContent = /[ap]\.\sm\./.test(time.textContent) ? "10:00\u202fa.\u00a0m.\u2009–\u200912:00\u202fp.\u00a0m." : "10:00\u202fAM\u2009–\u200912:00\u202fPM";
        n++;
      }
    });
    changed[p.dataset.poster] = n;
  });
  return changed;
}"""
# The lines about the meetings that break and leave one word alone at their end.
ALONE = r"""(v) => [...document.querySelectorAll('#posters [data-poster="' + v + '"] .cm-p-mt-list > li > span')].filter((line) => {
  const words = [], walk = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) for (const m of n.data.matchAll(/[^\s,]+/g)) {
    const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
    const b = r.getBoundingClientRect(); words.push(b.top + b.height / 2);
  }
  const last = words[words.length - 1], tall = line.getBoundingClientRect().height / 4;
  const on = words.filter((y) => Math.abs(y - last) < tall).length;
  return on < words.length && on < 2;
}).map((line) => line.textContent)"""


def problems_of(d: dict) -> list[str]:
    """What is wrong with a poster as DRAWN measures it: off the sheet or its part, on the same spot, a broken date."""
    out = [f"broken: {b}" for b in d["broken"]]
    parts = {p["name"]: p for p in d["parts"]}
    for a, b in zip(d["parts"], d["parts"][1:]):
        if b["t"] < a["b"] - .2:
            out.append(f"{b['name']} starts on {a['name']}")
    if d["parts"][-1]["b"] > d["height"] + .1:
        out.append(f"the sheet ends before its foot ({d['parts'][-1]['b']:.1f} of {d['height']:.1f})")
    for x in d["all"]:
        p = parts[x["part"]]
        if x["l"] < 3 or x["r"] > 97 or x["t"] < p["t"] - .1 or x["b"] > p["b"] + .1 or x["b"] > d["height"] - 1:
            out.append(f"leaves its place: {x['what'][:50]}")
    for i, a in enumerate(d["all"]):
        for b in d["all"][i + 1:]:
            w, h = min(a["r"], b["r"]) - max(a["l"], b["l"]), min(a["b"], b["b"]) - max(a["t"], b["t"])
            if w > .15 and h > .15:
                out.append(f"on the same spot: {a['what'][:40]} / {b['what'][:40]}")
    return out


def pick(page, v: str) -> None:
    page.evaluate(PICK, v)
    page.wait_for_function(SHOWN, arg=v, timeout=10_000)


class Layout(unittest.TestCase):
    def check(self, page, where: str) -> None:
        for v in VARIANTS:
            pick(page, v)
            d = page.evaluate(DRAWN, v)
            with self.subTest(where, poster=v):
                self.assertGreater(len(d["all"]), 20, "the poster's lines and icons")
                self.assertAlmostEqual(d["height"], 129.4, delta=2.5, msg="a Letter sheet")
                self.assertEqual(problems_of(d), [])
                # (with reduced motion, as here, a line set to "all" changes its size step by step when the window does)
                self.assertFalse(d["moving"], "nothing on the poster has a transition")

    def test_nothing_overflows_or_overlaps(self):
        for lang, path in PAGES.items():
            for width, height, prefs in ((390, 844, None), (1366, 900, None), (1366, 900, {"text": 150, "spacing": "relaxed"})):
                ctx = new_context(width, height, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, path)
                    self.check(page, f"/{path} at {width}px{' at 150 % with relaxed spacing' if prefs else ''}")
                    if width == 1366 and not prefs:
                        page.evaluate("document.documentElement.setAttribute('data-print', 'poster')")
                        page.set_viewport_size({"width": 816, "height": 1056})       # (Letter at 96 dpi)
                        page.emulate_media(media="print")
                        self.check(page, f"/{path} as printed")
                finally:
                    ctx.close()

    def test_room_for_other_days_and_times(self):
        """The poster is made from config/site.yml: with the longest day ("second Wednesday") and the longest times (across
        noon) for both meetings it still fits — the bilingual one had the meetings on top of the site's address —, and a
        line that breaks leaves no word alone ("… of the / month", "hora del / Centro")."""
        ctx = new_context(1366, 900)
        try:
            page = open_page(ctx, PAGES["en"])
            changed = page.evaluate(LONGEST)
            for v in VARIANTS:
                self.assertGreaterEqual(changed[v], 4 if v == "bi" else 2, "a day and a time of each meeting, in each language")
            self.check(page, "with the longest day and times")
            for v in VARIANTS:
                pick(page, v)
                with self.subTest(poster=v):
                    self.assertEqual(page.evaluate(ALONE, v), [])
        finally:
            ctx.close()


class Printed(unittest.TestCase):
    def test_one_letter_page_each(self):
        for lang, path in PAGES.items():
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_page(ctx, path)
                for v in VARIANTS:
                    pick(page, v)
                    for what in ("poster", "tent"):                                  # (community.js printVariant)
                        page.evaluate("(w) => document.documentElement.setAttribute('data-print', w)", what)
                        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
                        with self.subTest(page=path, language=v, what=what):
                            self.assertEqual(len(re.findall(rb"/Type\s*/Page(?!s)", pdf)), 1, "one Letter page")
                            self.assertIn(b"/MediaBox [0 0 612 792]", pdf.replace(b"  ", b" "))
            finally:
                ctx.close()


def modules(page_html: str, lang: str) -> list[list[bool]]:
    """The page's QR code (<symbol id="qr-sym-en">, eleventy/filters/community.js qrSymbol: one "M x y h w" run of dark
    modules after another) as rows of dark / light, without its quiet zone."""
    sym = re.search(rf'<symbol id="qr-sym-{lang}" viewBox="0 0 (\d+) \1">(.*?)</symbol>', page_html, re.S)
    side = int(sym.group(1))
    grid = [[False] * side for _ in range(side)]
    for x, y, w in re.findall(r"M(\d+) (\d+)h(\d+)v1h-\d+z", sym.group(2)):
        for i in range(int(w)):
            grid[int(y)][int(x) + i] = True
    rows = [r for r in range(side) if any(grid[r])]
    cols = [c for c in range(side) if any(grid[r][c] for r in range(side))]
    return [row[cols[0]:cols[-1] + 1] for row in grid[rows[0]:rows[-1] + 1]]


class Picture(unittest.TestCase):
    def download(self, page, v: str):
        """The picture "Download PNG" saves of this language's poster → (its name, the PIL image)."""
        from PIL import Image
        pick(page, v)
        with page.expect_download(timeout=120_000) as got:
            page.click("[data-poster-png]")
        page.wait_for_function("() => !document.querySelector('[data-poster-png]').hasAttribute('aria-busy')", timeout=10_000)
        with open(got.value.path(), "rb") as f:
            image = Image.open(BytesIO(f.read()))
        image.load()
        return got.value.suggested_filename, image

    def test_each_language_from_both_pages(self):
        from PIL import Image, ImageChops, ImageFilter
        for lang, path in PAGES.items():
            ctx = new_context(1366, 1000, lang=lang)
            try:
                page = open_page(ctx, path)
                html = page.content()
                for v in VARIANTS:
                    with self.subTest(page=path, poster=v):
                        name, png = self.download(page, v)
                        self.assertEqual(name, FILES[v])
                        self.assertEqual(png.size, (W, H))
                        self.assertEqual([round(d) for d in png.info.get("dpi", (0, 0))], [300, 300])
                        self.assertEqual(png.getextrema()[3:] or ((255, 255),), ((255, 255),), "nothing see-through")
                        png = png.convert("RGB")
                        # the sheet itself to its corners: the band's blue above, white below — no rounded corner, no shadow
                        for x in (0, W - 1):
                            self.assertLess(sum(png.getpixel((x, 0))), 420)
                            self.assertEqual(png.getpixel((x, H - 1)), (255, 255, 255))

                        d = page.evaluate(DRAWN, v)
                        at = {x["what"].split(" ")[0]: x for x in d["all"] if x["kind"] == "picture"}
                        # the code: every module as on the page
                        q = at["cm-p-qr"]
                        crop = png.crop([round(q[k] * W / 100) + (30 if k in "lt" else -30) for k in "ltrb"]).convert("L")
                        crop = crop.point(lambda p: 255 if p < 128 else 0)
                        code = crop.crop(crop.getbbox())
                        want = modules(html, "es" if v == "es" else "en")
                        n = len(want)
                        self.assertGreaterEqual(code.width, W * .22, "large enough to scan from a wall")
                        got = [[code.getpixel((int((c + .5) * code.width / n), int((r + .5) * code.height / n))) > 0
                                for c in range(n)] for r in range(n)]
                        self.assertEqual(got, want, "the QR code is the page's")
                        # the rest: the preview's drawing (both blurred a little: the two sizes set their letters on
                        # different pixels). An icon, a picture or a font that did not get into the file stands out
                        frame = page.locator('#posters [data-poster="' + v + '"]')
                        shot = Image.open(BytesIO(frame.screenshot())).convert("L")
                        small = png.convert("L").resize(shot.size, Image.LANCZOS)
                        soft = ImageFilter.GaussianBlur(shot.width / 170)
                        k = round(shot.width * .03)                                 # (not the preview's round corners)
                        diff = ImageChops.difference(shot.filter(soft), small.filter(soft)).crop((k, k, shot.width - k, shot.height - k))
                        self.assertLess(diff.getextrema()[1], 56, "the picture is not the preview")
                        for x in (x for x in d["all"] if x["kind"] == "picture"):
                            lo, hi = png.crop([round(x[k] * W / 100) for k in "ltrb"]).convert("L").getextrema()
                            self.assertGreater(hi - lo, 60, f"not drawn: {x['what']}")
            finally:
                ctx.close()

    def test_the_same_picture_whatever_the_page_is_set_to(self):
        from PIL import ImageChops
        pictures = {}
        for name, at in {"plain": dict(width=1366, height=900),
                         "a dark phone, large text": dict(width=390, height=844, theme="dark", prefs={"text": 150, "spacing": "relaxed"}),
                         "high contrast, data saver": dict(width=1024, height=800, prefs={"contrast": "high", "saver": "on"}),
                         # (its colours are the visitor's own: the picture is sent to people without them)
                         "Windows High Contrast": dict(width=1366, height=900, color_scheme="dark")}.items():
            ctx = new_context(**at)
            try:
                page = open_page(ctx, PAGES["en"])
                if name == "Windows High Contrast":
                    page.emulate_media(forced_colors="active")
                    self.assertTrue(page.evaluate("matchMedia('(forced-colors: active)').matches"))
                pictures[name] = self.download(page, "bi")[1].convert("RGB")
            finally:
                ctx.close()
        for name, png in pictures.items():
            with self.subTest(name):
                diff = ImageChops.difference(pictures["plain"], png).convert("L")
                self.assertLess(sum(diff.histogram()[40:]), 200, "pixels that differ from the plain page's")

    def test_the_page_stays_where_it_is_and_says_so(self):
        ctx = new_context(1366, 900, lang="es")
        try:
            page = open_page(ctx, PAGES["es"])
            pick(page, "bi")
            btn = page.locator("[data-poster-png]")
            btn.scroll_into_view_if_needed()
            btn.focus()
            # (the page's size and place now, and while the copy the picture is taken of stands beside the window)
            place = "(() => ({ y: scrollY, x: scrollX, w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight }))()"
            before = page.evaluate(place)
            # (…and the button's looks, frame by frame from now on: its words, faded or not, its width — watched, not asked
            # for at one moment: the fade itself takes a moment)
            page.evaluate("""() => { const b = document.querySelector('[data-poster-png]'), seen = window.__looks = [];
              (function frame() { const now = [b.textContent.trim(), getComputedStyle(b).opacity < 1, Math.round(b.getBoundingClientRect().width)];
                if (JSON.stringify(now) !== JSON.stringify(seen[seen.length - 1])) seen.push(now);
                requestAnimationFrame(frame); })(); }""")
            page.evaluate("""() => {
              window.__seen = []; window.__said = [];
              const say = GV.announce; GV.announce = (m) => { window.__said.push(m); return say.call(GV, m); };
              new MutationObserver((l) => l.forEach((m) => m.addedNodes.forEach((n) => { if (n.classList && n.classList.contains("cm-shot"))
                window.__seen.push({ y: scrollY, x: scrollX, w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight,
                  hidden: n.getAttribute("aria-hidden") === "true" && n.inert, off: n.getBoundingClientRect().right < 0 }); }))).observe(document.body, { childList: true });
            }""")
            with page.expect_download(timeout=120_000):
                page.keyboard.press("Enter")
                self.assertEqual(btn.get_attribute("aria-busy"), "true")
                self.assertIsNone(btn.get_attribute("disabled"), "a disabled button loses the keyboard's place")
            page.wait_for_function("() => !document.querySelector('[data-poster-png]').hasAttribute('aria-busy')", timeout=10_000)
            self.assertEqual(page.evaluate("window.__seen"), [{**before, "hidden": True, "off": True}])
            self.assertEqual(page.evaluate(place), before)
            self.assertEqual(page.locator(".cm-shot").count(), 0, "the copy is gone")
            self.assertTrue(page.evaluate("document.activeElement.matches('[data-poster-png]')"), "the button keeps the focus")
            own, working, saved = (WORDS[f"community.share.{k}"]["es"] for k in ("dl_png", "png_btn_working", "png_btn_saved"))
            page.wait_for_function("w => { const l = window.__looks; return l.length > 2 && l[l.length - 1][0] === w && !l[l.length - 1][1]; }", arg=own, timeout=15_000)
            looks = page.evaluate("window.__looks")
            words = [w for i, (w, *_) in enumerate(looks) if not i or looks[i - 1][0] != w]
            self.assertEqual(words, [own, working, saved, own], "the button itself says that it works (ten seconds and more on a slow phone)")
            self.assertIn([working, True], [x[:2] for x in looks], "faded while it works")
            self.assertEqual(len({w for *_, w in looks}), 1, f"always at its own width: {looks}")
            self.assertEqual(page.evaluate("window.__said"), [WORDS["community.share.png_working"]["es"], WORDS["community.share.png_saved"]["es"]])
        finally:
            ctx.close()


class Offline(unittest.TestCase):
    def test_the_message_says_the_connection(self):
        for lang, path in PAGES.items():
            with self.subTest(lang=lang):
                ctx = new_context(lang=lang)
                try:
                    asked: list[str] = []
                    ctx.route(LIB, lambda route: (asked.append(route.request.url), route.abort("internetdisconnected")))
                    page = open_page(ctx, path)
                    dialogs: list[str] = []
                    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
                    btn = page.locator("[data-poster-png]")
                    for n in (1, 2):                                                # (the button works again afterwards)
                        btn.click()
                        page.wait_for_function("() => !document.querySelector('[data-poster-png]').hasAttribute('aria-busy')", timeout=15_000)
                        self.assertEqual(dialogs, [WORDS["community.share.png_failed_offline"][lang]] * n)
                        self.assertEqual(len(asked), n)
                    # the file the button names: what the offline worker keeps with a saved page (sw-core.js laterUrls)
                    self.assertTrue(asked[0].endswith(btn.get_attribute("data-sw-keep")), asked)
                    self.assertIsNone(btn.get_attribute("aria-disabled"))
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
