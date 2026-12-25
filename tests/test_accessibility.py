"""Reading comfort ("Aa" panel) and the Accessibility page — static checks that need no browser (the
browser checks — keyboard, read aloud with a mocked voice, larger text at 320–1920 px, axe in high
contrast — are in the QA scripts; README → "Reading & display settings and the Accessibility page").

  * Strings   — every comfort.* (src/_i18n/common.json) and access.* (src/_i18n/access.json) key in
                English AND Spanish, within the design spec's length budgets, and following the wording
                rules ("document", never "PDF"; nothing about how the site updates itself).
  * Contract  — base.njk applies the saved choices (localStorage "gvlv-prefs") to <html> before the
                first paint (data-text / data-spacing / data-contrast / data-motion / data-saver); the
                panel is one non-modal dialog with the #pwa-slot the offline-app script fills.
  * Phone     — config/site.yml `phone_access:` numbers are U.S. dial-in numbers and the callers'
                passcodes are empty or numbers only (Zoom phone passcodes are digits); the one-tap
                "tel:" links write "#" as %23 (a raw # would end the number on Android — needs Node.js).
  * Page      — /accessibility/ and /es/accessibility/ exist, are in the footer (nav.js) and so in the
                search index, and the Meetings page points to its #phone section.
  * Bars      — the bars at the bottom of the screen (read aloud, the offline-app toast, the language
                banner, the podcast mini-player) and the slide deck's controls stay usable on a phone at
                130–150% text (the measured browser check: QA script bars2.mjs).

    python -m unittest tests.test_accessibility -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def strings() -> dict:
    common = json.loads(read("src", "_i18n", "common.json"))
    access = json.loads(read("src", "_i18n", "access.json"))
    out = {k: v for k, v in common.items() if k.startswith("comfort.") or k == "nav.accessibility"}
    out.update(access)
    return out


class Strings(unittest.TestCase):
    def test_every_key_in_both_languages(self):
        s = strings()
        self.assertGreater(len(s), 150)
        for key, val in s.items():
            with self.subTest(key=key):
                self.assertIsInstance(val.get("en"), str)
                self.assertIsInstance(val.get("es"), str)
                self.assertTrue(val["en"].strip() and val["es"].strip())

    def test_every_key_used_by_the_templates_exists(self):
        s = strings()
        src = read("src", "_includes", "partials", "comfort-panel.njk") + read("src", "_includes", "partials", "header.njk") \
            + read("src", "pages", "accessibility.njk") + read("src", "pages", "meetings.njk")
        used = set(re.findall(r'"((?:comfort|access)\.[a-z0-9_]+)"(?!\s*\+)', src))
        # keys built in the template from a prefix ("access.f_" + name + "_t", "access.cap_" + c + n …)
        prefixes = set(re.findall(r'"((?:comfort|access)\.[a-z0-9_]+)"\s*\+', src))
        self.assertTrue(used)
        for key in sorted(used):
            with self.subTest(key=key):
                self.assertTrue(key in s, key)
        for p in prefixes:
            with self.subTest(prefix=p):
                self.assertTrue(any(k.startswith(p) for k in s), p)

    def test_length_budgets(self):
        s = strings()
        budgets = {  # design spec 1.18: hero subtitle 110/135, buttons 24/28, chips 16/20
            "access.hero_sub": (110, 135),
            **{k: (24, 28) for k in ("access.open_settings", "access.open_short", "access.cap_watch", "access.asl_gv_btn",
                                     "access.ph_ask_btn", "access.fb_btn", "access.pr_posters_link", "access.aud_listen_cta",
                                     "access.aud_weekly_cta", "access.aud_record_cta", "access.aud_aa_cta", "comfort.read_play",
                                     "comfort.reset", "access.join_by_phone")},
            **{k: (16, 20) for k in s if k.startswith("access.nav_")},
        }
        for key, (en, es) in budgets.items():
            with self.subTest(key=key):
                self.assertLessEqual(len(s[key]["en"]), en)
                self.assertLessEqual(len(s[key]["es"]), es)

    def test_wording_rules(self):
        banned = re.compile(r"\bPDF\b|\bcrawl|\brobot|\bbot\b|automatically|itself every|every (day|morning)|GitHub Action|Cloudflare", re.I)
        for key, val in strings().items():
            for lang in ("en", "es"):
                with self.subTest(key=key, lang=lang):
                    self.assertIsNone(banned.search(val[lang]), val[lang])


class Contract(unittest.TestCase):
    def test_head_script_applies_the_saved_choices_before_paint(self):
        base = read("src", "_includes", "layouts", "base.njk")
        head = base.split("<title>")[0]
        self.assertIn('localStorage.getItem("gvlv-prefs")', head)
        # (contrast "Follow my device", the default: the device's own setting before the first paint too — round 50)
        self.assertIn('matchMedia("(prefers-contrast: more)").matches', head)
        for attr in ("data-text", "data-spacing", "data-contrast", "data-motion", "data-saver"):
            self.assertIn(f'setAttribute("{attr}"', head, attr)
        self.assertIn("try {", head)
        self.assertRegex(head, r"saveData === true")
        self.assertRegex(head, r"slow-2g\|2g")

    def test_panel_markup(self):
        panel = read("src", "_includes", "partials", "comfort-panel.njk")
        header = read("src", "_includes", "partials", "header.njk")
        self.assertIn('{% include "partials/comfort-panel.njk" %}', header)
        self.assertEqual(panel.count('<div id="pwa-slot"></div>'), 1)
        self.assertIn('role="dialog"', panel)
        self.assertIn('aria-modal="false"', panel)
        self.assertIn('aria-labelledby="gvlv-title"', panel)
        for group in ("text", "spacing", "contrast", "motion", "saver"):
            self.assertIn(f'seg("{group}"', panel, group)
        # the Aa buttons: header (from 640 px) and the drawer, all pointing at the one panel
        self.assertGreaterEqual(header.count('aria-controls="gvlv-panel"'), 3)
        # the Menu button names the drawer only once Alpine has made it (x-teleport): without JavaScript a
        # plain aria-controls="mobile-drawer" pointed at nothing (axe: aria-valid-attr-value)
        self.assertIn(":aria-controls=\"'mobile-drawer'\"", header)
        self.assertNotIn(' aria-controls="mobile-drawer"', header)
        self.assertIn('"comfort.button"', header)
        # the order the offline-app contract expects: data saver, then #pwa-slot, then Reset
        self.assertLess(panel.index('seg("saver"'), panel.index('id="pwa-slot"'))
        self.assertLess(panel.index('id="pwa-slot"'), panel.index('"comfort.reset"'))

    def test_raw_messages_say_their_language(self):
        # /status/'s technical details show the update's own messages (English): each is lang="en" and has a
        # caption that says so on /es/status/ — the one place the Spanish page shows words in English
        status = read("src", "pages", "status.njk")
        pres = [m.start() for m in re.finditer(r'<pre lang="en"', status)]
        self.assertEqual(len(pres), 2)
        for at in pres:
            self.assertIn('"community.status.raw_message" | t(lang)', status[at - 200:at])
        strings = json.loads(read("src", "_i18n", "community.json"))
        self.assertIn("(en inglés)", strings["community.status.raw_message"]["es"])

    def test_app_js_prefs_api(self):
        app = read("src", "assets", "js", "app.js")
        self.assertIn('var PREF_KEY = "gvlv-prefs";', app)
        self.assertIn('"gvlv:prefs"', app)
        self.assertRegex(app, r"text: \[100, 115, 130, 150\]")
        self.assertRegex(app, r'saver: \["off", "on", "auto"\]')
        # contrast: Normal / High / Follow my device — the default since round 50 (prefers-contrast: more → high)
        self.assertRegex(app, r'contrast: \["normal", "high", "auto"\]')
        self.assertIn('contrast: "auto", motion: "auto"', app)
        self.assertIn('window.matchMedia("(prefers-contrast: more)")', app)
        # every storage access is guarded
        for m in re.finditer(r"localStorage\.(getItem|setItem|removeItem)", app):
            window = app[max(0, m.start() - 200):m.start()]
            self.assertIn("try", window, app[m.start() - 80:m.end() + 40])


class Phone(unittest.TestCase):
    def setUp(self):
        self.cfg = yaml.safe_load(read("config", "site.yml"))

    def test_dial_in_numbers(self):
        nums = self.cfg["phone_access"]["numbers"]
        self.assertGreaterEqual(len(nums), 3)
        self.assertTrue(any("346" in n["number"] for n in nums), "Houston first/among the numbers")
        for n in nums:
            with self.subTest(number=n["number"]):
                digits = re.sub(r"\D", "", n["number"])
                self.assertRegex(digits, r"^1[2-9]\d{2}[2-9]\d{6}$")
                self.assertTrue(n.get("city"))

    def test_phone_passcodes_are_numbers_or_empty(self):
        pa = self.cfg["phone_access"]
        # (the committee's part is gone while its meeting is on Google Meet: no number to call)
        for part in ("committee", "weekly_open"):
            with self.subTest(part=part):
                self.assertRegex(str((pa.get(part) or {}).get("phone_passcode") or ""), r"^\d*$")

    def test_meeting_ids(self):
        # the committee meeting: a Zoom ID of 9 to 11 digits on a Zoom link, else (Google Meet) its meeting code
        meeting = self.cfg["meeting"]
        if "zoom.us/" in str(meeting.get("online_url") or meeting.get("zoom_url") or ""):
            self.assertRegex(re.sub(r"\D", "", str(meeting["meeting_id"])), r"^\d{9,11}$")
        else:
            self.assertRegex(str(meeting.get("meeting_id") or ""), r"^(?:[a-z]{3}-[a-z]{4}-[a-z]{3})?$")
        self.assertRegex(re.sub(r"\D", "", str(self.cfg["lavina_weekly_open"]["zoom_id"])), r"^\d{9,11}$")

    def test_accessibility_links(self):
        links = self.cfg["links"]
        self.assertRegex(links["asl_playlist"], r"^https://www\.youtube\.com/playlist\?list=PL[\w-]+$")
        for k in ("aa_big_book", "aa_twelve_and_twelve", "aa_accessibility_resources"):
            self.assertTrue(links[k].startswith("https://www.aa.org/"), k)
        # the Spanish pages of the two books (the Spanish page's ASL list; the Twelve and Twelve's also its audio,
        # read aloud in Spanish): aa.org's Spanish pages carry the same ASL videos
        for k in ("aa_big_book_es", "aa_twelve_and_twelve_es"):
            self.assertTrue(links[k].startswith("https://www.aa.org/es/"), k)
        self.assertRegex(links["aa_access_email"], r"^[\w.+-]+@aa\.org$")


class OneTapLinks(unittest.TestCase):
    """/accessibility/#phone "Call …" buttons (eleventy/filters/access.js oneTap / axPhone)."""

    def test_the_hash_is_escaped(self):
        # (settings of its own, in the form config/site.yml writes them: the committee's numbers are checked by Phone)
        site = {"meeting": {"meeting_id": "123 456 7890", "passcode": "abc123"},
                "phone_access": {"numbers": [{"number": "+1 346 248 7799", "city": "Houston"},
                                             {"number": "+1 312 626 6799", "city": "Chicago"}],
                                 "committee": {"phone_passcode": ""}, "weekly_open": {"phone_passcode": "238047"}}}
        weekly = [{"zoomDigits": "87120368287", "zoomId": "871 2036 8287", "passcode": "238047", "title": "Weekly Open"}]
        res = run_js(self, """
            const A = await imp("eleventy/filters/access.js");
            out({ one: A.oneTap("+13462487799", "87120368287", "238047"), plain: A.oneTap("+13462487799", "87120368287", "abc"),
                  phone: A.axPhone(input.site, input.weekly, "en") });
        """, data={"site": site, "weekly": weekly}, needs_modules=False)
        # Zoom's one-tap form, with every "#" written %23 (RFC 3966): Android's dialer drops a raw "#"
        # and everything after it, so the meeting ID would never be entered
        self.assertEqual(res["one"], "tel:+13462487799,,87120368287%23,,,,*238047%23")
        self.assertEqual(res["plain"], "tel:+13462487799,,87120368287%23")      # no digits-only passcode
        calls = [m["call"] for m in res["phone"]["meetings"]]
        self.assertGreaterEqual(len(calls), 2)                                    # the committee + the weekly room
        for href in calls:
            with self.subTest(href=href):
                self.assertRegex(href, r"^tel:\+1\d{10},,\d{9,11}%23(,,,,\*\d+%23)?$")
                self.assertNotIn("#", href)

    def test_a_google_meet_code_has_no_number_to_call(self):
        # the committee meeting on Google Meet ("rva-tmst-vdb"): no committee entry on the phone page — only the
        # weekly open meetings' Zoom room, which callers can dial
        site = {"meeting": {"platform": "Google Meet", "online_url": "https://meet.google.com/abc-defg-hij",
                            "meeting_id": "abc-defg-hij"},
                "phone_access": {"numbers": [{"number": "+1 346 248 7799", "city": "Houston"}],
                                 "weekly_open": {"phone_passcode": ""}}}
        weekly = [{"zoomDigits": "87120368287", "zoomId": "871 2036 8287", "passcode": "238047", "title": "Weekly Open"}]
        res = run_js(self, """
            const A = await imp("eleventy/filters/access.js");
            out(A.axPhone(input.site, input.weekly, "en").meetings.map((m) => [m.key, m.call]));
        """, data={"site": site, "weekly": weekly}, needs_modules=False)
        self.assertEqual(res, [["weekly-87120368287", "tel:+13462487799,,87120368287%23,,,,*238047%23"]])


class Bars(unittest.TestCase):
    """On a phone at 130–150% text or with relaxed spacing, the bars at the bottom of the screen give
    their words a row of their own with the buttons under them at the right (flex-wrap; the action and
    Close in one group), show their text at 115% at most below 640px (--bar-zoom) and never grow past
    40% of the screen (they scroll). main.css's "wrap the row, un-truncate the label" rules for <main>
    leave the podcast mini-player alone (it stays one row), and the slide deck's controls keep their
    100% size on a phone (--deck-zoom), so Exit is always on the screen."""

    def test_bottom_bars(self):
        css = {n: read("src", "assets", "css", "areas", f"{n}.css") for n in ("access", "pwa", "community", "media", "orientation")}
        self.assertRegex(css["access"], r':root:where\(\.gv-prefs\)\[data-text="130"\] \{ --bar-zoom: 0\.88\d*; \}')
        self.assertRegex(css["access"], r':root:where\(\.gv-prefs\)\[data-text="150"\] \{ --bar-zoom: 0\.76\d*; \}')
        for name, sel in (("access", ".tts-bar {"), ("pwa", ".pwa-toast {"), ("community", ".cm-lang-banner-card {")):
            block = css[name][css[name].index(sel):]
            block = block[: block.index("}")]
            with self.subTest(bar=sel):
                self.assertIn("flex-wrap: wrap", block)
                self.assertIn("max-height: 40vh", block)
                self.assertIn("var(--bar-zoom, 1)", css[name])
        self.assertIn('class="tts-bar-actions"', read("src", "_includes", "partials", "comfort-panel.njk"))
        self.assertIn('class="cm-lang-banner-actions"', read("src", "_includes", "partials", "lang-banner.njk"))
        self.assertIn('class="pwa-toast-actions"', read("src", "assets", "js", "pwa.js"))
        self.assertIn(".media-mini-card { zoom: var(--bar-zoom, 1); }", css["media"])
        self.assertGreaterEqual(read("src", "assets", "css", "main.css").count(".media-mini) *)"), 3)
        self.assertIn(".o101-deck-bar { zoom: var(--deck-zoom, 1); }", css["orientation"])


# A build of the Accessibility page alone (its ONLY switch), both languages, with links of the test's own (not the
# committee's file: the Phone tests above judge that one)
LINKS = {"aa_big_book": "https://www.aa.org/bb-test", "aa_big_book_es": "https://www.aa.org/es/bb-test",
         "aa_twelve_and_twelve": "https://www.aa.org/tt-test", "aa_twelve_and_twelve_es": "https://www.aa.org/es/tt-test",
         "aa_accessibility_resources": "https://www.aa.org/files/doc-test.pdf"}
PAGE_JS = r"""
process.env.ONLY = "accessibility";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-access-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(cfg) {
      // (the document: no Spanish twin)
      cfg.addGlobalData("eleventyComputed", { site: (data) => ({ ...data.site, links: { ...data.site.links, ...input, aa_accessibility_resources_es: "" } }) });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url === "/accessibility/" || p.url === "/es/accessibility/").map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class BuiltPage(unittest.TestCase):
    """The built page, both languages (Eleventy itself; needs Node.js and the npm packages)."""
    pages: dict | None = None

    def built(self) -> dict:
        if BuiltPage.pages is None:
            BuiltPage.pages = run_js(self, PAGE_JS, data=LINKS, timeout=600, env={"STRICT_BUILD": "", "ONLY": ""})
        return BuiltPage.pages

    def asl_rows(self, url: str) -> list[dict]:
        html = self.built()[url]
        i = html.index('id="asl"')
        sec = html[i:html.index("</section>", i)]
        rows = []
        for m in re.finditer(r'<li><a class="tap-link[^"]*" href="([^"]+)"[^>]*hreflang="([^"]+)"><span class="min-w-0 flex-1">(.*?)</span>', sec, re.S):
            rows.append({"href": m.group(1), "hreflang": m.group(2), "text": re.sub(r"<[^>]+>", "", m.group(3)).strip()})
        return rows

    def test_the_asl_list_in_the_pages_language(self):
        """aa.org's Spanish pages of the Big Book and the Twelve and Twelve carry the same ASL videos: on /es/ the
        list opens a link's Spanish twin (hreflang="es", no "(en inglés)"); a link without one (the
        accessibility-resources document, English only) keeps its English page and says so. The English page
        opens the English links, as before."""
        en = self.asl_rows("/accessibility/")
        self.assertEqual([r["href"] for r in en], [LINKS["aa_big_book"], LINKS["aa_twelve_and_twelve"], LINKS["aa_accessibility_resources"]])
        for r in en:
            with self.subTest(lang="en", href=r["href"]):
                self.assertEqual(r["hreflang"], "en")
                self.assertNotIn("(in English)", r["text"])
        es = self.asl_rows("/es/accessibility/")
        self.assertEqual([r["href"] for r in es], [LINKS["aa_big_book_es"], LINKS["aa_twelve_and_twelve_es"], LINKS["aa_accessibility_resources"]])
        for r in es[:2]:
            with self.subTest(lang="es", href=r["href"]):
                self.assertEqual(r["hreflang"], "es")
                self.assertNotIn("inglés", r["text"])
        self.assertEqual(es[2]["hreflang"], "en")
        self.assertTrue(es[2]["text"].endswith("(en inglés)"), es[2]["text"])


class Page(unittest.TestCase):
    def test_page_and_footer_link(self):
        page = read("src", "pages", "accessibility.njk")
        self.assertIn("accessibility/index.html", page)
        self.assertIn("pagination: { data: languages", page)
        for anchor in ("settings", "captions", "asl", "audio", "phone", "print", "feedback"):
            self.assertIn(f'id="{anchor}"', page, anchor)
        nav = read("src", "_data", "nav.js")
        self.assertRegex(nav, r'key: "nav\.accessibility", url: "/accessibility/"')

    def test_meetings_page_points_to_phone_section(self):
        meetings = read("src", "pages", "meetings.njk")
        self.assertGreaterEqual(meetings.count("#phone"), 3)
        self.assertIn('"access.join_by_phone"', meetings)


if __name__ == "__main__":
    unittest.main()
