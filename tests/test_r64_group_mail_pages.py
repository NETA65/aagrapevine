"""Round 64 · the committee's own e-mails on the pages. The owner, December 31, 2026: "similar to areas email on bulletin
page, can you do commitee mails from google groups?" and "on the same bulletin page just above area emails". What the
committee sends to its own Google Group (config/site.yml links.google_group) → data/site/group_emails.json (the robot's
part: tests/test_r64_group_mail.py) → /bulletin/#committee-emails, right above "The Area's e-mails", What's New, the RSS
feeds, the site search, /stay-updated/#groups and /status/.

Every page here is built from e-mails and settings of the test's own (made-up subjects and a made-up group: SITE_DATA and
the pages' `site`), at a fixed time: neither the day's data nor what the committee writes in config/site.yml can fail
them (these tests run before publishing: scripts/ops/gate_tests.py).

  * Filter      — committee.js cmGroupEmails: `show` (its own setting, never the Area's; default 10; "5" in quotes
                  counts), the group's address from links.google_group alone (one pasted without https:// gets it; not
                  an address: none), the button's /stay-updated/#group-email only with it, `shown` with an e-mail or an
                  address; the same rows as the Area's (cmAreaEmails: one code)
  * Bulletin    — /bulletin/ and /es/bulletin/: the section directly before the Area's and after the posts; its words, on
                  /es/ the line that the e-mails are in English and lang="en" on every subject and on Along the Vines; the
                  hero's three buttons in the owner's order and "On this page" the same (with one post and nothing of the
                  Area's, there for the committee's e-mails alone); the button to the e-mail-group card itself (this tab;
                  on /es/ La Viña's WhatsApp card comes before it), the rows, "Show all N", the link to the group (a
                  new tab), the paper's address; with no e-mails one line, the button and the link; with no
                  google_group and e-mails kept the list alone; with neither no section, no button, no line; the Area's
                  section the same with and without it
  * StayUpdated — the e-mail-group card's second button "Past e-mails" only while there is an e-mail to read; the page's
                  two "Past e-mails" told apart for screen readers; no card without a google_group
  * WhatsNew    — community.js: "Committee e-mail" (kindKey), never the Area's words, in the Bulletin's group with the
                  envelope, the subject English; the page's entry under its day (Central) with no time, the "EN" pill on
                  /es/; the search page's "Just added"; both feeds
  * Search      — the section's line (eleventy/search-sections.js), its entry in both languages only while the page shows
                  the section, before the Area's
  * Status      — the source's row with the envelope icon, in both languages

    python -m unittest tests.test_r64_group_mail_pages -v
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

I18N: dict = {}
for _f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
    I18N.update(json.loads(_f.read_text(encoding="utf-8")))
NOW = "2026-12-31T18:00:00Z"
GROUP = "https://groups.google.com/g/made_up_group"
SUBSCRIBE = "https://example.us20.list-manage.com/subscribe?u=1&id=2"
ARCHIVE = "https://us20.campaign-archive.com/home/?u=1&id=2"
AV = "Along the Vines"


def t(key: str, lang: str, **kw) -> str:
    s = I18N[key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def text(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def tight(s: str) -> str:
    """The text without the space a tag's end leaves before a punctuation mark."""
    return re.sub(r" (?=[,.:;)])", "", text(s))


def mail(n: int, day: str, title: str, new: bool = False) -> dict:
    """A group_emails.json row (docs/DATA_SCHEMA.md), sent at 7:59 PM Central of `day`: the next day already in UTC."""
    y, m, d = (int(x) for x in day.split("-"))
    return {"id": f"gmail-group:made_up_group/conv{n:02d}", "date": day, "sent": f"{y}-{m:02d}-{d + 1:02d}T01:59:20Z",
            "title": title, "url": f"{GROUP}/c/conv{n:02d}", "first_seen": "2026-12-31T14:00:00Z", "is_new": new}


MAILS = [mail(0, "2026-12-30", "Along the Vines: January & February <b>", True)] + [
    mail(n, f"2026-{12 - n // 3:02d}-{27 - n:02d}", f"Made-up e-mail number {n}", n == 1) for n in range(1, 13)]
AREA = [{"id": f"mail:eepurl.com/a{n}", "date": f"2026-12-{20 - n:02d}", "title": f"Area e-mail {n}",
         "url": f"https://eepurl.com/a{n}", "first_seen": "2026-12-20T14:00:00Z", "is_new": False} for n in range(2)]


def doc(items: list[dict]) -> dict:
    return {"updated": "2026-12-31T14:00:00Z", "fixture": False, "items": items}


def news(row: dict, source: str) -> dict:
    """The whatsnew.json entry build_data makes of an e-mail (email_news / group_email_news)."""
    return {"id": row["id"], "source": source, "kind": "email", "url": row["url"], "title": row["title"], "summary": "",
            "lang": "en", "date": row["date"], "first_seen": row["first_seen"], "image": None, "tags": [], "category": None,
            "status": "ok", "extra": {}, "i18n": {"title": {"en": row["title"], "es": row["title"]}, "summary": {"en": "", "es": ""}},
            "machine": [], "is_new": row["is_new"], "wn_date": row.get("sent") or row["date"] + "T23:00:00Z"}


# (newest first, as whatsnew.json lists them; the post: "Just added" on /search/ shows two groups' news or more)
POST = {**news({**MAILS[2], "id": "ig:MadeUp00001", "url": "https://www.instagram.com/p/MadeUp00001/", "title": "A made-up post"},
               "instagram"), "kind": "post", "date": "2026-12-19T12:30:15Z", "wn_date": "2026-12-19T12:30:15Z", "category": "gv"}
NEWS = [news(MAILS[0], "committee"), news(MAILS[1], "committee"), news(AREA[0], "neta65"), POST]
STATUS = {"generated": "2026-12-31T14:00:00Z", "built": "2026-12-31T14:00:00Z", "sources": [
    {"source": "area_emails", "label": "The Area's e-mails", "label_es": "Correos del Área", "ok": True, "count": 2,
     "new_7d": 0, "updated": "2026-12-31T14:00:00Z"},
    {"source": "group_emails", "label": "The committee's e-mails (Google Group)",
     "label_es": "Correos del comité (grupo de Google)", "ok": True, "count": 13, "new_7d": 2,
     "updated": "2026-12-31T14:00:00Z"}]}


# =========================================================================== the filter
class Filter(unittest.TestCase):
    def run_filter(self, data, cfg=None, group: str | None = GROUP, name: str = "cmGroupEmails") -> dict:
        """The filter `name` with `cfg` as its own source's settings — the other list's say `show: 1`, so one that read
        them would be seen at once."""
        from nodejs import run_js
        links = {} if group is None else {"links": {"google_group": group}}
        own, other = ("group_emails", "area_emails") if name == "cmGroupEmails" else ("area_emails", "group_emails")
        return run_js(self, "out(filters[input.name](input.data, input.site));", data={
            "name": name, "data": data, "site": {**links, "sources": {own: cfg, other: {"show": 1}}}})

    def test_show(self):
        got = self.run_filter(doc(MAILS), {"read": True, "show": 10})
        self.assertEqual((len(got["list"]), len(got["more"]), got["total"], got["shown"]), (10, 3, 13, True))
        self.assertEqual(got["list"][1], {"id": MAILS[1]["id"], "title": "Made-up e-mail number 1", "url": MAILS[1]["url"],
                                          "date": MAILS[1]["date"], "isNew": True})
        self.assertEqual((got["groupUrl"], got["joinUrl"]), (GROUP, "/stay-updated/#group-email"))
        for show, n in ((3, 3), ("5", 5), (0, 10), ("lots", 10), (None, 10), (-2, 10)):
            with self.subTest(show=show):
                self.assertEqual(len(self.run_filter(doc(MAILS), {"show": show})["list"]), n)
        self.assertEqual(len(self.run_filter(doc(MAILS), None)["list"]), 10, "no such setting: ten")
        # `read: false` stops the robot, not the page: the e-mails found before stay
        self.assertEqual(self.run_filter(doc(MAILS), {"read": False, "show": 10})["total"], 13)

    def test_the_groups_address_and_shown(self):
        # the button's card and the group's link go together: an address that is none gives neither
        for group in ("", None, "javascript:alert(1)", "/g/made_up_group"):
            with self.subTest(group=group):
                got = self.run_filter(None, {}, group)
                self.assertEqual((got["groupUrl"], got["joinUrl"], got["shown"]), ("", "", False), "nothing to show")
                got = self.run_filter(doc(MAILS[:1]), {}, group)
                self.assertEqual((got["groupUrl"], got["joinUrl"], got["shown"], got["total"]), ("", "", True, 1),
                                 "the e-mails kept stay on the page")
        got = self.run_filter(None, {})
        self.assertEqual((got["total"], got["list"], got["more"], got["shown"]), (0, [], [], True), "the button and the link alone")
        self.assertEqual(self.run_filter(None, {}, " " + GROUP.removeprefix("https://"))["groupUrl"], GROUP,
                         "pasted without https:// (safeUrl adds it), or with a space")

    def test_the_areas_rows_by_the_same_rule(self):
        rows = doc([{"id": "x", "title": " ", "url": GROUP + "/c/x"}, {"id": "y", "title": "Y", "url": ""},
                    {"id": "z", "title": "Z", "url": GROUP + "/c/z", "date": "12/03/2026"}, *MAILS])
        ours, area = (self.run_filter(rows, {"show": 4}, name=n) for n in ("cmGroupEmails", "cmAreaEmails"))
        for key in ("list", "more", "total"):
            self.assertEqual(ours[key], area[key], key)
        self.assertEqual((ours["list"][0]["id"], ours["list"][0]["date"]), ("z", None), "no subject or no link: left out")


# =========================================================================== the built pages
PAGES_JS = r"""
process.env.ONLY = "bulletin.njk,stay-updated.njk" + (input.more ? ",whats-new.njk,search.njk,status.njk" : "");
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r64-mail-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(cfg) {
      cfg.addGlobalData("eleventyComputed", { site: (data) => ({ ...data.site,
        links: { ...data.site.links, ...input.links }, sources: { ...data.site.sources, ...input.sources } }) });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url).map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
# a bulletin post, in the cases with one: "On this page" is there only above a post
NOTICE = {"id": "ann:made-up-notice", "source": "committee", "kind": "announcement", "url": "/bulletin/#made-up-notice",
          "title": "A made-up notice", "summary": "Its text.", "lang": "en", "date": "2026-12-20", "first_seen": "2026-12-20T14:00:00Z",
          "image": None, "tags": [], "category": "announcements", "status": "ok", "extra": {"body_md": "Its text.", "pinned": False},
          "i18n": {"title": {"en": "A made-up notice", "es": "Un aviso inventado"}, "summary": {"en": "Its text.", "es": "Su texto."}},
          "machine": [], "is_new": False}
# case → (the committee's e-mails, links.google_group, the bulletin's posts)
CASES = {"emails": (MAILS, GROUP, [NOTICE]), "none": ([], GROUP, []), "no-group": (MAILS[:2], "", []), "neither": ([], "", [NOTICE]),
         "no-area": (MAILS[:2], GROUP, [NOTICE])}
NO_AREA = "no-area"             # the case with nothing of the Area's: no e-mail, no archive page, no sign-up form
_BUILT: dict[str, dict] = {}


def built(case: unittest.TestCase, name: str) -> dict[str, str]:
    """The pages of one of CASES, built once. The Area's two e-mails and its two links are in each but NO_AREA."""
    if name not in _BUILT:
        from nodejs import run_js
        mails, group, posts = CASES[name]
        area, archive, subscribe = ([], "", "") if name == NO_AREA else (AREA, ARCHIVE, SUBSCRIBE)
        with tempfile.TemporaryDirectory(prefix="gv-r64-data-") as folder:
            files = {"area_emails": doc(area), "group_emails": doc(mails), "announcements": doc(posts), "status": STATUS,
                     "whatsnew": {"updated": NOW, "fixture": False, "items": NEWS}}
            if name == "neither":
                del files["group_emails"]                 # a site whose robot has not made the file yet
            for f, data in files.items():
                Path(folder, f"{f}.json").write_text(json.dumps(data), encoding="utf-8")
            _BUILT[name] = run_js(case, PAGES_JS, now=NOW, timeout=900, data={
                "more": name == "emails", "links": {"google_group": group, "lv_whatsapp": "https://chat.whatsapp.com/MadeUp"},
                "sources": {"group_emails": {"read": True, "show": 10},
                            "area_emails": {"archive_url": archive, "subscribe_url": subscribe, "show": 10}}},
                env={"SITE_DATA": folder, "WRITERS_ARCHIVE": "", "STRICT_BUILD": "", "ONLY": ""})
    return _BUILT[name]


def section(page: str, sid: str = "committee-emails") -> str:
    at = page.index(f'<section id="{sid}"')
    return page[at:page.index("</section>", at)]


def hero(page: str) -> list[tuple[str, str]]:
    """The hero's buttons: [(address, words)]."""
    at = page.index('class="hero-actions"')
    return [(h, text(w)) for h, w in re.findall(r'<a class="[^"]*" href="([^"]+)"[^>]*>(.*?)</a>', page[at:page.index("</div>", at)], re.S)]


class Bulletin(unittest.TestCase):
    def each(self, case: str = "emails"):
        pages = built(self, case)
        for url, lang in (("/bulletin/", "en"), ("/es/bulletin/", "es")):
            with self.subTest(url=url, case=case):
                yield pages[url], lang

    def test_just_above_the_areas(self):
        for pg, lang in self.each():
            at, area = pg.index('<section id="committee-emails"'), pg.index('<section id="area-emails"')
            self.assertLess(pg.index('<article id="'), at, "after the posts")
            self.assertLess(at, area, "the owner: \"just above area emails\"")
            self.assertEqual(pg.count("<section", at, area), 1, "nothing between the two")
            self.assertLess(area, pg.index('id="how-to-post"'))
            for sid in ("committee-emails", "area-emails"):
                self.assertEqual(pg.count(f'id="{sid}"'), 1)
                self.assertEqual(pg.count(f'id="{sid}-title"'), 1)
                self.assertRegex(pg, rf'<section id="{sid}" class="[^"]*" aria-labelledby="{sid}-title">')

    def test_its_words(self):
        for pg, lang in self.each():
            sec = section(pg)
            h2 = re.search(r'<h2 id="committee-emails-title"[^>]*>(.*?)</h2>', sec, re.S)
            self.assertEqual(text(h2.group(1)), t("committee.group_mail.title", lang))
            head = sec[:sec.index('class="card cm-mail-card"')]
            self.assertIn(t("committee.group_mail.eyebrow", lang), text(head))
            self.assertNotIn(t("committee.mail.eyebrow", lang), text(head), "never the Area's")
            sub = t("committee.group_mail.sub", lang, name=AV)
            self.assertIn(sub + ("" if lang == "en" else " " + t("committee.group_mail.in_english", lang)), tight(head))
            self.assertEqual(text(sec).count(t("committee.group_mail.in_english", "es")), 0 if lang == "en" else 1)
            self.assertNotIn(t("committee.group_mail.in_english", "en"), text(sec))
            self.assertEqual(head.count(f'<span lang="en">{AV}</span>'), 0 if lang == "en" else 1,
                             "the monthly e-mail's English name marked on /es/")
            self.assertNotIn("{name}", pg)

    def test_the_hero_and_on_this_page(self):
        """The hero: the digest, the committee's e-mails, the Area's; "On this page" the same two in the same order —
        each only while its section is there."""
        for case, ours in (("emails", True), ("none", True), ("no-group", True), ("neither", False)):
            for pg, lang in self.each(case):
                jumps = [("#committee-emails", t("committee.group_mail.title", lang))] if ours else []
                jumps.append(("#area-emails", t("committee.mail.title", lang)))
                got = hero(pg)
                self.assertEqual(got[-len(jumps):], jumps)
                self.assertEqual(len(got), 1 + len(jumps), "before them the digest alone")
                self.assertEqual(got[0], (("/es" if lang == "es" else "") + "/digest/", got[0][1]))
                posts = CASES[case][2]
                places = re.findall(r'<li><a class="tap-link[^"]*" href="(#[\w-]+)"', pg)
                first = ["#" + a for a in re.findall(r'<article id="([^"]+)"', pg)]
                self.assertEqual(len(first), len(posts))
                self.assertEqual(places, first + [h for h, _ in jumps] if posts else [], "the posts, then the e-mails")
                for h, _ in jumps:
                    self.assertIn(f'<section id="{h[1:]}"', pg, "a button only to what is there")

    def test_on_this_page_for_our_e_mails_alone(self):
        """One post, the committee's e-mails and nothing of the Area's: two places to go to, so the list is there."""
        for pg, lang in self.each(NO_AREA):
            self.assertNotIn("area-emails", pg)
            self.assertEqual(hero(pg)[1:], [("#committee-emails", t("committee.group_mail.title", lang))])
            post = re.search(r'<article id="([^"]+)"', pg).group(1)
            self.assertEqual(re.findall(r'<li><a class="tap-link[^"]*" href="(#[\w-]+)"', pg), ["#" + post, "#committee-emails"])

    def test_the_button_goes_to_the_e_mail_group_card(self):
        """This tab: the e-mail group's own card on Stay updated says what joining takes (a Google account), and the other
        way in. The card, not its section (#groups): on /es/ La Viña's WhatsApp group is the section's first card."""
        for case, there in (("emails", True), ("none", True), ("no-group", False)):
            for pg, lang in self.each(case):
                got = re.findall(r'<a class="btn-primary cm-mail-sub" href="([^"]+)"([^>]*)>(.*?)</a>', section(pg), re.S)
                want = ("/es" if lang == "es" else "") + "/stay-updated/#group-email"
                self.assertEqual([(h, a, text(w)) for h, a, w in got],
                                 [(want, "", t("committee.group_mail.get", lang))] if there else [])
                if there:
                    self.assertIn('<use href="#i-mail-plus"', got[0][2])
                    stay = built(self, case)[want.split("#")[0]]
                    self.assertEqual(stay.count('id="group-email"'), 1, "the card is there")
                    card = stay[stay.index('<li id="group-email"'):]
                    card = card[:card.index("</li>")]
                    self.assertIn(f'href="{GROUP}"', card, "the way in to the group")
                    self.assertIn(t("stay.gg_title", lang), text(card))
                    self.assertNotIn("whatsapp", card.lower())
                    wa = stay.index('href="https://chat.whatsapp.com/MadeUp"', stay.index('<section id="groups"'))
                    self.assertEqual(wa < stay.index('<li id="group-email"'), lang == "es", "La Viña's first on /es/")

    def test_the_rows_and_show_all(self):
        for pg, lang in self.each():
            sec = section(pg)
            first, _, rest = sec.partition("<details")
            rows, more = (re.findall(r'<li class="cm-mail-row">(.*?)</li>', part, re.S) for part in (first, rest))
            self.assertEqual((len(rows), len(more)), (10, 3))
            links = re.findall(r'<a class="cm-mail-link" href="([^"]+)" target="_blank" rel="noopener">', sec)
            self.assertEqual(links, [m["url"] for m in MAILS], "every e-mail in the group, newest first, a new tab")
            self.assertIn(t("committee.mail.show_all", lang, n=13), text(re.search(r"<summary.*?</summary>", rest, re.S).group(0)))
            subject = 'Along the Vines: January &amp; February &lt;b&gt;'
            self.assertIn((f'<span lang="en">{subject}</span>' if lang == "es" else f"<span>{subject}</span>"), rows[0], "escaped")
            self.assertIn(f'<span class="sr-only"> ({t("common.external", lang)})</span>', rows[0])
            # the day it was sent, Central (already the next one in UTC), with no time
            self.assertIn('<time class="cm-mail-date" datetime="2026-12-30">', rows[0])
            self.assertIn("Dec 30, 2026" if lang == "en" else "30 dic 2026", text(rows[0]))
            self.assertNotRegex(text(rows[0]), r"\d:\d\d")
            badge = f'<span class="badge-new">{t("common.new", lang)}</span>'
            self.assertEqual([badge in r for r in rows + more], [True, True] + [False] * 11)
            self.assertEqual(sec[sec.index('class="card cm-mail-card"'):].count('<span lang="en">'), 13 if lang == "es" else 0)

    def test_the_link_to_the_group(self):
        for case, there in (("emails", True), ("none", True), ("no-group", False)):
            for pg, lang in self.each(case):
                got = re.findall(r'<p class="cm-mail-foot print:hidden"><a [^>]*href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>',
                                 section(pg), re.S)
                self.assertEqual([(h, text(w)) for h, w in got],
                                 [(GROUP, f'{t("committee.group_mail.archive", lang)} ({t("common.external", lang)})')] if there else [])

    def test_on_paper_its_own_address(self):
        for case, key in (("emails", "paper_sub"), ("none", "paper_sub"), ("no-group", "paper")):
            for pg, lang in self.each(case):
                paper = re.findall(r'<p class="cm-mail-foot cm-mail-paper hidden print:block">(.*?)</p>', section(pg), re.S)
                self.assertEqual(len(paper), 1)
                addr = ("es/" if lang == "es" else "") + "bulletin/#committee-emails"
                self.assertRegex(paper[0], "^" + re.escape(htmlmod.escape(t(f"committee.mail.{key}", lang))) +
                                 r' <span class="font-semibold" translate="no">[a-z0-9.-]+\.[a-z]+/(?:[\w-]+/)?' + re.escape(addr) + "</span>$")

    def test_without_e_mails(self):
        for pg, lang in self.each("none"):
            sec = section(pg)
            self.assertIn(f'<p class="cm-mail-none">{t("committee.mail.none", lang)}</p>', sec)
            self.assertNotIn("cm-mail-row", sec)
            self.assertNotIn("<details", sec)
        for pg, lang in self.each("neither"):
            self.assertNotIn("committee-emails", pg, "no e-mail and no group: nothing of it on the page")
            self.assertIn('<section id="area-emails"', pg)

    def test_without_a_group_the_e_mails_kept(self):
        for pg, lang in self.each("no-group"):
            sec = section(pg)
            self.assertEqual(sec.count('<li class="cm-mail-row">'), 2)
            self.assertNotIn("<details", sec, "two e-mails: nothing more to show")
            self.assertNotIn(f'href="{GROUP}"', sec)

    def test_the_areas_section_is_the_same_with_and_without_it(self):
        for url, lang in (("/bulletin/", "en"), ("/es/bulletin/", "es")):
            with self.subTest(url=url):
                got = {section(built(self, c)[url], "area-emails") for c in CASES if c != NO_AREA}
                self.assertEqual(len(got), 1)
                sec = got.pop()
                self.assertIn(f'<a class="btn-primary cm-mail-sub" href="{htmlmod.escape(SUBSCRIBE)}" target="_blank" rel="noopener">', sec)
                self.assertIn(t("committee.mail.eyebrow", lang), text(sec))
                self.assertNotIn("groups.google.com", sec)

    def test_the_two_told_apart(self):
        """One family, each clearly its own: the same section, card and rows; another eyebrow, in another colour."""
        for pg, lang in self.each():
            ours, area = section(pg), section(pg, "area-emails")
            for cls in ('class="container-page section pt-0 cm-mail"', 'class="card cm-mail-card"', 'class="cm-mail-list"'):
                self.assertIn(cls, ours)
                self.assertIn(cls, area)
            tones = [re.search(r'<p class="[^"]*eyebrow[^"]*"', s).group(0) for s in (ours, area)]
            self.assertIn("text-vine", tones[0])
            self.assertIn("text-grape", tones[1])


class StayUpdated(unittest.TestCase):
    def each(self, case: str):
        pages = built(self, case)
        for url, lang in (("/stay-updated/", "en"), ("/es/stay-updated/", "es")):
            with self.subTest(url=url, case=case):
                yield pages[url], lang

    def test_past_e_mails_beside_the_way_in(self):
        for case, there in (("emails", True), ("none", False)):
            for pg, lang in self.each(case):
                at = pg.index(f'href="{GROUP}"', pg.index('<section id="groups"'))
                row = pg[pg.rindex("<p ", 0, at):pg.index("</p>", at)]
                past = ("/es" if lang == "es" else "") + "/bulletin/#committee-emails"
                got = re.findall(r'<a class="btn-secondary" href="([^"]+)"([^>]*)>(.*?)</a>', row, re.S)
                self.assertEqual([(h, a, tight(w)) for h, a, w in got],
                                 [(past, "", f'{t("stay.area_past", lang)}: {t("committee.group_mail.title", lang)}')] if there else [],
                                 "only while there is one to read")
                self.assertEqual(pg.count(f'href="{past}"'), 1 if there else 0)

    def test_the_pages_two_past_e_mails_told_apart(self):
        for pg, lang in self.each("emails"):
            names = [tight(w) for w in re.findall(r'<a class="btn-secondary" href="[^"]*/bulletin/#(?:committee|area)-emails"[^>]*>(.*?)</a>', pg, re.S)]
            self.assertEqual(sorted(names), sorted(f'{t("stay.area_past", lang)}: {t(k, lang)}'
                                                   for k in ("committee.group_mail.title", "committee.mail.title")))

    def test_without_a_group_no_card(self):
        for pg, lang in self.each("no-group"):
            self.assertNotIn("#committee-emails", pg, "the card is not there, nor its second button")
            self.assertNotIn("groups.google.com/g/", pg)


# =========================================================================== What's New, the search page, the feeds
class WhatsNew(unittest.TestCase):
    def test_the_label_and_its_group(self):
        from nodejs import run_js
        r = run_js(self, r"""
          const C = await imp("eleventy/filters/community.js");
          const all = filters.cmWnPrepare(input), chips = filters.cmWnChips(all);
          out({ items: all.map((i) => ({ id: i.id, key: i._kindKey, group: i._group, icon: i._icon, ext: i._ext, lang: i._titleLang })),
                chips: chips.map((c) => [c.key, c.count]),
                event: C.kindKey({ kind: "event", source: "committee" }) });""", data=NEWS, now=NOW)
        self.assertEqual(r["items"].pop()["key"], "kind.post")
        ours = {"key": "kind.email_committee", "group": "announcement", "icon": "mail", "ext": True, "lang": "en"}
        self.assertEqual({i.pop("id"): i for i in r["items"]},
                         {MAILS[0]["id"]: ours, MAILS[1]["id"]: ours, AREA[0]["id"]: {**ours, "key": "kind.email"}})
        self.assertIn(["announcement", 3], r["chips"], "the Bulletin's chip counts them")
        self.assertNotIn("email", [c[0] for c in r["chips"]], "no chip of their own")
        self.assertEqual(r["event"], "kind.event", "only an e-mail's label depends on whose it is")
        self.assertEqual((t("kind.email_committee", "en"), t("kind.email_committee", "es")), ("Committee e-mail", "Correo del comité"))

    def test_the_entry(self):
        for url, lang in (("/whats-new/", "en"), ("/es/whats-new/", "es")):
            with self.subTest(url=url):
                pg = built(self, "emails")[url]
                at = pg.index(f'href="{MAILS[0]["url"]}"')
                li = pg[pg.rindex('<li class="cm-entry', 0, at):pg.index("</li>", at)]
                self.assertIn('data-kind="announcement"', li, "the Bulletin chip shows it")
                self.assertIn('<use href="#cmi-mail"/>', li, "an envelope")
                self.assertIn("NETA 65</span>", li)
                self.assertIn(f'>{t("kind.email_committee", lang)}</span>', li)
                self.assertNotIn(t("kind.email", lang), text(li), "not the Area's")
                link = re.search(rf'<a href="{re.escape(MAILS[0]["url"])}" class="cm-entry-link[^"]*"([^>]*)>(.*?)</a>', li, re.S)
                self.assertEqual(link.group(1).strip(), 'target="_blank" rel="noopener"')
                self.assertEqual('<span lang="en">' in link.group(2), lang == "es")
                self.assertIn("Along the Vines: January &amp; February &lt;b&gt;", link.group(2))
                # under the Central day it was sent (wn_date is already the 31st in UTC), with no time
                day = re.findall(r'<li class="cm-day" data-day="([\d-]+)"', pg[:at])
                self.assertEqual(day[-1:], ["2026-12-30"])
                self.assertNotIn("<time", li)
                self.assertNotIn(t("common.auto_translated", lang), li)
                pill = re.findall(r'<span class="badge-muted uppercase" title="([^"]*)"><span aria-hidden="true">(\w+)</span>', li)
                self.assertEqual(pill, [(t("community.wn.mail_en", "es"), "en")] if lang == "es" else [])
                # the Area's keeps its own name beside it
                at = pg.index(f'href="{AREA[0]["url"]}"')
                li = pg[pg.rindex('<li class="cm-entry', 0, at):pg.index("</li>", at)]
                self.assertIn(f'>{t("kind.email", lang)}</span>', li)

    def test_just_added_on_the_search_page(self):
        for url, lang, day in (("/search/", "en", "Dec 30, 2026"), ("/es/search/", "es", "30 dic 2026")):
            with self.subTest(url=url):
                pg = built(self, "emails")[url]
                link = re.search(rf'<a class="hero-aside-link" href="{re.escape(MAILS[0]["url"])}"[^>]*>(.*?)</a>', pg, re.S)
                self.assertIsNotNone(link)
                said = re.search(r'<span class="hero-aside-link-text">(.*?)</span>', link.group(1)).group(1)
                self.assertEqual(text(said), f'{t("kind.email_committee", lang)} · {day}')

    def test_the_feeds(self):
        from nodejs import run_js
        r = run_js(self, r"""
          const feed = await imp("src/pages/feed.11ty.js");
          const site = { url: "https://example.org", built: "2026-12-31T15:00:00Z" };
          out(Object.fromEntries(["en", "es"].map((lang) => [lang, feed.render.call(
            { t: (k, l, v) => filters.t(k, l, v), fmtDate: () => "" },
            { site, db: { whatsnew: { items: input } }, lang, languages: ["en", "es"] })])));""", data=NEWS, now=NOW)
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                items = {re.search(r'<guid isPermaLink="false">(.*?)</guid>', i).group(1): i
                         for i in re.findall(r"<item>.*?</item>", r[lang], re.S)}
                it, kind = items[MAILS[0]["id"]], t("kind.email_committee", lang)
                self.assertIn("<title>Along the Vines: January &amp; February &lt;b&gt;</title>", it)
                self.assertIn(f'<link>{MAILS[0]["url"]}</link>', it)
                self.assertIn("<pubDate>Thu, 31 Dec 2026 01:59:20 GMT</pubDate>", it, "when it was sent")
                self.assertEqual(re.findall(r"<category>(.*?)</category>", it), [kind, "NETA 65"])
                desc = htmlmod.unescape(re.search(r"<description>(.*?)</description>", it, re.S).group(1))
                want = f"NETA 65 · {kind}" + (" · " + t("community.wn.mail_en", "es") if lang == "es" else "")
                self.assertEqual(desc, f"<p><em>{want}</em></p>")
                self.assertEqual(it.count("<dc:language>en</dc:language>"), 1 if lang == "es" else 0)
                self.assertIn(f'<category>{t("kind.email", lang)}</category>', items[AREA[0]["id"]], "the Area's its own")


# =========================================================================== the site search
class Search(unittest.TestCase):
    def test_its_line(self):
        from nodejs import run_js
        got = run_js(self, '''const S = (await imp("eleventy/search-sections.js")).SEARCH_SECTIONS;
          const at = S.findIndex((x) => x.id === "bulletin-committee-emails"), s = S[at];
          out({ line: s, next: S[at + 1].id, vars: s.subVars({}), off: s.shown({ groupMail: { shown: false } }),
                on: s.shown({ groupMail: { shown: true } }), unknown: s.shown({}) });''', needs_modules=False)
        self.assertEqual(got["line"], {"id": "bulletin-committee-emails", "page": "/bulletin/", "anchor": "committee-emails-title",
                                       "title": "committee.group_mail.title", "sub": "committee.group_mail.sub",
                                       "x": "search.sec.bulletin-committee-emails.x", "icon": "mail"})
        self.assertEqual((got["next"], got["vars"]), ("bulletin-area-emails", {"name": AV}))
        self.assertEqual((got["off"], got["on"], got["unknown"]), (False, True, True))
        for lang in ("en", "es"):
            words = t("search.sec.bulletin-committee-emails.x", lang).lower()
            for w in {"en": ("google group", "along the vines", "digest", "mailing list", "newsletter"),
                      "es": ("grupo de google", "along the vines", "resumen", "lista de correo", "boletín")}[lang]:
                self.assertIn(w, words, lang)

    def test_the_entry_only_while_the_page_has_the_section(self):
        """library.js searchIndex follows what bulletin.njk shows (cmGroupEmails `shown`): an entry pointing at a heading
        that is not there is a [search] problem of the build."""
        from nodejs import run_js
        # (one process per settings: the filter keeps one index per language for the build — searchIndexJson's cache)
        js = r'''
          const db = (await imp("src/_data/db.js")).default();
          const site = (await imp("src/_data/site.js")).default();
          const nav = (await imp("src/_data/nav.js")).default;
          const presentations = (await imp("src/_data/presentations.js")).default();
          const s = { ...site, links: { ...site.links, google_group: input.group } };
          const entry = (lang) => JSON.parse(filters.searchIndexJson({ ...db, group_emails: input.data }, nav, lang, s, presentations)).items
            .find((i) => i.id === "section:bulletin-committee-emails") || null;
          out({ en: entry("en"), es: entry("es") });'''
        for group, data, there in (("", None, False), (GROUP, None, True), ("", doc(MAILS[:1]), True)):
            with self.subTest(group=group, mails=bool(data)):
                got = run_js(self, js, data={"group": group, "data": data}, timeout=300)
                if not there:
                    self.assertEqual(got, {"en": None, "es": None})
                    continue
                for lang in ("en", "es"):
                    self.assertEqual(got[lang]["u"], ("/es" if lang == "es" else "") + "/bulletin/#committee-emails-title")
                    self.assertEqual(got[lang]["t"], t("committee.group_mail.title", lang))
                    self.assertIn(AV, got[lang]["s"], "the snippet, its placeholder filled")
                    self.assertNotRegex(got[lang]["s"], r"\{name\}|<span")


# =========================================================================== /status/
class Status(unittest.TestCase):
    def test_its_row(self):
        for url, lang, label in (("/status/", "en", "The committee's e-mails (Google Group)"),
                                 ("/es/status/", "es", "Correos del comité (grupo de Google)")):
            with self.subTest(url=url):
                pg = built(self, "emails")[url]
                rows = [li for li in re.findall(r'<li class="flex gap-3 px-4 py-3.5">.*?</li>', pg, re.S) if label in text(li)]
                self.assertEqual(len(rows), 1)
                self.assertIn('<use href="#i-mail"', rows[0], "the envelope, as the Area's")
                self.assertIn("13", text(rows[0]))


if __name__ == "__main__":
    unittest.main()
