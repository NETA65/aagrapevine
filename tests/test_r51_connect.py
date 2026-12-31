"""Round 51 — ways to stay connected (the owner's three links, config/site.yml `links`):

  * google_group  — the committee's own e-mail group on Google Groups (announcements; anyone can ask to join)
  * lv_whatsapp   — "LA VIÑA", the WhatsApp group the La Viña office runs (in Spanish)
  * gv_read_aloud — "Grapevine Read Aloud", the Chrome extension that reads aagrapevine.org's stories aloud

Where each is (a link left empty in the settings is left out everywhere — these checks follow the settings, they never
judge them):

  * Footer   — every page's "Stay updated" column: the two groups right under "All the ways to stay updated", La Viña's
               first on /es/, each a new tab with the small arrow and "(external)" — and NOT counted among the official
               sites (site-footer-official stays the two magazines' sites: tests/browser/test_r38_large_text.py); a
               label's last word keeps the arrow beside it.
  * Gvr      — /gvr/#steps "Stay up to date": the two groups (same order) before the digest and the RSS feed, and the
               step's words name them while both are set (read.gvr.s_updates_groups).
  * ReadAloud — the extension's note (src/_includes/macros/connect.njk readAloud): on /read/ right under the
               subscribers note, before the archive; /listen/#read-aloud (its own h2) after the episodes and before
               "Tell your group"; /accessibility/#audio (an h3) under the audio cards. Each: one button to its store
               page (a new tab, "(external)", hreflang="en" on /es/), its name marked lang="en" on /es/, the small print
               (made by the committee's volunteers, not AA Grapevine's; aagrapevine.org only; collects nothing).
  * Words    — connect.json: both languages, the same {placeholders}.
  * EmptySettings — the same pages built with links emptied (an Eleventy run whose `site.links` — and the Area's
               sign-up form, sources.area_emails.subscribe_url — are overridden), every word still true (config/site.yml:
               "Leave one empty to take it off every page"): only La Viña's group set → its card, its footer link and
               its GVR link alone, the GVR step's usual words, #groups' line naming La Viña's group alone, "Also by
               e-mail: …" over the digest and the Area's card, no e-mail group in the committee's sameAs, no Read Aloud
               note anywhere, Home's tile saying "groups to join"; only the e-mail group set (no Area's card) →
               likewise for it, the digest's own line; no group set → no #groups section nor its page-nav chip, #email
               first again with "Two lists: …" over the digest and the Area's card, no footer link, no GVR link, the
               page's description, Home's tile and the page's search result from before round 51, no search result
               for #groups. The checks for an address look only where the setting puts it (the footer's column,
               #groups, the GVR step, sameAs): a bulletin post may quote a group's address anywhere else on a page.
(/stay-updated/#groups: tests/test_stay_updated.py; the committee's sameAs: tests/test_seo_head.py.)

    python -m unittest tests.test_r51_connect -v
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
LINKS = CFG.get("links") or {}
GG, WA, RA = LINKS.get("google_group") or "", LINKS.get("lv_whatsapp") or "", LINKS.get("gv_read_aloud") or ""
I18N: dict = {}
for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    I18N.update(json.loads(f.read_text(encoding="utf-8")))
CONNECT = json.loads((ROOT / "src" / "_i18n" / "connect.json").read_text(encoding="utf-8"))

PAGES = ("/", "/es/", "/read/", "/es/read/", "/listen/", "/es/listen/", "/accessibility/", "/es/accessibility/",
         "/gvr/", "/es/gvr/")
WANT = PAGES + ("/stay-updated/", "/es/stay-updated/")
PAGES_JS = r"""
// (EmptySettings' build with no group: the site search's files too — the page's and the section's results)
process.env.ONLY = "index,read,listen,accessibility,gvr,stay-updated" + (input && input.search ? ",search-index" : "");
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r51-"));
try {
  const links = input && input.links, area = input && input.area;
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    // (EmptySettings: some links emptied, as the committee may leave them in config/site.yml — and the Area's sign-up
    // form set or not, sources.area_emails.subscribe_url: the words over /stay-updated/#email follow both)
    config(cfg) {
      if (links || area) cfg.addGlobalData("eleventyComputed", { site: (data) => ({ ...data.site,
        links: { ...data.site.links, ...(links || {}) },
        sources: area ? { ...data.site.sources, area_emails: { ...(data.site.sources || {}).area_emails, ...area } } : data.site.sources }) });
    },
  });
  const pages = await elev.toJSON();
  const want = new Set([...%s, "/search-index.json", "/es/search-index.json"]);
  out(Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
""" % json.dumps(list(WANT))


def lang_of(url: str) -> str:
    return "es" if url.startswith("/es/") else "en"


def joins(lang: str) -> list[str]:
    """The groups' links that are set, in the page language's order."""
    return [u for u in ([WA, GG] if lang == "es" else [GG, WA]) if u]


def plain(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


class Words(unittest.TestCase):
    def test_both_languages(self):
        for k, v in CONNECT.items():
            with self.subTest(key=k):
                self.assertTrue(v["en"].strip() and v["es"].strip())
                self.assertEqual(set(re.findall(r"\{(\w+)\}", v["en"])), set(re.findall(r"\{(\w+)\}", v["es"])))
        # what /es/ must say of an English-only tool for aagrapevine.org
        self.assertIn("aalavina.org", CONNECT["connect.ra_fine"]["es"])
        self.assertIn("inglés", CONNECT["connect.ra_text"]["es"])



class Built(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if Built.built is None:
            Built.built = run_js(self, PAGES_JS, timeout=900)
        self.p = Built.built

    def page(self, url: str) -> str:
        self.assertIn(url, self.p, f"{url} was built")
        return self.p[url]

    # ------------------------------------------------------------------ footer
    def test_the_footer_column(self):
        for url in PAGES:
            lang = lang_of(url)
            with self.subTest(url=url):
                foot = self.page(url)
                foot = foot[foot.index('<footer class="site-footer'):]
                h = foot.index(f'>{html.escape(I18N["footer.stay_updated"][lang], quote=False)}</h2>')
                col = foot[h:foot.index("</ul>", h)]
                rows = re.findall(r'<li class="([^"]*)"><a [^>]*?href="([^"]+)"', col)
                hrefs = [html.unescape(u) for _, u in rows]
                want = joins(lang)
                self.assertTrue(hrefs[0].endswith("stay-updated/"), "the column opens with the Stay updated page")
                self.assertEqual(hrefs[1:1 + len(want)], want, "the groups right under it, in the page language's order")
                for cls, u in rows:
                    if html.unescape(u) in want:
                        self.assertIn("site-footer-join", cls)
                        self.assertNotIn("site-footer-official", cls)
                self.assertEqual(sum("site-footer-official" in c for c, _ in rows), 2, "the two official sites only")
                for u in want:
                    a = re.search(r'<a [^>]*href="' + re.escape(html.escape(u)) + r'"[^>]*>(.*?)</a>', col, re.S)
                    self.assertIsNotNone(a, u)
                    self.assertRegex(a.group(0), r'target="_blank" rel="noopener"')
                    # (La Viña's group is in Spanish: the English pages say so for the link)
                    if u == WA and lang == "en":
                        self.assertIn('hreflang="es"', a.group(0))
                    else:
                        self.assertNotIn("hreflang", a.group(0))
                    self.assertIn(f'<span class="sr-only"> ({I18N["common.external"][lang]})</span>', a.group(1))
                    # the arrow follows the label's last word, inside the same unbreakable run
                    self.assertRegex(a.group(1), r'<span class="whitespace-nowrap">[^<\s]+<svg class="icon ml-0\.5 inline')

    # ------------------------------------------------------------------ GVR checklist
    def test_the_gvr_step(self):
        for url in ("/gvr/", "/es/gvr/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                page = self.page(url)
                at = page.index(f'<span>{html.escape(I18N["read.gvr.s_updates_t"][lang], quote=False)}</span>')
                step = page[at:page.index("</li>", at)]
                hrefs = [html.unescape(u) for u in re.findall(r'<a class="link tap-link" href="([^"]+)"', step)]
                want = joins(lang)
                self.assertEqual(hrefs[:len(want)], want)
                self.assertEqual(hrefs[len(want):len(want) + 1], [("/es" if lang == "es" else "") + "/digest/"])
                key = "read.gvr.s_updates_groups" if (GG and WA) else "read.gvr.s_updates"
                self.assertIn(I18N[key][lang], plain(step))
                if WA and lang == "en":
                    self.assertIn(f'href="{html.escape(WA)}" target="_blank" rel="noopener" hreflang="es"', step)

    # ------------------------------------------------------------------ read aloud
    def note_of(self, page: str) -> str:
        at = page.index('<div class="read-aloud ')
        return page[at:page.index("</a>", at) + 4]

    def check_note(self, note: str, lang: str, tag: str):
        self.assertIn(f'href="{html.escape(RA)}" target="_blank" rel="noopener"', note)
        self.assertIn(f'<span class="sr-only"> ({I18N["common.external"][lang]})</span>', note)
        self.assertIn(f"<{tag}", note)
        self.assertIn(CONNECT["connect.ra_title"][lang], plain(note))
        self.assertIn(CONNECT["connect.ra_fine"][lang], plain(note))
        if lang == "es":
            self.assertIn('hreflang="en"', note)
            self.assertIn('<span lang="en">Grapevine Read Aloud</span>', note)
        else:
            self.assertNotIn('lang="en"', note)

    def test_read_aloud_on_read(self):
        for url in ("/read/", "/es/read/"):
            with self.subTest(url=url):
                page = self.page(url)
                if not RA:
                    self.assertNotIn('class="read-aloud', page)
                    continue
                note = self.note_of(page)
                self.check_note(note, lang_of(url), "p")
                # right under the subscribers note (its button to the Shop's subscriptions), before the archive
                at = page.index('<div class="read-aloud ')
                self.assertLess(page.index('/shop/#subscriptions"'), at)
                self.assertLess(at, page.index('aria-labelledby="archive-title"'))

    def test_read_aloud_on_listen(self):
        for url in ("/listen/", "/es/listen/"):
            with self.subTest(url=url):
                page = self.page(url)
                if not RA:
                    self.assertNotIn('id="read-aloud"', page)
                    continue
                at = page.index('<section id="read-aloud"')
                self.assertIn('aria-labelledby="read-aloud-title"', page[at:at + 200])
                note = self.note_of(page[at:])
                self.check_note(note, lang_of(url), 'h2 id="read-aloud-title"')
                if 'id="episodes"' in page:
                    self.assertLess(page.index('id="episodes"'), at, "after the episodes")
                share = I18N["media.share_title"][lang_of(url)]
                if share in page:
                    self.assertLess(at, page.index(share), "before Tell your group")

    def test_read_aloud_on_accessibility(self):
        for url in ("/accessibility/", "/es/accessibility/"):
            with self.subTest(url=url):
                page = self.page(url)
                sec = page[page.index('<section id="audio"'):]
                sec = sec[:sec.index("</section>")]
                if not RA:
                    self.assertNotIn('class="read-aloud', sec)
                    continue
                self.check_note(self.note_of(sec), lang_of(url), "h3")
                self.assertLess(sec.index("</ul>"), sec.index('class="read-aloud'), "under the audio cards")


class EmptySettings(unittest.TestCase):
    """The pages built with some of round 51's links emptied (see the top of this file)."""
    builds: dict = {}
    SUB = "https://example.us20.list-manage.com/subscribe?u=1&id=2"     # (the Area's sign-up form, of the test's own)

    def build(self, name: str, links: dict, area: dict, search: bool = False) -> dict:
        if name not in EmptySettings.builds:
            EmptySettings.builds[name] = run_js(self, PAGES_JS, data={"links": links, "area": area, "search": search},
                                                timeout=900)
        return EmptySettings.builds[name]

    def footer_col(self, page: str, lang: str) -> str:
        foot = page[page.index('<footer class="site-footer'):]
        h = foot.index(f'>{html.escape(I18N["footer.stay_updated"][lang], quote=False)}</h2>')
        return foot[h:foot.index("</ul>", h)]

    def gvr_step(self, page: str, lang: str) -> str:
        at = page.index(f'<span>{html.escape(I18N["read.gvr.s_updates_t"][lang], quote=False)}</span>')
        return page[at:page.index("</li>", at)]

    def groups(self, page: str) -> str:
        return page[page.index('<section id="groups"'):page.index('<section id="email"')]

    def sub_of(self, page: str, sid: str) -> str:
        """The line under a /stay-updated/ section's heading (ui.sectionHead's subtitle)."""
        sec = page[page.index(f'<section id="{sid}"'):]
        return plain(re.search(r'<p class="mt-2 max-w-2xl leading-relaxed text-muted">(.*?)</p>', sec, re.S).group(1))

    def has_area_card(self, page: str, lang: str) -> bool:
        sec = page[page.index('<section id="email"'):page.index('<section id="calendar"')]
        pre = "/es" if lang == "es" else ""
        return f'href="{pre}/bulletin/#area-emails"' in sec

    def description(self, page: str) -> str:
        return html.unescape(re.search(r'<meta name="description" content="([^"]*)">', page).group(1))

    def tile(self, page: str, lang: str) -> str:
        """The line of Home's "More on this site" tile for Stay updated."""
        pre = "/es" if lang == "es" else ""
        a = re.search(r'<a href="' + pre + r'/stay-updated/" class="home-more-link .*?</a>', page, re.S)
        self.assertIsNotNone(a, "Home links Stay updated")
        return plain(re.search(r'<span class="mt-0\.5 block text-sm [^"]*">(.*?)</span>', a.group(0), re.S).group(1))

    def check_tiles(self, p: dict, key: str):
        for url in ("/", "/es/"):
            with self.subTest(url=url, tile=key):
                self.assertEqual(self.tile(p[url], lang_of(url)), I18N[key][lang_of(url)])

    def test_only_la_vinas_group(self):
        wa = "https://chat.whatsapp.com/TestInvite"
        p = self.build("wa", {"google_group": "", "lv_whatsapp": wa, "gv_read_aloud": ""}, {"subscribe_url": self.SUB})
        for url in WANT:
            lang = lang_of(url)
            with self.subTest(url=url):
                page = p[url]
                self.assertNotIn('class="read-aloud', page)
                self.assertNotIn('id="read-aloud"', page)
                col = self.footer_col(page, lang)
                self.assertEqual(col.count("site-footer-join"), 1)
                self.assertIn(f'href="{wa}"', col)
                self.assertNotIn("groups.google.com", col)
        for url in ("/stay-updated/", "/es/stay-updated/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                page = p[url]
                sec = self.groups(page)
                self.assertEqual(len(re.findall(r'<li\b[^>]*? class="card\b', sec)), 1)
                self.assertIn(f'href="{wa}"', sec)
                self.assertNotIn("groups.google.com", sec)
                # the words name La Viña's group alone; the digest's head follows a group: "Also by e-mail: …"
                self.assertEqual(self.sub_of(page, "groups"), I18N["stay.groups_sub_wa"][lang])
                self.assertTrue(self.has_area_card(page, lang))
                self.assertEqual(self.sub_of(page, "email"), I18N["stay.email_sub_both"][lang])
                self.assertEqual(self.description(page), I18N["stay.meta_desc"][lang])
        for url in ("/gvr/", "/es/gvr/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                step = self.gvr_step(p[url], lang)
                self.assertIn(I18N["read.gvr.s_updates"][lang], plain(step), "the usual words: one group only")
                self.assertIn(f'href="{wa}"', step)
                self.assertNotIn("groups.google.com", step)
        ld = re.search(r'"sameAs":(\[[^\]]*\])', p["/"])
        self.assertIsNotNone(ld)
        self.assertNotIn("groups.google.com", ld.group(1))
        # Home's tile: "groups to join" (whichever is set)
        self.check_tiles(p, "stay.short_desc")

    def test_only_the_email_group(self):
        gg = "https://groups.google.com/g/test-group"
        p = self.build("gg", {"google_group": gg, "lv_whatsapp": ""}, {"subscribe_url": ""})
        for url in WANT:
            lang = lang_of(url)
            with self.subTest(url=url):
                col = self.footer_col(p[url], lang)
                self.assertEqual(col.count("site-footer-join"), 1)
                self.assertIn(f'href="{gg}"', col)
                self.assertNotIn("chat.whatsapp.com", col)
        for url in ("/stay-updated/", "/es/stay-updated/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                page = p[url]
                sec = self.groups(page)
                self.assertEqual(len(re.findall(r'<li\b[^>]*? class="card\b', sec)), 1)
                self.assertIn(f'href="{gg}"', sec)
                self.assertNotIn("chat.whatsapp.com", sec)
                # the words name the e-mail group alone; no Area's card: the digest's own line
                self.assertEqual(self.sub_of(page, "groups"), I18N["stay.groups_sub_gg"][lang])
                self.assertFalse(self.has_area_card(page, lang))
                self.assertEqual(self.sub_of(page, "email"), I18N["stay.email_sub"][lang])
                self.assertEqual(self.description(page), I18N["stay.meta_desc"][lang])
        for url in ("/gvr/", "/es/gvr/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                step = self.gvr_step(p[url], lang)
                self.assertIn(I18N["read.gvr.s_updates"][lang], plain(step), "the usual words: one group only")
                self.assertIn(f'href="{html.escape(gg)}"', step)
                self.assertNotIn("chat.whatsapp.com", step)
        ld = re.search(r'"sameAs":(\[[^\]]*\])', p["/"])
        self.assertIn(gg, json.loads(ld.group(1)), "the committee's own e-mail group")
        self.check_tiles(p, "stay.short_desc")

    def test_no_group_at_all(self):
        p = self.build("none", {"google_group": "", "lv_whatsapp": ""}, {"subscribe_url": self.SUB}, search=True)
        for url in WANT:
            lang = lang_of(url)
            with self.subTest(url=url):
                col = self.footer_col(p[url], lang)
                self.assertNotIn("site-footer-join", col)
                self.assertNotIn("groups.google.com", col)
                self.assertNotIn("chat.whatsapp.com", col)
        for url in ("/gvr/", "/es/gvr/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                step = self.gvr_step(p[url], lang)
                self.assertIn(I18N["read.gvr.s_updates"][lang], plain(step), "the usual words: no group")
                self.assertNotIn("groups.google.com", step)
                self.assertNotIn("chat.whatsapp.com", step)
        ld = re.search(r'"sameAs":(\[[^\]]*\])', p["/"])
        self.assertIsNotNone(ld)
        self.assertNotIn("groups.google.com", ld.group(1))
        # Home's tile, and the site search's result for the page: the words from before round 51 (no group to name);
        # no result for the #groups section the page leaves out
        self.check_tiles(p, "stay.short_desc_nogroup")
        for url, lang in (("/search-index.json", "en"), ("/es/search-index.json", "es")):
            with self.subTest(url=url):
                docs = json.loads(p[url])["items"]
                hit = [d for d in docs if d.get("id") == "page:stay-updated"]
                self.assertEqual(len(hit), 1)
                self.assertEqual(hit[0]["s"], I18N["search.page_desc_nogroup.stay-updated"][lang])
                self.assertEqual([d for d in docs if d.get("id") == "section:stay-groups"], [])
        for url in ("/stay-updated/", "/es/stay-updated/"):
            lang = lang_of(url)
            with self.subTest(url=url):
                page = p[url]
                self.assertNotIn('id="groups"', page)
                self.assertNotIn('href="#groups"', page)
                self.assertIn('<section id="email" class="section container-page pt-10 sm:pt-12"', page)
                # the page's first section: "Two lists: …", not "Also by e-mail: …" (it would follow nothing)
                self.assertTrue(self.has_area_card(page, lang))
                self.assertEqual(self.sub_of(page, "email"), I18N["stay.email_sub_two"][lang])
                # no group to join: the description from before round 51
                self.assertEqual(self.description(page), I18N["stay.meta_desc_nogroup"][lang])


if __name__ == "__main__":
    unittest.main()
