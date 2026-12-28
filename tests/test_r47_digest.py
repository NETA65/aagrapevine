"""Round 47 (December 2026): the monthly digest on paper as a two-column newspaper. The owner: "the print of digest still
leaves so much space on the right side, can you make it like newspaper; 2 columns dynamically so it adjusts
automatically each month when it gets updated."

Round 46 printed the sections in one column: printed by Chrome on Letter, only 6–26 % of a page's characters were in
its right half, and November 2026 took 4 pages (5 in "Both languages"). Now the masthead and the intro go across the top
of page 1, the sections flow in two CSS columns — down the first, then the second, then the next page; the last page's
two level —, and after them, in the same columns, the pointer rows, the QR code and the notice, the very last: 3 pages
(4), the busy October 2026 3 (4) instead of 5 (6), the quiet April 2026 one page instead of two. Nothing is set per
month. (The closing parts went across the page under the columns at first; there they took a sheet of their own in
most editions — the round-47 integration measured it: in the columns, nine months' Letter prints 65 sheets → 57.)

    Columns    community.css "Digest print": the edition (the article) two columns of blocks (columns: 2, a gap, a thin
               rule, column-fill: balance), its body no box of its own (display: contents, over access.css's one flex
               column at 130 %+ text); the masthead, the intro and a quiet month's note across the page (column-span:
               all), the pointer rows, the foot and the notice never — they are the columns' last pieces — but at 130 %
               text with relaxed spacing together (there they grew most of a page tall in a column); the intro's
               space under it, never the first section's above it (the two columns' first lines level); ONE column at
               150 % text, over the two (130 % and relaxed spacing keep them); nothing inside the columns "position:
               relative" on paper and no stretched link's box (Chrome balances the last page only without an
               absolutely placed box held inside the columns); the room between two pointer rows the first one's
               bottom margin (at a page's top Chrome dropped the second one's top margin: the outlines touched — the
               round-47 review); the screen's columns (from 1280px) as they were, "screen" only.
    Fit        the type and the pictures for a column about 3.5in wide: the rows' type, the date box, a cover, a
               writer's photo; words and addresses that wrap inside the column (the pointer rows' addresses on a line
               of their own, broken only after a "/": digest.njk paperAddr); the writers' sub-heading one line of
               words. All in rem (the reader's text size counts): no pt or px font size.
    Template   digest.njk: the intro the body's first child, the pointer rows its last, the sections in between; the
               footer after the body, the notice its last child (on paper one box kept whole, the edition's last
               piece); the header comment (and the browser checks it names).
    Script     community.js: digestPaper's comment says it keeps a title with its first row in a column too; its
               copies draw each icon from the sprite's symbol, not a <use> (Firefox printed those blank: the
               round-47 review), in plain ES5.
    Docs       how-to/email-and-alerts.md and how-to/pages-and-code.md say two columns, none says "one-column newsletter".
    Built      the built /digest/ and /es/digest/ — the day's edition, and a busy and a quiet month (MONTHLY_NOW: a
               build of the digest alone): the structure the paper's columns need, whatever the month holds.

Chrome prints it in tests/browser/test_r47_digest.py (both halves of each full page carry text, the spans at the top,
the closing parts in the columns after the sections and the notice last, the last page level, the keep rules in each
column). Code only, but Docs (the guides: CONTENT_TESTS in
scripts/ops/gate_tests.py) and Built (the day's data, judged only for what any month must have).

    python -m unittest tests.test_r47_digest -v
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


def comment_before(css: str, marker: str) -> str:
    """The comment that ends right before `marker` (community.css's "Digest print" header)."""
    end = css.index(marker)
    return css[css.rindex("/*", 0, end):end]


def specificity(selector: str) -> tuple[int, int, int]:
    """A selector's specificity, enough for these rules: :where() counts nothing, :is() / :not() their argument's most
    specific selector (each argument here is one simple selector or a list of them), ids, classes / attributes /
    pseudo-classes, types."""
    s = selector
    total = [0, 0, 0]
    s = re.sub(r":where\((?:[^()]|\([^()]*\))*\)", "", s)
    def inner(m):
        best = max((specificity(part) for part in split_list(m.group(2))), default=(0, 0, 0))
        for i in range(3):
            total[i] += best[i]
        return ""
    while re.search(r":(is|not)\(", s):
        s = re.sub(r":(is|not)\(((?:[^()]|\([^()]*\))*)\)", inner, s, count=1)
    total[0] += len(re.findall(r"#[\w-]+", s))
    total[1] += len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+", s))
    total[2] += len(re.findall(r"(?:^|[\s>+~])([a-z][\w-]*)", s)) + len(re.findall(r"::[\w-]+", s))
    return tuple(total)


def split_list(sel: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in sel:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


class Columns(unittest.TestCase):
    css = read("src", "assets", "css", "areas", "community.css")
    acc = read("src", "assets", "css", "areas", "access.css")

    def test_two_newspaper_columns_on_paper(self):
        pr = print_block(self.css)
        art = re.search(r"\n  body\.cm-page-digest \.cm-digest \{([^}]*)\}", pr)
        self.assertIsNotNone(art, "the edition's rule on paper")
        decl = art.group(1)
        for want in ("columns: 2;", "column-fill: balance;", "column-rule: 1px solid var(--c-line);", "overflow-wrap: break-word;"):
            self.assertIn(want, decl)
        self.assertRegex(decl, r"column-gap: [\d.]+rem;")
        # the body gives its box up, so its parts are the columns' own (over access.css's one flex column at 130 %+ text
        # and relaxed spacing, which is not "screen" only)
        self.assertIn("body.cm-page-digest .cm-digest > .cm-dg-body { display: contents; }", pr)
        flex = ':root:where(.gv-prefs):is([data-text="130"], [data-text="150"], [data-spacing="relaxed"]) .cm-dg-body'
        self.assertIn(flex + " { display: flex; flex-direction: column; columns: auto; }", self.acc)
        self.assertGreater(specificity("body.cm-page-digest .cm-digest > .cm-dg-body"), specificity(flex))
        # what goes across the page: the masthead, the intro, a quiet month's note — never a section
        self.assertIn(".cm-page-digest .cm-digest > .cm-digest-mast, .cm-page-digest .cm-dg-body > :is(.cm-dg-intro, .empty-state) "
                      "{ column-span: all; }", pr)
        self.assertNotRegex(pr, r"cm-digest-group[^{]*\{[^}]*column-span")
        # the intro keeps the room under it (and above it, the body's top padding before); the first section has none
        # above it (else column 1 starts lower)
        self.assertIn(".cm-page-digest .cm-dg-body > .cm-dg-intro { margin: 0.75rem 0 1rem; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-body > .cm-dg-intro + * { margin-top: 0; }", pr)

    def test_the_closing_parts_in_the_columns(self):
        # the pointer rows, the foot (QR code, address) and the notice: the columns' last pieces, each whole, never across
        # the page (there they took a sheet of their own in most editions — the round-47 integration); the foot never
        # apart from the notice: one box, the notice inside the footer (free to part — or kept together only by
        # break-after: avoid, which Firefox ignores — it left the notice alone on a sheet)
        pr = print_block(self.css)
        # …but at 130 % text with relaxed spacing together: there the pointer rows and the foot go across the page under
        # the columns (in a column each grew most of a page tall — a sheet holding only the two rows, then one holding
        # only the foot — and the foot's address broke inside the site's name: the round-47 review), and only there
        both = ':root:where(.gv-prefs)[data-text="130"][data-spacing="relaxed"] body.cm-page-digest'
        across = f"  {both} .cm-dg-body > .cm-dg-line,\n  {both} .cm-digest > footer {{ column-span: all; }}"
        self.assertIn(across, pr)
        rest = pr.replace(across, "")
        for sel in ("cm-dg-line", "footer", "cm-dg-notice"):
            self.assertNotRegex(rest, r"(?m)^  [^{\n]*%s[^{\n]*\{[^}]*column-span" % sel, sel)
            self.assertNotRegex(rest, r"(?m)^  [^{\n]*%s[^{\n]*,\n[^{]*\{[^}]*column-span" % sel, sel)
        self.assertIn(".cm-page-digest .cm-dg-line { padding:", pr)
        self.assertIn(".cm-page-digest .cm-digest-group li, .cm-page-digest .cm-avoid-break { break-inside: avoid; }", pr)
        # (a grid on paper: the code and its words, the notice a row under them — the screen's flex row gave the notice a
        # share of the row at 130 %+ text, main.css)
        self.assertIn(".cm-page-digest .cm-digest > footer { display: grid; grid-template-columns: auto minmax(0, 1fr); "
                      "column-gap: 1rem; row-gap: 0; margin-top: 1.25rem; padding: 0.5rem 0 0; background: none; "
                      "break-inside: avoid; }", pr)
        self.assertIn(".cm-page-digest .cm-digest > footer > .cm-dg-notice { grid-column: 1 / -1; }", pr)
        self.assertRegex(pr, r"\.cm-page-digest \.cm-dg-notice \{[^}]*break-inside: avoid; \}")
        head = comment_before(self.css, "@page cm-digest {")
        self.assertIn("in the same columns, the closing parts", head)
        self.assertNotIn("under them, across the page, the pointer rows", head)

    def test_the_pointer_rows_space_is_the_firsts(self):
        # the room between two pointer rows is the first one's bottom margin, never the second one's top margin: at a
        # page's top Chrome dropped that top margin and the two outlines touched (the round-47 review)
        pr = print_block(self.css)
        self.assertIn(".cm-page-digest .cm-dg-body > .cm-dg-line + .cm-dg-line { margin-top: 0; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-body > .cm-dg-line:has(+ .cm-dg-line) { margin-bottom: 0.5rem; }", pr)
        self.assertNotRegex(pr, r"\.cm-dg-line \+ \.cm-dg-line \{[^}]*margin-top: (?!0;)")
        # (over the shared rule that pulls the second row up in the screen's flex column, and the sections' space)
        self.assertIn(".cm-dg-body .cm-dg-line + .cm-dg-line { margin-top: -1.5rem; }", self.css)
        self.assertGreater(specificity(".cm-page-digest .cm-dg-body > .cm-dg-line + .cm-dg-line"),
                           specificity(".cm-dg-body .cm-dg-line + .cm-dg-line"))
        self.assertGreater(specificity(".cm-page-digest .cm-dg-body > .cm-dg-line + .cm-dg-line"),
                           specificity(".cm-page-digest .cm-dg-body > * + *"))

    def test_one_column_at_150(self):
        pr = print_block(self.css)
        one = ':root:where(.gv-prefs)[data-text="150"] body.cm-page-digest .cm-digest'
        self.assertIn(one + " { columns: auto; column-rule: none; }", pr)
        self.assertGreater(specificity(one), specificity("body.cm-page-digest .cm-digest"))
        # 115 and 130 % text and relaxed spacing keep the two: no other rule of the paper sets the columns
        self.assertEqual(len(re.findall(r"\.cm-digest \{[^}]*columns:", pr)), 2)
        self.assertEqual(len(re.findall(r"\.cm-dg-body \{[^}]*columns:", pr)), 0)
        self.assertNotRegex(pr, r'data-spacing="relaxed"\][^{]*\.cm-digest \{')

    def test_the_last_page_can_balance(self):
        pr = print_block(self.css)
        # nothing inside the columns holds an absolutely placed box (Chrome then filled the first column of the last page
        # and left the second half empty); the screen readers' words stay absolutely placed and unseen
        self.assertIn(".cm-page-digest .cm-dg-body :not(.sr-only) { position: static; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-body a::after { content: none; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-body .cm-thumb > img { display: block; }", pr)
        self.assertGreater(specificity(".cm-page-digest .cm-dg-body :not(.sr-only)"), specificity(".cm-thumb img"))

    def test_the_screens_columns_are_unchanged(self):
        # the screen's two columns from 1280px, as round 46 left them, and "screen" only
        screen = self.css[self.css.index("@media screen and (width >= 80rem) {\n  .cm-dg-body {"):]
        screen = screen[:screen.index("\n}\n")]
        self.assertIn(".cm-dg-body { display: block; columns: 2; column-gap: 2.5rem; }", screen)
        self.assertIn(".cm-dg-intro { column-span: all; max-width: 72ch; }", screen)
        self.assertIn(".cm-dg-body > :is(.cm-dg-line, .empty-state) { column-span: all; }", screen)
        self.assertNotIn("column-rule", screen)
        # every column rule and "position: static" of the digest is the paper's
        outside = self.css.replace(print_block(self.css), "")
        self.assertNotIn("column-rule", outside)
        self.assertNotIn(".cm-dg-body :not(.sr-only)", outside)
        self.assertEqual(self.css.count("columns: 2;"), 2, "the screen's and the paper's")

    def test_the_comments_say_two_columns(self):
        head = comment_before(self.css, "@page cm-digest {")
        self.assertIn("TWO newspaper columns", head)
        self.assertIn("only the last fragment is balanced", head)
        self.assertIn("ONE column", head)
        self.assertNotIn("the sections in one column", head)
        self.assertNotIn("two newspaper columns read well in Chrome but break badly", head)
        # the evidence for the rules ("avoid" in columns): what each browser keeps
        self.assertIn("break-inside: avoid: Safari 10+, Firefox 65+", head)
        access = self.acc[self.acc.index("/* Monthly digest: the newsletter reads as ONE column"):]
        self.assertIn('On paper community.css "Digest print" decides', access[:600])


class Fit(unittest.TestCase):
    css = read("src", "assets", "css", "areas", "community.css")

    def test_the_sizes_for_a_column(self):
        pr = print_block(self.css)
        rem = lambda pat: float(re.search(pat, pr).group(1))  # noqa: E731
        self.assertLessEqual(rem(r"\.cm-page-digest \.cm-digest-group li \{ font-size: ([\d.]+)rem; \}"), 0.875)
        self.assertLessEqual(rem(r"\.cm-page-digest :is\(\.cm-digest-group, \.cm-dg-pk\) > h3 \{[^}]*font-size: ([\d.]+)rem;"), 1.125)
        self.assertLessEqual(rem(r"\.cm-page-digest \.cm-datebox \{ width: ([\d.]+)rem;"), 2.75)          # (3rem on screen)
        self.assertLessEqual(rem(r"\.cm-page-digest \.cm-dg-issues img \{ width: ([\d.]+)rem; \}"), 2.5)
        self.assertLessEqual(rem(r"\.cm-page-digest \.cm-dg-writers \.cm-thumb \{ width: ([\d.]+)rem; \}"), 3.5)
        # the reader's text size counts: every font size in rem
        sizes = re.findall(r"font-size: ([^;]+);", pr)
        self.assertTrue(sizes and all(s.endswith("rem") for s in sizes), sizes)

    def test_long_words_and_addresses_wrap(self):
        pr = print_block(self.css)
        self.assertIn(".cm-page-digest .cm-dg-addr { display: block; color: var(--c-muted); overflow-wrap: anywhere; }", pr)
        # (a line of its own under the link's words, broken after a "/": in a column it broke inside "2026-12")
        page = read("src", "pages", "digest.njk")
        self.assertIn('{% macro paperAddr(u) %}{% for part in u.split("/") %}{% if part %}<span class="whitespace-nowrap">{{ part }}'
                      '</span>{% endif %}{% if not loop.last %}/<wbr>{% endif %}{% endfor %}{% endmacro %}', page)
        self.assertEqual(page.count('<span class="cm-dg-addr hidden print:inline">{{ paperAddr('), 2)
        self.assertIn(".cm-page-digest .cm-dg-writers h4.flex { display: block; }", pr)
        self.assertIn(".cm-page-digest .cm-dg-writers h4.flex > svg { display: inline-block;", pr)
        page = read("src", "pages", "digest.njk")
        self.assertIn('<h4 class="eyebrow mt-4 flex items-center gap-1.5">{% icon "map-pin", "size-3.5" %}', page)


class Template(unittest.TestCase):
    page = read("src", "pages", "digest.njk")

    def test_the_header_comment(self):
        head = self.page[:self.page.index("-#}")]
        self.assertIn("two-column newspaper on Letter or A4 (since round 47)", head)
        self.assertIn("one column at 150 % text", head)
        self.assertNotIn("one-column newsletter", head)
        # the checks it names: round 46's and the two columns'
        self.assertIn("tests/browser/test_r46_digest.py and test_r47_digest.py", head)

    def test_spans_first_and_last_in_the_body(self):
        body = self.page[self.page.index('<div class="cm-dg-body'):self.page.index("<footer")]
        self.assertLess(body.index('<div class="cm-dg-intro">'), body.index('class="cm-digest-group'))
        self.assertLess(body.rindex('class="cm-digest-group'), body.index('<section class="cm-dg-line'))
        # the footer after the body, the notice its last child: the edition's last piece, one box with the foot (in the
        # columns on paper)
        art = self.page[self.page.index('<article class="cm-digest'):self.page.index("</article>")]
        self.assertLess(art.index("<footer"), art.index('<p class="cm-dg-notice'))
        self.assertEqual(art[art.index('<p class="cm-dg-notice'):].split("</p>", 1)[1].strip(), "</footer>", "the footer's last child")


def js_function(js: str, name: str) -> str:
    fn = js[js.index("function %s() {" % name):]
    return fn[:fn.index("\n  }\n")]


class Script(unittest.TestCase):
    js = read("src", "assets", "js", "community.js")

    def test_digest_paper_keeps_runs_in_columns_too(self):
        start = self.js.index("/* Monthly digest on paper (two newspaper columns since round 47")
        comment = self.js[start:self.js.index("function digestPaper()", start)]
        self.assertIn("at the foot of a column or a page", comment)
        self.assertIn("turn the column or the page between two highlights", comment)
        # (unchanged: the copies are made when printing starts and taken away after)
        fn = js_function(self.js, "digestPaper")
        self.assertIn('window.addEventListener("beforeprint", build);', fn)
        self.assertIn('window.addEventListener("afterprint", clear);', fn)

    def test_digest_paper_draws_the_icons(self):
        # a copy's icon is the sprite symbol's shapes in a <g>, not a <use>: Firefox printed the copies' <use> icons blank
        # (the round-47 review) — only where the symbol's viewBox is its icon's, so the shapes sit where the <use> drew them
        fn = js_function(self.js, "digestPaper")
        self.assertIn('if (e.localName === "use") {', fn)
        self.assertIn('document.createElementNS("http://www.w3.org/2000/svg", "g")', fn)
        self.assertIn('vb === svg.getAttribute("viewBox")', fn)
        self.assertIn("Firefox prints a <use> made at beforeprint blank", fn)
        # plain ES5 there (the site's rule for browser JavaScript)
        for modern in ("=>", "?.", "??", "const ", "let "):
            self.assertNotIn(modern, fn, modern)


class Docs(unittest.TestCase):
    def test_the_guides_say_two_columns(self):
        mail = read("how-to", "email-and-alerts.md")
        self.assertIn("two-column newspaper", mail)
        self.assertIn("tests/browser/test_r47_digest.py", mail)
        code = read("how-to", "pages-and-code.md")
        self.assertIn("since round 47 the digest prints as a two-column newspaper", code)
        for f in ("how-to/email-and-alerts.md", "how-to/pages-and-code.md", "docs/OPERATIONS.md", "README.md"):
            self.assertNotIn("one-column newsletter", read(*f.split("/")), f)
        ops = read("docs", "OPERATIONS.md")
        self.assertIn("`test_r47_digest.py`", ops)


def build_month(now: str, out: Path) -> subprocess.CompletedProcess:
    """The digest alone (ONLY=digest), as of `now` (MONTHLY_NOW: the edition of the month before)."""
    env = {**os.environ, "PATH_PREFIX": PREFIX, "I18N_STRICT": "1", "ONLY": "digest", "MONTHLY_NOW": now, "NODE_NO_WARNINGS": "1"}
    return subprocess.run([node_path(), str(ROOT / "node_modules" / "@11ty" / "eleventy" / "cmd.cjs"), "--quiet", "--output", str(out)],
                          cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)


@unittest.skipUnless(node_path() and (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir(), "Node.js and npm ci are needed for the build")
class Built(unittest.TestCase):
    # the day's edition, a busy month (October 2026: 9 events, 11 files, 3 issues, 6 writers …) and a quiet one (April 2026)
    MONTHS = {"busy": "2026-11-01T15:05:00Z", "quiet": "2026-05-01T15:05:00Z"}

    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        r = cached_build({"PATH_PREFIX": PREFIX, "I18N_STRICT": "1", "ONLY": None})
        if r.returncode != 0:
            raise AssertionError(f"the build failed:\n{r.stderr[-3000:]}")
        cls.tmp = Path(tempfile.mkdtemp(prefix="r47-digest-"))
        sites = {"today": r.site}
        for name, now in cls.MONTHS.items():
            b = build_month(now, cls.tmp / name)
            if b.returncode != 0:
                raise AssertionError(f"the build of {name} failed:\n{b.stderr[-3000:]}")
            sites[name] = cls.tmp / name
        for name, site in sites.items():
            for lang in ("en", "es"):
                f = site / (("es/" if lang == "es" else "") + "digest/index.html")
                cls.pages[(name, lang)] = BeautifulSoup(f.read_text(encoding="utf-8"), "lxml")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, "tmp", ""), ignore_errors=True)

    def test_the_paper_columns_have_what_they_need(self):
        for (name, lang), soup in self.pages.items():
            with self.subTest(month=name, lang=lang):
                art = soup.select_one("article.cm-digest")
                body = art.select_one(":scope > .cm-dg-body")
                kids = [k for k in body.find_all(recursive=False)]
                classes = [k.get("class") or [] for k in kids]
                # across the top: the intro, the first child
                self.assertIn("cm-dg-intro", classes[0])
                # the sections, then the closing parts (on paper the columns' last pieces): the pointer rows (and a
                # quiet month's note, across the page) — never a section after them
                kinds = ["group" if "cm-digest-group" in c else "line" if "cm-dg-line" in c else "empty" if "empty-state" in c
                         else "other" for c in classes[1:]]
                self.assertNotIn("other", kinds, classes)
                self.assertIn("line", kinds)
                first_end = min(i for i, k in enumerate(kinds) if k != "group")
                self.assertTrue(all(k in ("line", "empty") for k in kinds[first_end:]), kinds)
                self.assertTrue("group" in kinds or "empty" in kinds, kinds)
                # the toolkit's pointer row first among them, with its address for the paper
                lines = body.select(":scope > section.cm-dg-line")
                self.assertEqual(lines[0].select_one("h3")["id"], "dg-toolkit")
                for line in lines:
                    self.assertIsNotNone(line.select_one(".cm-dg-addr"))
                # the foot after the body, the edition's last part, the notice its last child (on paper one box, the
                # columns' last piece)
                rest = [k for k in art.find_all(recursive=False)]
                names = [k.name for k in rest]
                self.assertEqual(names[-1], "footer", names)
                self.assertIn("cm-dg-notice", rest[-1].find_all(recursive=False)[-1].get("class") or [])
                # every section: a title (h3) with its rows in a list right after it (digestPaper's runs)
                for g in body.select(":scope > .cm-digest-group"):
                    self.assertEqual(g.find(recursive=False).name, "h3")
                    self.assertIsNotNone(g.select_one(":scope > ul > li"))

    def test_the_months_differ(self):
        # (the busy and the quiet month are other editions than the day's: the build's clock moved)
        titles = {name: self.pages[(name, "en")].select_one("#digest-title").get_text(" ", strip=True) for name in ("today", "busy", "quiet")}
        self.assertEqual(len(set(titles.values())), 3, titles)
        self.assertIn("October 2026", titles["busy"])
        self.assertIn("April 2026", titles["quiet"])


if __name__ == "__main__":
    unittest.main()
