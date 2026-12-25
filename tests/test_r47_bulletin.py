"""Round 47 · "Print / save" on each bulletin post, and the Bulletin on paper (/bulletin/, /es/bulletin/). The owner,
December 10, 2026: "also add a print save function to the md bulletins i have" — decision: "Each post on its own", a
button on every post that prints only that post, with the site's name and the post's address at the top.

The posts of the test's own (tests/fixtures/bulletin_print/announcements.json): a committee post written in Markdown
(pinned, ending on December 31, with the committee's own Spanish), a Drive .md post (machine-translated on /es/) and a
Drive PDF ("Open the document"). No test asks the network for anything.

  * PaperUrl   — eleventy.config.js paperUrl: an address as a reader types it from paper — no https:// or www., the
                 share-tracking parts of the query left out (the rest kept), a bare site without its "/", a Drive or
                 Docs file without /view or /edit, a text fragment left out and any other "#…" kept, the path's
                 letters as written (a space stays %20); mailto: → the e-mail address, tel: → the number; nothing for
                 an address that is not one
  * MdPaper    — the md filter's `paper` option: data-paper on each link whose words are not its address (a page of
                 the site: its address on the site, /es/ on the Spanish page, its prefix in a prefixed build; "#…":
                 the page's own address), none where the words already say it (the address itself, linkify's, an
                 e-mail address, a phone number in other punctuation); a link inside parentheses marked data-paper-in
                 (its address then in square brackets, never "(…))"); without the option nothing changes (an event's
                 description, the home page)
  * QrBits     — community.js qrBits holds the very code qrSvg draws (the same modules), and committee.js annQr draws
                 from it the same path as qrSvg — a few hundred characters a post instead of ~6 KB
  * Pages      — the built Bulletin, EN and ES, from the fixture: in each post, hidden on the screen, its head for paper
                 (the header's logo file, the committee's name, the site's address, the post's QR code, "Bulletin" and
                 the post's short address — /es/ on the Spanish page); "Print / save" after Share in its actions
                 (type="button", JavaScript only, its own post's anchor; its words first in its name, then "this post:"
                 and the title); "Open the document"'s address for paper; the "Auto-translated" note beside the date for
                 paper on /es/; the name of the PDF "Save as PDF" offers; the links' addresses for paper
  * Css        — committee.css "the bulletin on paper": hidden on screens; on paper no card, badges, buttons, "Show
                 original" (closed) or members' help (closed); the text across the sheet (no 72ch measure); addresses
                 after links (never underlined; in square brackets inside parentheses); the breaks; one
                 post alone (html[data-print="ann"]: the rest of the page off the sheet — the site footer too —, the
                 post's head with its logo and QR code, its end box — the notice, "Open the document" — kept with its
                 last lines); the Area's e-mails heading kept with its list and their address
                 to type in with their last row (a closed "Show all" off paper); the bar's three
                 buttons on a narrow card and the wide card's panel
  * Script     — committee.js annPrint: the class and the attribute, the title (split / join: a "$&" in a title stays as
                 written), window.print() a moment later, back on afterprint (or the next key or tap), focus back on
                 the button (after afterprint once more a moment later where it did not take — Firefox), the browser's
                 own Print never kept to one post; the notice (and "Open the document"'s address) copied to the end of
                 the post's text and taken away after; plain old-browser JavaScript, no innerHTML
  * Docs       — content/bulletin/README.md, how-to/bulletin.md and the README say what the button does

    python -m unittest tests.test_r47_bulletin -v
"""
from __future__ import annotations

import base64
import html as htmlmod
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from nodejs import run_js  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "bulletin_print" / "announcements.json"
POSTS = json.loads(FIX.read_text(encoding="utf-8"))
I18N = {k: v for f in ("committee.json", "common.json")
        for k, v in json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
SITE = "https://grapevine.neta65.org"
ANCHORS = ["2026-12-01-test-spring-writing-workshop", "ann-drive-1test-md-carry-0000000000000",
           "ann-drive-1test-pdf-flyer-000000000000"]


def t(key: str, lang: str, **kw) -> str:
    s = I18N[key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def text(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def article(page: str, anchor: str) -> str:
    at = page.index(f'<article id="{anchor}"')
    return page[at:page.index("</article>", at)]


class PaperUrl(unittest.TestCase):
    CASES = {
        "https://www.aagrapevine.org/2gifts?utm_source=x&utm_medium=email": "aagrapevine.org/2gifts",
        "https://www.aagrapevine.org/": "aagrapevine.org",
        "http://aalavina.org": "aalavina.org",
        "https://WWW.AALavina.org/Tienda": "aalavina.org/Tienda",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ&si=AbC": "youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ?si=AbC": "youtu.be/dQw4w9WgXcQ",
        "https://open.spotify.com/episode/x?si=1&fbclid=2&gclid=3&mc_cid=4&mc_eid=5&igsh=6": "open.spotify.com/episode/x",
        "https://drive.google.com/file/d/1AbC_d-9/view?usp=sharing": "drive.google.com/file/d/1AbC_d-9",
        "https://docs.google.com/document/d/1AbC/edit?usp=drive_link": "docs.google.com/document/d/1AbC",
        "https://drive.google.com/drive/folders/1Xy": "drive.google.com/drive/folders/1Xy",
        "https://grapevine.neta65.org/es/shop/#subscriptions": "grapevine.neta65.org/es/shop/#subscriptions",
        "https://grapevine.neta65.org/": "grapevine.neta65.org",
        "https://neta65.github.io/aagrapevine/bulletin/#area-emails": "neta65.github.io/aagrapevine/bulletin/#area-emails",
        "https://example.org/page#:~:text=hello": "example.org/page",
        "https://www.aalavina.org/ni%C3%B1o/Sign-up%20form.pdf": "aalavina.org/niño/Sign-up%20form.pdf",
        "https://example.org/search?q=big+book&ref=x": "example.org/search?q=big+book&ref=x",
        "mailto:grapevine@neta65.org?subject=Hello": "grapevine@neta65.org",
        "tel:+1-800-555-1212": "+1-800-555-1212",
        "javascript:alert(1)": "",
        "/shop/": "",
        "": "",
        "not an address": "",
    }

    def test_the_short_forms(self):
        got = run_js(self, """const { paperUrl } = await imp("eleventy.config.js");
          out(Object.fromEntries(input.map((u) => [u, paperUrl(u)])));""", data=list(self.CASES))
        for url, want in self.CASES.items():
            with self.subTest(url=url):
                self.assertEqual(got[url], want)

    def test_the_filter_makes_the_sites_own_pages_absolute(self):
        got = run_js(self, """out([filters.paperUrl("/es/shop/", { url: "https://grapevine.neta65.org" }),
          filters.paperUrl("/bulletin/files/Sign-up form.pdf", { url: "https://neta65.github.io/aagrapevine" }),
          filters.paperUrl("https://www.aagrapevine.org/store", { url: "https://grapevine.neta65.org" })]);""")
        self.assertEqual(got, ["grapevine.neta65.org/es/shop/", "neta65.github.io/aagrapevine/bulletin/files/Sign-up%20form.pdf",
                               "aagrapevine.org/store"])


class MdPaper(unittest.TestCase):
    MD = ("[the offer](https://www.aagrapevine.org/2gifts?utm_source=x) · [aagrapevine.org](https://www.aagrapevine.org/) · "
          "https://www.aagrapevine.org/carry-the-message · [our Shop](/shop/#subscriptions) · [the next post](#ann-x) · "
          "[write to us](mailto:grapevine@neta65.org?subject=Hi) · [grapevine@neta65.org](mailto:grapevine@neta65.org) · "
          "[(800) 555-1212](tel:+18005551212) · [call us](tel:+18005551212) · [**bold** words](https://www.aalavina.org/escribe)")

    def render(self, opts: dict) -> list[tuple[str, str, str | None]]:
        h = run_js(self, "out(filters.md(input.md, input.opts));", data={"md": self.MD, "opts": opts})
        return [(htmlmod.unescape(text(m.group(3))), htmlmod.unescape(m.group(1)), htmlmod.unescape(m.group(2)) if m.group(2) else None)
                for m in re.finditer(r'<a href="([^"]*)"(?: data-paper="([^"]*)")?[^>]*>(.*?)</a>', h)]

    def test_each_link_whose_words_are_not_its_address(self):
        got = self.render({"lang": "en", "paper": {"site": SITE, "page": SITE + "/bulletin/"}})
        self.assertEqual([(w, p) for w, _h, p in got], [
            ("the offer", "aagrapevine.org/2gifts"),
            ("aagrapevine.org", None),                                  # its words are its address
            ("https://www.aagrapevine.org/carry-the-message", None),    # (linkify's)
            ("our Shop", "grapevine.neta65.org/shop/#subscriptions"),
            ("the next post", "grapevine.neta65.org/bulletin/#ann-x"),   # a link within the page: the page's address
            ("write to us", "grapevine@neta65.org"),
            ("grapevine@neta65.org", None),
            ("(800) 555-1212", None),                                   # the same number, its punctuation aside
            ("call us", "+18005551212"),
            ("bold words", "aalavina.org/escribe"),                    # (the words of a link with markup)
        ])
        # the link itself is as it was: the tracking stays in the href (the publisher's own), only paper drops it
        self.assertEqual(got[0][1], "https://www.aagrapevine.org/2gifts?utm_source=x")

    def test_on_the_spanish_page_and_in_a_prefixed_build(self):
        got = self.render({"lang": "es", "paper": {"site": "https://neta65.github.io/aagrapevine",
                                                   "page": "https://neta65.github.io/aagrapevine/es/bulletin/"}})
        papers = {w: p for w, _h, p in got}
        self.assertEqual(papers["our Shop"], "neta65.github.io/aagrapevine/es/shop/#subscriptions")
        self.assertEqual(papers["the next post"], "neta65.github.io/aagrapevine/es/bulletin/#ann-x")
        self.assertEqual({h for w, h, _p in got if w == "our Shop"}, {"/es/shop/#subscriptions"})

    def test_a_link_inside_parentheses(self):
        """Its address prints in square brackets (data-paper-in), never as a second pair of parentheses: "(current prices
        [grapevine.neta65.org/shop/])." — the owner's "Ways to Support" post. Any "(" still open before the link on its
        line counts; one closed before it, one in code, or one in another paragraph does not."""
        md = ("Less than 20 cents a day ([current prices](/shop/)). See (our [Shop page](/shop/) for prices) and [the "
              "magazine](https://www.aagrapevine.org/) (monthly). Then [after](/events/) it. Code `(` [code](/listen/).\n\n"
              "(An open one\n\nin another paragraph [next](/share/).")
        h = run_js(self, "out(filters.md(input.md, input.opts));",
                   data={"md": md, "opts": {"lang": "en", "paper": {"site": SITE, "page": SITE + "/bulletin/"}}})
        got = {text(m.group(2)): "data-paper-in=\"1\"" in m.group(1) for m in re.finditer(r"<a ([^>]*)>(.*?)</a>", h)}
        self.assertEqual(got, {"current prices": True, "Shop page": True, "the magazine": False, "after": False,
                               "code": False, "next": False})
        self.assertNotIn("data-paper-in", run_js(self, "out(filters.md(input, { lang: 'en' }));", data=md),
                         "only with the paper option")

    def test_without_the_option_nothing_changes(self):
        """An event's description, the home page, "Show original" before round 47: no data-paper anywhere."""
        h = run_js(self, "out(filters.md(input, { h: 4, lang: 'en' }));", data=self.MD)
        self.assertNotIn("data-paper", h)


QR_PATH_PY = re.compile(r'<path fill="#000000" d="([^"]+)"')


def qr_path_from_bits(bits: str) -> str:
    """The drawing qrSvg makes, from qrBits' "<side>:<base64>" (as committee.js annQr draws it)."""
    side, b64 = bits.split(":", 1)
    n, raw = int(side), base64.b64decode(b64)
    on = lambda r, c: (raw[(r * n + c) >> 3] >> (7 - ((r * n + c) & 7))) & 1  # noqa: E731
    d = ""
    for r in range(n):
        c = 0
        while c < n:
            if on(r, c):
                run = 1
                while c + run < n and on(r, c + run):
                    run += 1
                d += f"M{c + 2} {r + 2}h{run}v1h-{run}z"
                c += run
            else:
                c += 1
    return d


class QrBits(unittest.TestCase):
    URLS = [SITE + "/bulletin/#2026-12-01-test-spring-writing-workshop", SITE + "/es/bulletin/#ann-drive-1test-md-carry-0000000000000",
            "https://neta65.github.io/aagrapevine/es/bulletin/#2026-11-11-holiday-gift-offers-free-shipping-and-new-prices"]

    @classmethod
    def setUpClass(cls):
        js = (ROOT / "src/assets/js/committee.js").read_text(encoding="utf-8")
        fn = re.search(r"\n  function annQr\(box\) \{.*?\n  \}\n", js, re.S).group(0)
        cls.got = run_js(unittest.TestCase(), r"""
          const draw = new Function("window", "document", input.fn + "; return annQr;");
          // the box and the few DOM calls annQr makes
          const el = (tag) => ({ tag, attrs: {}, kids: [], setAttribute(k, v) { this.attrs[k] = String(v); },
                                 appendChild(c) { this.kids.push(c); }, get firstChild() { return this.kids[0] || null; } });
          const doc = { createElementNS: (_ns, tag) => el(tag) };
          const win = { atob: (s) => Buffer.from(s, "base64").toString("latin1") };
          const annQr = draw(win, doc);
          out(input.urls.map((u) => {
            const bits = filters.cmQrBits(u), box = el("span");
            box.attrs["data-qr"] = bits;
            box.getAttribute = (k) => box.attrs[k];
            annQr(box);
            annQr(box);                                   // (once per box)
            const svg = box.kids[0];
            return { bits, svg: filters.qrSvg(u), drawn: box.kids.length, viewBox: svg.attrs.viewBox,
                     path: svg.kids[1].attrs.d, rect: svg.kids[0].attrs, hidden: svg.attrs["aria-hidden"] };
          }));""", data={"fn": fn, "urls": cls.URLS})

    def test_the_bits_are_qrsvgs_code(self):
        for u, g in zip(self.URLS, self.got):
            with self.subTest(url=u):
                self.assertRegex(g["bits"], r"^\d+:[A-Za-z0-9+/]+=*$")
                self.assertEqual(qr_path_from_bits(g["bits"]), QR_PATH_PY.search(g["svg"]).group(1))
                # a few hundred characters where qrSvg's drawing is several KB
                self.assertLess(len(g["bits"]), 400)
                self.assertGreater(len(g["svg"]), 4000)

    def test_annqr_draws_what_qrsvg_draws(self):
        for u, g in zip(self.URLS, self.got):
            with self.subTest(url=u):
                self.assertEqual(g["drawn"], 1)
                self.assertEqual(g["path"], QR_PATH_PY.search(g["svg"]).group(1))
                self.assertEqual(g["viewBox"], re.search(r'viewBox="([^"]+)"', g["svg"]).group(1))
                self.assertEqual(g["rect"]["fill"], "#ffffff")
                self.assertEqual(g["hidden"], "true")


PAGES_JS = r"""
process.env.ONLY = "bulletin.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r47-bulletin-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const site = (await imp("src/_data/site.js")).default();
  out({ site: site.url, pages: Object.fromEntries(pages.filter((p) => ["/bulletin/", "/es/bulletin/"].includes(p.url))
    .map((p) => [p.url, p.content])),
    qr: Object.fromEntries(input.map((u) => [u, filters.cmQrBits(site.url + u)])) });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class Pages(unittest.TestCase):
    built: dict | None = None

    @classmethod
    def setUpClass(cls):
        if Pages.built is None:
            want = [("/es" if L == "es" else "") + "/bulletin/#" + a for L in ("en", "es") for a in ANCHORS] + ["/", "/es/"]
            with tempfile.TemporaryDirectory(prefix="gv-r47-data-") as folder:
                Path(folder, "announcements.json").write_text(FIX.read_text(encoding="utf-8"), encoding="utf-8")
                Pages.built = run_js(unittest.TestCase(), PAGES_JS, data=want, now="2026-12-10T18:00:00Z", timeout=900,
                                     env={"SITE_DATA": folder, "WRITERS_ARCHIVE": ""})
        cls.site = Pages.built["site"]
        cls.short = re.sub(r"^https?://(www\.)?", "", cls.site)

    def each(self):
        for url, lang in (("/bulletin/", "en"), ("/es/bulletin/", "es")):
            with self.subTest(lang=lang):
                yield Pages.built["pages"][url], lang

    def test_every_post_has_its_head_for_paper(self):
        for pg, lang in self.each():
            base = "/es" if lang == "es" else ""
            for a in ANCHORS:
                art = article(pg, a)
                head = art[art.index('<div class="cm-ann-paper">'):art.index('<div class="cm-ann-main">')]
                self.assertLess(art.index('<div class="cm-ann-paper">'), art.index('<div class="cm-ann-main">'), "first in the post")
                # the header's own logo file (it prints, as an <img>; no second download), the committee's name
                self.assertRegex(head, r'<img src="/assets/img/logo-wide\.png" alt="" width="128" height="63" class="cm-ann-logo">')
                self.assertIn('src="/assets/img/logo-wide.png"', pg[:pg.index("<main")], "the header's logo is the same file")
                self.assertIn(htmlmod.escape(t("site.tagline", lang), quote=False), head)
                # the site's address in this language, as paperUrl writes it ("grapevine.neta65.org", ".../es/";
                # "neta65.github.io/aagrapevine/" — a site in a folder keeps its "/")
                site = re.search(r'<span class="cm-ann-brand-site" translate="no">([^<]*)</span>', head).group(1)
                home = self.short + ("/es/" if lang == "es" else "/")
                self.assertEqual(site, home[:-1] if home.count("/") == 1 else home)
                # the post's QR code (drawn only when it is printed): the code of its own address
                qr = re.search(r'<span class="cm-ann-qr" data-qr="([^"]+)"></span>', head).group(1)
                self.assertEqual(qr, Pages.built["qr"][f"{base}/bulletin/#{a}"])
                where = re.search(r'<p class="cm-ann-where">(.*?)</p>', head, re.S).group(1)
                self.assertEqual(re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", where))).strip(),
                                 f"{t('nav.bulletin', lang)} {self.short}{base}/bulletin/#{a}")
                self.assertIn(f'<span class="cm-ann-where-hash">#{a}</span>', where, "its own part kept in one piece")

    def test_print_save_follows_share(self):
        for pg, lang in self.each():
            for a in ANCHORS:
                art = article(pg, a)
                acts = art[art.index('<div class="cm-ann-actions">'):]
                share, btn = acts.index("data-share="), acts.index("cm-ann-print")
                self.assertLess(share, btn, "after Copy link and Share")
                tag = re.search(r'<button ([^>]*cm-ann-print[^>]*)>(.*?)</button>', acts, re.S)
                attrs, inner = tag.group(1), tag.group(2)
                self.assertIn('type="button"', attrs)
                self.assertIn("data-js-only", attrs, "window.print needs JavaScript: hidden without it")
                self.assertIn(f'data-ann-print="{a}"', attrs)
                self.assertIn('<use href="#i-printer"/>', inner)
                shown = text(re.sub(r'<span class="sr-only">.*', "", inner, flags=re.S))
                self.assertEqual(shown, t("committee.ann.print", lang))
                # the accessible name: the words shown first (WCAG 2.5.3), then which post
                title = text(re.search(rf'<h2 id="{a}-h"[^>]*>(.*?)<span class="cm-hash"', art, re.S).group(1))
                self.assertEqual(text(inner), f"{t('committee.ann.print', lang)} {t('committee.ann.print_this', lang)}: {title}")
            self.assertEqual(pg.count("cm-ann-print"), len(ANCHORS))
            doc = re.search(r'<ol class="cm-ann-list"[^>]* data-ann-doc="([^"]+)"', pg).group(1)
            self.assertEqual(htmlmod.unescape(doc), t("committee.ann.print_doc", lang))
            self.assertIn("{title}", htmlmod.unescape(doc))

    def test_the_documents_address_for_paper(self):
        for pg, lang in self.each():
            art = article(pg, ANCHORS[2])
            self.assertRegex(art, r'<a class="btn-primary btn-sm" href="https://drive\.google\.com/file/d/1test-pdf-flyer-000000000000/view"')
            paper = re.search(r'<p class="cm-ann-more-paper">(.*?)</p>', art, re.S).group(1)
            self.assertEqual(text(paper), f"{t('committee.ann.open_doc', lang)}: drive.google.com/file/d/1test-pdf-flyer-000000000000")
            for a in ANCHORS[:2]:
                self.assertNotIn("cm-ann-more-paper", article(pg, a), "a post without the button has no line for it")

    def test_the_auto_translated_note_beside_the_date(self):
        for pg, lang in self.each():
            for a, machine in zip(ANCHORS, (False, True, True)):
                art = article(pg, a)
                meta = re.search(r'<p class="meta-row text-muted">(.*?)</p>', art, re.S).group(1)
                note = re.search(r'<span class="cm-ann-mt-paper">(.*?)</span></span>', meta, re.S)
                if lang == "es" and machine:
                    self.assertIn(t("common.auto_translated", "es"), text(note.group(1)))
                    self.assertEqual(art.count("auto-note"), 2, "one beside the date (paper), one with the buttons (screen)")
                else:
                    self.assertIsNone(note)

    def test_the_links_addresses_for_paper(self):
        want = {"en": {"write to us": "grapevine@neta65.org", "La Viña's page for writers": "aalavina.org/escribe",
                       "a short video on writing your story": "youtube.com/watch?v=dQw4w9WgXcQ",
                       "the flyer": "drive.google.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345",
                       "our Shop page": f"{self.short}/shop/#subscriptions",
                       "the next post": f"{self.short}/bulletin/#{ANCHORS[2]}",
                       "aagrapevine.org": None, "(800) 555-1212": None,
                       "https://www.aagrapevine.org/carry-the-message": None},
                "es": {"escríbenos": "grapevine@neta65.org", "nuestra Tienda": f"{self.short}/es/shop/#subscriptions",
                       "la publicación siguiente": f"{self.short}/es/bulletin/#{ANCHORS[2]}", "aagrapevine.org": None}}
        for pg, lang in self.each():
            md = article(pg, ANCHORS[0])
            got = {text(m.group(3)): (htmlmod.unescape(m.group(2)) if m.group(2) else None)
                   for m in re.finditer(r'<a href="([^"]*)"(?: data-paper="([^"]*)")?[^>]*>(.*?)</a>', md)}
            for words, paper in want[lang].items():
                with self.subTest(words=words):
                    self.assertIn(words, got)
                    self.assertEqual(got[words], paper)
            self.assertNotIn("utm_", "".join(v for v in got.values() if v))
            # the Drive post's own links (Markdown from Drive): its site pages
            md2 = article(pg, ANCHORS[1])
            base = "/es" if lang == "es" else ""
            self.assertIn(f'data-paper="{self.short}{base}/monthly/"', md2)
            # ("… chat ([today's quote](/#quote-title)).": inside parentheses — its address in square brackets on paper)
            quote = re.search(r'<a href="[^"]*#quote-title" data-paper="([^"]*)"([^>]*)>', md2)
            self.assertEqual((quote.group(1), quote.group(2)), (f"{self.short}{base}/#quote-title", ' data-paper-in="1"'))
            self.assertRegex(md2, r'<a href="[^"]*/monthly/" data-paper="[^"]*">', "a link outside parentheses: no mark")
            # the title's own link (to the post) and the buttons are not the text's: no address for paper there
            self.assertNotRegex(md[:md.index('class="prose-site cm-md')], r"data-paper=")


class Css(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        css = (ROOT / "src/assets/css/areas/committee.css").read_text(encoding="utf-8")
        a = css.index("/* ---------- the bulletin on paper (round 47")
        cls.css, cls.paper = css, css[a:css.index("\n}\n", css.index("@media print {", a)) + 3]
        cls.screen_print = cls.paper[:cls.paper.index("@media print {")]

    def test_nothing_of_it_on_a_screen(self):
        self.assertIn(".cm-ann-paper, .cm-ann-more-paper, .cm-ann-mt-paper, .cm-ann-end { display: none; }", self.screen_print)
        # outside print rules nothing shows them, and the one-post mode is paper only (the rules: comments aside)
        outside = re.sub(r"/\*.*?\*/", "", self.css.replace(self.paper, ""), flags=re.S)
        for name in ("cm-ann-paper", "cm-ann-more-paper", "cm-ann-mt-paper", "cm-ann-end", "cm-ann-notice", "cm-ann-printing",
                     'data-print="ann"', "data-paper"):
            self.assertNotIn(name, outside, name)

    def test_every_printed_post(self):
        p = self.paper
        for bit in (".cm-ann, .cm-ann.is-pinned { border: 0 !important; border-radius: 0 !important; background: none !important; box-shadow: none !important; }",
                    ".cm-ann :is(.badge-lv, .badge-new) { display: none !important; }",
                    ".cm-original:not([open]) { display: none !important; }",
                    "#how-to-post:not([open]) { display: none !important; }",
                    ".cm-ann-actions > :is(a, .cm-ann-gap, .auto-note) { display: none !important; }",
                    ".cm-ann-actions:not(:has(> .cm-ann-more-paper)) { display: none !important; }",
                    ".cm-ann-list > li + li {",
                    ".cm-ann .cm-md { font-size: 0.9375rem; line-height: 1.55; }",
                    # the text across the sheet: the screen's 72ch measure stopped every line ~0.6in short of the margin
                    ".cm-ann .cm-md :is(p, ul, ol, h2, h3, h4, h5, h6, blockquote, hr) { max-width: none; }",
                    # a link inside parentheses: its address in square brackets
                    '.cm-md a[data-paper][data-paper-in]::after { content: "[" attr(data-paper) "]"; }'):
            self.assertIn(bit, p)
        self.assertLess(p.index(".cm-md a[data-paper]::after {"), p.index(".cm-md a[data-paper][data-paper-in]::after"),
                        "the brackets after the parentheses' rule (same weight: the later wins)")
        # a link's address after its words: never underlined with them (an inline-block), in one piece where it fits
        after = re.search(r"\.cm-md a\[data-paper\]::after \{([^}]*)\}", p).group(1)
        for bit in ('content: "(" attr(data-paper) ")";', "display: inline-block;", "text-decoration: none;", "overflow-wrap: anywhere;"):
            self.assertIn(bit, after)

    def test_the_breaks(self):
        p = self.paper
        self.assertIn(".cm-ann-main > h2, .cm-md :is(h3, h4, h5, h6) { break-after: avoid; break-inside: avoid; }", p)
        # (Safari and Firefox: the heading's box reaches down over the lines after it, taken back by its own margin)
        m = re.search(r"\.cm-ann-main > h2::after, \.cm-md :is\(h3, h4, h5, h6\)::after \{ content: \"\"; display: block; "
                      r"height: ([\d.]+)rem; margin-bottom: -([\d.]+)rem; \}", p)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), m.group(2))
        self.assertIn(".cm-md :is(li, tr, img, pre, blockquote, .md-table) { break-inside: avoid; }", p)
        self.assertIn(".cm-md :is(p, li) { orphans: 3; widows: 3; }", p)
        # round 46's Area's e-mails: its heading kept with its list (Chrome needs the head to be one piece)
        self.assertIn(".cm-mail > .section-head { break-inside: avoid; break-after: avoid; }", self.css)
        # …and their address to type in with the last row over it, never alone on a sheet (round 47 review: alone on
        # page 6 of the English Bulletin on Letter) — a closed "Show all" off paper, or Chrome breaks before its box
        mail = self.css[self.css.index(".cm-mail-row { break-inside: avoid; }"):]
        mail = mail[:mail.index("\n  }\n")]
        self.assertIn(".cm-mail-more:not([open]) { display: none !important; }", mail)
        self.assertIn(".cm-mail-card > .cm-mail-paper { break-inside: avoid; break-before: avoid; }", mail)

    def test_one_post_alone(self):
        p = self.paper
        hide = re.search(r'(:root\[data-print="ann"\] body > [^{]*)\{ display: none !important; \}', p).group(1)
        # (the site footer too: the notice prints at the end of the post — annNotice's box, below)
        for bit in (':root[data-print="ann"] body > :not(main, svg[data-icon-sprite])',
                    ':root[data-print="ann"] main > :not(.cm-ann-sec)', ':root[data-print="ann"] .cm-ann-sec > :not(.cm-ann-list)',
                    ':root[data-print="ann"] .cm-ann-list > li:not(.cm-ann-printing)'):
            self.assertIn(bit, hide)
        for bit in ('.cm-ann-printing .cm-ann-paper {', 'grid-template-areas: "logo brand qr" "logo where qr";',
                    ".cm-ann-printing .cm-ann-brand { display: contents; }", ".cm-ann-printing .cm-ann-qr:empty { display: none; }"):
            self.assertIn(bit, p)
        # the post's end (committee.js annNotice; hidden on every screen: above): on paper one box kept whole, at the end of the
        # text, "avoid" before it — Chrome carries the post's last lines over with it (the round-47 review: as the site
        # footer under the post, the notice went alone onto a last sheet) —, and the post's aside off the sheet (its
        # "Open the document" is in the box)
        # (plain blocks around it: in the page's flex column and the posts' grid Firefox cut the box in two)
        self.assertIn(':root[data-print="ann"] body, :root[data-print="ann"] .cm-ann-list { display: block !important; }', p)
        for bit in (".cm-ann-printing .cm-ann-side { display: none !important; }",
                    ".cm-ann-printing .cm-ann-end { display: block; margin-top: 1.75rem; break-before: avoid; break-inside: avoid; }",
                    ".cm-ann-printing .cm-ann-notice { max-width: none; margin: 0; font-size: 0.6875rem;"):
            self.assertIn(bit, p)
        # (the whole page — Ctrl+P — still prints the footer's own notice: main.css's print rules, only it, once)
        main = (ROOT / "src/assets/css/main.css").read_text(encoding="utf-8")
        self.assertIn(".site-footer-main, .site-footer :has(> .site-footer-notice) > :not(.site-footer-notice) { display: none !important; }", main)

    def test_the_buttons_on_the_screen(self):
        css = self.css
        narrow = re.search(r"@container cm-ann \(width < 30rem\) \{(.*?)\n  \}", css, re.S).group(1)
        self.assertIn(".cm-ann-actions > button { flex: 1 1 auto; }", narrow)
        self.assertIn(".cm-ann-gap { display: none; }", narrow)
        self.assertIn(":is(.cm-ann-copy, .cm-ann-print) { border: 1px solid var(--c-line); background: var(--c-surface); }", css)


class Script(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = (ROOT / "src/assets/js/committee.js").read_text(encoding="utf-8")
        cls.js = js
        cls.part = js[js.index('/* ---------------- /bulletin/: "Print / save"'):js.index('/* ---------------- /bulletin/: "In this post"')]

    def test_the_job(self):
        p = self.part
        for bit in ('li.classList.add("cm-ann-printing")', 'document.documentElement.setAttribute("data-print", "ann")',
                    'document.documentElement.removeAttribute("data-print")', 'j.li.classList.remove("cm-ann-printing")',
                    'doc.split("{title}").join(name)', "document.title = j.title;", "window.print();", "}, 60);",
                    'window.addEventListener("afterprint", function () { annEnd(false, true); });',
                    'window.addEventListener("beforeprint", function () {',
                    'if (j.called && !j.seen) { j.seen = true; return; }', '["pointerdown", "keydown"]',
                    "b.focus({ preventScroll: true })", 'closest("[data-ann-print]")', 'annQr(art.querySelector("[data-qr]"))',
                    # (Firefox: a focus() inside afterprint does not take — once more a moment later, only from afterprint,
                    # and only while the focus is nowhere: a new job, or the reader's own click, keeps theirs)
                    "if (again && document.activeElement !== btn) {",
                    "if (!annJob && document.contains(btn) && (!now || now === document.body)) annFocus(btn);"):
            self.assertIn(bit, p)
        # (a title's "$&" or "$$" — a price — is never read as a replace() pattern)
        self.assertNotIn('.replace("{title}"', re.sub(r"/\*.*?\*/|//[^\n]*", "", p, flags=re.S))
        self.assertIn("function annDone() { annEnd(false); }", p, "the fallback's key or tap: no second focus")

    def test_the_post_end(self):
        """annNotice: the footer's notice (and "Open the document"'s address) copied into a box at the end of the post's
        text — the original's when "Show original" is open —, made with the job and taken away when it ends."""
        p = self.part
        for bit in ("function annNotice(art) {", 'document.querySelector(".site-footer-notice")',
                    'art.querySelector(".cm-original[open] > .cm-md") || art.querySelector(".cm-ann-main > .cm-md")',
                    'end.className = "cm-ann-end";', 'if (more) end.appendChild(more.cloneNode(true));',
                    'n.className = "cm-ann-notice";', "box.appendChild(end);", "notice: annNotice(art) }",
                    "if (j.notice && j.notice.parentNode) j.notice.parentNode.removeChild(j.notice);"):
            self.assertIn(bit, p)

    def test_plain_old_browser_javascript(self):
        # (the code: its comments aside)
        p = re.sub(r"/\*.*?\*/|//[^\n]*", "", self.part, flags=re.S)
        for bad in ("=>", "?.", "??", "innerHTML", "let ", "const ", "`"):
            self.assertNotIn(bad, p, bad)


class Docs(unittest.TestCase):
    def test_the_guides_say_it(self):
        readme = (ROOT / "content/bulletin/README.md").read_text(encoding="utf-8")
        howto = (ROOT / "how-to/bulletin.md").read_text(encoding="utf-8")
        top = (ROOT / "README.md").read_text(encoding="utf-8")
        for doc, name in ((readme, "content/bulletin/README.md"), (howto, "how-to/bulletin.md"), (top, "README.md")):
            with self.subTest(doc=name):
                self.assertIn("Print / save", doc)
        self.assertIn("Imprimir / guardar", howto)
        # (no page count promised: "Ways to Support" prints on 3 Letter pages, 5 at 150 % text)
        for doc, name in ((readme, "content/bulletin/README.md"), (howto, "how-to/bulletin.md"), (top, "README.md")):
            self.assertNotRegex(doc, r"one-page-or-two|one or two pages|1–2 pages", name)
        self.assertIn("square brackets", howto)


if __name__ == "__main__":
    unittest.main()
