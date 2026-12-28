"""The installable app / offline use / Data saver ("works with a weak signal") — static checks that
need no browser (the browser checks are in the QA scripts; README → "Install the app, offline use
and Data saver").

  * Icons      — every manifest icon exists at its size; "any" icons have transparent corners;
                 maskable + iPhone icons are opaque and keep the mark inside the 80 % safe circle.
  * Strings    — src/_i18n/pwa.json: every key in English AND Spanish, within the length budgets of
                 the design spec; every pwa.* key the offline page uses exists.
  * Pages      — the offline page ("Saved pages & app") is a page like the others: in the sitemap and
                 the collections, indexed; base.njk links the manifest and (partials/icon-links.njk) the iPhone
                 icon, loads install-core.js right before pwa.js and versions styles/scripts with
                 build.version. (Installing as an app — the steps
                 on /offline/, install-core.js, the notice, the stand-in's script: test_pwa_install.)
  * Worker     — sw-core.js only handles GET requests to our own origin, revalidates navigations,
                 never skips waiting on its own, and keeps visitors' saved pages across versions — and
                 the booth display's copy (gvlv-booth-v1: never trimmed; its photos and videos are answered
                 before the byte-range rule, so a video plays offline). Its behaviour: test_pwa_worker.

    python -m unittest tests.test_pwa -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "src" / "assets" / "img"


def read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


class Icons(unittest.TestCase):
    ANY = {"app-icon-192.png": 192, "app-icon-512.png": 512}
    FULL = {"app-icon-maskable-192.png": 192, "app-icon-maskable-512.png": 512, "apple-touch-icon-180.png": 180}

    def test_sizes(self):
        for name, size in {**self.ANY, **self.FULL}.items():
            with self.subTest(name=name), Image.open(IMG / name) as im:
                self.assertEqual(im.size, (size, size))

    def test_any_icons_have_transparent_corners(self):
        for name, size in self.ANY.items():
            with Image.open(IMG / name) as f:
                im = f.convert("RGBA")
            with self.subTest(name=name):
                self.assertEqual(im.getpixel((0, 0))[3], 0)
                self.assertEqual(im.getpixel((size - 1, size - 1))[3], 0)
                self.assertEqual(im.getpixel((size // 2, size // 2))[3], 255)

    def test_full_bleed_icons_are_opaque_and_mark_is_in_safe_zone(self):
        for name, size in self.FULL.items():
            with Image.open(IMG / name) as f:
                im = f.convert("RGBA")
            with self.subTest(name=name):
                self.assertEqual(im.getchannel("A").getextrema(), (255, 255))
                # the mark (gold grapes, green leaf) never leaves the maskable safe circle (radius 40 %)
                c = (size - 1) / 2
                far = 0.0
                px = im.load()
                for y in range(size):
                    for x in range(size):
                        r, g, b, _ = px[x, y]
                        if r > 180 or g > 170:
                            far = max(far, math.hypot(x - c, y - c))
                self.assertGreater(far, 0.15 * size, "the mark is missing")
                self.assertLess(far, 0.40 * size)

    def test_manifest_template_lists_the_icons(self):
        src = read("src", "pages", "manifest.11ty.js")
        for name in [*self.ANY, "app-icon-maskable-192.png", "app-icon-maskable-512.png"]:
            self.assertIn(name, src)
        self.assertIn('"maskable"', src)
        self.assertIn('display: "standalone"', src)
        self.assertIn('short_name: "GV/LV 65"', src)
        self.assertIn('name: "Grapevine / La Viña — NETA 65"', src)


class Strings(unittest.TestCase):
    def setUp(self):
        self.pwa = json.loads(read("src", "_i18n", "pwa.json"))

    def test_every_key_in_both_languages(self):
        for key, v in self.pwa.items():
            with self.subTest(key=key):
                self.assertTrue(key.startswith("pwa."))
                self.assertTrue((v.get("en") or "").strip())
                self.assertTrue((v.get("es") or "").strip())

    def test_length_budgets(self):
        # design spec §1.2 / §1.18: hero subtitle 110 / 135, eyebrow 32 / 38 characters
        for key in ("pwa.offline.sub", "pwa.offline.sub_online", "pwa.offline.sub_direct"):
            self.assertLessEqual(len(self.pwa[key]["en"]), 110, key)
            self.assertLessEqual(len(self.pwa[key]["es"]), 135, key)
        self.assertLessEqual(len(self.pwa["pwa.offline.eyebrow"]["en"]), 32)
        self.assertLessEqual(len(self.pwa["pwa.offline.eyebrow"]["es"]), 38)

    def test_offline_page_keys_exist(self):
        used = set(re.findall(r"['\"](pwa\.[a-z0-9_.]+)['\"]", read("src", "pages", "offline.njk")))
        self.assertTrue(used)
        self.assertEqual(used - set(self.pwa), set())

    def test_no_pdf_wording(self):
        for key, v in self.pwa.items():
            for lang in ("en", "es"):
                self.assertNotRegex(v[lang], r"\bPDF\b", f"{key}.{lang}")


class Pages(unittest.TestCase):
    def test_offline_page_is_a_page_like_the_others(self):
        # "Saved pages & app" holds the steps to install the site: in the sitemap and the collections, indexed
        # (canonical + hreflang) — the worker's stand-in copy only exists on a visitor's device
        src = read("src", "pages", "offline.njk")
        self.assertNotRegex(src, r"(?m)^sitemap: false$")
        self.assertNotRegex(src, r"(?m)^eleventyExcludeFromCollections: true$")
        self.assertRegex(src, r"(?m)^pageKey: offline$")
        base = read("src", "_includes", "layouts", "base.njk")
        self.assertNotIn('pageKey == "offline"', base)
        self.assertNotIn('content="noindex', base)          # (round 43: no page of the site carries one)
        self.assertIn('"/offline/"', read("src", "pages", "sitemap.11ty.js"))       # REQUIRED there (test_pwa_install)

    def test_base_layout_wiring(self):
        base = read("src", "_includes", "layouts", "base.njk")
        self.assertIn("'/manifest.webmanifest' | lurl(L)", base)
        self.assertIn('/assets/js/pwa.js?v={{ build.version }}', base)
        # install-core.js (window.GVInstall) is loaded before pwa.js, which uses it; both deferred
        core = '<script src="/assets/js/install-core.js?v={{ build.version }}" defer></script>'
        self.assertIn(core, base)
        self.assertLess(base.index(core), base.index('<script src="/assets/js/pwa.js?v={{ build.version }}" defer></script>'))
        self.assertIn('/assets/css/main.css?v={{ build.version }}', base)
        # ONE address-bar colour, the light theme's: the site starts light whatever the device's setting (no
        # light / dark media pair); the theme script sets the dark one before the first paint for a saved "dark"
        self.assertEqual(re.findall(r'<meta name="theme-color"[^>]*>', base), ['<meta name="theme-color" content="#07457c">'])
        self.assertNotIn("prefers-color-scheme", base)
        # the iPhone icon, with the favicons: partials/icon-links.njk (tests/test_r37_icons.py checks them all)
        self.assertIn('{% include "partials/icon-links.njk" %}', base)
        self.assertIn('rel="apple-touch-icon" href="/assets/img/apple-touch-icon-180.png"',
                      read("src", "_includes", "partials", "icon-links.njk"))
        self.assertIn('@import "./areas/pwa.css";', read("src", "assets", "css", "main.css"))

    def test_build_version_ignores_synced_content(self):
        src = read("src", "_data", "build.js")
        roots = re.search(r"const ROOTS = \[([^\]]+)\]", src).group(1)
        self.assertNotIn('"data"', roots)
        self.assertIn('path.join("src", "assets", "cache")', src)


class Worker(unittest.TestCase):
    def setUp(self):
        self.core = read("src", "_includes", "pwa", "sw-core.js")
        self.tpl = read("src", "pages", "sw.11ty.js")

    def test_only_our_own_get_requests(self):
        self.assertIn('if (req.method !== "GET") return;', self.core)
        self.assertIn("if (url.origin !== self.location.origin || !url.pathname.startsWith(BASE)) return;", self.core)
        self.assertIn('if (req.headers.has("range")) return;', self.core)

    def test_navigations_are_network_first_and_revalidated(self):
        self.assertIn('fetch(new Request(event.request, { cache: "no-cache" }))', self.core)
        self.assertRegex(self.core, r"const NAV_TIMEOUT = 4000;")
        # no saved copy and no answer at all by then: the offline page (a connection that hangs)
        self.assertRegex(self.core, r"const NAV_GIVEUP = 15000;")
        self.assertIn("setTimeout(resolve, NAV_GIVEUP - NAV_TIMEOUT, null)", self.core)

    def test_an_update_waits_for_nobody(self):
        # (the owner, December 28, 2026: no more "press OK" after every update) a new version takes over as soon as its
        # files are in — asked first of all, before anything in install can fail or wait; the pages it does not reload
        install = self.core[self.core.index('addEventListener("install"'):self.core.index('addEventListener("activate"')]
        self.assertRegex(install, r"(?s)\(event\) => \{\s*(//[^\n]*\n\s*)*self\.skipWaiting\(\);\s*event\.waitUntil\(")
        self.assertIn("await self.clients.claim();", self.core)
        self.assertNotIn(".navigate(", self.core)
        # (the booth display still asks one that waits for an old worker to finish)
        self.assertIn('if (d.type === "SKIP_WAITING") self.skipWaiting();', self.core)

    def test_saved_pages_survive_new_versions(self):
        self.assertIn('pages: PREFIX + "pages-v1"', self.core)
        self.assertIn('saved: PREFIX + "saved-v1"', self.core)
        self.assertIn('shell: PREFIX + "shell-" + V', self.core)
        self.assertRegex(self.core, r"LIMIT = \{ static: \d+, pages: 80, img: 200")

    def test_the_booth_display_copy(self):
        # gvlv-booth-v1 is in CACHE (activate keeps it) and has no LIMIT (never trimmed: the booth's own list decides);
        # its photos and videos are routed BEFORE the byte-range early return — a media player asks in parts
        self.assertIn('booth: PREFIX + "booth-v1"', self.core)
        self.assertNotIn("booth", re.search(r"const LIMIT = \{([^}]*)\}", self.core).group(1))
        self.assertLess(self.core.index("event.respondWith(boothMedia(event, url))"), self.core.index('if (req.headers.has("range")) return;'))
        self.assertIn('const booth = { media: "about/booth/media/", json: "about/booth.json" };', self.tpl)
        self.assertIn("save, files, booth };", self.tpl)
        for msg in ("BOOTH_SAVE", "BOOTH_STATUS", "BOOTH_CLEAR", "BOOTH_PROGRESS", "BOOTH_DONE", "BOOTH_CLEARED"):
            self.assertIn(f'"{msg}"', self.core)

    def test_template_config(self):
        for needle in ('permalink: "/sw.js"', "offline.en, offline.es", '"monthly/{month}/"', '"meetings/"', '"contribute/"', '"shop/"'):
            self.assertIn(needle, self.tpl)
        # install-core.js is in the shell but optional: without it pwa.js links to the steps (/offline/#steps)
        self.assertIn("a(`assets/js/install-core.js?v=${v}`)", self.tpl)
        self.assertNotIn("install-core", re.search(r"const required = \[(.*?)\];", self.tpl, re.S).group(1))

    def test_the_shell_keeps_every_latin_font(self):
        # the faces main.css loads — no Inter italic since November 2026 (its italic is the upright face slanted, offline
        # too: tests/test_fonts.py), Fraunces' italic kept (Home's hero and quotes); the latin-ext files are left out on
        # purpose — unicode-range fetches them only for rare letters, and every Spanish one is in latin
        css = read("src", "assets", "css", "main.css")
        fonts = sorted(set(re.findall(r'url\("\.\./fonts/([a-z0-9-]+\.woff2)"\)', css)) - {f for f in re.findall(r"[a-z0-9-]+-latin-ext-[a-z0-9-]+\.woff2", css)})
        self.assertEqual(fonts, ["fraunces-latin-opsz-italic.woff2", "fraunces-latin-opsz-normal.woff2", "inter-latin-wght-normal.woff2"])
        shell = re.search(r"const shell = \[(.*?)\];", self.tpl, re.S).group(1)
        for f in fonts:
            self.assertIn(f'a("assets/fonts/{f}")', shell)


if __name__ == "__main__":
    unittest.main()
