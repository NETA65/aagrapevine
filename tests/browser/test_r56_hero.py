"""Round 56 · the hero's grapevine picture in a real browser, on the built site (tests/browser/__init__.py says how to run
these; the site server, the browser and the helpers are test_site_in_browser.py's; the files and the stylesheet on their
own: tests/test_r56_hero.py). Since December 2026 the art is one prepared picture, a CSS background (main.css "PAGE HERO"):

  * Requests — one page asks for ONE picture, once (the early request in the <head> and main.css choose the same file by
               the same rules, or the browser would fetch two): the wide one from 1024px, the corner one below,
               with relaxed spacing and at 130 or 150 % text on a small laptop; none with Data saver on
               — until "Show images" —, with forced colours or on paper.
  * Clear    — words and grapes never meet, whatever the contrast says (white on a dark berry passes and still looks like
               an accident): every line of a hero's words ends left of the wide picture's main bunch, or left of the very
               grapes of the phone's one beside it (live-phone.json says where each is); the buttons stand under that —
               measured where the browser really draws the picture. Every page of the
               menus, the pages with the longest titles, and among the events' own pages those with the longest titles and
               those with no label above the title (it starts higher there), English and Spanish; at every kind of width,
               in a short window, with relaxed spacing and larger text. A page that fails here has a longer title than the
               others: give it a --vine of its own (main.css "The art").
  * Large    — on a phone the bunch is a third of the screen wide, whole, and beside the first words. (The owner, of the
               first one: "the grape clusters on phone screen are very small and way in the corner".)
  * Alike    — an event's own page has the vine of every other page, in a hero as low as its words. (The owner, of the
               small bunch in its corner: "the canvas feel different on individual events page".)
  * Words    — no word of a title is cut in two beside the grapes, on small phones and with larger text or relaxed spacing.
  * Whole    — the lower edge of the hero never cuts the bunch (a short window's heroes are low), and on a computer Home's
               two cards leave it free: they hid all but 8 % of it at 1280px until its words were set 36rem wide there.
  * Kept     — a page kept offline from before round 56 still brings the old <canvas>, and its script sizes that to the
               hero: with the stylesheet of today the hero must not grow.
  * Readable — the hero's and the header's words against the very pixels behind them: 4.5:1 (3:1 for large type), on the
               2 % lightest of each line; the glow at full strength.
  * Motion   — the glow moves only on a computer's screen, for a reader who has not asked for less motion (the device's
               setting or the Aa panel's) and not with high contrast; it never runs for ever.
"""
from __future__ import annotations

import html
import io
import json
import re
import unittest
from pathlib import Path

from .long_titles import SAMPLES, WIDEST
from .test_site_in_browser import S, _luminance, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

PAGES = ("", "meetings/", "events/", "read/", "listen/", "watch/", "shop/", "contribute/", "published/", "gvr/", "monthly/",
         "documents/", "photos/", "bulletin/", "games/", "games/crossword/", "games/missing-titles/", "tracker/", "about/",
         "orientation/", "orientation/magazines/", "orientation/role/", "whats-new/", "search/", "accessibility/", "status/")

# the phone's grapes: middle and radius, in px of a picture 520 px wide
GRAPES = [(g[0], g[1], g[3]) for g in json.loads((Path(__file__).resolve().parents[2] / "src/assets/img/hero/live-phone.json").read_text(encoding="utf-8"))["grapes"]]

# the lines of the hero's own words (its card stands on a panel of its own), and the main bunch where the picture is really
# drawn: its left edge and its lower end, as shares of the picture's width (scripts/dev/hero_art: the build prints them)
LINES = """() => {
  const hero = document.querySelector(".gv-hero"), top = hero.getBoundingClientRect().top + scrollY, out = [];
  const walk = document.createTreeWalker(hero.querySelector(".gv-hero-copy"), NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const e = n.parentElement;
    if (!n.nodeValue.trim() || e.closest(".sr-only, [hidden], template, .cm-menu-panel") || !e.checkVisibility({ checkVisibilityCSS: true })) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    for (const b of r.getClientRects()) if (b.width > 3 && b.height > 3) out.push([n.nodeValue.trim().slice(0, 40), Math.round(b.right), Math.round(b.top + scrollY), Math.round(b.bottom + scrollY)]);
  }
  const c = getComputedStyle(hero), sizes = c.backgroundSize.split(", "), at = sizes.findIndex((s) => s !== "auto");
  const width = parseFloat(sizes[at]);
  // "calc(100% + 24px) -14px" or "709.2px 0px" → px
  const [, pc, plus, x, y] = /^(?:calc\\((\\d+)% ([+-] [\\d.]+)px\\)|(-?[\\d.]+)px) (-?[\\d.]+)px$/.exec(c.backgroundPosition.split(", ")[at].replace(/calc\\((-?[\\d.]+)px\\)/g, "$1px"));
  const wide = c.backgroundImage.includes("vine-wide");
  const left = pc ? (hero.clientWidth - width) * pc / 100 + parseFloat(plus.replace(" ", "")) : +x;
  const buttons = hero.querySelector(".gv-hero-body > *");
  return { wide, lines: out, height: hero.offsetHeight, bunch: Math.round(left + width * (wide ? .2553 : .7212)), ends: Math.round(top + +y + width * (wide ? .2235 : .6192)),
    at: [left, top + +y, width / 520], buttons: buttons && Math.round(buttons.getBoundingClientRect().top + scrollY) };
}"""


def on_the_grapes(got: dict) -> list:
    """The lines of words that a grape touches, or nearly (4 px)."""
    if got["wide"]:
        return [line for line in got["lines"] if line[1] > got["bunch"] - 4]
    x0, y0, k = got["at"]
    grapes = [(x0 + (x - r) * k, y0 + (y - r) * k, y0 + (y + r) * k) for x, y, r in GRAPES]
    return [line for line in got["lines"] if any(line[1] > left - 4 and line[2] < low and line[3] > high for left, high, low in grapes)]

# after a new window size. These pages are opened with less motion, and main.css then gives every change a transition of
# 0.01 ms: asked at once, the hero still names the place that the picture had in the old window
SETTLED = """(async () => {
  const frame = () => new Promise((done) => requestAnimationFrame(done)), hero = document.querySelector(".gv-hero");
  await frame();
  await Promise.all(hero.getAnimations().map((a) => a.finished.catch(() => 0)));
  await frame();
  return hero.getAnimations().length;
})()"""

# header and hero, cards too: each line's box (what its clipped ancestors show of it, without the line's empty rim: a
# badge's outline runs there), colour and size
WORDS = """() => {
  const out = [];
  for (const root of document.querySelectorAll("header, .gv-hero, .gv-hero-shell > .hero-side")) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      const e = n.parentElement, t = n.nodeValue.trim();
      if (!t || e.closest(".sr-only, [hidden], template, dialog") || !e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
      const c = getComputedStyle(e), r = document.createRange(); r.selectNodeContents(n);
      const paint = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
      paint.fillStyle = c.color; paint.fillRect(0, 0, 1, 1);
      const rgba = [...paint.getImageData(0, 0, 1, 1).data];
      for (const line of r.getClientRects()) {
        let [x0, y0, x1, y1] = [line.left, line.top + line.height * .15, line.right, line.bottom - line.height * .15];
        for (let p = e; p !== root.parentElement; p = p.parentElement) {
          const o = getComputedStyle(p), q = p.getBoundingClientRect();
          if (o.display !== "inline" && o.overflow !== "visible") { x0 = Math.max(x0, q.left); y0 = Math.max(y0, q.top); x1 = Math.min(x1, q.right); y1 = Math.min(y1, q.bottom); }
        }
        if (x1 - x0 > 3 && y1 - y0 > 3) out.push({ t: t.slice(0, 40), x: x0, y: y0, w: x1 - x0, h: y1 - y0, rgba, large: parseFloat(c.fontSize) >= 24 || (parseFloat(c.fontSize) >= 18.66 && +c.fontWeight >= 700) });
      }
    }
  }
  return out;
}"""
BARE = """*, *::before, *::after { color: transparent !important; -webkit-text-fill-color: transparent !important;
  text-shadow: none !important; transition: none !important; text-decoration-color: transparent !important; }
header svg, .gv-hero svg, .hero-side svg { visibility: hidden !important; }"""


def too_faint(page, before_shot=None) -> tuple[list, int]:
    """([(words, contrast) that are hard to read against the pixels behind them], how many lines were looked at), on the page
    as it stands; its words go for good. before_shot: something to do right before the picture is taken."""
    from PIL import Image
    words = page.evaluate(WORDS)
    page.add_style_tag(content=BARE)
    page.wait_for_timeout(120)
    if before_shot:
        before_shot()
    shot = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
    low = []
    for w in words:
        box = (max(0, int(w["x"])), max(0, int(w["y"])), min(shot.width, int(w["x"] + w["w"])), min(shot.height, int(w["y"] + w["h"])))
        if box[2] - box[0] < 3 or box[3] - box[1] < 3 or not w["rgba"][3]:
            continue
        size = (min(80, box[2] - box[0]), min(20, box[3] - box[1]))
        raw = shot.crop(box).resize(size, Image.NEAREST).tobytes()
        solid, values = w["rgba"][3] / 255, []                                 # (see-through ink takes on some of what is behind it)
        for i in range(0, len(raw), 3):
            pair = _luminance([c * solid + b * (1 - solid) for c, b in zip(w["rgba"], raw[i:i + 3])]), _luminance(raw[i:i + 3])
            values.append((max(pair) + .05) / (min(pair) + .05))
        values.sort()
        worst = values[int(len(values) * .02)]
        if worst < (3 if w["large"] else 4.5):
            low.append((w["t"], round(worst, 2)))
    return low, len(words)


def longest_events(lang: str, n: int = 3) -> list[str]:
    """Among the day's events' own pages those with the longest titles, and those with no label above the title."""
    root = S["site"] / ("es/events" if lang == "es" else "events")
    found, bare = [], []
    for f in sorted(root.glob("2*/index.html")):
        hero = re.search(r'<section class="gv-hero.*?</h1>', f.read_text(encoding="utf-8"), re.S)
        if hero:
            title = re.search(r"<h1[^>]*>(.*)</h1>", hero.group(0), re.S).group(1)
            entry = (-len(re.sub(r"<[^>]+>|\s+", " ", title).strip()), f.parent.name)
            (found if "gv-hero-eyebrow" in hero.group(0) else bare).append(entry)
    return [f"events/{name}/" for _, name in sorted(found)[:n] + sorted(bare)[:n]]


class Requests(unittest.TestCase):
    def asked(self, width: int, prefs: dict | None = None, path: str = "", **media) -> tuple[list, object]:
        ctx = new_context(width, 844, prefs=prefs)
        self.addCleanup(ctx.close)
        page, asked = ctx.new_page(), []
        page.on("request", lambda r: asked.append(r.url.rsplit("/", 1)[1].split("?")[0]) if "/img/hero/" in r.url else None)
        if media:
            page.emulate_media(**media)
        page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
        page.wait_for_timeout(300)
        return asked, page

    def test_one_page_one_picture(self):
        for width, want in ((390, "vine-phone.avif"), (1023, "vine-phone.avif"), (1024, "vine-wide.avif"), (1440, "vine-wide.avif")):
            with self.subTest(width=width):
                asked, page = self.asked(width)
                self.assertEqual(asked, [want])
                self.assertIn(want, page.evaluate("getComputedStyle(document.querySelector('.gv-hero')).backgroundImage"))
                size = page.evaluate("""async (u) => { const i = new Image(); i.src = u; await i.decode(); return [i.naturalWidth, i.naturalHeight]; }""",
                                     S["server"].address("assets/img/hero/" + want))
                self.assertGreater(min(size), 1000, "the picture opens")

    def test_the_corner_picture_on_a_computer(self):
        # the reading settings' own rules: the same choice in the <head> and in main.css
        event = longest_events("en", 1)[0]
        # (Home, whose cards would hide the wide one's bunch, later than the others)
        for path, width, prefs, want in (("events/", 1280, {"text": "130"}, "vine-phone.avif"), ("events/", 1440, {"text": "130"}, "vine-wide.avif"),
                                         ("events/", 1439, {"text": "150"}, "vine-phone.avif"), ("", 1280, {"text": "115"}, "vine-wide.avif"),
                                         ("", 1919, {"text": "130"}, "vine-phone.avif"), ("", 1920, {"text": "130"}, "vine-wide.avif"),
                                         ("", 1920, {"spacing": "relaxed"}, "vine-phone.avif"), (event, 1440, None, "vine-wide.avif"), (event, 1280, {"text": "130"}, "vine-phone.avif")):
            with self.subTest(page=path, width=width, prefs=prefs):
                asked, page = self.asked(width, {**prefs, "v": 2} if prefs else None, path)
                self.assertEqual(asked, [want])

    def test_none_where_it_is_not_shown(self):
        for case, prefs, media in (("Data saver", {"saver": "on", "v": 2}, {}), ("forced colours", None, {"forced_colors": "active"}),
                                   ("paper", None, {"media": "print"})):
            for width in (390, 1440):
                with self.subTest(case=case, width=width):
                    asked, page = self.asked(width, prefs, **media)
                    if case == "paper":        # (the page was opened to be read: only the early request may have gone out)
                        self.assertNotIn("vine-", page.evaluate("getComputedStyle(document.querySelector('.gv-hero')).backgroundImage"))
                        self.assertLessEqual(len(asked), 1)
                    else:
                        self.assertEqual(asked, [])

    def test_show_images_brings_it_back(self):
        asked, page = self.asked(1440, {"saver": "on", "v": 2})
        page.evaluate("document.documentElement.classList.add('pwa-imgs')")      # what "Show images" does (pwa.js)
        page.wait_for_timeout(500)
        self.assertEqual(asked, ["vine-wide.avif"])


class Clear(unittest.TestCase):
    def check(self, lang: str, widths: tuple, paths: list, prefs: dict | None = None, height: int = 900) -> None:
        ctx = new_context(widths[0], height, lang=lang, prefs={**prefs, "v": 2} if prefs else None)
        self.addCleanup(ctx.close)
        page, seen = ctx.new_page(), 0
        for path in paths:
            page.goto(S["server"].address(("es/" if lang == "es" else "") + path), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for width in widths:
                page.set_viewport_size({"width": width, "height": height})
                page.evaluate(SETTLED)
                got = page.evaluate(LINES)
                seen += len(got["lines"])
                with self.subTest(page=f"{lang}/{path}", width=width, prefs=prefs):
                    self.assertTrue(got["lines"])
                    self.assertEqual(on_the_grapes(got), [], f"words on the grapes (from x = {got['bunch']}, down to y = {got['ends']})")
                    if got["buttons"] and not got["wide"] and width < 640:
                        self.assertGreater(got["buttons"], got["ends"] - 2, "buttons as wide as the screen stand under the bunch")
        self.assertGreater(seen, 40)

    def test_the_menus_pages(self):
        for lang in ("en", "es"):
            self.check(lang, (360, 390, 600, 768, 1023, 1024, 1280, 1440, 1536, 1680, 1920, 2560), list(PAGES))

    def test_with_relaxed_spacing_and_larger_text(self):
        some = ["", "meetings/", "read/", "games/crossword/", "orientation/magazines/", "orientation/role/", "status/"]
        for lang in ("en", "es"):
            for prefs in ({"spacing": "relaxed"}, {"spacing": "relaxed", "text": "150"}, {"text": "130"}, {"text": "150"}):
                self.check(lang, (390, 768, 1024, 1280, 1440, 1920), some, prefs)

    def test_in_a_short_window(self):
        for lang in ("en", "es"):
            self.check(lang, (844, 1093, 1366), ["", "events/", "games/", "gvr/", *longest_events(lang, 2)], height=500)

    def test_the_events_own_pages(self):
        for lang in ("en", "es"):
            self.check(lang, (360, 390, 768, 1023, 1024, 1280, 1440, 1920, 2560), longest_events(lang))
        # (an event that is over has no buttons, a smaller bunch and a lower hero: its title met the lowest grapes)
        for prefs in ({"text": "150"}, {"text": "150", "spacing": "relaxed"}):
            self.check("en", (390, 640, 1024, 1280, 1366, 1440), [*low_events(), *longest_events("en", 2)], prefs)


class Large(unittest.TestCase):
    def test_a_phones_bunch_is_large_and_beside_the_words(self):
        ctx = new_context(390, 844)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        for path in ("", "events/", "es/shop/", longest_events("en", 1)[0]):
            page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for width in (320, 360, 390, 430, 600, 768, 1023):
                page.set_viewport_size({"width": width, "height": 844})
                page.evaluate(SETTLED)
                got = page.evaluate(LINES)
                with self.subTest(page=path, width=width):
                    x0, y0, k = got["at"]
                    right, high = x0 + max(x + r for x, _, r in GRAPES) * k, y0 + min(y - r for _, y, r in GRAPES) * k
                    self.assertLess(abs(right - width), 8, "it hangs at the window's edge, whole")
                    self.assertGreater(got["bunch"], width / 2)
                    # 95 px at least on the narrowest phone, 125 on most, 200 on a tablet. Smaller on an event's own page, whose
                    # hero is as low as its words, and between a phone's width and a tablet's
                    event, between = path.startswith("events/2"), 480 <= width < 640
                    self.assertGreater(right - got["bunch"], min(width * .33, (110 if event else 135) if between else 135 if event else 195))
                    self.assertGreater(got["ends"] - 64, min(width * .45, (150 if event else 185) if between else 185 if event else 270), "how far it hangs down under the menu")
                    self.assertTrue(20 < high < 90, "it begins under the menu's leaves")
                    self.assertTrue(any(line[2] < got["ends"] - 60 for line in got["lines"]), "words beside it")


LONGEST = re.compile(r"[^\W\d_]{11,}")
# the words of a hero's title that stand on two lines
CUT = """() => {
  const out = [], walk = document.createTreeWalker(document.querySelector(".gv-hero-title > span:last-child"), NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) for (const m of n.data.matchAll(/[\\p{L}\\d]{4,}/gu)) {
    const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
    if (new Set([...r.getClientRects()].filter((b) => b.width > 1).map((b) => Math.round(b.top))).size > 1) out.push(m[0]);
  }
  return out;
}"""

# the icon of a hero's title stands above it, not beside it
ALONE = """() => {
  const icon = document.querySelector(".gv-hero-icon"), r = document.createRange();
  r.selectNodeContents(document.querySelector(".gv-hero-title > span:last-child"));
  return !!icon && icon.getClientRects().length > 0 && r.getClientRects()[0].top > icon.getBoundingClientRect().bottom - 8;
}"""


def long_words() -> list[str]:
    """A page for each long word in the site's titles (they are the ones a narrow line cuts in two): events' own pages apart,
    their titles are smaller."""
    page_of = {}
    for file in sorted(S["site"].rglob("*.html")):
        text = file.read_text(encoding="utf-8")
        if title := re.search(r'<h1 class="gv-hero-title".*?</h1>', text, re.S):
            for word in LONGEST.findall(html.unescape(re.sub(r"<svg.*?</svg>|<[^>]+>", " ", title[0], flags=re.S))):
                page_of.setdefault((word, "evp-hero" in text), file.relative_to(S["site"]).as_posix().removesuffix("index.html"))
    return sorted(set(page_of.values()))


def low_events() -> list[str]:
    """An event's own page with no button in its hero — it is over —, and the shortest title among those that have one."""
    bare, short = [], []
    for f in sorted((S["site"] / "events").glob("2*/index.html")):
        hero = re.search(r'<section class="gv-hero.*?</section>', f.read_text(encoding="utf-8"), re.S)
        if hero:
            title = re.search(r"<h1[^>]*>(.*)</h1>", hero.group(0), re.S).group(1)
            (short if "gv-hero-body" in hero.group(0) else bare).append((len(re.sub(r"<[^>]+>|\s+", " ", title).strip()), f.parent.name))
    return [f"events/{min(found)[1]}/" for found in (bare, short) if found]


class Alike(unittest.TestCase):
    def test_an_events_page_has_the_vine_of_the_others(self):
        for text, widths in (("100", (1024, 1280, 1440, 1920, 2560)), ("115", (1366, 1920, 2560)), ("150", (1920, 2560))):
            ctx = new_context(1440, 800, prefs={"text": text, "v": 2} if text != "100" else None)
            self.addCleanup(ctx.close)
            self.look(ctx.new_page(), text, widths)
            ctx.close()

    def look(self, page, text: str, widths: tuple) -> None:
        for path in (longest_events("en", 1)[0], "es/" + longest_events("es", 1)[0], *low_events()):
            page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for width in widths:
                page.set_viewport_size({"width": width, "height": 800})
                page.evaluate(SETTLED)
                got = page.evaluate(LINES)
                left, _, k = got["at"]                                      # (k: how often 520 px go into its width)
                with self.subTest(page=path, width=width, text=text):
                    self.assertTrue(got["wide"])
                    self.assertGreater(left + 520 * k, width, "the leaves go on to the window's edge")
                    low = max(got["ends"], max(line[3] for line in got["lines"]))        # (a long title ends lower than the bunch)
                    self.assertGreater(got["height"] - got["ends"], 4, "the bunch is whole")
                    self.assertLess(got["height"] - low, 64 * int(text) / 100, "the hero ends under the bunch, or under the words")
                    self.assertGreater(got["ends"], 270)
                    if width < 1900 and text == "100":
                        self.assertTrue(40 < got["bunch"] - max(line[1] for line in got["lines"]) < 330, "right after the words")


class Words(unittest.TestCase):
    SETTINGS = (("100", "normal"), ("115", "normal"), ("150", "normal"), ("100", "relaxed"), ("150", "relaxed"))
    # (as app.js sets them on <html> when the reader chooses them)
    SET = """([text, spacing]) => { const d = document.documentElement; d.dataset.text = text; d.dataset.spacing = spacing;
      d.classList.toggle("gv-prefs", text !== "100" || spacing === "relaxed"); }"""

    def test_nor_one_of_a_longer_title(self):
        # (the committee can name an event anything: "Commemoration Lunch" was cut in two at 320 and 360 px)
        ctx = new_context(320, 740)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        for lang in ("en", "es"):
            page.goto(S["server"].address(("es/" if lang == "es" else "") + longest_events(lang, 1)[0]), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for title in (*SAMPLES[lang], *WIDEST[lang], *(("Commemoration Lunch — Duncanville",) if lang == "en" else ())):
                page.evaluate("(t) => { document.querySelector('.gv-hero-title > span:last-child').textContent = t; }", title)
                for text, spacing in self.SETTINGS:
                    page.evaluate(self.SET, [text, spacing])
                    for width in (320, 360, 390, 640, 768):
                        page.set_viewport_size({"width": width, "height": 740})
                        page.evaluate(SETTLED)
                        with self.subTest(title=title, width=width, text=text, spacing=spacing):
                            self.assertEqual(page.evaluate(CUT), [])
                            got = page.evaluate(LINES)
                            self.assertLess(max(line[1] for line in got["lines"]), width, "whole on the screen")
                            self.assertEqual(on_the_grapes(got), [])
                            self.assertFalse(page.evaluate(ALONE), "the title's icon on a line of its own")

    def test_no_word_of_a_title_is_cut_in_two(self):
        # beside the grapes a phone's line is short: "Accessibilit | y" it said, with larger text or relaxed spacing
        pages, seen = long_words(), 0
        self.assertGreater(len(pages), 8)
        ctx = new_context(320, 740)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        for path in pages:
            page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for text, spacing in self.SETTINGS:
                page.evaluate(self.SET, [text, spacing])
                for width in (320, 360, 390, 640):
                    page.set_viewport_size({"width": width, "height": 740})
                    page.evaluate(SETTLED)
                    seen += 1
                    with self.subTest(page=path, width=width, text=text, spacing=spacing):
                        self.assertEqual(page.evaluate(CUT), [])
        self.assertGreater(seen, 160)


class Whole(unittest.TestCase):
    def test_no_gap_between_the_words_and_the_buttons(self):
        # the room that the words leave the phone's bunch was kept free on every computer too, for no bunch at all: the
        # buttons of nearly every page stood 60 to 90 px too low; and in a window 600 px wide they waited 100 to 170 px under
        # the words, below a bunch as large as a tablet's
        ctx = new_context(1280, 800)
        self.addCleanup(ctx.close)
        page, seen = ctx.new_page(), 0
        for path in ("", "events/", "gvr/", "listen/", "es/shop/", *longest_events("en", 1), *low_events()):
            page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
            page.evaluate("document.fonts.ready.then(() => 1)")
            for width in (390, 480, 540, 600, 768, 1023, 1024, 1280, 1920):
                page.set_viewport_size({"width": width, "height": 800})
                page.evaluate(SETTLED)
                gap = page.evaluate("""() => { const b = document.querySelector(".gv-hero-copy > .gv-hero-body"), a = b && b.previousElementSibling;
                  return b && b.getBoundingClientRect().height ? b.firstElementChild.getBoundingClientRect().top - a.getBoundingClientRect().bottom : null; }""")
                if gap is None:
                    continue
                seen += 1
                with self.subTest(page=path, width=width):
                    self.assertTrue(8 < gap < (64 if width < 640 else 36), f"{gap} px")       # (buttons under the bunch there)
        self.assertGreater(seen, 45)

    def test_the_heros_lower_edge_never_cuts_the_bunch(self):
        ctx = new_context(1366, 500)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        for path in ("", "games/", "events/", "search/", "photos/", longest_events("en", 1)[0], *low_events()):
            page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
            for width, height in ((390, 844), (700, 900), (820, 1180), (740, 360), (1093, 500), (1366, 500), (1280, 800), (1920, 1080), (2560, 1300)):
                page.set_viewport_size({"width": width, "height": height})
                page.evaluate(SETTLED)
                got = page.evaluate(LINES)
                with self.subTest(page=path, window=f"{width}x{height}"):
                    self.assertLess(got["ends"], got["height"])


    def test_nor_with_larger_text(self):
        # (the big bunch grew with the text, the hero did not: at 115 % it was cut 24 px above its end on an event's page, at
        # 130 and 150 % 30 px above it on every page)
        for text in ("115", "130", "150"):
            ctx = new_context(1024, 800, prefs={"text": text, "v": 2})
            self.addCleanup(ctx.close)
            page = ctx.new_page()
            for path in (*low_events(), "games/", "es/shop/"):
                page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
                for width in (390, 820, 1024, 1440, 1920):
                    page.set_viewport_size({"width": width, "height": 800})
                    page.evaluate(SETTLED)
                    got = page.evaluate(LINES)
                    with self.subTest(page=path, text=text, width=width):
                        self.assertLess(got["ends"], got["height"])
            ctx.close()

    def test_homes_cards_leave_the_bunch_free(self):
        for lang in ("en", "es"):
            for text in ("100", "115"):
                ctx = new_context(1280, 800, lang=lang, prefs={"text": text, "v": 2} if text != "100" else None)
                self.addCleanup(ctx.close)
                page = ctx.new_page()
                page.goto(S["server"].address("es/" if lang == "es" else ""), wait_until="load", timeout=60_000)
                page.evaluate("document.fonts.ready.then(() => 1)")
                # (at 115 % the words and the cards leave less room between them below 1440px. Small laptops: as much as there
                # is room for beside the words, in Spanish less than in English)
                for width in (1100, 1180, 1280, 1366, 1440, 1503, 1512, 1535, 1536, 1600, 1680, 1792, 1919, 1920, 2560)[4 if text == "115" else 0:]:
                    page.set_viewport_size({"width": width, "height": 800})
                    page.evaluate(SETTLED)
                    got = page.evaluate(LINES)
                    card = page.evaluate("document.querySelector('.gv-hero-aside').getBoundingClientRect().left")
                    # the bunch: .2553 to .3766 of the picture's width (its place on the sheet: live-wide.json, "main")
                    wide = page.evaluate("Math.max(...getComputedStyle(document.querySelector('.gv-hero')).backgroundSize.split(', ').map(parseFloat).filter(Boolean))") * .1213
                    with self.subTest(lang=lang, text=text, width=width):
                        self.assertGreater((card - got["bunch"]) / wide, .74 if width > 1100 else .5, "how much of the bunch is to be seen left of the cards")


class Kept(unittest.TestCase):
    def test_the_old_canvas_does_not_make_the_hero_grow(self):
        ctx = new_context(390, 844)
        self.addCleanup(ctx.close)
        page = open_page(ctx, "shop/")
        # what a page of before round 56 has: a <canvas> first in the hero, sized to it by a script whenever it changes
        was, now, shown = page.evaluate("""async () => {
          const hero = document.querySelector(".gv-hero"), was = hero.offsetHeight, c = document.createElement("canvas");
          c.className = "gv-hero-canvas";
          hero.prepend(c);
          const fit = () => { c.width = hero.offsetWidth; c.height = hero.offsetHeight; c.style.height = hero.offsetHeight + "px"; };
          new ResizeObserver(fit).observe(hero); fit();
          await new Promise((r) => setTimeout(r, 600));
          return [was, hero.offsetHeight, getComputedStyle(c).display];
        }""")
        self.assertEqual((now, shown), (was, "none"))


class Readable(unittest.TestCase):
    def test_against_the_pixels_behind(self):
        for lang, path, width, height, *text in (("en", "", 1440, 900), ("en", "", 1100, 800), ("en", "", 390, 844), ("es", "", 1440, 900),
                                          ("es", "", 390, 844), ("en", "photos/", 1440, 900), ("en", "photos/", 390, 844),
                                          ("es", "photos/", 1536, 860), ("en", "events/", 844, 390), ("en", "events/", 1440, 900),
                                          ("en", low_events()[0], 1280, 500), ("en", low_events()[-1], 1440, 500), ("en", "gvr/", 1440, 500),
                                          ("es", "meetings/", 1440, 500), ("es", "meetings/", 1280, 900, "115"),
                                          ("es", "meetings/", 1180, 900, "115")):
            with self.subTest(page=f"{lang}/{path}", width=width, text=text):
                ctx = new_context(width, height, lang=lang, prefs={"text": text[0], "v": 2} if text else None)
                self.addCleanup(ctx.close)
                page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                bottom = page.evaluate("document.querySelector('.gv-hero').getBoundingClientRect().bottom")
                page.set_viewport_size({"width": width, "height": max(height, int(bottom) + 40)} if height > 512 else {"width": width, "height": height})
                low, looked_at = too_faint(page)
                self.assertGreater(looked_at, 8)
                self.assertEqual(low, [])
                if path == "meetings/":   # (the vine hangs further right there: not so far that the window's edge cuts its bunch)
                    self.assertGreaterEqual(width - page.evaluate(LINES)["bunch"], 215)


class Motion(unittest.TestCase):
    GLOW = "(() => { const c = getComputedStyle(document.querySelector('.gv-hero'), '::before'); return [c.animationName, c.animationIterationCount]; })()"

    def test_the_glow_only_where_it_may_move(self):
        ctx = new_context(1440, 900)
        self.addCleanup(ctx.close)
        page = open_page(ctx, "")
        self.assertEqual(page.evaluate(self.GLOW)[0], "none", "the device asks for less motion")
        page.emulate_media(reduced_motion="no-preference")
        self.assertEqual(page.evaluate(self.GLOW), ["gv-dusk", "3"])
        for name, value in (("data-motion", "reduce"), ("data-contrast", "high"), ("data-saver", "on")):
            with self.subTest(setting=name):
                was = page.evaluate("([k, v]) => { const d = document.documentElement, w = d.getAttribute(k); d.setAttribute(k, v); return w; }", [name, value])
                self.assertEqual(page.evaluate(self.GLOW)[0], "none")
                page.evaluate("([k, v]) => document.documentElement.setAttribute(k, v)", [name, was])
        page.set_viewport_size({"width": 390, "height": 844})
        self.assertEqual(page.evaluate(self.GLOW)[0], "none", "a phone's picture is still")


if __name__ == "__main__":
    unittest.main()
