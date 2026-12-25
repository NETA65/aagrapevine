"""Round 50 · the site's chrome (base layout, header, footer, the shared styles and scripts, the offline worker, the 404
page, the forwarding stubs) — the round-50 audit's fixes, checked on a BUILT site and in Node:

  * FirstVisitLight  — every stand-alone forwarding page (the Library's and the Portfolio's old addresses too) starts light
                       whatever the device's setting, "only light" so a browser's own darkening leaves it alone; a saved
                       dark choice still applies (light-1, light-2). main.css's light theme is "only light" too.
  * Chrome           — the header's buttons keep to the right while the nav waits at larger text (.site-actions), the
                       Menu button says "Menu" / "Menú" from 1024px, the drawer and the Aa panel clear an iPhone's notch,
                       the page gutter is never inside the safe area, the footer starts with "Back to top", keeps 44px
                       links on touch screens and draws its icon from the 96 px file (screens-1/3/7/8, scroll-8,
                       perf-10).
  * Styles           — one rule locks the page behind any modal dialog, the scrollbar's room is kept while a lock hides it
                       (app.js measures it), short screens get a
                       short hero, touch screens get 16px form fields, chip rows show a thin scrollbar with a mouse,
                       headings and wrapped button labels wrap evenly, small print is 12px (scroll-2/5/7, screens-2/10,
                       uiux-4/10/11).
  * Arrival          — <html> is not scroll-smooth while the page opens (scroll-4).
  * ArrivalScript    — app.js turns it on at the first tap / key; the drawer closes on Back where the browser has a
                       CloseWatcher (scroll-4, scroll-6). It reads only app.js: no build needed, so it runs in CI's offline
                       job too.
  * Worker           — sw.js goes out without sw-core.js's comments (its CONFIG still JSON); with the browser's data
                       saver only the required shell comes at install; the files "Save key pages" keeps are never
                       trimmed by the data cache's cap (perf-6, perf-7).
  * NotFound         — a broken Spanish address gets the root 404 page in Spanish first: title, hero, search card (to
                       /es/search/), the popular pages; the card under the hero then says it in English (crawl-4, uiux-6,
                       search-12). Every address with the build's own path prefix (site_base(): "/" or "/aagrapevine/").
  * FutureParts      — a part of a page written for a moment to come (ui.when, hidden) is data-nosnippet (ai-6; Google
                       honours it on span / div / section only — see the test).

  Round 50's second pass:
  * PaperAddress     — every page but "Page not found" and the offline page prints its own address in the header
                       ("grapevine.neta65.org/events/…", paperUrl of its canonical address; hidden on the screen), and
                       on paper the logo and name keep their width beside it, never cut (print-4).
  * HeaderLine       — the header's committee line is 12px (text-xs), no longer 10.56px (screens-9).
  * ForcedColours    — in forced colours the current page in the drawer and the dropdowns gets a Highlight outline, the
                       Watch dialog an edge (a11y-3).
  * LanguageWords    — a language pill ("ES" / "EN") is for the eye; a screen reader hears "Originally in Spanish" …
                       (ui.langPill, the offline page's saved list) (a11y-7); a hero aside's pictures are aria-hidden
                       (the link's title names it) (a11y-8).
  * DriveButtons     — About's and the corner's Drive players: the Play button's name starts with its words ("Play
                       5:16 — the video “…”"), a hidden "Stop the video" line under each box (a11y-5, a11y-1); the
                       corner's two small links are 24px tall (a11y-6).
  * SiteMediaScript  — app.js in the pretend page: Play puts Drive's frame in with tabindex -1 and gives the focus to
                       Stop, never to the frame; Stop and Escape take it out and give the focus back to Play; the booth's
                       frame is out of the Tab order too (a11y-1). No build needed.
  * ContrastAuto     — contrast "Follow my device" (the default): base.njk's head script and app.js give data-contrast
                       "high" while the device asks for more contrast, follow a change, and a saved Normal / High wins
                       — a "normal" saved before round 50 (no v: 2, the old default every save carried) does not; the
                       Accessibility page's "High contrast" button reads the contrast in effect (a11y-11). No build.
  * PrintFolds       — a browser without ::details-content opens the closed FAQ answers, "more" parts, booth how-to and
                       volume prices for the printout and closes them after it (print-8, the script's part). No build.
  * AaPanelScript    — the Aa panel gives the focus once it is shown (a frame loop, not $nextTick) (engines-1). No build.

    GV_BUILT_SITE=<build> python -m unittest tests.test_r50_chrome -v
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from built_site import SITE, needs_build  # noqa: E402
from fakedom import PAGE_JS  # noqa: E402
from nodejs import run_js  # noqa: E402
from test_pwa_worker import HARNESS_JS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def built(rel: str) -> str:
    return (SITE / rel).read_text(encoding="utf-8")


def i18n(name: str) -> dict:
    return json.loads(read("src", "_i18n", name))


HAVE_BUILD = (SITE / "404.html").is_file() and (SITE / "assets" / "css" / "main.css").is_file()


def site_base() -> str:
    """The build's path prefix, as its pages tell their scripts (base.njk: window.SITE.base): "/" for
    grapevine.neta65.org, "/aagrapevine/" for a github.io copy and the Code check's build (check.yml PATH_PREFIX). The
    checks below compare the build's addresses against it, so they hold on either build (since round 50's review: they
    assumed "/" and missed a 404 script that lost the prefix)."""
    m = re.search(r'window\.SITE = \{[^}]*\bbase: "([^"]*)"', built("index.html"))
    return m.group(1) if m else "/"


# ------------------------------------------------------------------------------------------------- first visit light
@needs_build(HAVE_BUILD, "no build to check")
class FirstVisitLight(unittest.TestCase):
    def test_every_stand_alone_page_starts_light(self):
        """light-1 / light-2: the stand-alone pages (no main.css: the forwarding stubs, meeting/, the past months) never
        follow the device's dark setting, and the forwarding stubs say "only light"."""
        plain, only = [], []
        for p in sorted(SITE.rglob("*.html")):
            s = p.read_text(encoding="utf-8", errors="replace")
            if "/assets/css/main.css" in s or "<style>" not in s:
                continue
            rel = p.relative_to(SITE).as_posix()
            with self.subTest(page=rel):
                self.assertNotIn("prefers-color-scheme", s)
                self.assertNotIn("color-scheme: light dark", s)
                m = re.search(r":root \{ color-scheme: (only light|light);", s)
                self.assertIsNotNone(m, "a light first rule")
                (only if m.group(1) == "only light" else plain).append(rel)
        for old in ("library", "portfolio", "es/library", "es/portfolio", "subscribe", "app"):
            self.assertIn(f"{old}/index.html", only)
        # every one of them "only light" — meeting/ and the past months' pages too (meeting.njk, monthly-past.njk: round 50
        # pass 2): a browser that darkens sites by itself ignores a plain "light"
        self.assertEqual(plain, [])
        self.assertTrue(any(re.fullmatch(r"(es/)?meeting/index\.html", r) for r in only), "meeting/ is checked")

    def test_the_old_library_and_portfolio_keep_a_saved_dark_choice(self):
        for old in ("library", "portfolio", "es/library", "es/portfolio"):
            s = built(f"{old}/index.html")
            with self.subTest(page=old):
                self.assertRegex(s, r':root\[data-theme="dark"\] \{ color-scheme: dark; --paper: #121019;')
                self.assertIn('localStorage.getItem("gvlv-theme")', s)            # forward-fresh.njk applies it

    def test_main_css_light_is_only_light(self):
        css = built("assets/css/main.css")
        self.assertRegex(css, r":root\{[^}]*color-scheme:light only\}")
        self.assertRegex(css, r':root\[data-theme=dark\]\{[^}]*color-scheme:dark\}')
        self.assertIn("color-scheme:light!important", css)                  # (print: light paper)


# ------------------------------------------------------------------------------------------------------------ chrome
@needs_build(HAVE_BUILD, "no build to check")
class Chrome(unittest.TestCase):
    def test_header_actions_and_menu_word(self):
        common = i18n("common.json")
        for path, lang in (("about/index.html", "en"), ("es/about/index.html", "es")):
            s = built(path)
            with self.subTest(lang=lang):
                self.assertIn('<div class="site-actions ml-auto', s)
                btn = re.search(r'<button type="button" x-ref="menuBtn".*?</button>', s, re.S).group(0)
                self.assertIn(f'aria-label="{common["nav.menu"][lang]}"', btn)
                self.assertIn(f'<span class="hidden text-sm font-semibold lg:inline">{common["nav.menu"][lang]}</span>', btn)
                self.assertIn("lg:w-auto", btn)
                drawer = s[s.index('id="mobile-drawer"'):]
                self.assertIn("padding-right: env(safe-area-inset-right)", drawer[:drawer.index("</button>")])
        access = read("src", "assets", "css", "areas", "access.css")
        self.assertIn('[data-spacing="relaxed"]) .site-actions { margin-left: auto; }', access)
        self.assertEqual(access.count(".site-actions { margin-left: 0.5rem; }"), 6, "each width that shows the nav again")
        self.assertIn("calc(0.5rem + env(safe-area-inset-right, 0px))", access)   # the Aa panel

    def test_footer(self):
        common = i18n("common.json")
        base = site_base()
        for path, lang in (("index.html", "en"), ("es/index.html", "es"), ("404.html", "en")):
            s = built(path)
            at = s.index('<footer class="site-footer')
            foot = s[at:s.index("</footer>", at)]
            with self.subTest(page=path):
                # "Back to top" first: a plain link to #main (not floating), never printed
                first = re.search(r'<p class="site-footer-top ([^"]*)"><a class="([^"]*)" href="#main">.*?</a></p>', foot, re.S)
                self.assertIsNotNone(first)
                self.assertLess(foot.index("site-footer-top"), foot.index("site-footer-main"))
                self.assertIn("print:hidden", first.group(1).split())
                self.assertIn(common["footer.back_to_top"][lang], first.group(0))
                # touch screens keep 44px links: compact only with a mouse from 640px
                self.assertNotRegex(foot, r'class="[^"]*\bsm:min-h-0')
                self.assertGreaterEqual(foot.count("sm:pointer-fine:min-h-0"), 20)
                # the icon from the 96 px file
                self.assertIn(f'<img src="{base}assets/img/favicon-96.png" alt="" width="96" height="96" class="size-11 shrink-0"', foot)
                self.assertNotIn("app-icon-192", foot)
        css = built("assets/css/main.css")
        self.assertIn("@media (pointer:fine){.sm\\:pointer-fine\\:min-h-0{min-height:0}", css)

    def test_the_gutter_clears_the_safe_area(self):
        css = re.sub(r",\s+", ",", built("assets/css/main.css"))
        self.assertIn("--gutter:max(clamp(1rem,3.5vw,4.5rem),env(safe-area-inset-left,0px),env(safe-area-inset-right,0px))", css)
        self.assertIn("viewport-fit=cover", built("index.html"))


# ------------------------------------------------------------------------------------------------------------ styles
@needs_build(HAVE_BUILD, "no build to check")
class Styles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = built("assets/css/main.css")

    def test_a_modal_dialog_locks_the_page_and_the_scrollbars_room_is_kept(self):
        self.assertIn(":root:has(dialog:modal){overflow:hidden}", self.css)
        self.assertIn("dialog:modal{overscroll-behavior:contain}", self.css)
        # (scroll-5) the room of the scrollbar a lock hides: measured by app.js, padding while locked — never a gutter kept
        # beside every page (a browser that hides its scrollbars kept 15px blank)
        self.assertNotIn("scrollbar-gutter", self.css)
        for rule in (":root.gv-sbw{padding-right:var(--gv-sbw)}", ":root.gv-sbw .site-header{right:var(--gv-sbw)}",
                     ":root.gv-sbw .gscrollbar-fixer{margin-right:0!important}"):
            self.assertIn(rule, self.css)
        app = read("src", "assets", "js", "app.js")
        self.assertIn('var now = getComputedStyle(root).overflowY === "hidden";', app)
        self.assertIn('attributeFilter: ["open"]', app)

    def test_a_short_screen_has_a_short_hero(self):
        self.assertIn("@media not all and (min-height:32rem){.gv-hero,.page-hero{--hero-min:0px;--hero-pad-top:.75rem}}",
                      self.css)
        # after the width steps (it wins over them)
        self.assertLess(self.css.index(".gv-hero,.page-hero{--hero-min:30rem"), self.css.index("--hero-min:0px"))

    def test_touch_screen_form_fields_are_16px(self):
        self.assertRegex(self.css, r"@media \(pointer:coarse\)\{:is\(input:not\(\[type=checkbox\][^)]*\),select,textarea\)"
                                   r"\{font-size:max\(1rem,1em\)\}\}")
        self.assertIn("@media (pointer:coarse){:is(input,select,textarea):is(.text-xs,.text-sm){font-size:max(1rem,1em)}}", self.css)

    def test_chip_rows_with_a_mouse(self):
        """scroll-7: a thin scrollbar with a mouse — its thumb drawn for Safari's ::-webkit-scrollbar (a styled bar with no
        thumb is invisible) — and no extra room under a row (a row that fits is no taller); the wheel stays the page's."""
        for row in ("chip-row", "chip-row-nowrap"):
            self.assertIn(f"@media (pointer:fine){{.{row}{{scrollbar-width:thin}}.{row}::-webkit-scrollbar{{height:6px;display:block}}"
                          f".{row}::-webkit-scrollbar-thumb{{background:var(--c-faint);border-radius:9999px}}}}", self.css)
        self.assertNotRegex(self.css, r"\.chip-row(-nowrap)?\{[^}]*padding-bottom")
        app = read("src", "assets", "js", "app.js")
        self.assertNotIn('addEventListener("wheel"', app)

    def test_headings_and_buttons_wrap_evenly(self):
        self.assertIn("main :is(h2,h3,h4){text-wrap-style:balance}", self.css)
        for u in ("h-card", "h-section"):
            self.assertRegex(self.css, r"\." + u + r"\{[^}]*text-wrap-style:balance")
        btn = "".join(re.findall(r"\.btn-primary\{[^}]*\}", self.css))
        self.assertIn("text-align:center", btn)
        self.assertIn("text-wrap-style:balance", btn)

    def test_small_print_is_12px(self):
        badge = re.search(r"\.badge-gv\{[^}]*\}", self.css).group(0)
        self.assertIn("font-size:var(--text-xs)", badge)
        for sel in (r"\.gv-hero-eyebrow\{[^}]*\}", r"\.hero-aside-h\{[^}]*\}", r"\.page-nav-label\{[^}]*\}"):
            rule = re.search(sel, self.css).group(0)
            self.assertIn("font-size:.75rem", rule, sel)
        self.assertNotIn("text-[0.7rem]", read("src", "assets", "css", "main.css"))


# ----------------------------------------------------------------------------------------------------------- arrival
@needs_build(HAVE_BUILD, "no build to check")
class Arrival(unittest.TestCase):
    def test_no_smooth_scrolling_while_the_page_opens(self):
        for path in ("index.html", "events/index.html", "es/meetings/index.html", "404.html"):
            html_tag = re.search(r"<html [^>]*>", built(path)).group(0)
            self.assertNotIn("scroll-smooth", html_tag, path)
        self.assertIn(".scroll-smooth{scroll-behavior:smooth}", built("assets/css/main.css"))


class ArrivalScript(unittest.TestCase):
    """app.js itself (no build needed: these run in CI's offline job too)."""

    def test_the_first_tap_or_key_turns_it_on(self):
        app = read("src", "assets", "js", "app.js")
        r = run_js(self, PAGE_JS + r"""
          const p = page({ html: "<main id='main'><a href='#x' id='a'>x</a></main>", scripts: ["src/assets/js/app.js"],
                           globals: { SITE: { lang: "en", base: "/" }, matchMedia: () => ({ matches: false, addEventListener() {} }) } });
          await p.ready();
          const before = p.doc.documentElement.classList.contains("scroll-smooth");
          p.fire(p.doc, "keydown", { key: "Tab" });
          out({ before, after: p.doc.documentElement.classList.contains("scroll-smooth") });""", needs_modules=False)
        self.assertEqual(r, {"before": False, "after": True})
        self.assertIn('evs = ["pointerdown", "keydown"]', app)

    def test_back_closes_the_drawer_where_the_browser_can(self):
        app = read("src", "assets", "js", "app.js")
        watch = app[app.index('this.$watch("drawer"'):]
        watch = watch[:watch.index("/* The drawer is hidden by CSS")]
        self.assertIn("new window.CloseWatcher()", watch)
        self.assertIn("watcher.onclose = function () { watcher = null; self.drawer = false; };", watch)
        self.assertIn("w.destroy()", watch)
        self.assertNotIn("pushState", app)


# ------------------------------------------------------------------------------------------------------------ worker
TRIM_JS = HARNESS_JS + r"""
// "Save key pages for offline" kept 15 presentations; then 30 indexes are opened (search, documents … in both languages)
const w = world();
w.CONFIG.files = Array.from({ length: 15 }, (_, i) => `orientation/presentations/deck-${i}.json`);
for (const f of w.CONFIG.files) w.page(B + f, { body: '{"deck":1}', ct: "application/json" });
await w.run("saveFiles()");
await w.run("trimming.data");
const savedAfterSave = (await w.keys("gvlv-data-v1")).length;
for (let i = 0; i < 30; i++) {
  w.page(B + `index-${i}.json`, { body: `{"i":${i}}`, ct: "application/json" });
  await w.request(B + `index-${i}.json`);
}
await w.run("trimming.data");
const keys = await w.keys("gvlv-data-v1");
const files = w.CONFIG.files.map((f) => ORIGIN + B + f);
R.trim = { savedAfterSave, kept: files.filter((f) => keys.includes(f)).length, indexes: keys.filter((k) => /index-\d+\.json$/.test(k)).length,
           newest: keys.includes(ORIGIN + B + "index-29.json"), oldest: keys.includes(ORIGIN + B + "index-0.json") };
// with the browser's data saver on, the install fetches only the required shell
const lean = world();
shellOnline(lean);
lean.self.navigator.connection = { saveData: true };
R.leanInstall = await lean.lifecycle("install");
R.leanShell = (await lean.keys("gvlv-shell-t1")).map((u) => u.slice(ORIGIN.length)).sort();
R.required = lean.CONFIG.required.slice().sort();
const full = world();
shellOnline(full);
await full.lifecycle("install");
R.fullShell = (await full.keys("gvlv-shell-t1")).length;
R.shellLength = full.CONFIG.shell.length;
out(R);
"""


class Worker(unittest.TestCase):
    def test_saved_files_outlast_the_data_cap(self):
        """perf-6: the 15 files "Save key pages" keeps share the data cache with the indexes a visit keeps, and its cap of
        24 counts only the indexes: all 15 are still there after 30 indexes."""
        r = run_js(self, TRIM_JS, needs_modules=False, env={"PATH_PREFIX": "/aagrapevine/"}, timeout=120)["trim"]
        self.assertEqual(r["savedAfterSave"], 15)
        self.assertEqual(r["kept"], 15)
        self.assertEqual(r["indexes"], 24)
        self.assertEqual((r["newest"], r["oldest"]), (True, False))

    def test_data_saver_installs_only_the_required_shell(self):
        """perf-7: with Save-Data (or 2G) the install fetches only `required`; the rest is kept as pages use it."""
        r = run_js(self, TRIM_JS, needs_modules=False, env={"PATH_PREFIX": "/aagrapevine/"}, timeout=120)
        self.assertEqual(r["leanInstall"], ["fulfilled"])
        self.assertEqual(r["leanShell"], r["required"])
        self.assertEqual(r["fullShell"], r["shellLength"])



# (round 50's acceptance: a class of its own, needs_build, among the Code check's offline checks of its build — as a
# Worker test with a skip of its own it ran nowhere in CI: the Python tests job builds nothing)
@needs_build(HAVE_BUILD, "no build to check")
class WorkerBuilt(unittest.TestCase):
    def test_the_worker_goes_out_without_its_comments(self):
        """perf-7: sw.js = the CONFIG (JSON) + sw-core.js reprinted without its comments (esbuild, no minifying)."""
        sw = built("sw.js")
        head, rest = sw.split("\n", 1)
        self.assertTrue(head.startswith("/* NETA 65 Grapevine / La Viña — service worker, version "))
        cfg = re.match(r"const CONFIG = (\{.*?\n\});\n", rest, re.S)
        self.assertIsNotNone(cfg)
        config = json.loads(cfg.group(1))
        self.assertIn("assets/img/favicon-96.png", " ".join(config["shell"]))
        self.assertNotIn("app-icon-192", " ".join(config["shell"]))
        core = rest[cfg.end():]
        src = read("src", "_includes", "pwa", "sw-core.js")
        self.assertLess(len(core), len(src) * 0.6, "more than half of the file was comments")
        self.assertLessEqual(len(re.findall(r"^\s*//", core, re.M)), 2)
        self.assertNotRegex(core, r"/\*(?! @__PURE__ \*/)")
        for name in ("async function networkFirst(event) {", "async function keptCopy(key) {", "function trim(which) {",
                     "async function saveFiles() {", "const DATA_TIMEOUT = 6e3;"):
            self.assertEqual(core.count(name), 1, name)


# ----------------------------------------------------------------------------------------------------------- 404 page
NF_JS = PAGE_JS + r"""
const run = (path) => {
  const p = page({ url: "https://example.test" + input.base + path, html: input.html, globals: { SITE: { lang: "en", base: input.base } } });
  for (const s of input.scripts) vm.runInContext(s, p.win);
  const $ = p.$;
  const card = $(".nf-popular > li");
  return {
    title: p.doc.title, h1: $(".gv-hero-title").textContent.trim(), h1Lang: $(".gv-hero-title").getAttribute("lang"),
    sub: $(".gv-hero-sub").textContent.trim(), subLang: $(".gv-hero-sub").getAttribute("lang"),
    home: [$("[data-nf-home]").getAttribute("href"), $("[data-nf-home] span").textContent.trim(), $("[data-nf-home]").getAttribute("lang")],
    action: $("form[role=search]").getAttribute("action"), ph: $("#nf-q").getAttribute("placeholder"),
    search: [$("#nf-search-title").textContent.trim(), $("#nf-search-title").getAttribute("lang")],
    otherLine: [$("[data-nf-other-line]").textContent.trim(), $("[data-nf-other-line]").getAttribute("lang")],
    saved: [$(".hero-aside-link").getAttribute("href"), $(".hero-aside-link-label").textContent.trim()],
    other: [$("[data-nf-other]").getAttribute("lang"), $("#nf-other-h").textContent.trim(), $("#nf-other-h + p").textContent.trim(),
            $("[data-nf-other] a").getAttribute("href"), $("[data-nf-other] a span").textContent.trim()],
    lost: $("[data-nf-lost]").textContent.trim(),
    popular: [$("#nf-popular-h").textContent.trim(), $("[data-nf-popular-other]").textContent.trim()],
    card: [card.querySelector("[data-nf-page]").getAttribute("href"), card.querySelector("[data-nf-page]").textContent.trim(),
           card.querySelector("a[hreflang]").getAttribute("href"), card.querySelector("span[lang]").textContent.trim()],
    errors: p.errors.map(String),
  };
};
out({ es: run("es/eventos/asamblea/"), en: run("events/no-such-page/"), word: run("escuela/") });
"""


@needs_build(HAVE_BUILD, "no build to check")
class NotFound(unittest.TestCase):
    """crawl-4 / uiux-6 / search-12: GitHub Pages answers EVERY missing address with the root /404.html."""

    def test_a_broken_spanish_link_gets_spanish_first(self):
        page = built("404.html")
        body = page[page.index("<main"):page.index("</main>")]
        scripts = [m.group(1) for m in re.finditer(r"<script>(\(function \((?:S, b|P, h, b)\).*?)</script>", body, re.S)]
        self.assertEqual(len(scripts), 2, "the hero's and the popular pages'")
        self.assertNotIn("(function (S, b)", built("es/404.html"), "the Spanish file is Spanish first already")
        c, nf = i18n("common.json"), i18n("community.json")
        # every address with the build's own prefix (a github.io copy: /aagrapevine/es/search/, never /es/search/ — the
        # HTML base plugin leaves a script's text alone, so the scripts' addresses must come with it)
        b = site_base()
        r = run_js(self, NF_JS, data={"html": page, "scripts": scripts, "base": b}, needs_modules=False)
        es, en = r["es"], r["en"]
        self.assertEqual(es["errors"], [])
        self.assertEqual(es["title"], f'{nf["community.nf.page_title"]["es"]} · Grapevine / La Viña — NETA 65')
        self.assertEqual((es["h1"], es["h1Lang"]), (nf["community.nf.title"]["es"], "es"))
        self.assertEqual((es["sub"], es["subLang"]), (nf["community.nf.text"]["es"], "es"))
        self.assertEqual(es["home"], [b + "es/", nf["community.nf.home"]["es"], "es"])
        self.assertEqual(es["action"], b + "es/search/")
        self.assertEqual(es["ph"], nf["community.nf.search_ph"]["es"])
        self.assertEqual(es["search"], [nf["community.nf.search_label"]["es"], "es"])
        self.assertEqual(es["otherLine"], [nf["community.nf.search_label"]["en"], "en"])
        self.assertEqual(es["saved"], [b + "es/offline/", nf["community.nf.saved"]["es"]])
        # the card under the hero says it in English now: the Spanish message is never shown twice
        self.assertEqual(es["other"], ["en", nf["community.nf.title"]["en"], nf["community.nf.text"]["en"], b, nf["community.nf.home"]["en"]])
        self.assertEqual(es["lost"], nf["community.nf.still_lost"]["es"])
        self.assertEqual(es["popular"], [nf["community.nf.popular"]["es"], nf["community.nf.popular"]["en"]])
        self.assertEqual(es["card"], [b + "es/whats-new/", c["nav.whats_new"]["es"], b + "whats-new/", c["nav.whats_new"]["en"]])
        # an English address (and one that only starts with "es") stays as built
        for k in ("en", "word"):
            x = r[k]
            self.assertEqual((x["h1"], x["h1Lang"], x["action"], x["home"][0]), (nf["community.nf.title"]["en"], None, b + "search/", b), k)
            self.assertEqual(x["other"][0], "es", k)
            self.assertEqual(x["card"][:2], [b + "whats-new/", c["nav.whats_new"]["en"]], k)
        # (the scripts' own data: no address in it without the prefix — 4 in the hero's, 2 x 9 in the popular pages')
        hrefs = [h for data in re.findall(r"\}\)\((.*?), window\.SITE && window\.SITE\.base\);", "".join(scripts), re.S)
                 for h in re.findall(r'"(?:homeHref|action|savedHref|esHref|enHref)":"([^"]*)"', data)]
        self.assertEqual(len(hrefs), 22, hrefs)
        self.assertEqual([h for h in hrefs if not h.startswith(b)], [])


# ------------------------------------------------------------------------------------------------------ future parts
@needs_build(HAVE_BUILD, "no build to check")
class FutureParts(unittest.TestCase):
    def test_a_part_still_to_come_is_never_quoted(self):
        """ai-6: ui.when's hidden part (the state to come) carries data-nosnippet.

        What this does NOT prove: Google honours data-nosnippet only on span, div and section elements. On the other
        elements ui.when is written on (most of these parts are <p>: the shop's "Book prices changed on January 1,
        2027" notes; then <ul>, <details>, <li>) the attribute is a hint at most — those call sites (shop.njk,
        orientation.njk, monthly-month.njk) can put the words in a <span data-nosnippet> of their own. And text
        extractors that read the raw HTML ignore it whatever the element (ui.njk's comment on the macro)."""
        self.assertIn('{% if w and w.hidden %} data-nosnippet hidden{% endif %}', read("src", "_includes", "macros", "ui.njk"))
        found = 0
        # (hidden="" on a path-prefix build: the HTML base plugin writes the tags out again, empty values spelled out)
        for p in sorted(SITE.rglob("*.html")):
            s = p.read_text(encoding="utf-8", errors="replace")
            for tag in re.findall(r"<[a-z][a-z0-9]*\b[^>]*\bdata-gv-from=[^>]*>", s):
                if re.search(r'\shidden(?:="")?(?=[\s>])', tag):
                    found += 1
                    self.assertIn(" data-nosnippet", tag, p.relative_to(SITE).as_posix())
        if not found:
            self.skipTest("no part to come on this build's pages")


# ==================================================================================================== round 50, pass 2
def html_pages() -> list[Path]:
    return sorted(SITE.rglob("*.html"))


def paper_of(canonical: str) -> str:
    """eleventy.config.js paperUrl for one of the site's own canonical addresses: no scheme, no "www.", the bare host
    for its home page ("grapevine.neta65.org"), the path as written otherwise."""
    m = re.match(r"https?://(?:www\.)?([^/]+)(/.*)?$", canonical)
    host, path = m.group(1).lower(), m.group(2) or "/"
    return host + ("" if path == "/" else path)


@needs_build(HAVE_BUILD, "no build to check")
class PaperAddress(unittest.TestCase):
    """print-4: a printout says where it came from (Safari prints no address of its own)."""

    def test_every_page_prints_its_own_address(self):
        n = 0
        for p in html_pages():
            s = p.read_text(encoding="utf-8", errors="replace")
            if 'class="site-header' not in s:
                continue
            rel = p.relative_to(SITE).as_posix()
            lines = re.findall(r'<span class="site-paper-url ([^"]*)" translate="no" data-nosnippet(?:="")?>([^<]*)</span>', s)
            if rel in ("404.html", "es/404.html", "offline/index.html", "es/offline/index.html"):
                # Page not found: the address missed is not its own; the offline page: the worker shows it in place of
                # any page not saved (pwa.js isFallback), so its own address is not the one asked for either
                self.assertEqual(lines, [], f"{rel} prints no address")
                continue
            canon = re.search(r'<link rel="canonical" href="([^"]+)">', s)
            if not canon:
                continue
            with self.subTest(page=rel):
                self.assertEqual(len(lines), 1, "one address line, in the header")
                cls, text = lines[0]
                self.assertEqual(text, paper_of(canon.group(1)))
                self.assertIn("hidden", cls.split())
                self.assertIn("print:block", cls.split())
                self.assertIn("print:flex-1", cls.split(), "the rest of the row, where it wraps")
                n += 1
        # (a floor that only says the loop above looked at the site's pages: each page is judged where it is read.
        # 200, not the 300 of round 50: the pages of a series' dates leave the build as their days pass — 318 pages
        # on December 23, 2026 with no new event are 298 on February 2, 2027 and 284 on April 10)
        self.assertGreater(n, 200)
        # on paper only (Tailwind's print variant), in the header's row
        css = built("assets/css/main.css")
        self.assertRegex(css, r"@media print\{[^@]*\.print\\:block\{display:block\}")

    def test_the_name_stays_whole_beside_it(self):
        """review of print-4: beside a long address (an event's: 65 characters and more) the name printed "Grapevine /
        La …" — the logo link could shrink (min-w-0) and the name truncates from 640px. On paper the logo keeps its
        width, nothing in it is cut, and the address takes the rest of the row."""
        for path in ("index.html", "es/index.html"):
            s = built(path)
            logo = s[s.index('class="site-logo'):]
            logo_cls = logo[len('class="'):logo.index('"', len('class="'))].split()
            logo = logo[:logo.index("</a>")]
            self.assertIn("site-logo", logo_cls)
            self.assertIn("print:shrink-0", logo_cls, path)
            truncated = [c for c in re.findall(r'<span class="([^"]*)"', logo) if "truncate" in c.split() or "sm:truncate" in c.split()]
            self.assertEqual(len(truncated), 2, "the name and the committee line")
            for cls in truncated:
                self.assertIn("print:overflow-visible", cls.split(), cls)
        css = built("assets/css/main.css")
        for rule in (r"\.print\\:shrink-0\{flex-shrink:0\}", r"\.print\\:flex-1\{flex:1\}", r"\.print\\:overflow-visible\{overflow:visible\}"):
            self.assertRegex(css, r"@media print\{[^@]*" + rule, rule)


@needs_build(HAVE_BUILD, "no build to check")
class HeaderLine(unittest.TestCase):
    def test_the_committee_line_is_12px(self):
        """screens-9: the committee line under the site name (from 640px) — 10.56px until round 50."""
        for path, words in (("index.html", "NETA 65 Committee"), ("es/index.html", "Comité de NETA 65")):
            s = built(path)
            logo = s[s.index('class="site-logo'):]
            logo = logo[:logo.index("</a>")]
            line = re.search(r'<span class="([^"]*)">' + re.escape(words) + "</span>", logo)
            self.assertIsNotNone(line, path)
            cls = line.group(1).split()
            self.assertIn("text-xs", cls)
            self.assertFalse([c for c in cls if c.startswith("text-[")], cls)
            self.assertIn("tracking-[0.1em]", cls)
        self.assertNotIn("text-[0.66rem]", read("src", "_includes", "partials", "header.njk"))


@needs_build(HAVE_BUILD, "no build to check")
class ForcedColours(unittest.TestCase):
    def test_the_current_page_and_the_watch_dialog(self):
        """a11y-3: forced colours drop the pale fill that marks the current page in the drawer and the dropdowns, and the
        Watch dialog had no edge."""
        css = built("assets/css/main.css")
        blocks = re.findall(r"@media \(forced-colors:\s*active\)\{((?:[^{}]*\{[^{}]*\})*)\}", css)
        rules = " ".join(blocks)
        self.assertRegex(rules, r":is\(#mobile-drawer,\[id\^=nav-menu-\]\) a\[aria-current\]:not\(:focus-visible\)\{"
                                r"outline-offset:-2px;outline:2px solid highlight\}")
        self.assertIn(".media-dialog{border:1px solid canvastext}", rules)


# (the lang.* words of ui.langPill: what a title-only "ES" / "EN" pill carried until round 50)
LANG_WORDS = sorted({v[k] for key, v in i18n("common.json").items() if key in ("lang.en", "lang.es") for k in ("en", "es")})


@needs_build(HAVE_BUILD, "no build to check")
class LanguageWords(unittest.TestCase):
    def test_a_language_pill_says_its_words(self):
        """a11y-7: "es" / "en" read out as a word (on a Spanish page "en" is "in"); the meaning was only a tooltip."""
        title_only, said = [], 0
        words = "|".join(re.escape(w) for w in LANG_WORDS)
        for p in html_pages():
            s = p.read_text(encoding="utf-8", errors="replace")
            rel = p.relative_to(SITE).as_posix()
            for m in re.finditer(r'<span class="badge-muted uppercase" title="(' + words + r')"( aria-hidden="true")?>([a-z]{2})</span>'
                                 r'(<span class="sr-only"> \(([^)<]*)\)</span>)?', s):
                if not m.group(2) or not m.group(4):
                    title_only.append(f"{rel}: {m.group(0)[:90]}")
                else:
                    self.assertEqual(m.group(5), m.group(1), rel)
                    said += 1
        self.assertEqual(title_only, [])
        self.assertGreater(said, 20)
        # the offline page's list of saved pages (pwa.js): the code for the eye, the words in the page's language
        pwa = read("src", "assets", "js", "pwa.js")
        self.assertIn("""'<span class="badge-muted uppercase" aria-hidden="true">' + lang + '</span><span class="sr-only" lang="' + LANG + '"> (' +""", pwa)
        self.assertIn('T("in Spanish", "en español")', pwa)

    def test_a_hero_asides_pictures_are_quiet(self):
        """a11y-8: the picture beside a hero aside's link title (a cover, a post) — its alt is for image searches; the
        title names the link, so a screen reader hears it once."""
        n = 0
        for p in html_pages():
            s = p.read_text(encoding="utf-8", errors="replace")
            for img in re.findall(r'<span class="hero-aside-thumb[^"]*">(<img [^>]*>)', s):
                n += 1
                self.assertIn('aria-hidden="true"', img, p.relative_to(SITE).as_posix())
        self.assertGreater(n, 5)


@needs_build(HAVE_BUILD, "no build to check")
class DriveButtons(unittest.TestCase):
    def test_play_says_its_words_first_and_stop_waits_under_the_box(self):
        for path, play, stop in (("about/index.html", "Play", "Stop the video"), ("gvr/index.html", "Play", "Stop the video"),
                                 ("es/about/index.html", "Reproducir", "Detener el video"), ("es/gvr/index.html", "Reproducir", "Detener el video")):
            s = built(path)
            with self.subTest(page=path):
                labels = re.findall(r'<button type="button" class="drive-play"[^>]*aria-label="([^"]*)"', s)
                self.assertEqual(len(labels), 2)
                for lab in labels:
                    # a11y-5: "Play 5:16 — the video “…”" (WCAG 2.5.3: voice control says what it sees)
                    self.assertRegex(lab, r"^" + play + r" \d+:\d\d — ")
                # a11y-1: the site's own Stop, under each box, hidden until Play (app.js), never on paper
                lines = re.findall(r'<p class="drive-stop [^"]*print:hidden" data-gv-media-stopline(?:="")? hidden(?:="")?>'
                                   r'<button type="button" class="btn-secondary btn-sm" data-gv-media-stop(?:="")?>(.*?)</button></p>', s, re.S)
                self.assertEqual(len(lines), 2)
                for ln in lines:
                    self.assertEqual(re.sub(r"<[^>]+>", "", ln).strip(), stop)
                if "gvr" in path:
                    # a11y-6: the corner's two small links, 24px tall at least, a row gap between two rows
                    self.assertEqual(s.count('<p class="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-sm"><a class="link inline-flex min-h-6 items-center"'), 2)


SITE_MEDIA_JS = PAGE_JS + r"""
const box = (id, fid) => `<div class="media-native" data-gv-media data-gv-media-kind="video" id="${id}"><div class="drive-box" data-gv-media-box>
  <div class="drive-facade" data-gv-media-facade><button type="button" class="drive-play" data-gv-media-play
  data-gv-embed="https://drive.google.com/file/d/${fid}/preview?autoplay=1" data-gv-frame-title="T — Google Drive’s player"
  aria-label="Play 5:16 — the video “T”">Play</button></div></div>
  <p class="drive-stop" data-gv-media-stopline hidden><button type="button" data-gv-media-stop>Stop the video</button></p>
  <p class="drive-help">If the player doesn't load, <a href="https://drive.google.com/file/d/${fid}/view">open it</a>.</p></div>`;
const p = page({ html: "<main id='main'>" + box("a", "AAAAAAAAAAAAAAAAAAAAAAAA") + box("b", "BBBBBBBBBBBBBBBBBBBBBBBB") + "</main>",
                 scripts: ["src/assets/js/app.js"],
                 globals: { SITE: { lang: "en", base: "/" }, matchMedia: () => ({ matches: false, addEventListener() {} }) } });
await p.ready();
const st = (id) => { const w = p.$("#" + id), f = w.querySelector("iframe"), a = p.doc.activeElement;
  return { on: w.classList.contains("is-on"), frame: f ? { tabindex: f.getAttribute("tabindex"), src: f.getAttribute("src") } : null,
           stopShown: !w.querySelector("[data-gv-media-stopline]").hidden,
           focus: a === f ? "frame" : a && a.hasAttribute && a.hasAttribute("data-gv-media-stop") ? "stop:" + a.closest("[data-gv-media]").id
                : a && a.hasAttribute && a.hasAttribute("data-gv-media-play") ? "play:" + a.closest("[data-gv-media]").id : (a && a.tagName) }; };
const R = {};
p.$("#a [data-gv-media-play]").focus();
p.key(p.$("#a [data-gv-media-play]"), "Enter");
p.click(p.$("#a [data-gv-media-play]"));
await p.tick(50);
R.played = st("a");
p.key(p.doc.activeElement, "Escape");
await p.tick(400);
R.escaped = st("a");
p.click(p.$("#a [data-gv-media-play]"));
await p.tick(50);
p.click(p.$("#b [data-gv-media-play]"));
await p.tick(50);
R.other = [st("a"), st("b")];
p.click(p.$("#b [data-gv-media-stop]"));
await p.tick(400);
R.stopped = st("b");
R.errors = p.errors.map(String);
out(R);
"""


class SiteMediaScript(unittest.TestCase):
    """a11y-1: Google Drive's page keeps the keyboard once it has it (Tab and Shift+Tab go round its own controls, Escape
    goes to Drive) — app.js never gives it the focus."""

    def test_play_stop_and_escape(self):
        r = run_js(self, SITE_MEDIA_JS, needs_modules=False)
        self.assertEqual(r["errors"], [])
        src = "https://drive.google.com/file/d/AAAAAAAAAAAAAAAAAAAAAAAA/preview?autoplay=1"
        self.assertEqual(r["played"], {"on": True, "frame": {"tabindex": "-1", "src": src}, "stopShown": True, "focus": "stop:a"})
        self.assertEqual(r["escaped"], {"on": False, "frame": None, "stopShown": False, "focus": "play:a"})
        # another card's Play: the first player goes, quietly (the focus is the new card's)
        self.assertEqual(r["other"][0], {"on": False, "frame": None, "stopShown": False, "focus": "stop:b"})
        self.assertEqual(r["other"][1]["focus"], "stop:b")
        self.assertEqual(r["stopped"], {"on": False, "frame": None, "stopShown": False, "focus": "play:b"})

    def test_no_focus_into_drives_frame_anywhere(self):
        app = read("src", "assets", "js", "app.js")
        media = app[app.index("GV.siteMedia = (function"):app.index("GV.touchScreen = function")]
        self.assertNotIn("contentWindow", media)
        self.assertIn('f.setAttribute("tabindex", "-1");', media)
        booth = read("src", "assets", "js", "booth.js")
        frame = booth[booth.index('var f = attrs(el("iframe", "gvb-drive-frame")'):]
        self.assertIn('"data-gvb-drive-frame": "", tabindex: "-1" });', frame[:400])


CONTRAST_JS = r"""
function fakeHtml() { const attrs = {}; return { attrs, getAttribute: (k) => (k in attrs ? attrs[k] : null), setAttribute: (k, v) => { attrs[k] = String(v); },
  classList: { add() {}, remove() {}, contains: () => false, toggle() {} } }; }
function fakeStorage(value) { const m = new Map(value === null ? [] : [["gvlv-prefs", value]]);
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
const res = { head: {}, app: {} };
// base.njk's head script, before the first paint
for (const [name, value] of Object.entries(input.cases)) {
  for (const more of [false, true]) {
    const d = fakeHtml();
    const document = { documentElement: d, head: { appendChild() {} }, createElement: () => ({}) };
    const matchMedia = (q) => ({ matches: q === "(prefers-contrast: more)" ? more : false });
    new Function("document", "navigator", "localStorage", "matchMedia", input.head)(document, { connection: {}, onLine: true }, fakeStorage(value), matchMedia);
    res.head[name + (more ? "+more" : "")] = d.attrs["data-contrast"];
  }
}
// app.js GV.prefs, the device's setting changing while the page is open
{
  const d = fakeHtml(), events = [];
  let more = true, listener = null;
  const window = { dispatchEvent: (e) => events.push(e.detail.contrast),
    matchMedia: (q) => ({ get matches() { return q === "(prefers-contrast: more)" ? more : false; }, addEventListener: (t, f) => { listener = f; } }),
    addEventListener() {} };
  const GV = {};
  class CustomEvent { constructor(type, o) { this.type = type; this.detail = o.detail; } }
  new Function("GV", "document", "window", "navigator", "localStorage", "CustomEvent", input.part)(
    GV, { documentElement: d }, window, { connection: {}, onLine: true }, fakeStorage(null), CustomEvent);
  const look = () => [GV.prefs.get().contrast, d.attrs["data-contrast"]];
  res.app.defaults = GV.prefs.defaults.contrast;
  res.app.start = look();                         // (the head script set data-contrast before the first paint: not here)
  more = false; listener && listener(); res.app.deviceOff = look();
  more = true; listener && listener(); res.app.deviceOn = look();
  GV.prefs.set({ contrast: "normal" }); res.app.normal = look();
  more = false; listener && listener(); more = true; listener && listener(); res.app.normalStays = look();
  GV.prefs.set({ contrast: "high" }); more = false; listener && listener(); res.app.high = look();
  GV.prefs.reset(); res.app.reset = look();
  res.app.custom = GV.prefs.isCustom();
  res.app.events = events;
}
// app.js reading what an earlier visit saved: before round 50 every save carried the old default "normal" (no v)
const appWith = (stored, more) => {
  const d = fakeHtml(), store = fakeStorage(stored), GV = {};
  const window = { dispatchEvent() {}, addEventListener() {},
    matchMedia: (q) => ({ matches: q === "(prefers-contrast: more)" ? more : false, addEventListener() {} }) };
  class CustomEvent { constructor(type, o) { this.type = type; this.detail = o.detail; } }
  new Function("GV", "document", "window", "navigator", "localStorage", "CustomEvent", input.part)(
    GV, { documentElement: d }, window, { connection: {}, onLine: true }, store, CustomEvent);
  return { GV, d, store };
};
for (const [name, value] of Object.entries(input.cases)) {
  const { GV } = appWith(value, true);   // (data-contrast is the head script's until a change: contrastNow)
  res.app["read:" + name] = [GV.prefs.get().contrast, GV.prefs.contrastNow()];
}
{
  // a chosen Normal is saved with v: 2 and read back as Normal
  const a = appWith(null, true);
  a.GV.prefs.set({ contrast: "normal" });
  const saved = JSON.parse(a.store.getItem("gvlv-prefs"));
  res.app.saved = saved;
  res.app.savedBack = appWith(a.store.getItem("gvlv-prefs"), true).GV.prefs.get().contrast;
}
// the Accessibility page's "High contrast" button (GV.prefs.contrastNow / toggleContrast)
for (const more of [true, false]) {
  const { GV, d, store } = appWith(null, more), seen = [];
  const look = () => seen.push([GV.prefs.get().contrast, GV.prefs.contrastNow(), d.attrs["data-contrast"]]);
  look(); GV.prefs.toggleContrast(); look(); GV.prefs.toggleContrast(); look();
  res.app["toggle" + (more ? "+more" : "")] = { seen, left: store.getItem("gvlv-prefs"),
    of: [GV.prefs.contrastNow({ contrast: "auto" }), GV.prefs.contrastNow({ contrast: "normal" }), GV.prefs.contrastNow({ contrast: "high" })] };
}
out(res);
"""


class ContrastAuto(unittest.TestCase):
    """a11y-11: a device set to "Increase contrast" (iOS / macOS) or a Windows contrast setting gets High contrast until
    the visitor chooses otherwise — contrast "Follow my device", the default, mirroring Motion's."""

    def test_follow_my_device(self):
        base = read("src", "_includes", "layouts", "base.njk")
        head = re.sub(r"\{#.*?#\}", "", base.split("<title>")[0], flags=re.S)
        head = head[head.index("<script>") + len("<script>"): head.index("</script>")]
        head = re.sub(r"\{\{.*?\}\}", "/font.woff2", re.sub(r"\{%.*?%\}", "", head, flags=re.S), flags=re.S)
        app = read("src", "assets", "js", "app.js")
        part = app[app.index('  var PREF_KEY = "gvlv-prefs";'): app.index("  /* ---------------- Video captions")]
        cases = {"none": None, "auto": '{"contrast":"auto","v":2}', "normal": '{"contrast":"normal","v":2}',
                 "high": '{"contrast":"high","v":2}', "old": '{"text":130,"contrast":"normal","motion":"auto"}',
                 "oldhigh": '{"text":130,"contrast":"high"}', "odd": '{"contrast":"loud"}', "bad": "{not json"}
        r = run_js(self, CONTRAST_JS, data={"head": head, "part": part, "cases": cases}, needs_modules=False)
        self.assertEqual(r["head"], {"none": "normal", "none+more": "high", "auto": "normal", "auto+more": "high",
                                     "normal": "normal", "normal+more": "normal", "high": "high", "high+more": "high",
                                     "old": "normal", "old+more": "high", "oldhigh": "high", "oldhigh+more": "high",
                                     "odd": "normal", "odd+more": "high", "bad": "normal", "bad+more": "high"})
        a = r["app"]
        # app.js reads a saved setting as the head script did (on a device asking for more contrast): a "normal" saved
        # before round 50 (no v — the old default every save carried) is "Follow my device"; one saved with v: 2 wins
        self.assertEqual({k[5:]: v for k, v in a.items() if k.startswith("read:")},
                         {"none": ["auto", "high"], "auto": ["auto", "high"], "normal": ["normal", "normal"], "high": ["high", "high"],
                          "old": ["auto", "high"], "oldhigh": ["high", "high"], "odd": ["auto", "high"], "bad": ["auto", "high"]})
        self.assertEqual((a["saved"]["v"], a["saved"]["contrast"], a["savedBack"]), (2, "normal", "normal"))
        # the Accessibility page's "High contrast" button: pressed while the page IS high, a press gives the other one,
        # and "Follow my device" again when that is what the device gives (nothing left saved)
        # ([contrast, contrastNow(), data-contrast] — the first data-contrast is the head script's, not run here)
        self.assertEqual(a["toggle+more"]["seen"], [["auto", "high", None], ["normal", "normal", "normal"], ["auto", "high", "high"]])
        self.assertEqual(a["toggle"]["seen"], [["auto", "normal", None], ["high", "high", "high"], ["auto", "normal", "normal"]])
        self.assertIsNone(a["toggle+more"]["left"])
        self.assertIsNone(a["toggle"]["left"])
        self.assertEqual((a["toggle+more"]["of"], a["toggle"]["of"]), (["high", "normal", "high"], ["normal", "normal", "high"]))
        self.assertEqual(a["defaults"], "auto")
        self.assertEqual(a["start"], ["auto", None])
        self.assertEqual((a["deviceOff"], a["deviceOn"]), (["auto", "normal"], ["auto", "high"]), "it follows a change at once")
        self.assertEqual((a["normal"], a["normalStays"]), (["normal", "normal"], ["normal", "normal"]), "a chosen Normal wins")
        self.assertEqual(a["high"], ["high", "high"])
        self.assertEqual(a["reset"], ["auto", "normal"])
        self.assertFalse(a["custom"], "Follow my device is the default: nothing to save")
        self.assertEqual(a["events"][:2], ["auto", "auto"], "each flip of the device's setting is a gvlv:prefs event")

    def test_the_panel_offers_it(self):
        panel = read("src", "_includes", "partials", "comfort-panel.njk")
        self.assertIn('["auto", "comfort.contrast_auto" | t(L)]', panel)
        words = i18n("common.json")
        self.assertEqual(words["comfort.contrast_auto"], words["comfort.motion_auto"], "the same words as Motion's")

    def test_the_accessibility_pages_button_reads_the_contrast_in_effect(self):
        """review of a11y-11: the Quick settings' "High contrast" button read p.contrast === 'high', so with "Follow my
        device" on a device asking for more contrast the page was high but the button said not pressed."""
        page = read("src", "pages", "accessibility.njk")
        button = re.search(r'<button type="button" class="hero-aside-cta ax-quick-cta"[^>]*>', page).group(0)
        self.assertIn(""":aria-pressed="String(GV.prefs.contrastNow(p) === 'high')\"""", button)
        self.assertIn('@click="GV.prefs.toggleContrast()"', button)
        self.assertNotIn("p.contrast", button)


PRINT_FOLDS_JS = PAGE_JS + r"""
const html = `<main id="main"><details class="read-faq" id="q1"><summary>Q</summary><p>A</p></details>
  <details class="read-faq" id="q2" open><summary>Q</summary><p>A</p></details>
  <details class="shop-vol" id="v"><summary>V</summary><p>P</p></details><details class="other" id="x"><summary>X</summary></details></main>`;
const R = {};
for (const css of [false, true]) {
  const p = page({ html, scripts: ["src/assets/js/app.js"],
                   globals: { SITE: { lang: "en", base: "/" }, CSS: { supports: (q) => css && q === "selector(::details-content)" },
                              matchMedia: () => ({ matches: false, addEventListener() {} }) } });
  await p.ready();
  const open = () => ["q1", "q2", "v", "x"].filter((id) => p.$("#" + id).hasAttribute("open"));
  p.fire(p.win, "beforeprint", { bubbles: false }); const during = open();
  p.fire(p.win, "afterprint", { bubbles: false }); const after = open();
  R[css ? "css" : "script"] = { during, after, errors: p.errors.map(String) };
}
out(R);
"""


class PrintFolds(unittest.TestCase):
    def test_folded_answers_print_where_css_cannot_open_them(self):
        """print-8 (the script's part; the stylesheet's ::details-content rule is the print unit's): /contribute/'s FAQ
        printed questions without answers."""
        r = run_js(self, PRINT_FOLDS_JS, needs_modules=False)
        self.assertEqual(r["script"], {"during": ["q1", "q2", "v"], "after": ["q2"], "errors": []})
        self.assertEqual(r["css"], {"during": ["q2"], "after": ["q2"], "errors": []}, "a browser with ::details-content: CSS does it")


class AaPanelScript(unittest.TestCase):
    def test_the_focus_waits_for_the_shown_panel(self):
        """engines-1: in Safari (and often Firefox) $nextTick's timer ran before x-show's frame, focus() hit a hidden
        radio and Tab walked the page behind the open panel (the browser test forces that order in Chrome)."""
        app = read("src", "assets", "js", "app.js")
        watch = app[app.index('this.$watch("$store.gvlv.open"'):]
        watch = watch[:watch.index("set: function (k, v)")]
        self.assertNotIn("self.$nextTick(", watch)
        # (the behaviour itself: the browser test AaPanelFocus, with every animation frame held behind a timer)
        self.assertRegex(watch, r"getClientRects\(\)\.length[^;]*\)\s*\{[^}]*requestAnimationFrame\(")


if __name__ == "__main__":
    unittest.main()
