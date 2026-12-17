"""Stay updated (/stay-updated/, /es/stay-updated/ — src/pages/stay-updated.njk, src/_i18n/stay.json): one page that
gathers every way to keep up with the committee.

  * Menus   — src/_data/nav.js lists it in `footer` (group "hub"): the footer's "Stay updated" column opens with it
              ("All the ways to stay updated"), the phone menu's "More" lists it, and the site search finds it (its
              own description and search words); the home page's "More on this site" links it.
  * Page    — one build (English and Spanish): its parts (#groups — round 51, while one of its two links is set —,
              #email, #calendar, #feeds, #phone) in the page nav and in that order; the two groups to join (the
              committee's e-mail group and La Viña's WhatsApp group: config/site.yml links.google_group / lv_whatsapp,
              La Viña's first on /es/, each a new tab with the "(external)" note, the e-mail group's ready-made e-mail
              to be added without a Google account, the WhatsApp card's phone-number note; the line under the heading
              names the groups shown, and the page's description (as Home's tile and the page's search result) says
              "groups to join" while one is set — the words with one or neither set: tests/test_r51_connect.py
              EmptySettings); the monthly digest (this month's on /digest/, and a ready-made e-mail asking to be
              added, to the committee's address — no form, nothing sent by the site —, the address written out too,
              with a button to copy it; its words promise only what the chair does, never the automatic e-mail, which
              is off until its secrets are set; with the Area's card
              under it, the line under the heading names both lists: "Also by e-mail: …" below a group to join, "Two
              lists: …" as the page's first section); the calendars to subscribe to — /events.ics and /deadlines.ics,
              each with Google Calendar's link, its webcal:// address and its address to copy, and the how-to on its
              own page (the deadlines' only while one is open: Share your story's how-to section is there only then)
              —; the files to add once (this month's dates, the weekly open meetings, each title marked with the
              language its words are in: La Viña's English title on /stay-updated/ is never lang="es"); the RSS feed,
              Instagram, YouTube and the podcasts; the app and saved pages (/offline/), the QR Post (/share/) and
              WhatsApp (wa.me: the site's name and address only); every address in the page language.
  * WeeklyTitleLanguage — committee.js weeklyOpen's titleLang, the language that mark uses (round 41 review).
  * Search  — the sitemap lists both languages (with their hreflang pair) and each language's search index has the
              page (its line: "groups to join" while one is set, as the description and Home's tile) and, while the
              page has #groups, that section with words of its own that name neither group (the whole site's build:
              tests/test_seo_sitemap.py and the [seo] check do the rest).

    python -m unittest tests.test_stay_updated -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STAY = json.loads((ROOT / "src" / "_i18n" / "stay.json").read_text(encoding="utf-8"))
COMMON = json.loads((ROOT / "src" / "_i18n" / "common.json").read_text(encoding="utf-8"))
CFG = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
SITE = CFG["site"]
LINKS = CFG.get("links") or {}
GROUPS = bool(LINKS.get("google_group") or LINKS.get("lv_whatsapp"))
PARTS = (["groups"] if GROUPS else []) + ["email", "calendar", "feeds", "phone"]

PAGES_JS = r"""
process.env.ONLY = "stay-updated,sitemap,search-index,events-ics,deadlines-ics,feed,meetings-weekly-ics,monthly-ics";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-stay-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const want = new Set(["/stay-updated/", "/es/stay-updated/", "/sitemap.xml", "/search-index.json", "/es/search-index.json",
                        "/deadlines.ics", "/es/deadlines.ics"]);
  out(Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class Menus(unittest.TestCase):
    def test_footer_drawer_and_home(self):
        nav = read("src", "_data", "nav.js")
        self.assertIn('{ key: "nav.stay_updated", url: "/stay-updated/", page: "stay-updated", icon: "bell-ring", group: "hub" }', nav)
        footer = read("src", "_includes", "partials", "footer.njk")
        self.assertIn('{% if f.group == "hub" %}', footer)
        self.assertIn('"nav.stay_updated_all" | t(L)', footer)
        # the column's first link: before the official sites
        self.assertLess(footer.index('f.group == "hub"'), footer.index("officialSites"))
        # (round 38) its icon steps aside at 115 % with relaxed spacing on 640–719px, where the four groups share a row:
        # beside it "mantenerte" broke in two (what the browser draws: tests/browser/test_r38_large_text.py FooterHub)
        self.assertIn('<a class="site-footer-hub inline-flex', footer)
        access = read("src", "assets", "css", "areas", "access.css")
        self.assertIn('@media (40rem <= width < 45rem) { :root:where(.gv-prefs)[data-text="115"][data-spacing="relaxed"] '
                      '.site-footer-hub > .icon { display: none; } }', access)
        # (round 38b) the official sites after it: a <wbr> before ".org", and never a break inside "aagrapevine" — each
        # link's line is a size container whose grapes icon (and, with relaxed spacing, arrow) steps aside where the line
        # is narrower than the name beside them, in em (what the browser draws: tests/browser/test_r38_large_text.py
        # FooterHub)
        self.assertIn('<li class="site-footer-official flex"><a class="inline-flex', footer)
        self.assertIn('{{ u | hostname | replace(".", "<wbr>.") | safe }}', footer)
        self.assertIn(".site-footer-official { container: ft-site / inline-size; }", access)
        self.assertIn("@container ft-site (width < 9.1em) { .site-footer-official > a > .icon:first-child { display: none; } }", access)
        header = read("src", "_includes", "partials", "header.njk")
        self.assertIn('{%- for f in nav.footer %}{% if f.page != "search" %}', header, "the phone menu's More lists every footer page")
        # (its line names the groups to join only while one is set, round 51: the same test as the page's description;
        # each wording, built: tests/test_home_start.py, tests/test_r51_connect.py EmptySettings)
        self.assertIn('{ url: "/stay-updated/", icon: "bell-ring", key: "nav.stay_updated",\n    desc: "stay.short_desc" if '
                      '(site.links.google_group or site.links.lv_whatsapp) else "stay.short_desc_nogroup" }', read("src", "pages", "index.njk"))

    def test_its_words(self):
        for k, v in STAY.items():
            with self.subTest(key=k):
                self.assertTrue(v["en"].strip() and v["es"].strip())
                self.assertEqual(set(re.findall(r"\{(\w+)\}", v["en"])), set(re.findall(r"\{(\w+)\}", v["es"])))
        self.assertIn("search.page_desc.stay-updated", STAY)
        self.assertIn("search.page_desc_nogroup.stay-updated", STAY)
        self.assertIn("search.kw.stay-updated", STAY)


class Page(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if Page.built is None:
            Page.built = run_js(self, PAGES_JS, timeout=900)
        self.p = Page.built

    def each(self):
        for url, lang, pre in (("/stay-updated/", "en", ""), ("/es/stay-updated/", "es", "/es")):
            with self.subTest(url=url):
                yield self.p[url], lang, pre

    def test_the_parts_in_order(self):
        for page, lang, pre in self.each():
            at = [page.index(f'<section id="{s}"') for s in PARTS]
            self.assertEqual(at, sorted(at))
            nav = page[page.index('class="page-nav'):]
            nav = nav[:nav.index("</nav>")]
            self.assertEqual(re.findall(r'href="(#[a-z]+)"', nav), ["#" + s for s in PARTS])
            if not GROUPS:
                self.assertNotIn('id="groups"', page, "no group to join: no section")
            self.assertIn(f"<title>{COMMON['nav.stay_updated'][lang]} · ", page)
            # (round 51) "groups to join" while one is set (whichever: its words name neither); without, the words
            # from before round 51
            desc = re.search(r'<meta name="description" content="([^"]*)">', page).group(1)
            self.assertEqual(html.unescape(desc), STAY["stay.meta_desc" if GROUPS else "stay.meta_desc_nogroup"][lang])

    def test_the_groups(self):
        """(round 51) #groups: one card per group whose link is set, La Viña's WhatsApp group first on /es/ — each ONE
        button, a new tab, with the "(external)" note; the e-mail group's card names Google Groups and offers a
        ready-made e-mail to the committee's address for a visitor without a Google account; the WhatsApp card says
        that the other members may see your phone number. Each card's note comes before its button (the two buttons
        line up at the cards' foot)."""
        gg, wa = LINKS.get("google_group"), LINKS.get("lv_whatsapp")
        if not GROUPS:
            self.skipTest("no group link set in config/site.yml")
        ext = COMMON["common.external"]
        for page, lang, pre in self.each():
            sec = page[page.index('<section id="groups"'):page.index('<section id="email"')]
            want = [u for u in ([wa, gg] if lang == "es" else [gg, wa]) if u]
            buttons = re.findall(r'<a class="btn-primary" href="([^"]+)" target="_blank" rel="noopener"[^>]*>(.*?)</a>', sec, re.S)
            self.assertEqual([html.unescape(h) for h, _ in buttons], want)
            for _, inner in buttons:
                self.assertIn(f'<span class="sr-only"> ({ext[lang]})</span>', inner)
            text = html.unescape(re.sub(r"<[^>]+>", "", sec))
            # the line under the heading names the groups shown (both, or the one set)
            sub = re.search(r'<p class="mt-2 max-w-2xl leading-relaxed text-muted">(.*?)</p>', sec, re.S).group(1)
            key = "stay.groups_sub_both" if (gg and wa) else "stay.groups_sub_gg" if gg else "stay.groups_sub_wa"
            self.assertEqual(html.unescape(sub).strip(), STAY[key][lang])
            cards = sec.split("<li ")[1:]
            self.assertEqual(len(cards), len(want))
            for c in cards:
                self.assertLess(c.index('mt-3 text-xs'), c.index('class="btn-primary"'), "the note before the button")
            if gg:
                self.assertIn("Google Groups", text)
                self.assertIn(STAY["stay.gg_title"][lang], text)
                mail = html.unescape(re.search(r'href="(mailto:[^"]+)"', sec).group(1))
                u = urlparse(mail)
                self.assertEqual(u.path, SITE["contact_email"])
                self.assertEqual(parse_qs(u.query)["subject"], [STAY["stay.gg_subject"][lang]])
                self.assertIn(SITE["contact_email"].replace("@", "@<wbr>"), sec, "the address breaks only after its @")
            if wa:
                self.assertIn(STAY["stay.lvwa_title"][lang], text)
                self.assertIn(STAY["stay.lvwa_note"][lang], text)
                # (La Viña's group is in Spanish: the English page says so for the link too)
                if lang == "en":
                    self.assertRegex(sec, r'href="' + re.escape(wa) + r'" target="_blank" rel="noopener" hreflang="es"')

    def test_the_digest(self):
        for page, lang, pre in self.each():
            sec = page[page.index('<section id="email"'):page.index('<section id="calendar"')]
            self.assertIn(f'href="{pre}/digest/"', sec)
            mail = html.unescape(re.search(r'href="(mailto:[^"]+)"', sec).group(1))
            u = urlparse(mail)
            self.assertEqual(u.path, SITE["contact_email"])
            q = parse_qs(u.query)
            self.assertEqual(q["subject"], [STAY["stay.email_subject"][lang]])
            self.assertEqual(q["body"], [STAY["stay.email_body"][lang]])
            self.assertNotIn("<form", sec)
            # the address as text, and to copy (a device with no mail app opens nothing for mailto:)
            shown = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(sec)))
            self.assertIn(f'{STAY["stay.email_to"][lang]} {SITE["contact_email"]} ', shown)
            self.assertIn(f'data-copy="{SITE["contact_email"]}"', sec)
            # it promises only what a person does (ask the chair; to stop, write to the same address): the automatic
            # monthly e-mail, and the "unsubscribe" reply its footer asks for, go out only once its secrets are set
            self.assertIn(STAY["stay.email_join_text"][lang], shown)
            self.assertIn(STAY["stay.email_leave"][lang], shown)
            self.assertNotIn("unsubscribe", shown.lower())
            # the line under the heading: the digest's own — or, with the Area's card under it (its "Past e-mails"
            # link: the card is there while its sign-up form is set), both lists: "Also by e-mail: …" below a group
            # to join, "Two lists: …" as the page's first section
            sub = re.search(r'<p class="mt-2 max-w-2xl leading-relaxed text-muted">(.*?)</p>', sec, re.S).group(1)
            area = f'href="{pre}/bulletin/#area-emails"' in sec
            key = ("stay.email_sub_both" if GROUPS else "stay.email_sub_two") if area else "stay.email_sub"
            self.assertEqual(html.unescape(sub).strip(), STAY[key][lang])

    def test_the_calendars(self):
        base = SITE["url"].rstrip("/")
        for page, lang, pre in self.each():
            sec = page[page.index('<section id="calendar"'):page.index('<section id="feeds"')]
            # (the deadlines' how-to, /contribute/#deadlines-calendar, is on that page only while a deadline is open —
            # the same open deadlines as the calendar file's)
            open_dl = "BEGIN:VEVENT" in self.p[pre + "/deadlines.ics"]
            self.assertEqual(f'href="{pre}/contribute/#deadlines-calendar"' in sec, open_dl)
            for path, howto in (("/events.ics", "/events/#subscribe"), ("/deadlines.ics", "/contribute/#deadlines-calendar" if open_dl else "")):
                feed = base + pre + path
                webcal = feed.replace("https://", "webcal://").replace("http://", "webcal://")
                self.assertIn(f'data-copy="{feed}"', sec)
                self.assertIn(f'href="{webcal}"', sec)
                gcal = [unquote(h.replace("&amp;", "&")) for h in re.findall(r'href="(https://calendar\.google\.com/calendar/r\?cid=[^"]+)"', sec)]
                self.assertIn("https://calendar.google.com/calendar/r?cid=" + webcal, gcal)
                if howto:
                    self.assertIn(f'href="{pre}{howto}"', sec)
            # the files to add once: this month's (the Monthly toolkit's) and the weekly open meetings'
            self.assertRegex(sec, r'href="%s/monthly/\d{4}-\d{2}/neta65-grapevine-\d{4}-\d{2}-%s\.ics" type="text/calendar"' % (pre, lang))
            for f in re.findall(r'href="([^"]*weekly-open-[a-z]+\.ics)"', sec):
                self.assertTrue(f.startswith(pre + "/meetings/weekly-open-"), f)

    def test_the_weekly_titles_say_the_language_they_are_in(self):
        # (round 41 review) a weekly open meeting's title is marked with the language its words are in, never the one
        # the meeting is held in: La Viña's English title on /stay-updated/ ("La Viña Open Meeting (in Spanish)") is
        # English with no lang="es" (as "Inglés" on /es/listen/ is no lang="en"); a title in the meeting's own words on
        # the other language's page (Grapevine's English one on /es/stay-updated/) is lang="en"
        items = [it for it in json.loads(read("data", "site", "weekly_open.json")).get("items", [])
                 if it.get("kind") == "meeting" and it.get("status") != "gone"]
        seen = 0
        for page, lang, pre in self.each():
            sec = page[page.index('<section id="calendar"'):page.index('<section id="feeds"')]
            shown = {html.unescape(m.group(2)).strip(): m.group(1)
                     for m in re.finditer(r'<span class="block font-semibold text-ink"(?: lang="(\w+)")?>([^<]+)</span>', sec)}
            for it in items:
                title = ((it.get("i18n") or {}).get("title") or {}).get(lang) or it.get("title") or ""
                if title not in shown:
                    continue                                   # (a meeting whose calendar file is not out: no card)
                seen += 1
                own = it.get("lang") or ("es" if it.get("source") == "lavina" else "en")
                want = own if own != lang and " ".join(title.split()) == " ".join(str(it.get("title") or "").split()) else None
                with self.subTest(lang=lang, title=title):
                    self.assertEqual(shown[title], want)
                    if title.endswith("(in Spanish)"):
                        self.assertIsNone(shown[title], "an English title is never lang=\"es\"")
        if items:
            self.assertGreater(seen, 0, "the weekly open meetings' cards are on the page")

    def test_feeds_and_the_phone(self):
        base = SITE["url"].rstrip("/")
        for page, lang, pre in self.each():
            feeds = page[page.index('<section id="feeds"'):page.index('<section id="phone"')]
            self.assertIn(f'href="{pre}/feed.xml"', feeds)
            self.assertIn(f'data-copy="{base}{pre}/feed.xml"', feeds)
            for u in ("/instagram/", "/watch/", "/listen/"):
                self.assertIn(f'href="{pre}{u}"', feeds)
            phone = page[page.index('<section id="phone"'):page.index("</main>")]
            self.assertIn(f'href="{pre}/offline/#steps"', phone)
            self.assertIn(f'href="{pre}/share/"', phone)
            wa = re.search(r'href="https://wa\.me/\?text=([^"]+)"', phone).group(1)
            msg = unquote(wa)
            self.assertTrue(msg.endswith(base + pre + "/"), msg)
            self.assertNotIn("@", msg, "nothing but the site's name and address")

    def test_in_the_sitemap_and_the_search(self):
        sm = self.p["/sitemap.xml"]
        for url in ("/stay-updated/", "/es/stay-updated/"):
            self.assertIn(f"<loc>{SITE['url'].rstrip('/')}{url}</loc>", sm)
        for lang, url in (("en", "/search-index.json"), ("es", "/es/search-index.json")):
            idx = json.loads(self.p[url])
            docs = idx["items"]
            hit = [d for d in docs if d.get("id") == "page:stay-updated"]
            with self.subTest(lang=lang):
                self.assertEqual(len(hit), 1, "the page is in the site search")
                self.assertEqual(hit[0]["t"], COMMON["nav.stay_updated"][lang])
                # ("groups to join" while one is set, as the page's description; without, the words from before round 51)
                key = "search.page_desc.stay-updated" if GROUPS else "search.page_desc_nogroup.stay-updated"
                self.assertEqual(hit[0]["s"], STAY[key][lang])
                self.assertEqual(hit[0]["ic"], "bell-ring")
                # the #groups section's result (while the page has it): words of its own that name neither group — the
                # line under the heading names the ones shown (search.sec.stay-groups.s, src/_i18n/library.json)
                sec = [d for d in docs if d.get("id") == "section:stay-groups"]
                self.assertEqual(len(sec), 1 if GROUPS else 0)
                if sec:
                    lib = json.loads(read("src", "_i18n", "library.json"))
                    self.assertEqual(sec[0]["s"], lib["search.sec.stay-groups.s"][lang])


class WeeklyTitleLanguage(unittest.TestCase):
    """(round 41 review) committee.js weeklyOpen's titleLang: the language a weekly open meeting's title is written in
    on each page (stay-updated.njk marks its card's title with it), as monthly.js's weekly titleLang."""

    def test_the_title_language(self):
        lv = {"id": "weekly_open_lv", "kind": "meeting", "source": "lavina", "lang": "es", "title": "Reunión Abierta de La Viña"}
        gv = {"id": "weekly_open", "kind": "meeting", "source": "grapevine", "lang": "en", "title": "Grapevine Weekly Open AA Meeting"}
        cases = {
            # La Viña's translated title on /en/ is English; on /es/ its own Spanish words
            "lv_tr": dict(lv, i18n={"title": {"en": "La Viña Open Meeting (in Spanish)", "es": "Reunión Abierta de La Viña"}}),
            # no English title: its own Spanish words on /en/ are lang="es"
            "lv_own": lv,
            # Grapevine's English title kept on /es/ (the same words) is English
            "gv_same": dict(gv, i18n={"title": {"en": gv["title"], "es": gv["title"]}}),
            # a Spanish title for it on /es/ is the page's language
            "gv_tr": dict(gv, i18n={"title": {"es": "Reunión abierta semanal de Grapevine"}}),
            # no title at all: the page's words (the card's "committee.weekly.title")
            "none": {"id": "x", "kind": "meeting", "source": "grapevine", "lang": "en"},
        }
        got = run_js(self, r"""
          const C = await imp("eleventy/filters/committee.js");
          const res = {};
          for (const [k, it] of Object.entries(input)) res[k] = { en: C.weeklyOpen(it, "en").titleLang, es: C.weeklyOpen(it, "es").titleLang,
                                                                  enTitle: C.weeklyOpen(it, "en").title };
          out(res);""", data=cases)
        self.assertEqual({k: (v["en"], v["es"]) for k, v in got.items()}, {
            "lv_tr": ("en", "es"), "lv_own": ("es", "es"), "gv_same": ("en", "en"), "gv_tr": ("en", "es"), "none": ("en", "es"),
        })
        self.assertEqual(got["lv_tr"]["enTitle"], "La Viña Open Meeting (in Spanish)")


if __name__ == "__main__":
    unittest.main()
