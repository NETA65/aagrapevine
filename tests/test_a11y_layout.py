"""Accessibility and layout rules that axe cannot see — static checks of the CSS and templates, with the
contrast worked out from the theme tokens, and the What's New filter bar's script run in Node.js (the measured
browser checks — focus-ring contrast at the top of the page, a focused link under the sticky bar, 150% text on a
360px phone, print, Windows High Contrast — are the QA scripts' job).

  * Focus ring   — in the site header the ring takes the header's text colour (white over the hero, ink once
                   solid): ≥ 3:1 on both, in light, dark and high contrast (the blue ring was ≈ 1.6:1 on the hero).
  * Fields       — text boxes and dropdowns (main.css input, the library / search box, the booth and presenter
                   drawers) have an edge of ≥ 3:1 (--c-field) in every theme; --c-line (1.3:1) is a divider only.
  * Switch       — the pages' on / off switches (.cm-switch) are drawn like the menu's Dark mode switch: a
                   --c-faint ring and knob (≥ 3:1) when off, system colours in Windows High Contrast.
  * Booth        — "Tap for full screen & sound" is dark on gold (≥ 4.5:1), not the inherited near-white; the
                   About page's "How to use it" steps never push a phone page sideways.
  * What's New   — html's scroll-padding-top adds the sticky filter bar's measured height (community.js
                   whatsNew.watchBar → --wn-bar-h), so a focused link never lands under it; on a desktop the
                   chips wrap instead of hiding under the fade; at 130 %+ text the bar stops sticking there.
  * Header ARIA  — the dropdowns are disclosure buttons (aria-expanded + aria-controls, no aria-haspopup); the
                   theme button is a "Dark mode" toggle (aria-pressed); accessible names start with the words
                   shown ("ES …", "Show post here …").
  * Label in Name — (round 46) a button that shows short words on a phone (aria-hidden) and gives screen readers
                   its full name keeps the short words inside that name, in English and Spanish ("Calendar" in
                   "Add to calendar"): a voice-control user says what they see (WCAG 2.5.3).
  * Landmarks    — no <aside> inside a named section or an article (axe landmark-complementary-is-top-level).
  * Smaller      — of the footer only the copyright / reprint notice prints; no hero art in Windows High
                   Contrast; the digest's "also on YouTube" link is ≥ 24px tall; Instagram pictures don't repeat
                   the caption printed under them; the Texas archive rows render only near the screen
                   (content-visibility), all of them in print.
  * Round 7      — the mini posters' year clears the month's descenders; on the narrowest phones at large text a
                   button makes room for its words (a web address breaks at its dot); the pressed chip keeps its
                   state in Windows High Contrast; the tracker's "Discard what you typed?" is centred.

    python -m unittest tests.test_a11y_layout -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def contrast(a: str, b: str) -> float:
    def lum(h: str) -> float:
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def tokens(block: str) -> dict:
    return {m.group(1): m.group(2).lower() for m in re.finditer(r"--c-([\w-]+):\s*(#[0-9a-fA-F]{6})\b", block)}


def block(css: str, selector: str, indent: str = "") -> str:
    m = re.search("^" + indent + re.escape(selector) + r" \{(.*?)^" + indent + r"\}", css, re.S | re.M)
    assert m, selector
    return m.group(1)


def themes() -> dict:
    """The colour tokens as each theme resolves them (the later blocks override the earlier ones, as on the page)."""
    css = read("src", "assets", "css", "main.css")
    light = tokens(block(css, ":root"))
    dark = {**light, **tokens(block(css, ':root[data-theme="dark"]'))}
    hc = {**light, **tokens(block(css, ':root[data-contrast="high"]'))}
    hcdark = {**dark, **hc, **tokens(block(css, ':root[data-contrast="high"][data-theme="dark"]'))}
    return {"light": light, "dark": dark, "hc": hc, "hcdark": hcdark}


class FocusRing(unittest.TestCase):
    def test_the_header_ring_takes_the_header_text_colour(self):
        css = read("src", "assets", "css", "main.css")
        self.assertIn(".site-header :focus-visible { outline-color: currentColor; }", css)
        header = read("src", "_includes", "partials", "header.njk")
        tag = re.search(r'<header x-data="siteHeader"(.*?)>', header, re.S).group(1)
        self.assertIn("text-ink!", tag)       # solid (scrolled, or a page without a hero)
        self.assertIn("text-white", tag)      # over the hero
        # white over the hero's gradient (before its darkening scrim): ≥ 3:1 at its lightest stop
        hero = re.search(r"background-image: linear-gradient\(135deg,([^;]*)\);", css).group(1)
        for stop in re.findall(r"#[0-9a-f]{6}", hero):
            with self.subTest(hero=stop):
                self.assertGreaterEqual(contrast("#ffffff", stop), 3)
        # ink on the solid header (surface) in every theme
        for name, t in themes().items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(contrast(t["ink"], t["surface"]), 3)


class Fields(unittest.TestCase):
    def test_the_field_edge_is_3_to_1_in_every_theme(self):
        for name, t in themes().items():
            for bg in ("surface", "surface-2", "paper"):
                with self.subTest(theme=name, bg=bg):
                    self.assertGreaterEqual(contrast(t["field"], t[bg]), 3, (t["field"], t[bg]))
        # (why a token of its own: the soft divider is far below that in the two normal themes)
        for name in ("light", "dark"):
            with self.subTest(theme=name, line="a divider, not a field edge"):
                self.assertLess(contrast(themes()[name]["line"], themes()[name]["surface"]), 3)

    def test_print_keeps_a_field_edge(self):
        css = read("src", "assets", "css", "main.css")
        for sel in (':root[data-theme="dark"]', ':root[data-theme="dark"][data-contrast="high"]'):
            t = tokens(block(css, sel, "  "))
            with self.subTest(print=sel):
                self.assertGreaterEqual(contrast(t["field"], t["surface"]), 3)

    def test_the_boxes_use_it(self):
        css = read("src", "assets", "css", "main.css")
        util = re.search(r"@utility input \{([^}]*)\}", css).group(1)
        self.assertIn("border-field", util)
        self.assertNotIn("border-line", util)
        self.assertIn("--color-field: var(--c-field);", css)
        lib = read("src", "assets", "css", "areas", "library.css")
        self.assertIn("border-radius: 1rem; border: 1px solid var(--c-field);", lib)
        for area, cls in (("booth", ".gvb-input {"), ("presentations", ".gvp-input {")):
            rule = read("src", "assets", "css", "areas", f"{area}.css")
            rule = rule[rule.index(cls):]
            rule = rule[:rule.index("}")]
            edge = re.search(r"border: 1px solid (#[0-9a-f]{6})", rule).group(1)
            with self.subTest(area=area):
                self.assertGreaterEqual(contrast(edge, "#ffffff"), 3)


class Switch(unittest.TestCase):
    def test_the_page_switch_is_the_menu_switch(self):
        css = read("src", "assets", "css", "main.css")
        for bit in (".site-switch, .cm-switch {", ".cm-switch { appearance: none; -webkit-appearance: none; margin: 0; cursor: pointer; }",
                    ".site-switch::after, .cm-switch::after {",
                    '[aria-checked="true"] > .site-switch, .cm-switch:checked { border-color: var(--c-gv); background: var(--c-gv); }',
                    '[aria-checked="true"] > .site-switch::after, .cm-switch:checked::after { transform: translateX(1.25rem);'):
            self.assertIn(bit, css)
        forced = css[css.index("@media (forced-colors: active) {\n  .site-switch"):]
        forced = forced[:forced.index("\n}")]
        self.assertIn(".site-switch, .cm-switch { border-color: ButtonText; }", forced)
        self.assertIn(".site-switch::after, .cm-switch::after { background: ButtonText; forced-color-adjust: none; }", forced)
        self.assertIn(".cm-switch:checked { border-color: Highlight; background: Highlight; forced-color-adjust: none; }", forced)
        # the old soft track is gone from the committee area
        self.assertNotIn(".cm-switch {", read("src", "assets", "css", "areas", "committee.css"))
        # off: the --c-faint ring and knob stand out on the page and on the track
        for name, t in themes().items():
            for bg in ("paper", "surface"):
                with self.subTest(theme=name, bg=bg):
                    self.assertGreaterEqual(contrast(t["faint"], t[bg]), 3)

    def test_the_meetings_page_uses_it(self):
        # /meetings/' "Nearby areas"; /events/ has none since round 30 (every date is a card: no "Show every monthly
        # date" switch — tests/test_r30_events_list.py)
        self.assertRegex(read("src", "pages", "meetings.njk"), r'<input type="checkbox" class="cm-switch" x-model="\w+">')
        self.assertNotIn("cm-switch", read("src", "pages", "events.njk"))


class Booth(unittest.TestCase):
    def test_the_tap_chip_is_dark_on_gold(self):
        css = read("src", "assets", "css", "areas", "booth.css")
        # ".gvb-screen button" (0,1,1) sets font and colour to inherit: the chip's own rule must be stronger
        self.assertIn(".gvb-screen button { font: inherit; color: inherit; cursor: pointer; }", css)
        self.assertIsNone(re.search(r"^\.gvb-tapchip\b", css, re.M), "a bare .gvb-tapchip rule loses to .gvb-screen button")
        rule = re.search(r"^\.gvb-screen \.gvb-tapchip \{(.*?)\}", css, re.S | re.M).group(1)
        ink = re.search(r"[^-]color: (#[0-9a-f]{6})", rule).group(1)
        self.assertIn("background: var(--gold)", rule)
        self.assertIn("font-size: calc(2.6 * var(--u))", rule)
        gold = re.search(r"--gold: (#[0-9a-f]{6})", css).group(1)
        self.assertGreaterEqual(contrast(ink, gold), 4.5)

    def test_the_steps_fit_a_phone_at_large_text(self):
        css = read("src", "assets", "css", "areas", "booth.css")
        self.assertIn(".gvb-how-steps { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0.75rem; }", css)
        self.assertIn(".gvb-how-steps > li > :last-child { min-width: 0; overflow-wrap: anywhere; }", css)
        mac = read("src", "_includes", "macros", "booth.njk")
        self.assertIn('{{ ("booth.how_" + n) | t(lang) | escape | replace("/", "/<wbr>") | safe }}', mac)


class WhatsNewBar(unittest.TestCase):
    def test_the_css(self):
        css = read("src", "assets", "css", "areas", "community.css")
        self.assertIn(":root:has(.cm-chipbar) { scroll-padding-top: calc(var(--header-h) + var(--wn-bar-h, 0px) + 1.5rem); }", css)
        self.assertNotIn("scroll-margin-top: 4.5rem", css)          # it would add up with the padding
        desk = css[css.index("@media (width >= 64rem) {\n  .cm-chipbar"):]
        desk = desk[:desk.index("\n}")]
        self.assertIn(".cm-chipbar .cm-chips { flex-wrap: wrap; overflow: visible; padding-right: 0.25rem; -webkit-mask-image: none; mask-image: none; }", desk)
        self.assertIn(':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .cm-chipbar { position: static; }', desk)
        self.assertIn("@media (80rem <= width < 96rem) { .cm-chipbar .cm-chips { gap: 0.25rem; } .cm-chipbar .chip { padding-inline: 0.5rem; } }", css)
        self.assertIn("this.watchBar();", read("src", "assets", "js", "community.js"))

    def run_bar(self, script: str):
        return run_js(self, r"""
import vm from "node:vm";
const vars = {}, docL = {}, winL = {}, reg = {};
let ro = null;
const html = { style: { setProperty: (k, v) => { vars[k] = v; } } };
const box = (left, right, top, height, pos) => ({ pos, rect: { left, right, top, height, bottom: top + height } });
const make = (bar, feed) => ({ querySelector: (s) => (s === ".cm-chipbar" ? bar && Object.assign(bar, { getBoundingClientRect: () => bar.rect })
                                                       : s === ".cm-wn-feed" ? feed && Object.assign(feed, { getBoundingClientRect: () => feed.rect }) : null) });
const ctx = { console, JSON, Math, Object, Array, String, Number, RegExp, Intl, Date, URL,
  document: { readyState: "loading", documentElement: html, addEventListener: (t, fn) => { (docL[t] ||= []).push(fn); } },
  location: { search: "" }, history: { replaceState() {} },
  getComputedStyle: (e) => ({ position: e.pos }),
  addEventListener: (t, fn) => { (winL[t] ||= []).push(fn); } };
ctx.window = ctx;
if (!input.noRO) ctx.ResizeObserver = class { constructor(cb) { ro = { cb, el: null }; } observe(el) { ro.el = el; } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync("src/assets/js/community.js", "utf8"), ctx);
ctx.Alpine = { data: (n, fn) => { reg[n] = fn; } };
for (const fn of docL["alpine:init"] || []) fn();
const comp = (bar, feed) => { const c = reg.whatsNew({}); c.$el = make(bar, feed); c.$root = { getAttribute: () => "{n}" }; return c; };
const resize = () => { for (const fn of winL.resize || []) fn(); };
// the next frame (requestAnimationFrame): run by hand — frame()
const frames = [];
ctx.requestAnimationFrame = (fn) => frames.push(fn);
const frame = () => { while (frames.length) frames.shift()(); };
const prefs = () => { for (const fn of winL["gvlv:prefs"] || []) fn({ detail: {} }); };   // a reading setting changed
""" + script, data={"noRO": "noRO" in script}, needs_modules=False, timeout=60)

    def test_the_bar_height_while_it_covers_the_feed(self):
        r = self.run_bar(r"""
const bar = box(80, 880, 64, 56, "sticky"), feed = box(80, 880, 140, 4000, "static");
const c = comp(bar, feed);
c.$el.querySelectorAll = () => [];
c.init();                                         // init measures it
const one = vars["--wn-bar-h"];
bar.rect = { ...bar.rect, height: 110.4 };        // the chips wrap onto a second row (larger text)
ro.cb();
const two = vars["--wn-bar-h"];
bar.pos = "static"; resize();                     // a window under 40rem tall: the bar scrolls away
const short = vars["--wn-bar-h"];
bar.pos = "sticky"; resize();
const back = vars["--wn-bar-h"];
out({ one, two, short, back, observed: ro.el === bar, resizeListeners: (winL.resize || []).length });
""")
        self.assertEqual(r["one"], "56px")
        self.assertEqual(r["two"], "111px")            # rounded up: never a pixel short
        self.assertEqual(r["short"], "0px")
        self.assertEqual(r["back"], "111px")
        self.assertTrue(r["observed"])
        self.assertEqual(r["resizeListeners"], 1)

    def test_measured_again_when_a_reading_setting_changes(self):
        # Round-7 review: from 64rem the bar stays in place at larger text or relaxed spacing, and is sticky otherwise —
        # turning relaxed spacing off in the Aa panel made it sticky at the same size, so neither the ResizeObserver nor
        # a window resize measured it again: --wn-bar-h stayed 0px and keyboard focus could land under the bar
        r = self.run_bar(r"""
const bar = box(80, 880, 64, 56, "static"), feed = box(80, 880, 140, 4000, "static");
comp(bar, feed).watchBar();                       // relaxed spacing: the bar stays in place
const relaxed = vars["--wn-bar-h"];
bar.pos = "sticky";                               // relaxed spacing off: sticky, the same size (no resize)
prefs();
const sameFrame = vars["--wn-bar-h"];             // (measured once the new styles apply: the next frame)
frame();
const normal = vars["--wn-bar-h"];
bar.pos = "static"; prefs(); frame();             // 130 % text: in place again
out({ relaxed, sameFrame, normal, larger: vars["--wn-bar-h"], listeners: (winL["gvlv:prefs"] || []).length });
""")
        self.assertEqual(r, {"relaxed": "0px", "sameFrame": "0px", "normal": "56px", "larger": "0px", "listeners": 1})

    def test_nothing_to_leave_room_for(self):
        r = self.run_bar(r"""
// the three-column layout: the bar is the left column, beside the feed (sticky, but over nothing)
comp(box(80, 304, 88, 420, "sticky"), box(352, 1100, 88, 4000, "static")).watchBar();
const side = vars["--wn-bar-h"];
// hidden (no JavaScript-only bar on screen: display none → no height)
comp(box(0, 0, 0, 0, "sticky"), box(80, 880, 140, 4000, "static")).watchBar();
const hidden = vars["--wn-bar-h"];
delete vars["--wn-bar-h"];
comp(null, box(80, 880, 140, 4000, "static")).watchBar();   // an empty feed: no bar at all
out({ side, hidden, none: vars["--wn-bar-h"] === undefined });
""")
        self.assertEqual(r["side"], "0px")
        self.assertEqual(r["hidden"], "0px")
        self.assertTrue(r["none"])

    def test_without_resize_observer(self):
        r = self.run_bar(r"""
// noRO: an old browser — measured once, and again on every window resize
const bar = box(0, 390, 64, 64, "sticky"), feed = box(16, 374, 150, 4000, "static");
comp(bar, feed).watchBar();
const first = vars["--wn-bar-h"];
bar.rect = { ...bar.rect, height: 96 }; resize();
out({ first, after: vars["--wn-bar-h"], ro: ro === null });
""")
        self.assertEqual(r, {"first": "64px", "after": "96px", "ro": True})


class HeaderAria(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.header = read("src", "_includes", "partials", "header.njk")
        cls.common = json.loads(read("src", "_i18n", "common.json"))

    def test_dropdowns_are_disclosures(self):
        h = self.header
        self.assertNotIn('aria-haspopup="true"', h)
        self.assertNotIn('aria-haspopup="menu"', h)
        self.assertIn('{%- set menuId = "nav-menu-" + loop.index %}', h)
        btn = re.search(r'<button type="button" x-ref="btn"([^>]*)>', h).group(1)
        for bit in ('aria-expanded="false"', ':aria-expanded="open"', 'aria-controls="{{ menuId }}"', '@click="open = !open"'):
            self.assertIn(bit, btn)
        self.assertIn('<div id="{{ menuId }}" x-show="open" x-cloak', h)
        # the keyboard behaviour stays with app.js navMenu (Escape back to the button, tabbing out closes)
        app = read("src", "assets", "js", "app.js")
        self.assertIn('Alpine.data("navMenu"', app)
        self.assertIn("this.$refs.btn.focus()", app)

    def test_the_theme_button_is_a_dark_mode_toggle(self):
        btn = re.search(r'<button type="button" @click="toggleTheme\(\)" class="hidden[^"]*"([^>]*)>', self.header, re.S).group(1)
        self.assertIn("""aria-label="{{ 'nav.theme_dark' | t(L) }}\"""", btn)
        self.assertIn('aria-pressed="false"', btn)
        self.assertIn(""":aria-pressed="(theme === 'dark').toString()\"""", btn)
        self.assertNotIn("nav.theme_aria", self.common)        # the old "Switch light / dark mode" name

    def test_names_start_with_the_visible_words(self):
        # the header's language button shows "ES" on English pages, "EN" on Spanish ones
        self.assertIn('<span>{{ "ES" if L == "en" else "EN" }}</span>', self.header)
        self.assertIn("""aria-label="{{ 'nav.switch_lang_aria' | t(L) }}\"""", self.header)
        name = self.common["nav.switch_lang_aria"]
        self.assertTrue(name["en"].startswith("ES"), name["en"])
        self.assertTrue(name["es"].startswith("EN"), name["es"])
        # Instagram's "Show post here"
        media = json.loads(read("src", "_i18n", "media.json"))
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                self.assertTrue(media["media.ig_load_embed_aria"][lang].startswith(media["media.ig_load_embed"][lang]))
        ig = read("src", "pages", "instagram.njk")
        # (since round 50 each name ends with its post — "(A post from @…, Dec 13, 2026, 9:00 AM CST)", a11y-14 —; it
        # still starts with the visible words, and so does "Hide post"'s, which then got a name of its own)
        self.assertIn("""aria-label="{{ 'media.ig_load_embed_aria' | t(lang) }} ({{ igName }})">{% micon "square-play", "size-4" %} {{ "media.ig_load_embed" | t(lang) }}""", ig)
        self.assertIn("""aria-label="{{ 'media.ig_hide_embed' | t(lang) }} ({{ igName }})">{% micon "x", "size-4" %} {{ "media.ig_hide_embed" | t(lang) }}""", ig)


class LabelInName(unittest.TestCase):
    """WCAG 2.5.3 Label in Name: a button or link that shows short words on a phone and gives screen readers its full
    name — <span class="sm:hidden" aria-hidden="true">{{ "…_short" | t(lang) }}</span><span class="max-sm:sr-only">{{ "…"
    | t(lang) }}</span> — keeps the short words inside the full name, in English and Spanish ("Calendar" in "Add to
    calendar", "Conectarse" in "Conectarse en línea"): a voice-control user says the words they see, and only a name
    that contains them answers. (Round 46's review: the new "Ask for link" was not in "Ask for the Zoom link".) Read in
    every template; a pair whose words are made in code is listed in MADE_ELSEWHERE and checked where they are made.
    Nor may a button or link hide the words it shows behind other words for screen readers (SWAP below: round 46's
    final review, the "77th GSC" quick collection)."""

    PAIR = re.compile(r'<span class="sm:hidden" aria-hidden="true">\{\{\s*(.*?)\s*\}\}</span>'
                      r'<span class="max-sm:sr-only">\{\{\s*(.*?)\s*\}\}</span>')
    KEY = re.compile(r'^"([\w.]+)"\s*\|\s*t\(\s*(?:lang|L)\s*\)$')
    # the online event's "Ask by e-mail" / "Ask by e-mail for the Zoom link" (committee.js shapeEvent askLink: the name
    # depends on its platform) — tests/test_r46_events.py AskForTheLink.test_the_short_words_are_a_part_of_the_name and
    # ThePages
    MADE_ELSEWHERE = {("ev.askLink.short", "ev.askLink.label")}

    def test_the_short_words_are_a_part_of_the_name(self):
        words: dict = {}
        for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
            words.update(json.loads(f.read_text(encoding="utf-8")))
        checked = 0
        for f in sorted((ROOT / "src").rglob("*.njk")):
            for m in self.PAIR.finditer(f.read_text(encoding="utf-8")):
                short, full = m.group(1), m.group(2)
                ks, kf = self.KEY.match(short), self.KEY.match(full)
                with self.subTest(file=f.relative_to(ROOT).as_posix(), short=short):
                    if not (ks and kf):
                        self.assertIn((short, full), self.MADE_ELSEWHERE, "words made in code: check them where they are made")
                        continue
                    checked += 1
                    for lang in ("en", "es"):
                        a, b = words[ks.group(1)][lang], words[kf.group(1)][lang]
                        self.assertIn(a.casefold(), b.casefold(), f"{lang}: the phone's {a!r} is not in the name {b!r}")
        self.assertGreaterEqual(checked, 10)

    # A button or a link that swaps its words: the words shown hidden from screen readers (aria-hidden) and other words
    # read in their place (<span aria-hidden="true">X</span><span class="sr-only">Y</span>) — a pattern that is fine on a
    # badge (no one clicks it) but takes the shown words out of a control's name. (Round 46's final review: the "77th GSC"
    # quick collection on /documents/ was such a button — its name only "77th General Service Conference …".) Allowed
    # only where the words read still hold the words shown (each with why); PAIR's phone words above are checked there;
    # marks that are no words ("↗", "→") do not count.
    CONTROL = re.compile(r"<(button|a|summary)\b[^>]*>(.*?)</\1>", re.S)
    SWAP = re.compile(r'<span\b([^>]*)\baria-hidden="true"[^>]*>((?:(?!</span>).)*?)</span>\s*<span class="sr-only">', re.S)
    SWAPS_OK = {
        # /events/' month calendar: a day's number ("13") — its sr-only words are the day in full ("Wednesday, January 13:
        # Grapevine Meeting, 7:00 PM"), which hold the number (committee.js calendarWeeks day.sr)
        ("src/pages/events.njk", "{{ d.day }}"),
        # the "New to AA?" card's offices: a language tag ("ES") beside the link's own words (the office's name, which
        # are its name) — read as ", Spanish"
        ("src/_includes/macros/ui.njk", "{{ of.lang }}"),
    }

    def swaps(self, src: str) -> list[str]:
        """The words a control shows but hides from its name, in a template's text → [words …]."""
        src = re.sub(r"\{#.*?#\}", "", src, flags=re.S)
        found = []
        for m in self.CONTROL.finditer(src):
            for s in self.SWAP.finditer(m.group(2)):
                if "sm:hidden" in s.group(1):
                    continue
                words = re.sub(r"<[^>]+>|\{%.*?%\}|&#?\w+;", "", s.group(2), flags=re.S).strip()
                if re.search(r"\w", words):
                    found.append(words)
        return found

    def test_the_swap_check_finds_one(self):
        self.assertEqual(self.swaps('<button type="button" class="lib-col"><span class="lib-col-label"><span aria-hidden="true">'
                                    '{{ c.label }}</span><span class="sr-only">{{ c.full }}</span></span></button>'), ["{{ c.label }}"])
        # a badge is no control; a mark is no word; a phone's short words are PAIR's; the words kept in the name are fine
        self.assertEqual(self.swaps('<span class="badge-muted"><span aria-hidden="true">{{ s }}</span><span class="sr-only">{{ l }}</span></span>'
                                    '<a href="x">Go<span aria-hidden="true">&#8288;{% icon "arrow-up-right" %}</span><span class="sr-only"> (new tab)</span></a>'
                                    '<a href="x"><span class="sm:hidden" aria-hidden="true">{{ a }}</span><span class="max-sm:sr-only">{{ b }}</span></a>'
                                    '<button>{{ c.label }}<span class="sr-only"> ({{ c.full }})</span></button>'), [])

    def test_a_control_never_hides_the_words_it_shows(self):
        seen = set()
        for f in sorted((ROOT / "src").rglob("*.njk")):
            name = f.relative_to(ROOT).as_posix()
            for words in self.swaps(f.read_text(encoding="utf-8")):
                seen.add((name, words))
                with self.subTest(file=name, words=words):
                    self.assertIn((name, words), self.SWAPS_OK, "a button or link shows words its name does not have "
                                  "(WCAG 2.5.3): keep them in the name — the whole words added in a .sr-only span after them")
        self.assertEqual(self.SWAPS_OK - seen, set(), "listed but gone: take it off SWAPS_OK")


class Landmarks(unittest.TestCase):
    """axe's landmark-complementary-is-top-level: an <aside> inside a named <section> (a region), an <article>
    or another landmark is a landmark within a landmark — the inner ones are <div>s or named <section>s."""

    TAG = re.compile(r"<(/?)(section|article|aside|main|nav|header|footer|form)\b([^>]*)>", re.I)

    def nested(self, src: str) -> list:
        src = re.sub(r"\{#.*?#\}", "", src, flags=re.S)
        stack, found = [], []
        for m in self.TAG.finditer(src):
            close, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
            if close:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        del stack[i:]
                        break
                continue
            if tag == "aside" and [t for t, named in stack if (t == "section" and named) or t in ("article", "aside", "nav", "header", "footer", "form")]:
                found.append(attrs.strip()[:60])
            stack.append((tag, bool(re.search(r"aria-label(ledby)?=", attrs))))
        return found

    def test_the_check_finds_one(self):
        self.assertEqual(len(self.nested('<section aria-label="x"><div><aside class="a">…</aside></div></section>')), 1)
        self.assertEqual(self.nested('<main><aside class="a"></aside></main><section><aside></aside></section>'), [])

    def test_no_aside_inside_another_landmark(self):
        files = sorted(ROOT.joinpath("src", "pages").glob("*.njk")) + sorted(ROOT.joinpath("src", "_includes").rglob("*.njk"))
        self.assertGreater(len(files), 40)
        for f in files:
            with self.subTest(file=f.name):
                self.assertEqual(self.nested(f.read_text(encoding="utf-8")), [])

    def test_the_inner_ones_kept_their_classes(self):
        self.assertIn('<div class="cm-ann-side">', read("src", "pages", "bulletin.njk"))
        self.assertIn('<div class="sticky-aside">', read("src", "pages", "contribute.njk"))
        self.assertIn('<div class="sticky-aside space-y-5">', read("src", "pages", "gvr.njk"))
        # (the Library's filters: the Documents page's since round 41)
        self.assertIn("""<section id="lib-facets" class="lib-facets hidden lg:block" aria-label="{{ 'library.filters' | t(lang) }}">""",
                      read("src", "pages", "documents.njk"))
        self.assertIn('<div class="mt-8 flex flex-col gap-4 rounded-[var(--radius-card)] border border-line bg-surface-2', read("src", "pages", "read.njk"))


class Smaller(unittest.TestCase):
    def test_only_the_footer_notice_prints(self):
        css = read("src", "assets", "css", "main.css")
        prints = [css[m.start():css.find("\n}", m.start())] for m in re.finditer(r"@media print \{", css)]
        footer = [p for p in prints if ".site-footer {" in p]
        self.assertEqual(len(footer), 1)
        rules = footer[0]
        # the link lists, buttons, "Last updated" and the disclaimer go; the copyright / reprint notice stays
        self.assertIn(".site-footer-main, .site-footer :has(> .site-footer-notice) > :not(.site-footer-notice) { display: none !important; }", rules)
        self.assertNotRegex(rules, r"\.site-footer \{[^}]*display: none")
        self.assertNotRegex(rules, r"\.site-footer-notice \{[^}]*display: none")
        self.assertIn(".site-footer { margin-top: 1.25rem !important; border: 0 !important; background: none !important; }", rules)
        tpl = read("src", "_includes", "partials", "footer.njk")
        self.assertRegex(tpl, r'<footer class="site-footer [^"]*"')
        self.assertRegex(tpl, r'<p class="site-footer-notice [^"]*"><span class="block">\{\{ "footer\.reprints" \| t\(L\) \}\}</span> <span class="mt-2 block">\{\{ "footer\.reprints_note" \| t\(L\) \}\}</span></p>')
        self.assertEqual(tpl.count("site-footer-notice"), 1)
        # the Accessibility page says so
        pr = json.loads(read("src", "_i18n", "access.json"))["access.pr_page2"]
        # (since round 50 the notice prints once, at the top of the first sheet: main.css, tests/test_r50_print.py)
        self.assertIn("the footer's copyright notice prints once, in small type at the top of the first page", pr["en"])
        self.assertIn("el aviso de derechos de autor del pie de página sale una sola vez, en letra pequeña, al principio de la primera página", pr["es"])

    def test_no_hero_art_in_windows_high_contrast(self):
        self.assertIn("@media (forced-colors: active) { .gv-hero-canvas { display: none !important; } }", read("src", "assets", "css", "main.css"))

    def test_the_hidden_hero_art_draws_nothing(self):
        # hero-canvas.js on a pretend page (tests/fakedom.py) with a 2D context that counts what is drawn: in forced
        # colours (the canvas is hidden) nothing — no animation loop, no still picture —; switched off while the page
        # is open, the lights run; switched on again, they stop
        from fakedom import PAGE_JS
        r = run_js(self, PAGE_JS + r"""
          const forced = { matches: true, fns: [] };
          const mm = (q) => /forced-colors/.test(q)
            ? { get matches() { return forced.matches; }, media: q, addEventListener: (t, f) => forced.fns.push(f), removeEventListener() {} }
            : { matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
          const p = page({ html: '<section data-gv-hero><canvas class="gv-hero-canvas"></canvas><h1>Hi</h1></section>', scripts: [] });
          let drawn = 0;
          // (setTransform only sizes the canvas: everything else draws)
          const ctx2d = new Proxy({}, { get: (t, k) => (k in t ? t[k] : (...a) => { if (k !== "setTransform") drawn += 1; return new Proxy({}, { get: () => () => {} }); }),
                                        set: (t, k, v) => { t[k] = v; return true; } });
          p.win.matchMedia = mm;
          p.win.Element.prototype.getContext = () => ctx2d;
          const hero = p.$("[data-gv-hero]");
          Object.defineProperty(hero, "offsetWidth", { value: 900 });
          Object.defineProperty(hero, "offsetHeight", { value: 360 });
          vm.runInContext(fs.readFileSync("src/assets/js/hero-canvas.js", "utf8"), p.win, { filename: "hero-canvas.js" });
          await p.ready();
          await p.tick(3000);
          const res = { forced: drawn, art: p.win.GVHeroArt.arts.length };
          forced.matches = false; forced.fns.forEach((f) => f({ matches: false }));
          await p.tick(3000);
          res.off = drawn;
          forced.matches = true; forced.fns.forEach((f) => f({ matches: true }));
          const at = drawn;
          await p.tick(5000);
          res.onAgain = drawn - at;
          res.errors = p.errors.map(String);
          out(res);""", needs_modules=False)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["art"], 1)
        self.assertEqual(r["forced"], 0, "hidden in forced colours: nothing drawn")
        self.assertGreater(r["off"], 1000, "switched off: the lights run")
        self.assertEqual(r["onAgain"], 0, "switched on again: the loop stops")

    def test_the_digest_youtube_link_is_24px_tall(self):
        dg = read("src", "pages", "digest.njk")
        link = re.search(r'\{% if it\._twin %\}<span class="whitespace-nowrap"><a class="([^"]*)"', dg).group(1).split()
        self.assertTrue({"inline-flex", "min-h-6", "items-center"} <= set(link), link)

    def test_instagram_alt_text_does_not_repeat_the_caption(self):
        ig = read("src", "pages", "instagram.njk")
        img = re.search(r'<img src="\{\{ img \}\}" alt="([^"]*)" width="480"', ig).group(1)
        # (round 43) whose post it is and its day — with "View on Instagram" the link's name —, never the caption
        self.assertEqual(img, "{{ fromDated }}")
        self.assertIn('{%- set fromDated = (fromLabel + ", " + (p.date | fmtDate(lang, "medium"))) if p.date else fromLabel -%}', ig)
        self.assertIn('{% if img and cap %}<p class="line-clamp-3', ig)       # the caption is printed under the picture
        self.assertIn('<span class="sr-only">{{ "media.ig_view" | t(lang) }} ({{ "common.external" | t(lang) }})</span>', ig)

    def test_texas_archive_rows_render_near_the_screen(self):
        css = read("src", "assets", "css", "areas", "published.css")
        self.assertIn(".pw-arc-row { content-visibility: auto; contain-intrinsic-block-size: auto 8.5rem; }", css)
        pr = css[css.index("@media print {"):]
        self.assertIn(".pw-arc-row { break-inside: avoid; content-visibility: visible; }", pr)


class Round7Polish(unittest.TestCase):
    """The round-7 browser testers' last small problems, as the CSS and templates keep them fixed (measured in Edge:
    the year clear of the month's descenders on every mini poster, EN + ES; no word that fits broken in a button on
    /es/meetings/ at 150 % on a 360px phone, no sideways scroll; the pressed chip in Windows High Contrast; the
    tracker's "Discard what you typed?" centred)."""

    def test_the_mini_posters_year_clears_the_descenders(self):
        css = read("src", "assets", "css", "areas", "monthly.css")
        # the name's line is 0.9 high: the p / y / g hang below it — the year's margin grows with the name (em)
        self.assertIn(".mp-mini .mp-year { display: block; margin: 0.5em 0 0; font-size: 0.42em; }", css)
        self.assertNotIn(".mp-mini .mp-year { display: block; margin: 12px 0 0;", css)

    def test_buttons_make_room_for_their_words_on_a_narrow_phone(self):
        css = read("src", "assets", "css", "areas", "access.css")
        narrow = css[css.index("@media (width < 30rem) {\n  :root:where(.gv-prefs):is([data-text=\"130\"]"):]
        narrow = narrow[:narrow.index("\n}")]
        self.assertIn(":not(.btn-sm):not(:is(.mp-poster, .cm-frame) *) { padding-inline: 0.75rem; }", narrow)
        self.assertIn(".btn-ghost:not(.btn-sm):not(:is(.mp-poster, .cm-frame) *) { padding-inline: 0.25rem; }", narrow)
        self.assertLess(narrow.index("padding-inline: 0.75rem"), narrow.index("padding-inline: 0.25rem"))   # (the ghost's wins)
        self.assertIn("overflow-wrap: anywhere", narrow)                       # still the last resort for a word too long
        mt = read("src", "pages", "meetings.njk")
        # a web address breaks at its dot — only when even a line of its own is too narrow for it: an inline-block
        # with a <wbr> (a bare <wbr> broke "Details on aagrapevine / .org" where "Details on / aagrapevine.org" fit),
        # in a span, so it flows with the words (a bare inline-block would be a flex item of its own in the pill)
        wrap = """<span>{{ %s | escape | replace(r/(\\S+)\\.org/g, '<span class="inline-block">$1<wbr>.org</span>') | safe }}</span>"""
        self.assertIn(wrap % '("committee.weekly.details_" + key) | t(lang)', mt)
        self.assertIn(wrap % '"committee.weekly.details_gv" | t(lang)', mt)
        self.assertNotIn('replace(".org", "<wbr>.org")', mt)
        rd = read("src", "pages", "read.njk")                                   # (/read/'s "Read on aagrapevine.org" too)
        self.assertIn(wrap % '"read.read_on" | t(lang, {site: site_})', rd)
        # the slimmer pills must not let a copy button squeeze in beside its neighbour: a min-w-0 button is a "text
        # column" at 130 %+ (main.css: down to 7em) — /digest/'s "Copy for WhatsApp" broke as "WhatsA / pp" beside
        # "More" at 150 % on a 390px phone; 12em keeps its words whole (and the monthly page's pair the same)
        dg = read("src", "pages", "digest.njk")
        self.assertIn('class="btn-primary min-w-0 grow basis-48 [--text-col-min:12em] lg:w-full"', dg)
        mm = read("src", "pages", "monthly-month.njk")
        self.assertEqual(mm.count("min-w-0 grow basis-48 [--text-col-min:12em]"), 2)
        self.assertNotIn("min-w-0 grow basis-48\"", dg + mm)

    def test_the_pressed_chip_in_windows_high_contrast(self):
        css = read("src", "assets", "css", "main.css")
        i = css.index(':root .chip:is([aria-pressed="true"], .is-active) {')
        forced = css[css.rindex("@media (forced-colors: active) {", 0, i):]
        forced = forced[:forced.index("\n}")]
        self.assertIn(':root .chip:is([aria-pressed="true"], .is-active) { border-color: Highlight; background: Highlight; color: HighlightText; forced-color-adjust: none; }', forced)
        self.assertIn(":is(.cm-chip-count, .cm-wn-count) { background: HighlightText; color: Highlight; }", forced)
        lib = read("src", "assets", "css", "areas", "library.css")
        lf = lib[lib.index("@media (forced-colors: active) {"):]
        self.assertIn('.lib-col[aria-pressed="true"] { outline: 3px solid Highlight;', lf)
        self.assertIn('.lib-view button[aria-pressed="true"] { background: Highlight; color: HighlightText;', lf)

    def test_the_trackers_are_you_sure_is_centred(self):
        css = read("src", "assets", "css", "areas", "expenses.css")
        ask = css[css.index(".xp-ask {"):]
        ask = ask[:ask.index("}")]
        self.assertIn("margin: auto;", ask)                                    # (the page's reset set margin: 0 — top-left)
        self.assertIn("max-height: calc(100dvh - 2rem)", ask)


if __name__ == "__main__":
    unittest.main()
