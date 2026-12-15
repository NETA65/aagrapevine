"""Round 39 · accessibility, CSS and print fixes — what the source must keep, app.js's chip-row focus rule run in
Node.js on a pretend page, and what a real build of /meetings/ (Eleventy, ONLY=meetings, both languages) writes.
tests/browser/test_r39_a11y.py measures the same things in a real browser (focus, rings, forced colours, print, 320px).

  * ChipRowFocus   — app.js: keyboard focus in a row that scrolls sideways (chip-row, chip-row-nowrap, the committee
                     sub-nav) brings the chip clear of the row's fades by changing only the row's own scroll position:
                     a chip row puts the chip's start at its scroll-padding (2rem; 1rem at 150 % text below 360px —
                     main.css), the sub-nav puts the tab in its middle; a chip already clear, a row that wraps or does
                     not scroll stays as it is — and so does a row whose chip a click or a tap focused (not
                     :focus-visible; in a browser without it, the last input was a mouse button or a finger going
                     down): moved, the row would take the click and the chip would not toggle.
  * Fields         — main.css input and the library / search box draw the site's 3px focus ring (no outline: none).
  * DisabledFocus  — the aria-disabled buttons that keep keyboard focus never fade their focus ring (report, expenses,
                     access, pwa).
  * HighContrast   — forced colours: the committee sub-nav's current tab is marked, the solid buttons have an edge.
  * Paper          — print: no sub-nav, no month jumps, the chip rows wrap, the last section ends 1rem above the notice.
  * SmallPhone     — the Bingo stepper's number box may shrink; "Choose squares yourself" and its count share a box
                     that wraps (the count under the title on a phone; the list icon goes below 360px at 150 %);
                     search results' foot and kind line may break inside a word; the search box's icon and clear
                     button keep their 100 % size.
  * Built          — /meetings/ and /es/meetings/: the chair's Copy button is named "Copy …" / "Copiar …"; the preview
                     dialog's Open / Download keep their words for screen readers on a phone (sr-only, shown from
                     640px), and its note shows Open's icon (no "{icon}" left); the sub-nav is .cm-subnav-bar, its
                     seven tabs (round 40: Games between Bulletin and Tracker) with Meetings the current one.

    python -m unittest tests.test_r39_a11y -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakedom import PAGE_JS  # noqa: E402
from nodejs import node_path, run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def rule(css: str, selector: str) -> str:
    """The declarations of the first rule whose selector is exactly `selector` (at the start of a line)."""
    m = re.search(r"(?m)^\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return m.group(1) if m else ""


# ----------------------------------------------------------------------------------------------- app.js
# A row (its class, its box from x 0, its scroll size, its padding-right / scroll-padding-left), its chips (x and
# width, in the row's content), the chip that gets focus and the row's scroll position before: → where the row is
# scrolled after the focusin event (the browser's own scrolling is not part of the pretend page).
FOCUS_JS = PAGE_JS + r"""
function run(c) {
  const chips = c.chips.map((ch, i) => `<a class="chip" href="#c${i}" id="c${i}">c${i}</a>`).join("");
  const p = page({ html: `<div id="row" class="${c.cls}">${chips}</div><p id="out"><a href="#x" id="x">x</a></p>`,
                   globals: { SITE: { lang: "en", base: "/" } } });
  vm.runInContext(fs.readFileSync("src/assets/js/app.js", "utf8"), p.win, { filename: "app.js" });
  const row = p.$("#row"), rem = c.rem || 16;
  let left = c.scrollLeft || 0;
  const def = (el, k, get) => Object.defineProperty(el, k, { configurable: true, get });
  def(row, "clientWidth", () => c.w); def(row, "scrollWidth", () => c.sw); def(row, "clientLeft", () => 0);
  Object.defineProperty(row, "scrollLeft", { configurable: true, get: () => left, set: (v) => { left = v; } });
  row.scrollTo = (o) => { left = o.left; };
  row.getBoundingClientRect = () => ({ left: 0, right: c.w, top: 0, bottom: 44, width: c.w, height: 44, x: 0, y: 0 });
  c.chips.forEach(([x, w], i) => { p.$("#c" + i).getBoundingClientRect = () => ({ left: x - left, right: x + w - left, top: 0, bottom: 44, width: w, height: 44, x: x - left, y: 0 }); });
  const style = { overflowX: c.overflow || "auto", paddingRight: (c.pad ?? 2) * rem + "px",
                  scrollPaddingLeft: c.lead === undefined ? 2 * rem + "px" : c.lead };
  p.win.getComputedStyle = (el) => el === row ? style : { fontSize: rem + "px" };
  const target = p.$(c.focus === "out" ? "#x" : "#c" + c.focus);
  if (c.old) {                                   // a browser without :focus-visible: the selector is an error there
    const m = target.matches;
    target.matches = function (s) { if (/focus-visible/.test(s)) throw new SyntaxError("not a selector: " + s); return m.call(this, s); };
  }
  if (c.input) p.fire(target, c.input, c.input === "keydown" ? { key: "Tab" } : {});   // (what moved the focus)
  target.focus();
  return { left, snap: row.style.scrollSnapType || "", errors: p.errors.map(String) };
}
const R = {};
for (const [k, c] of Object.entries(input)) R[k] = run(c);
out(R);
"""
# a 358px row of ten 100px chips 8px apart (from x 4: the row's 0.25rem): scrollWidth 1112
TEN = [[4 + i * 108, 100] for i in range(10)]
CASES = {
    # Tab to the fourth chip (x 328–428): the browser left it under the right fade (and past the edge) → its start at
    # the row's scroll-padding, 32px in: 328 − 32 = 296
    "forward": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3},
    # the second chip (x 112–212) is clear already: nothing moves
    "clear": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 1},
    # Shift+Tab back to the second chip while the row is scrolled to 296 (the chip at −184): its start 32px in → 80
    "back": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 1, "scrollLeft": 296},
    # the first chip, the row scrolled: back to the start (never past it)
    "first": {"cls": "chip-row-nowrap", "w": 358, "sw": 1112, "chips": TEN, "focus": 0, "scrollLeft": 150},
    # the last chip: as far as the row goes (1112 − 358 = 754), never further
    "last": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 9, "scrollLeft": 300},
    # 150 % text below 360px: the fade and the scroll-padding are 1rem (24px at 150 %) → 328 − 24 = 304
    "large-text": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "rem": 24, "pad": 1, "lead": "24px"},
    # the committee sub-nav: the tab in the middle — tab 5 (x 436–536, middle 486) in a 358px bar → 486 − 179 = 307
    "sub-nav": {"cls": "cm-subnav-scroll", "w": 358, "sw": 1112, "chips": TEN, "focus": 4, "scrollLeft": 0},
    # (round 43) its fades are 2.5rem, at most a tenth of the bar: at 150 % text in a 270px bar 27px (not 60) — a tab wider
    # than the clear middle ("Títulos escondidos", 241px for 216px) is in the middle too, its padding under the fades:
    # 436 + 120.5 − 135 = 421.5 (round 41 started it where a 60px fade ended: its end was cut off)
    "sub-nav-wide": {"cls": "cm-subnav-scroll", "w": 270, "sw": 1300, "chips": [*TEN[:4], [436, 241], *TEN[5:]], "focus": 4, "rem": 24},
    # …and never wider than what is hidden: a bar that misses one line by 20px, its last tab (x 250–338) clear of the 20px
    # fade at the right: nothing moves; the same tab 5px further is brought in (as far as the bar goes: 20)
    "sub-nav-near": {"cls": "cm-subnav-scroll", "w": 358, "sw": 378, "chips": [[4, 100], [112, 130], [250, 88]], "focus": 2},
    "sub-nav-near-under": {"cls": "cm-subnav-scroll", "w": 358, "sw": 378, "chips": [[4, 100], [112, 130], [255, 88]], "focus": 2},
    # a chip row that wraps (from 1024px: overflow visible) or that does not scroll: left alone
    "wraps": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "overflow": "visible"},
    "fits": {"cls": "chip-row", "w": 358, "sw": 358, "chips": TEN[:3], "focus": 2},
    # focus outside any row: nothing
    "outside": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": "out", "scrollLeft": 40},
    # Tab (a key went down first): as "forward"
    "key": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "keydown"},
    # a click or a tap focuses the chip as the button / the finger goes down (not :focus-visible): the row stays put —
    # moved, it would take the click and the chip would not toggle (the chip row's fourth chip, the sub-nav's fifth tab)
    "click": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "mousedown"},
    "tap": {"cls": "chip-row-nowrap", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "pointerdown", "scrollLeft": 4},
    "tap-sub-nav": {"cls": "cm-subnav-scroll", "w": 358, "sw": 1112, "chips": TEN, "focus": 4, "input": "touchstart", "scrollLeft": 2},
    # a browser without :focus-visible: the last input decides — a key moves the row, a mouse button or a finger not
    "old-key": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "keydown", "old": True},
    "old-click": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "mousedown", "old": True},
    "old-tap": {"cls": "chip-row", "w": 358, "sw": 1112, "chips": TEN, "focus": 3, "input": "touchstart", "old": True},
}


class ChipRowFocus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def result(self):
        if ChipRowFocus.r is None:
            ChipRowFocus.r = run_js(self, FOCUS_JS, CASES, needs_modules=False)
        return ChipRowFocus.r

    def test_the_row_scrolls_to_the_place_its_snapping_keeps(self):
        r = self.result()
        for k, v in r.items():
            self.assertEqual(v["errors"], [], k)
        self.assertEqual(r["forward"]["left"], 296)
        self.assertEqual(r["clear"]["left"], 0)
        self.assertEqual(r["back"]["left"], 80)
        self.assertEqual(r["first"]["left"], 0)
        self.assertEqual(r["last"]["left"], 754)
        self.assertEqual(r["large-text"]["left"], 304)
        self.assertEqual(r["sub-nav"]["left"], 307)
        self.assertEqual(r["sub-nav-wide"]["left"], 422)
        self.assertEqual((r["sub-nav"]["snap"], r["sub-nav-wide"]["snap"]), ("", ""), "a tab in the middle: a snap point, the snapping stays on")
        self.assertEqual((r["sub-nav-near"]["left"], r["sub-nav-near-under"]["left"]), (0, 20))
        self.assertEqual(r["wraps"]["left"], 0)
        self.assertEqual(r["fits"]["left"], 0)
        self.assertEqual(r["outside"]["left"], 40)

    def test_only_focus_reached_with_the_keyboard_moves_the_row(self):
        r = self.result()
        self.assertEqual(r["key"]["left"], 296)
        self.assertEqual(r["click"]["left"], 0, "a click would land on the row, not the chip")
        self.assertEqual(r["tap"]["left"], 4, "a tap would land on the row, not the chip")
        self.assertEqual(r["tap-sub-nav"]["left"], 2, "a tap would land on the sub-nav, not the tab")
        self.assertEqual(r["old-key"]["left"], 296)
        self.assertEqual(r["old-click"]["left"], 0)
        self.assertEqual(r["old-tap"]["left"], 0)

    def test_the_css_gives_the_rows_their_scroll_padding(self):
        css = read("src", "assets", "css", "main.css")
        for name in ("chip-row", "chip-row-nowrap"):
            body = re.search(r"@utility " + name + r" \{(.*?)\n@utility|\Z", css, re.S).group(1)
            self.assertIn("scroll-padding-inline: 2rem;", body, name)
        self.assertRegex(css, r"\[data-text=\"150\"\] main :is\(\.chip-row, \.chip-row-nowrap\) \{ padding-right: 1rem !important; "
                              r"scroll-padding-inline: 1rem !important;")


class Fields(unittest.TestCase):
    def test_the_boxes_draw_the_site_ring(self):
        css = read("src", "assets", "css", "main.css")
        util = re.search(r"@utility input \{([^}]*)\}", css).group(1)
        self.assertNotIn("outline-none", util)
        self.assertNotIn("ring-gv/30", util, "no faint halo instead of the ring")
        self.assertIn("focus:border-gv", util)
        lib = read("src", "assets", "css", "areas", "library.css")
        self.assertNotIn("outline: none", rule(lib, ".lib-find-input:focus"))
        self.assertIn("outline: 3px solid var(--c-gv); outline-offset: 2px;", rule(lib, ".lib-find-input:focus-visible"))


class DisabledFocus(unittest.TestCase):
    def test_the_ring_never_fades(self):
        areas = ROOT / "src" / "assets" / "css" / "areas"
        report, expenses = (areas / "report.css").read_text(encoding="utf-8"), (areas / "expenses.css").read_text(encoding="utf-8")
        access, pwa = (areas / "access.css").read_text(encoding="utf-8"), (areas / "pwa.css").read_text(encoding="utf-8")
        # the icon buttons fade their icon, never themselves
        self.assertNotIn("opacity", rule(report, '.rp-icon-btn[aria-disabled="true"]'))
        self.assertIn("opacity: 0.3", rule(report, '.rp-icon-btn[aria-disabled="true"] > *'))
        self.assertNotIn("opacity", rule(expenses, '.xp-icon-btn[aria-disabled="true"]'))
        self.assertIn("opacity: 0.45", rule(expenses, '.xp-icon-btn[aria-disabled="true"] > *'))
        # the buttons with words fade only while they don't have keyboard focus
        self.assertIn("opacity: 0.5", rule(access, '.gvlv-read [aria-disabled="true"]:not(:focus-visible), .tts-bar [aria-disabled="true"] > *'))
        self.assertNotIn("opacity", rule(access, ':is(.gvlv-read, .tts-bar) [aria-disabled="true"]'))
        self.assertIn("opacity: 0.6", rule(pwa, '.pwa-wide[aria-disabled="true"]:not(:focus-visible)'))
        self.assertNotIn("opacity", rule(pwa, '.pwa-wide[aria-disabled="true"]'))
        # (no other aria-disabled rule anywhere fades a whole button)
        for f in areas.glob("*.css"):
            for m in re.finditer(r"([^{}\n]*\[aria-disabled=\"true\"\][^{}\n]*)\{([^}]*)\}", f.read_text(encoding="utf-8")):
                sel, body = m.group(1).strip(), m.group(2)
                if "opacity" in body:
                    with self.subTest(file=f.name, selector=sel):
                        self.assertTrue(":not(:focus-visible)" in sel or "> *" in sel, "the focus ring would fade with it")


class HighContrast(unittest.TestCase):
    def test_forced_colours(self):
        com = read("src", "assets", "css", "areas", "committee.css")
        block = re.search(r"\.cm-subnav-link\.is-current \{[^}]*\}\s*/\*.*?\*/\s*@media \(forced-colors: active\) \{(.*?)\n  \}", com, re.S)
        self.assertIsNotNone(block, "a forced-colours rule right after the current tab's")
        self.assertIn(".cm-subnav-link.is-current:not(:focus-visible) { outline: 2px solid Highlight; outline-offset: -2px; }", block.group(1))
        self.assertIn(".cm-subnav-link.is-current > span { text-decoration: underline;", block.group(1))
        main = read("src", "assets", "css", "main.css")
        self.assertRegex(main, r"@media \(forced-colors: active\) \{\s*:root :is\(\.btn-primary, \.btn-lv, \.btn-light\) "
                               r"\{ border: 1px solid ButtonText; \}\s*\}")


class Paper(unittest.TestCase):
    def test_print_rules(self):
        main = read("src", "assets", "css", "main.css")
        self.assertRegex(main, r":is\(\.chip-row, \.chip-row-nowrap\) \{ flex-wrap: wrap !important; overflow: visible !important; "
                               r"padding-right: 0\.25rem !important;\s*-webkit-mask-image: none !important; mask-image: none !important; \}")
        # (since round 50 the last section keeps no bottom padding or border on paper — the notice prints at the top —, and
        # the lines after it that never print, an event page's flyer viewer and a lesson's Previous / Next, don't count)
        self.assertIn("main > :is(.section, .section-tight, .page-start, .section-band):not(:has(~ :not(script, template, dialog, style, div[data-nosnippet], nav.section))),", main)
        self.assertIn(":not(:has(~ :not(script, template, dialog, style))) { padding-bottom: 0 !important; border-bottom-width: 0 !important; }", main)
        com = read("src", "assets", "css", "areas", "committee.css")
        self.assertIn("@media print { .cm-subnav-bar { display: none !important; } }", com)
        self.assertIn("@media print { .ev-months { display: none !important; } }", com)
        self.assertIn('<nav class="ev-months ', read("src", "pages", "events.njk"))


class SmallPhone(unittest.TestCase):
    def test_bingo_stepper_box_may_shrink(self):
        body = rule(read("src", "assets", "css", "areas", "bingo.css"), ".bgo-num")
        self.assertIn("flex: 0 1 5.5rem;", body)
        self.assertIn("min-width: 3.5rem;", body)

    def test_bingo_pick_title_and_count(self):
        # "Choose squares yourself" and its "3 chosen by hand": one box that wraps, the count under the title on a phone
        css = read("src", "assets", "css", "areas", "bingo.css")
        self.assertIn("flex-wrap: wrap;", rule(css, ".bgo-pick-sum-w"))
        self.assertIn("flex: 1 1 auto; min-width: 0;", rule(css, ".bgo-pick-sum-w"))
        self.assertIn("flex: 0 1 auto; min-width: 0;", rule(css, ".bgo-pick-sum-n"))
        self.assertNotIn("flex-shrink: 0", rule(css, ".bgo-pick-sum-n"))
        self.assertRegex(css, r"@media \(width < 22\.5rem\) \{\s*:root:where\(\.gv-prefs\)\[data-text=\"150\"\] "
                              r"\.bgo-pick-sum > svg:first-child \{ display: none; \}")
        page = read("src", "pages", "games-bingo.njk")
        self.assertRegex(page, r'<span class="bgo-pick-sum-w">\s*<span class="bgo-pick-sum-t">[^<]*</span>\s*'
                               r'<span class="bgo-pick-sum-n"[^>]*></span>\s*</span>')

    def test_search_results_and_box(self):
        lib = read("src", "assets", "css", "areas", "library.css")
        self.assertIn("overflow-wrap: anywhere;", rule(lib, ".ss-foot > *, .ss-foot > * > *"))
        self.assertIn("min-width: 0;", rule(lib, ".ss-foot > *, .ss-foot > * > *"))
        self.assertIn("min-width: 0; max-width: 100%; overflow-wrap: anywhere;", rule(lib, ".ss-meta > *"))
        box = re.search(r"\n\.lib-find-input \{([^}]*)\}", lib).group(1)
        self.assertIn("padding: 0 min(3.5rem, 56px) 0 min(3rem, 48px);", box)
        self.assertIn("left: min(1rem, 16px);", rule(lib, ".lib-find-ic"))
        self.assertIn("width: min(2.75rem, 44px); height: min(2.75rem, 44px);", re.search(r"\n\.lib-find-clear \{([^}]*)\}", lib).group(1))
        # (the Documents page — the Library's box since round 41 — and the site search)
        for page in ("search.njk", "documents.njk"):
            self.assertIn('<span class="lib-find-ic ', read("src", "pages", page), page)


class Built(unittest.TestCase):
    """/meetings/ in both languages, built for real."""

    tmp: Path | None = None
    pages: dict = {}

    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        if not node_path() or not (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir():
            return
        cls.tmp = Path(tempfile.mkdtemp(prefix="r39-a11y-"))
        env = {**os.environ, "ONLY": "meetings", "PATH_PREFIX": "/", "I18N_STRICT": "1", "NODE_NO_WARNINGS": "1"}
        env.pop("STRICT_BUILD", None)
        cls.built = subprocess.run([node_path(), str(ROOT / "node_modules" / "@11ty" / "eleventy" / "cmd.cjs"), "--quiet",
                                    "--output", str(cls.tmp / "site")], cwd=ROOT, env=env, capture_output=True, text=True,
                                   encoding="utf-8", timeout=600)
        for lang in ("", "es/"):
            f = cls.tmp / "site" / lang / "meetings" / "index.html"
            if f.is_file():
                cls.pages[lang or "en"] = f.read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        if cls.tmp:
            shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if not node_path() or not (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir():
            self.skipTest("Node.js or the site's npm packages (npm ci) are missing")
        self.assertEqual(self.built.returncode, 0, self.built.stderr[-3000:])
        self.assertEqual(sorted(self.pages), ["en", "es/"])

    def test_the_chair_copy_button_says_what_it_does(self):
        for lang, word in (("en", "Copy"), ("es/", "Copiar")):
            with self.subTest(lang=lang):
                buttons = re.findall(r'<button type="button" class="btn-secondary max-w-full" data-js-only data-copy="([^"]+)"([^>]*)>',
                                     self.pages[lang])
                self.assertEqual(len(buttons), 1, "the chair's Copy button")
                address, attrs = buttons[0]
                self.assertIn(f'aria-label="{word} {address}"', attrs)

    def test_every_copy_button_has_a_name_that_says_copy(self):
        for lang, word in (("en", "Copy"), ("es/", "Copiar")):
            for b in re.findall(r"<button[^>]*\bdata-copy=[^>]*>.*?</button>", self.pages[lang], re.S):
                label = re.search(r'aria-label="([^"]*)"', b)
                text = re.sub(r"<[^>]+>", "", b).strip()
                with self.subTest(lang=lang, button=text[:40]):
                    self.assertIn(word, label.group(1) if label else text)

    def test_the_preview_dialog_names_its_links_on_a_phone(self):
        for lang, words in (("en", ("Open", "Download")), ("es/", ("Abrir", "Descargar"))):
            with self.subTest(lang=lang):
                dlg = re.search(r'<dialog id="cm-preview".*?</dialog>', self.pages[lang], re.S).group(0)
                for attr, word in (("data-cm-open", words[0]), ("data-cm-download", words[1])):
                    link = re.search(r"<a [^>]*" + attr + r"[^>]*>(.*?)</a>", dlg, re.S).group(1)
                    self.assertIn(f'<span class="sr-only sm:not-sr-only">{word}</span>', link)
                self.assertNotIn("hidden sm:inline", dlg)
                note = re.search(r'<p class="border-t border-line px-4 py-2 text-xs text-faint">(.*?)</p>', dlg, re.S).group(1)
                self.assertNotIn("{icon}", note)
                self.assertIn('href="#i-external-link"', note, "the note shows Open's icon")
                self.assertIn(f"“{words[0]}”", note)

    def test_the_sub_nav_has_its_print_class(self):
        for lang in ("en", "es/"):
            self.assertIn('<nav class="cm-subnav-bar container-page page-overlap"', self.pages[lang])

    def test_the_sub_nav_has_seven_tabs(self):
        # (round 40) Games between Bulletin and Tracker, as in the menu (tests/test_r40_subnav.py has the rest);
        # (round 41) Documents in the Portfolio's place
        for lang, pre in (("en", ""), ("es/", "/es")):
            with self.subTest(lang=lang):
                bar = re.search(r'<nav class="cm-subnav-bar.*?</nav>', self.pages[lang], re.S).group(0)
                hrefs = re.findall(r'<a href="([^"]+)" class="cm-subnav-link', bar)
                self.assertEqual(hrefs, [f"{pre}/{k}/" for k in ("meetings", "events", "documents", "photos", "bulletin",
                                                                  "games", "tracker")])
                self.assertEqual(re.findall(r'<a href="([^"]+)" class="cm-subnav-link is-current" aria-current="page"', bar),
                                 [f"{pre}/meetings/"])


if __name__ == "__main__":
    unittest.main()
