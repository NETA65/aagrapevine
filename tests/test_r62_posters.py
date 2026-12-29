"""Round 62 · the monthly posters' pictures and deadlines, checked without a browser (tests/browser/test_r62_posters.py
looks at the painted posters):

  * Scenes     — each of the 12 designs has its own scene in the masthead, drawn in plain shapes: no ids (a page with two
                 posters would repeat them), no <use>, no gradients or files, hidden from screen readers; a sky and four
                 colours of its own in the stylesheet, whose words on each colour's chip and headings on the month's
                 paper reach 4.5:1.
  * Movement   — it ends by itself within 5 seconds, only on screens and without "reduce motion"; never in the copy the
                 fit measures, the PNG or the share picture (mp-still).
  * Deadlines  — the English poster of a month in which a La Viña theme closes says so, and never "No theme deadline
                 this month"; a due date stays in one piece ("Dec 15", "2 de febrero").
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402

DESIGNS = ("frost", "rose", "sprout", "rain", "bloom", "notebook", "sun", "shore", "chalk", "autumn", "harvest", "holiday")


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CSS = read("src", "assets", "css", "areas", "monthly.css")


def rgb(color: str) -> tuple[float, ...]:
    color = color.lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))


def contrast(a: str, b: str) -> float:
    def light(color):
        r, g, bl = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb(color))
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def palette(design: str) -> dict[str, str]:
    rule = re.search(r"\.mp-d-" + design + r" \{(.*?)\n?\}", CSS, re.S).group(1)
    return dict(re.findall(r"(--p-[\w-]+): ([^;]+);", rule))


class Scenes(unittest.TestCase):
    def setUp(self):
        self.art = run_js(self, """
const nunjucks = (await import("nunjucks")).default;
const env = new nunjucks.Environment(new nunjucks.FileSystemLoader("src/_includes"), { autoescape: true, trimBlocks: true, lstripBlocks: true });
const art = {};
for (const d of input) art[d] = ["headArt", "footArt"].map((m) => env.renderString(`{% import "macros/poster-art.njk" as art %}{{ art.${m}(d) }}`, { d }));
out(art);""", data=list(DESIGNS))

    def test_every_design_has_its_own_scene(self):
        self.assertEqual(set(re.findall(r'id: "(\w+)", layout:', read("eleventy", "filters", "monthly.js"))), set(DESIGNS))
        heads = [self.art[d][0] for d in DESIGNS]
        self.assertEqual(len(set(heads)), 12)
        for d in DESIGNS:
            head, foot = self.art[d]
            for svg in filter(str.strip, (head, foot)):
                with self.subTest(design=d):
                    self.assertRegex(svg, r'<svg class="mp-(scene|ground)" viewBox="0 0 \d+ \d+" [^>]*aria-hidden="true"')
                    self.assertGreater(len(re.findall(r'(?:fill|stroke)="#', svg)), 3, "a picture in colour")
                    self.assertNotRegex(svg, r"\bid=|<use|<image|url\(|Gradient|<text|&lt;|undefined|NaN")
        self.assertTrue(all(self.art[d][0].strip() for d in DESIGNS))

    def test_the_colours_of_every_design(self):
        for d in DESIGNS:
            p = palette(d)
            paper = p.get("--p-stub") or p.get("--p-card" if d in ("rain", "autumn") else "--p-bg")
            for n, own in (("", "#fff"), ("2", "#fff"), ("3", "#fff"), ("4", "#fff")):
                color, on = p[f"--p-accent{n}"], p.get(f"--p-on-accent{n}", own)
                with self.subTest(design=d, accent=n or "1"):
                    self.assertGreaterEqual(contrast(color, on), 4.5, "the chip's words")
                    self.assertGreaterEqual(contrast(color, paper), 4.5, "a heading on the paper")
            if d not in ("notebook", "chalk"):
                with self.subTest(design=d, sky=p["--p-sky"]):
                    dark = re.findall(r"#[0-9a-f]{6}", p["--p-sky"])[0]
                    self.assertGreaterEqual(contrast(dark, "#fff"), 4.5)
                    self.assertGreaterEqual(contrast(dark, p["--p-sky-accent"]), 4.5)


class Movement(unittest.TestCase):
    def test_short_and_only_where_it_may(self):
        start = CSS.index("@media screen and (prefers-reduced-motion: no-preference) {\n  [data-mp-poster][data-mp-fit]")
        block = CSS[start:CSS.index("\n}\n", start)]
        self.assertNotRegex(CSS[:start] + CSS[start + len(block):], r"animation-name: mp-|animation: [\d.]+s[^;]*mp-(?:fall|sway|rise|glow|drift)")
        self.assertNotRegex(block, r"[\s{]animation:")                          # (the build drops a shorthand without a name)
        self.assertEqual(len(set(re.findall(r"animation-name: (mp-\w+)", block))), len(re.findall(r"animation-duration:", block)))
        self.assertNotRegex(block, r"infinite|iteration-count")                 # once, not again and again
        for name in ("fall", "rise", "drift"):                                  # a see-through shape ends as it is drawn
            frames = re.search(r"@keyframes mp-" + name + r" \{(.+)\}\n", CSS).group(1)
            self.assertNotIn("opacity", frames[frames.rindex("to {"):], name)
        for seconds in re.findall(r"animation-duration: ([\d.]+)s", block):
            self.assertLess(float(seconds), 5)
        self.assertIn(".mp-measure .mp-poster *, .mp-still * { animation: none !important; }", CSS)

    def test_the_pictures_stand_still(self):
        js = read("src", "assets", "js", "monthly.js")
        render = js[js.index("function render()"):]
        self.assertLess(render.index('poster.classList.add("mp-still")'), render.index("h2i.toBlob"))
        share = read("scripts", "ops", "poster_share.py")
        self.assertIn('poster.classList.add("mp-still")', share)


class Deadlines(unittest.TestCase):
    """The story block, printed by the template itself (macros/monthly.njk story()) for made-up months."""

    def setUp(self):
        self.got = run_js(self, """
const nunjucks = (await import("nunjucks")).default, { dayNoBreak } = await imp("eleventy/filters/monthly.js");
const words = JSON.parse(fs.readFileSync("src/_i18n/monthly.json", "utf8"));
const env = new nunjucks.Environment(new nunjucks.FileSystemLoader("src/_includes"), { autoescape: true, trimBlocks: true, lstripBlocks: true });
env.addFilter("t", (k, l, v = {}) => { let s = (words[k] || {})[l] ?? k; for (const [a, b] of Object.entries(v)) s = s.replaceAll(`{${a}}`, b); return s; });
env.addFilter("dayNoBreak", dayNoBreak); env.addFilter("selectattr", (a) => a);
class Icon { constructor() { this.tags = ["icon"]; } parse(p, n) { const t = p.nextToken(); const a = p.parseSignature(null, true); p.advanceAfterBlockEnd(t.value); return new n.CallExtension(this, "run", a); } run() { return ""; } }
env.addExtension("icon", new Icon());
const gv = { theme: "Fun in Sobriety", hook: "", issueLabel: "May 2099", dueLabel: "Dec 1" };
const lv = { theme: "Prisiones", gloss: "Prisons", issueLabel: "July–August 2099", dueLabel: "Dec 15" };
const site = { links: { gv_email_editorial: "gv@example.org", lv_email_editorial: "lv@example.org" } };
const one = (deadlines, lvDeadlines) => env.renderString(`{% import "macros/monthly.njk" as mp with context %}{{ mp.story(m, "en", site) }}`,
  { site, m: { density: "roomy", deadlines, lvDeadlines, gvTopics: [], lvTopics: [] } });
out({ both: one([gv], [lv]), gv: one([gv], []), lv: one([], [lv]), none: one([], []),
  days: ["Dec 15", "Jan 1, 2027", "2 de febrero", "1 de enero de 2027"].map(dayNoBreak) });""")

    @staticmethod
    def words(html: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html).replace("\u00a0", " "))

    def test_la_vinas_deadline_is_on_the_english_poster(self):
        none = "No theme deadline this month"
        for months in ("both", "lv"):
            with self.subTest(months=months):
                text = self.words(self.got[months])
                for part in ("La Viña (in Spanish)", "Prisiones", "Prisons", "For July–August 2099 — stories due Dec 15", "Send it to lv@example.org"):
                    self.assertIn(part, text)
                self.assertNotIn(none, text)
                self.assertIn('<span lang="es">Prisiones</span>', self.got[months])
        self.assertIn("No Grapevine theme closes this month", self.words(self.got["lv"]))
        self.assertNotIn("No Grapevine theme closes", self.words(self.got["both"]))
        both = self.words(self.got["both"])                     # each magazine's address under its own deadlines
        self.assertLess(both.index("gv@example.org"), both.index("La Viña (in Spanish)"))
        self.assertIn(none, self.words(self.got["none"]))
        self.assertNotIn("La Viña (in Spanish)", self.words(self.got["gv"]))

    def test_a_due_date_stays_in_one_piece(self):
        self.assertEqual(self.got["days"], ["Dec\u00a015", "Jan\u00a01, 2027", "2\u00a0de\u00a0febrero", "1\u00a0de\u00a0enero de 2027"])
        self.assertIn("stories due Dec\u00a015", self.got["both"])


if __name__ == "__main__":
    unittest.main()
