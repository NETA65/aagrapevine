"""Round 56 (December 2026) · the hero's grapevine picture, on every page. The owner: the banner's graphics looked "as if
they were coded in 90's" and were "not optimized properly". Until then a script drew grapes, leaves and string lights
on a <canvas>, on every page and again and again; since then a page starts with one prepared picture, a CSS background
(main.css "PAGE HERO"), made by scripts/dev/hero_art, and the live vine takes its place (tests/test_r56_live.py). What the
files must keep to (what a browser shows of it — which picture is asked for, the words clear of the vine —:
tests/browser/test_r56_hero.py):

  * Files    — two still pictures (wide, phone), each as AVIF and as WebP, of the size main.css counts with, and light: at
               most 100 KB for a computer, 45 KB for a phone; beside them the live vine's files and nothing else.
  * Css      — main.css names exactly these files, by the version of what is in them, AVIF first where the browser can
               choose; the picture never with Data
               saver on unless the reader asked for pictures, none in forced colours (and a browser that has never heard
               of them still gets the picture); paper gets no art; the glow moves by opacity alone, in steps, stops by
               itself and never starts for a reader who wants less motion; a page kept offline from before, which still
               brings the old <canvas>, does not grow. The live vine's canvas lies on the picture and under the words,
               takes its place from the same rules, catches no click and is not printed.
  * Early    — the head's first script asks for the picture main.css will use: by the same widths and reading settings,
               AVIF only where main.css would take the AVIF, not in forced
               colours, not with Data saver on (run in Node).
  * OldScript — the old script and its <canvas> are gone, from the pages, the app shell and the guides' lists.
  * Source   — the picture can be made again: the scripts are there, name no folder of somebody's computer, write to the
               site's folder and agree with main.css about where the main bunch hangs.

    python -m unittest tests.test_r56_hero -v
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

IMG = ROOT / "src" / "assets" / "img" / "hero"
ART = ROOT / "scripts" / "dev" / "hero_art"
# name: (width, height in px, width it is shown at in CSS px, most bytes)
PICTURES = {"vine-wide": (2820, 1080, 1880, 100_000), "vine-phone": (1300, 1700, 520, 45_000)}


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def version(files: str) -> str:
    """What the files hold, in 8 characters (scripts/dev/hero_art/live.py writes it into the site's sources)."""
    both = hashlib.sha256()
    for f in sorted(IMG.glob(files)):
        both.update(f.name.encode() + f.read_bytes())
    return both.hexdigest()[:8]


def rules(css: str) -> str:
    """The stylesheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def body(css: str, head: str) -> str:
    """What stands between the { } of the first rule or at-rule that starts with `head`."""
    at = css.index(head)
    start = css.index("{", at + len(head) - 1)
    depth = 0
    for i in range(start, len(css)):
        depth += {"{": 1, "}": -1}.get(css[i], 0)
        if depth == 0:
            return css[start + 1:i]
    raise AssertionError(f"{head}: never closed")


SCREEN = "@media screen {"
WITH_PICTURES = ':root:is(:not([data-saver="on"]), .pwa-imgs, .hero-kept) :is(.gv-hero, .page-hero) {'


class Files(unittest.TestCase):
    def test_the_files_of_the_right_kind_and_weight(self):
        self.assertEqual(sorted(p.name for p in IMG.iterdir()),
                         sorted([f"{n}.{e}" for n in PICTURES for e in ("avif", "webp")]
                                + [f"live-{n}.{e}" for n in ("wide", "phone") for e in ("avif", "webp", "json")]))
        for name, (_w, _h, _shown, most) in PICTURES.items():
            for ext, mark in (("avif", b"ftypavif"), ("webp", b"WEBP")):
                with self.subTest(file=f"{name}.{ext}"):
                    data = (IMG / f"{name}.{ext}").read_bytes()
                    self.assertIn(mark, data[:16])
                    self.assertGreater(len(data), 4_000)
                    self.assertLessEqual(len(data), most)

    def test_the_size_main_css_counts_with(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        for name, (w, h, _shown, _most) in PICTURES.items():
            with self.subTest(file=name), Image.open(IMG / f"{name}.webp") as im:
                self.assertEqual(im.size, (w, h))


class Css(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = rules(read("src", "assets", "css", "main.css"))
        cls.screen = body(cls.css, SCREEN)
        cls.on = body(cls.screen, WITH_PICTURES)

    def test_it_names_the_files_that_are_there(self):
        named = re.findall(r'url\("(\.\./img/hero/[^"?]+)\?v=\w+"\)', self.css)
        # relative to /assets/css/main.css, like the fonts: the build adds its path prefix to the pages only
        self.assertEqual(len(named), 6)
        self.assertEqual({n.rsplit("/", 1)[1] for n in named}, {p.name for p in IMG.glob("vine-*")})
        self.assertNotRegex(self.css, r"url\([\"']?/?assets/img/hero")
        for var, name in (("corner", "vine-phone"), ("wide", "vine-wide")):
            with self.subTest(picture=name):
                # with the version of what they hold: browsers and the site's worker keep a picture, and a new one under the
                # old address came with the new layout only to those who had never been here (build.py writes it)
                v = "?v=" + version(name + ".*")
                self.assertIn(f'--{var}: image-set(url("../img/hero/{name}.avif{v}") type("image/avif"), '
                              f'url("../img/hero/{name}.webp{v}") type("image/webp"));', self.on)
                self.assertIn(f'--{var}: url("../img/hero/{name}.webp{v}");', self.on)

    def test_a_picture_only_where_it_may_be(self):
        # every address stands inside "no Data saver, or pictures asked for, or kept while offline (pwa.js keepHero)"
        self.assertEqual(self.css.count("../img/hero/"), self.on.count("../img/hero/"))
        self.assertEqual(self.on.count("../img/hero/"), 6)
        self.assertEqual(self.css.count(SCREEN), 1)
        # …and forced colours take it away by a rule of their own: "(forced-colors: none)" around it would be false in a
        # browser that does not know the question (Safari 15), which then got no picture at all
        self.assertIn("@media (forced-colors: active) { .gv-hero, .page-hero { background-image: none !important; --beside: 0px !important; } }", self.css)
        self.assertNotIn("forced-colors", self.screen)

    def test_which_picture_where(self):
        # the corner picture everywhere, the wide one only from 64rem (130 and 150 % text: 90rem; on Home, whose cards
        # would hide the bunch, 120rem), never with relaxed spacing — the early request says the same (Early). An event's own page like
        # every other (the owner, of the small corner bunch that it had: "the canvas feel different on individual events page")
        # (--scene names the same picture to the live vine's script)
        self.assertRegex(self.on, r"--scene: phone;\s*--art: var\(--corner\);")
        wide = re.findall(r"@media \(width >= (\d+)rem\) \{\s*(:root[^{]*)\{\s*--scene: wide; --art: var\(--wide\);", self.screen)
        saver = ':root:is(:not([data-saver="on"]), .pwa-imgs, .hero-kept)'
        large = saver.replace(":root", ":root:where(.gv-prefs)") + ':not([data-spacing="relaxed"]):is([data-text="130"], [data-text="150"]) '
        self.assertEqual([(w, sel.strip()) for w, sel in wide], [
            ("64", saver + ':not([data-spacing="relaxed"], [data-text="130"], [data-text="150"]) :is(.gv-hero, .page-hero)'),
            ("90", large + ":is(.gv-hero, .page-hero):not(.gv-hero--split)"), ("120", large + ".gv-hero--split")])
        self.assertEqual((self.css.count("var(--wide)"), self.css.count("--scene: wide"), self.css.count("--scene:")), (3, 3, 4))

    def test_a_kept_page_with_the_old_canvas_does_not_grow(self):
        # the worker keeps a page's old script longer than its old stylesheet (sw-core.js CARRY_COPIES): the old canvas in
        # the new stylesheet's hands was a block in the flow, sized to the hero by the script — which made the hero taller,
        # and so on without end
        rest = ".gv-hero > *, .page-hero > * { position: relative; z-index: 3; }"
        gone = ".gv-hero > canvas:not(.hero-live), .page-hero > canvas:not(.hero-live) { display: none; }"
        self.assertLess(self.css.index(rest), self.css.index(gone))

    def test_the_live_vine_lies_between_the_picture_and_the_words(self):
        live = body(self.css, ".gv-hero > .hero-live, .page-hero > .hero-live {")
        for rule in ("position: absolute; inset: 0; z-index: 0;", "pointer-events: none;", "background: none no-repeat var(--art-at);", "opacity: 0;"):
            self.assertIn(rule, live)
        self.assertIn(".is-live > .hero-live { opacity: 1; }", self.css)
        # what makes the words readable lies on both, the still picture and the live one: in ::after, never in the background
        after = body(self.css, ".gv-hero::after, .page-hero::after {")
        self.assertIn("var(--shade, none)", after)
        self.assertEqual(self.css.count("var(--shade"), 1)
        self.assertIn("@media print { .gv-hero > .hero-live, .page-hero > .hero-live { display: none; } }", self.css)

    def test_paper_gets_no_art(self):
        self.assertIn(".gv-hero, .page-hero { min-height: 0; padding: 0 0 1rem; background: none; color: #000; }", self.css)
        self.assertIn(".gv-hero::before, .gv-hero::after, .page-hero::before, .page-hero::after { display: none; }", self.css)

    def test_the_glow_is_opacity_alone_and_stops(self):
        self.assertEqual(body(self.css, "@keyframes gv-dusk {").strip(), "from { opacity: .2; }")
        uses = re.findall(r"animation: gv-dusk ([^;]+);", self.css)
        # half a minute, then it rests; in steps too small to see (a smooth change redraws the hero at the screen's full rate)
        self.assertEqual(uses, ["10s steps(24) 3 alternate both"])
        glow = body(self.css, "@media screen and (width >= 64rem) and (forced-colors: none) {")
        self.assertIn("@media (prefers-reduced-motion: no-preference) { animation: gv-dusk", glow)
        self.assertIn(':root:is(:not([data-saver="on"]), .pwa-imgs, .hero-kept):not([data-contrast="high"])', glow)
        self.assertRegex(glow, r':root\[data-motion="reduce"\] :is\(\.gv-hero, \.page-hero\)::before \{ animation: none !important; \}')
        # once the live vine is there with lamps of its own, it comes to rest, smoothly (without !important the rule above wins)
        self.assertIn(".is-live:is(.gv-hero, .page-hero)::before { animation: gv-lit .7s linear !important; }", self.css)
        self.assertEqual(body(self.css, "@keyframes gv-lit {").strip(), "from { opacity: .25; }")


class Early(unittest.TestCase):
    def script(self, page: str = "") -> str:
        """The head's first script as a page gets it: "home", or any other."""
        base = re.sub(r"\{#.*?#\}", "", read("src", "_includes", "layouts", "base.njk"), flags=re.S)
        script = re.search(r"<script>(.*?)</script>", base[base.index("<head>"):], re.S).group(1)
        script, n = re.subn(r'\{% if "gv-hero--split" in \(content or ""\) %\}(.*?)\{% endif %\}', r"\1" if page == "home" else "", script, flags=re.S)
        self.assertEqual(n, 1)
        script = re.sub(r"\{% if .*?%\}.*?\{% endif %\}", "", script, flags=re.S)
        script = re.sub(r"\{\{ '([^']+)' \| url \}\}", r"\1", script)
        self.assertNotRegex(script, r"\{[{%#]")
        return script

    def test_the_picture_main_css_will_use(self):
        r = run_js(self, r"""
const run = (js, prefs, avif, conn) => {
  const attrs = {}, links = [], names = [];
  const d = { setAttribute: (k, v) => { attrs[k] = String(v); }, getAttribute: (k) => (k in attrs ? attrs[k] : null), classList: { add: (n) => names.push(n) } };
  const document = { documentElement: d, head: { appendChild: (l) => links.push(l) }, createElement: () => ({}) };
  const CSS = { supports: (p, v) => avif && p === "background" && v.startsWith("image-set(") && v.includes('type("image/avif")') };
  new Function("document", "navigator", "localStorage", "matchMedia", "CSS", js)(document, { connection: conn || {}, onLine: !(conn && conn.off) },
    { getItem: () => (prefs ? JSON.stringify(prefs) : null) }, () => ({ matches: false }), avif === null ? undefined : CSS);
  if (conn && conn.off) return [attrs["data-saver"], names.includes("hero-kept")];
  return links.filter((l) => l.as === "image").map((l) => [l.rel, l.type, l.href.replace("/assets/img/hero/", ""), l.media]);
};
const { page, home } = input;
out({ page: run(page, null, true), text: run(page, { text: "130" }, true), large: run(page, { text: 150 }, true), small: run(page, { text: "115" }, true),
      relaxed: run(page, { spacing: "relaxed" }, true), old: run(page, null, false), older: run(page, null, null),
      saver: run(page, { saver: "on" }, true), auto: run(page, null, true, { saveData: true }),
      home: run(home, null, true), homeText: run(home, { text: 130 }, true), homeRelaxed: run(home, { spacing: "relaxed" }, true),
      offline: [run(page, null, true, { off: 1 }), run(page, { saver: "off" }, true, { off: 1, saveData: true }), run(page, { saver: "on" }, true, { off: 1 }), run(page, null, true, { off: 1, saveData: true })] });
""", data={"page": self.script(), "home": self.script("home")}, needs_modules=False)

        phone, wide = ("?v=" + version(f"vine-{name}.*") for name in ("phone", "wide"))        # the very address in main.css

        def links(step, ext="avif"):
            kind = "image/" + ext
            return [["preload", kind, "vine-phone." + ext + phone, f"(max-width: {step - .02:.2f}rem) and (forced-colors: none)"],
                    ["preload", kind, "vine-wide." + ext + wide, f"(min-width: {step}rem) and (forced-colors: none)"]]
        never = 9999        # no screen is that wide: the corner picture at every width
        for case, want in {"page": links(64), "small": links(64), "text": links(90), "large": links(90), "relaxed": links(never),
                           "old": links(64, "webp"), "older": links(64, "webp"), "saver": [], "auto": [],
                           "home": links(64), "homeText": links(120), "homeRelaxed": links(never)}.items():
            with self.subTest(case=case):
                self.assertEqual(r[case], want)
        # opened offline the hero has its picture from the first moment (keepHero() in pwa.js comes a second later), but not
        # for a visitor who asked for Data saver
        self.assertEqual(r["offline"], [["on", True], ["off", True], ["on", False], ["on", False]])
        # AVIF or WebP by the very question main.css asks
        self.assertIn('@supports (background: image-set(url("a") type("image/avif"))) {', read("src", "assets", "css", "main.css"))
        self.assertIn("""CSS.supports("background", 'image-set(url("a") type("image/avif"))')""", self.script())


class OldScript(unittest.TestCase):
    def test_the_drawing_script_is_gone(self):
        self.assertFalse((ROOT / "src" / "assets" / "js" / "hero-canvas.js").exists())
        files = [*(ROOT / "src").rglob("*.njk"), *(ROOT / "src").rglob("*.js"), *(ROOT / "src").rglob("*.css"),
                 *(ROOT / "eleventy").rglob("*.js"), ROOT / "eleventy.config.js"]
        self.assertGreater(len(files), 100)
        for f in files:
            with self.subTest(file=str(f.relative_to(ROOT))):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"hero-canvas|GVHeroArt|grapevineCanvas")
        hero = read("src", "_includes", "macros", "ui.njk")
        hero = hero[hero.index("{% macro pageHero("):]
        self.assertNotIn("<canvas", hero[:hero.index("{% endmacro %}")])


class Source(unittest.TestCase):
    def test_the_picture_can_be_made_again(self):
        names = {p.name for p in ART.iterdir() if p.is_file()}
        self.assertLessEqual({"README.md", "build.py", "composition.py", "scenes.py", "leafmaps.py", "geometry.py",
                              "materials.py", "vine.py", "compose.py", "live.py"}, names)
        for f in ART.glob("*.py"):
            text = f.read_text(encoding="utf-8")
            with self.subTest(file=f.name):
                compile(text, f.name, "exec")
                self.assertNotRegex(text, r"(?i)[a-z]:[\\/]+users|/home/|/__art/")
        self.assertIn('SITE = HERE.parents[2] / "src" / "assets" / "img" / "hero"', read("scripts", "dev", "hero_art", "build.py"))
        self.assertIn("work/", (ART / ".gitignore").read_text(encoding="utf-8").split("\n"))     # the renders stay out of git

    def test_it_agrees_with_main_css(self):
        numbers = read("scripts", "dev", "hero_art", "composition.py")
        width, height, scale = map(float, re.search(r"WIDE = Canvas\((\d+), (\d+), ([\d.]+)\)", numbers).groups())
        anchor = float(re.search(r"^ANCHOR = (\d+)", numbers, re.M).group(1))
        self.assertEqual((width * scale, height * scale, width),
                         tuple(map(float, PICTURES["vine-wide"][:3])))
        css = rules(read("src", "assets", "css", "main.css"))
        shares = re.findall(r"var\(--vine\) - var\(--wide-w\) \* (\d*\.\d+)\)", css)
        self.assertEqual(len(shares), 3)        # the usual place, a short window's, and an event's own page
        for share in shares:
            self.assertAlmostEqual(float(share), anchor / width, places=3)
        self.assertIn(f"--wide-w: max(var(--art-rem) * {width / 16:g},", css)
        # the phone's: how large it was made; and its bunch, that the words keep clear of (live-phone.json: where every grape is)
        width, height, scale = map(float, re.search(r"PHONE = Canvas\((\d+), (\d+), ([\d.]+)\)", numbers).groups())
        self.assertEqual((width * scale, height * scale, width), tuple(map(float, PICTURES["vine-phone"][:3])))
        data = json.loads((IMG / "live-phone.json").read_text(encoding="utf-8"))
        self.assertEqual((data["width"], data["height"]), (width, height))
        left, low = min(g[0] - g[3] for g in data["grapes"]), max(g[1] + g[3] for g in data["grapes"])
        room, down, up = (float(re.search(rf"var\(--corner-w\) \* (\.\d+){after}", css).group(1)) for after in
                          (r" \+ 12px - var\(--edge\)", r" \+ 8px - var\(--hero-pad-top\)", r"\) / var\(--corner-w\)"))
        self.assertAlmostEqual(room, 1 - left / width - .02, delta=.01)           # (.02: the picture goes on beyond the window's edge)
        self.assertAlmostEqual(down, low / width - up, delta=.01)


if __name__ == "__main__":
    unittest.main()
