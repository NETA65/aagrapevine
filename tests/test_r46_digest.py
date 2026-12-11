"""Round 46 (December 2026): the monthly digest on paper. The owner: "the monthly digest when i print through the
print/save a copy, its formatting is not as good, can you make sure on the print it is formatted correctly."

What was wrong, printed in Chrome (Letter and A4, English and Spanish, light and dark, one language and both): the
magazines' covers printed as empty boxes when the page was printed before they had been scrolled to (loading="lazy");
five or six pages in the screen's type and spacing, with half a page left blank before an issue (an unbreakable row);
"Writers from Area 65 & Texas" and its line alone at the foot of a page; "See all 39", "also on YouTube" and
"This month's toolkit →" as links nobody can follow on paper, the toolkit's address nowhere; the pointer rows as grey
panels; no site address on page 1; at 130–150 % text the newsletter stayed a flex column with the phone's padding.

    PrintRules   community.css "Digest print": the named page cm-digest gives the margins (no unnamed @page — this file
                 is in every page's stylesheet), the body blocks (over access.css's flex column at 130 %+ text; in two
                 newspaper columns since round 47 — tests/test_r47_digest.py), a smaller type in rem, the pointer rows outlined, the QR code big enough to scan (about 1.6cm),
                 the page breaks — a heading kept with its first row (break-after: avoid; for Safari and Firefox
                 community.js digestPaper's copies, one unbreakable box per run, never a box of a set height: the
                 round-46 review found those too short), an issue split only between two highlights and only when its
                 head is in such a copy; the screen's two columns are "screen" only, and so are access.css's phone rules
                 for the newsletter and digestColumns' boxes.
    Template     digest.njk: the site's address under the masthead's logo, on paper only; "+ N more" without "See
                 all N" on paper (the screen's link text unchanged, in one piece); the toolkit's and the shop's short
                 addresses beside their links, on paper only; an issue's head and highlights where digestPaper looks.
    Paper        community.js digestPaper: on beforeprint each run copied into a box (no id in it, Alpine kept out,
                 pictures given their address only once in the page — a copied img downloads at once), the parts
                 marked, the hidden stand-ins; afterprint takes it all away.
    Pictures     community.js digestImages: a second after the load (not while Data saver hides them) each lazy picture
                 is fetched on its own, with the page's referrer policy, and only then the page's own switched to
                 eager; nothing on beforeprint (a switch there printed the covers blank — the round-46 review).
    Built        the built /digest/ and /es/digest/: the masthead's address is the footer's, the toolkit's address is
                 its link's, every "+ N more" line has its screen and paper texts.

The browser prints it: tests/browser/test_r46_digest.py. Code only (the templates, the stylesheets, the script and a
build of them): no data the bot or the committee edits is judged.

    python -m unittest tests.test_r46_digest -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_build import cached_build, node_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/aagrapevine/"


def read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def print_block(css: str) -> str:
    """community.css's "Digest print" rules (the @media print block right after @page cm-digest)."""
    start = css.index("@page cm-digest")
    block = css[css.index("@media print {", start):]
    return block[:block.index("\n}\n")]


class PrintRules(unittest.TestCase):
    css = read("src", "assets", "css", "areas", "community.css")

    def test_the_margins_come_from_a_named_page(self):
        self.assertRegex(self.css, r"@page cm-digest \{ margin: [\d.]+in [\d.]+in [\d.]+in; \}")
        self.assertIn("body.cm-page-digest { page: cm-digest; }", print_block(self.css))
        # never an unnamed @page here (it would set the paper of every page the site prints), and no paper size: the
        # reader's Letter or A4
        self.assertNotRegex(self.css, r"@page\s*\{")
        self.assertNotIn("size:", self.css[self.css.index("@page cm-digest"):self.css.index("@media print {", self.css.index("@page cm-digest"))])
        self.assertIn('bodyClass: "cm-page-digest cm-print-light"', read("src", "pages", "digest.njk"))

    def test_blocks_at_every_text_size(self):
        pr = print_block(self.css)
        # body.: (0,3,1) over access.css's flex column at 130 %+ text, (0,3,0), which comes later in main.css
        # (since the round-47 integration the body gives its box up: its parts are the edition's columns' own blocks)
        self.assertIn("body.cm-page-digest .cm-digest > .cm-dg-body { display: contents; }", pr)
        acc = read("src", "assets", "css", "areas", "access.css")
        self.assertIn(':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .cm-dg-body { display: flex;', acc)
        # the screen's two newspaper columns never reach paper, nor the phone's padding at larger text (a sheet is
        # under 40rem wide at 130 %+)
        self.assertIn("@media screen and (width >= 80rem) {\n  .cm-dg-body { display: block; columns: 2;", self.css)
        phone = acc[acc.index("(Screen only: at 130 %+ text a sheet of paper is"):]
        self.assertTrue(phone[:phone.index("{\n")].rstrip().endswith("@media screen and (width < 40rem)"), phone[:600])
        self.assertIn("cm-digest > :is(.cm-digest-mast, .cm-dg-body, footer) { padding-inline: 0.75rem; }", phone[:1200])
        # (the paper's own columns — two since round 47, one at 150 % text — are tests/test_r47_digest.py's: the
        # screen's rule above is not what the paper gets)
        self.assertEqual(len(re.findall(r"columns:\s*2", pr)), 1)

    def test_the_type_is_in_rem(self):
        # the reader's text size (the Aa panel) still counts on paper: no pt or px font sizes in the print rules
        pr = print_block(self.css)
        sizes = re.findall(r"font-size: ([^;]+);", pr)
        self.assertTrue(sizes)
        self.assertTrue(all(s.endswith("rem") for s in sizes), sizes)

    def test_the_page_breaks(self):
        pr = print_block(self.css)
        self.assertIn(".cm-page-digest .cm-digest-group li, .cm-page-digest .cm-avoid-break { break-inside: avoid; }", pr)
        self.assertIn(".cm-page-digest .cm-digest-group > :is(h3, h4, :is(h3, h4) + p) { break-inside: avoid; break-after: avoid; }", pr)
        self.assertIn(".cm-page-digest .cm-digest-group > :is(ul, ol), .cm-page-digest .cm-digest-group > :is(ul, ol) + p { break-before: avoid; }", pr)
        # community.js digestPaper's copies: one whole box per run; its parts (and the stand-ins) hidden; what goes on
        # after a copy without the top space the copy gives, free to start a page; on screen never
        self.assertIn(".cm-page-digest .cm-dg-pk { display: block; break-inside: avoid; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-orig { display: none !important; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-cont { margin-top: 0 !important; padding-top: 0 !important; break-before: auto !important; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-pk li.cm-dg-top { padding-bottom: 0; }", pr)
        self.assertIn(".cm-dg-pk { display: none; }", self.css[self.css.index(print_block(self.css)):])
        # the copies of a title look as the title (print type)
        self.assertIn(".cm-page-digest :is(.cm-digest-group, .cm-dg-pk) > h3 { gap: 0.5rem;", pr)
        self.assertIn(".cm-page-digest :is(.cm-digest-group, .cm-dg-pk) > h4 { margin-top: 0.6rem; }", pr)
        # never a box of a set height (--dgk: too short for long rows, large text, relaxed spacing), never the screen's
        # measured heights (--keep / --keep-mt: digestColumns, for the columns) — its boxes take no room on paper
        self.assertNotIn("--dgk", self.css)
        self.assertNotIn("--keep", pr)
        self.assertNotIn("cm-dg-keep", pr)
        self.assertNotIn("cm-dg-pkeep", self.css)
        # an issue: a row (whole) — split between two highlights only with its head and first highlight in a copy
        self.assertIn(".cm-page-digest .cm-dg-issues li.cm-dg-flow { break-inside: auto; }", pr)
        self.assertNotIn(".cm-page-digest .cm-dg-issues li.cm-avoid-break { break-inside: auto; }", pr)
        # the foot and the notice together — one box since the round-47 integration (the notice inside the footer) —,
        # the notice once (the site footer does not print here)
        self.assertRegex(pr, r"\.cm-page-digest \.cm-digest > footer \{[^}]*break-inside: avoid; \}")
        self.assertIn("body.cm-print-light > header, body.cm-print-light > footer", self.css)

    def test_what_paper_leaves_out(self):
        pr = print_block(self.css)
        self.assertIn(".cm-page-digest .cm-dg-line a .icon { display: none; }", pr)            # the arrows
        self.assertIn(".cm-page-digest .cm-digest .empty-state > :is(span, a) { display: none; }", pr)
        self.assertIn("background: none;", pr[pr.index(".cm-page-digest .cm-dg-line {"):])   # the grey panels
        # the QR code: the printout's call to action, its code about 1.6cm wide (5.25rem less a 0.125rem padding: the
        # SVG's own 4-module quiet zone does the rest) — never smaller than the screen's 5rem box
        qr = re.search(r"\.cm-page-digest \.cm-digest > footer > \.cm-qr-sm \{ width: ([\d.]+)rem; height: ([\d.]+)rem; padding: ([\d.]+)rem; \}", pr)
        self.assertIsNotNone(qr)
        side, pad = float(qr.group(1)), float(qr.group(3))
        self.assertEqual(side, float(qr.group(2)))
        self.assertGreaterEqual(side - 2 * pad, 5)
        page = read("src", "pages", "digest.njk")
        # the tool card and the previews (and the stale note, the "since" line) never print
        self.assertIn('<aside class="cm-dg-tools cm-no-print"', page)
        self.assertIn('<div id="dg-previews" class="cm-dg-previews cm-no-print', page)


class Template(unittest.TestCase):
    page = read("src", "pages", "digest.njk")

    def test_the_site_address_under_the_logo(self):
        mast = self.page[self.page.index('<header class="cm-digest-mast'):self.page.index("</header>")]
        self.assertIn('<div class="hidden shrink-0 text-right sm:block print:block">', mast)
        self.assertIn('<img src="/assets/img/logo-wide.png" alt="NETA 65" width="128" height="63" class="ml-auto block h-14 w-auto rounded-md bg-white p-1 ring-1 ring-line">', mast)
        self.assertIn('<p class="cm-dg-site hidden print:block">{{ homeAbs | cmShortUrl }}</p>', mast)

    def test_see_all_is_for_the_screen(self):
        for n, total in (("(items | length) - PER", "items | length"), ("(ann | length) - PER", "ann | length")):
            more = '{{ "community.digest.and_more" | t(lang, { n: %s }) }}' % n
            screen = '<span class="print:hidden">%s — {{ "community.digest.see_all" | t(lang, { n: %s }) }}</span>' % (more, total)
            paper = '<span class="hidden print:inline">%s</span>' % more
            self.assertIn(screen + paper + "</a>", self.page)
        # (the writers' "+ N more" has no "See all" of its own: one text on screen and paper)
        self.assertIn('{{ "community.digest.and_more" | t(lang, { n: (list | length) - PER }) }}</a>', self.page)

    def test_the_pointer_rows_print_their_address(self):
        # (paperAddr: broken only after a "/" — tests/test_r47_digest.py)
        self.assertIn('<span class="cm-dg-addr hidden print:inline">{{ paperAddr(md.toolkit.path | lurl(lang) | siteUrl(site) | cmShortUrl) }}</span>', self.page)
        self.assertIn("""<span class="cm-dg-addr hidden print:inline">{{ paperAddr('/shop/' | lurl(lang) | siteUrl(site) | cmShortUrl) }}</span>""", self.page)

    def test_an_issues_head_and_highlights_where_digest_paper_looks(self):
        # community.js digestPaper: an issue's head is the li's div.flex, its highlights the li's own ul's rows
        issue = self.page[self.page.index('{% for iss in issues %}'):self.page.index('{% endfor %}', self.page.index('{% for a in iss.highlights %}') + 40)]
        head = issue[issue.index('<li class="cm-avoid-break py-4">'):]
        self.assertRegex(head, r'^<li class="cm-avoid-break py-4">\s*\{#-[^#]*-#\}\s*<div class="flex items-start gap-4">')
        self.assertRegex(issue, r'\{% if iss.highlights \| length %\}\s*<ul class="mt-3 space-y-1" role="list">\s*\{% for a in iss.highlights %\}')
        self.assertNotIn("cm-dg-pkeep", self.page)
        self.assertNotIn("is-bi", self.page)


def js_function(js: str, name: str) -> str:
    fn = js[js.index("function %s() {" % name):]
    return fn[:fn.index("\n  }\n")]


class Paper(unittest.TestCase):
    js = read("src", "assets", "js", "community.js")

    def test_each_run_copied_when_printing_starts(self):
        fn = js_function(self.js, "digestPaper")
        self.assertIn('window.addEventListener("beforeprint", build);', fn)
        self.assertIn('window.addEventListener("afterprint", clear);', fn)
        # a box per run, Alpine kept out, the parts marked (and unmarked by clear)
        self.assertIn('b.className = "cm-dg-pk";', fn)
        self.assertIn('b.setAttribute("x-ignore", "");', fn)
        for cls in ("cm-dg-orig", "cm-dg-cont", "cm-dg-flow", "cm-dg-top", "cm-dg-pk-tail"):
            self.assertIn('"%s"' % cls, fn)
        self.assertIn("marked.forEach(function (m) { m[0].classList.remove(m[1]); });", fn)
        # no id in a copy; a picture is a new img that gets its address once in the page (never cloneNode on an img)
        self.assertIn('c.removeAttribute("id");', fn)
        self.assertIn('var img = document.createElement("img");', fn)
        self.assertIn('if (a.name !== "src" && a.name !== "id") img.setAttribute(a.name, a.value);', fn)
        self.assertLess(fn.index("into.appendChild(c);"), fn.index('i.setAttribute("src", i.getAttribute("data-dg-src"));'))
        # the stand-ins after a copy whose part had something after it (Tailwind's :not(:last-child) rules)
        self.assertIn("if (!part.nextElementSibling) return;", fn)
        enhance = self.js[self.js.index("function enhance() {"):]
        self.assertIn("digestPaper();", enhance[:200])
        self.assertNotRegex(fn, r"=>|\blet\b|\bconst\b|\?\.|\?\?|innerHTML")


class Pictures(unittest.TestCase):
    js = read("src", "assets", "js", "community.js")

    def test_the_lazy_pictures_are_fetched_before_printing(self):
        fn = js_function(self.js, "digestImages")
        self.assertIn("""document.querySelectorAll(".cm-digest img[loading='lazy']")""", fn)
        # a second after the load — not while Data saver hides them (its hidden pictures stay unfetched: areas/pwa.css)
        self.assertIn('window.addEventListener("load", soon)', fn)
        self.assertIn("setTimeout(warm, 1000);", fn)
        self.assertIn("""if (document.documentElement.matches("[data-saver='on']:not(.pwa-imgs)")) return;""", fn)
        # each on its own, with the page's referrer policy; the page's own switched to eager only once it came back
        self.assertIn("var copy = new Image(), policy = img.getAttribute(\"referrerpolicy\");", fn)
        self.assertIn('if (policy) copy.setAttribute("referrerpolicy", policy);', fn)
        self.assertIn('copy.onload = copy.onerror = function () { if (img.getAttribute("loading") === "lazy") img.setAttribute("loading", "eager"); };', fn)
        self.assertLess(fn.index("copy.onload"), fn.index("copy.src = img.src;"))
        # never on beforeprint: Chrome's print waits for lazy pictures, not for one switched to eager then
        self.assertNotIn("beforeprint", fn)
        enhance = self.js[self.js.index("function enhance() {"):]
        self.assertIn("digestImages();", enhance[:200])
        # plain ES5-ish script (src/assets/js): no arrow functions, let / const, ?. or ??
        self.assertNotRegex(fn, r"=>|\blet\b|\bconst\b|\?\.|\?\?")


@unittest.skipUnless(node_path(), "Node.js is needed for the build")
class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = cached_build({"PATH_PREFIX": PREFIX, "I18N_STRICT": "1", "ONLY": None})
        if r.returncode != 0:
            raise AssertionError(f"the build failed:\n{r.stderr[-3000:]}")
        cls.pages = {lang: BeautifulSoup((r.site / (("es/" if lang == "es" else "") + "digest/index.html")).read_text(encoding="utf-8"), "lxml")
                     for lang in ("en", "es")}

    def test_the_masthead_says_the_sites_address(self):
        for lang, soup in self.pages.items():
            with self.subTest(lang=lang):
                art = soup.select_one("article.cm-digest")
                site = art.select_one("header.cm-digest-mast .cm-dg-site")
                self.assertIsNotNone(site)
                foot = art.select_one("footer").get_text(" ", strip=True)
                address = site.get_text(strip=True)
                self.assertRegex(address, r"^[\w.-]+\.[a-z]{2,}/")                   # an address, no https://
                self.assertIn(address, foot.replace(" ", ""))                         # the footer's, under the QR code
                self.assertTrue(address.endswith("/es/") == (lang == "es"), address)

    def test_the_pointer_rows_addresses_are_their_links(self):
        for lang, soup in self.pages.items():
            with self.subTest(lang=lang):
                lines = soup.select("article.cm-digest .cm-dg-line")
                self.assertTrue(lines)
                host = soup.select_one("article.cm-digest .cm-dg-site").get_text(strip=True).split("/")[0]
                for line in lines:
                    link, addr = line.select_one("a.link"), line.select_one(".cm-dg-addr")
                    self.assertIsNotNone(addr, line.get_text(" ", strip=True)[:80])
                    path, text = link["href"].split("#")[0], addr.get_text(strip=True)
                    self.assertTrue(path.startswith(PREFIX), path)
                    # the site's address (the masthead's host, site.url's path) and the link's page under it
                    self.assertTrue(text.startswith(host + "/") and text.endswith("/" + path[len(PREFIX):]), (text, path))
                    self.assertNotIn("http", text)

    def test_every_more_line_has_a_screen_and_a_paper_text(self):
        for lang, soup in self.pages.items():
            with self.subTest(lang=lang):
                for p in soup.select("article.cm-digest .cm-digest-group > ul + p"):
                    if "cm-no-print" in (p.get("class") or []):
                        continue
                    a = p.select_one("a")
                    screen, paper = a.select_one("span.print\\:hidden"), a.select_one("span.print\\:inline")
                    if screen is None:              # the writers' "+ N more": one text
                        self.assertIsNone(paper)
                        self.assertRegex(a.get_text(strip=True), r"^\+ \d+ ")
                        continue
                    self.assertIn("hidden", paper["class"])
                    self.assertTrue(screen.get_text().startswith(paper.get_text() + " — "), (screen.get_text(), paper.get_text()))


if __name__ == "__main__":
    unittest.main()
