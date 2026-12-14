"""The home page's filters (eleventy/filters/home.js), run with Node.js like the pages run them.

  * Write  — the themes behind "I want to write my story" (homeThemes: its first dated one is the button's "Next
             deadline"): half Grapevine, half La Viña, so both magazines are always invited. La Viña's dated themes
             (its yearly themes document) count as La Viña's half — they never take Grapevine's places; a magazine
             with too few fills from the other; the dated themes soonest first.

  (The line under Published writers — homeArchive — went with that section in November 2026: the archive's numbers
  are on /published/, tests/test_published_archive.py.)

  * Cover   — From the magazines (homeLatestIssue): a column's cover is the issue's portrait front cover only, never
             its wide hero banner (`image`).
  * Padded  — (review N1-5) a new issue with fewer than 2 stories yet keeps its name, theme, cover and link, and the
             earlier issues' stories that fill its rows each say which issue they are from (`from`; on the built
             Home page "From the November–December 2026 issue" / "De la edición de noviembre–diciembre de 2026").

The checks are skipped without Node.js or the site's npm packages (tests/nodejs.py).

    python -m unittest tests.test_home -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

NOW = "2026-10-05T17:00:00Z"        # Monday, October 5, 2026, noon in Texas

SCRIPT = r"""
// "now" fixed for the filter (its Central-time day and its weekly rotation)
const fixed = Date.parse(input.now);
Date.now = () => fixed;
out(Object.fromEntries(Object.entries(input.cases).map(([k, items]) => [k, filters.homeThemes(items, 4).map((t) => t.id)])));
"""


def topic(iid: str, title: str, pub: str, deadline: str | None = None, **kw) -> dict:
    """An editorial topic as scripts/sync/editorial.py writes it (data/site/editorial.json)."""
    extra = {"publication": pub, "evergreen": deadline is None and pub == "lv" and not kw.get("issue_key")}
    if deadline:
        extra["deadline"] = deadline
    extra.update(kw)
    return {"id": iid, "kind": "topic", "status": "ok", "title": title, "lang": "es" if pub == "lv" else "en",
            "source": "lavina" if pub == "lv" else "grapevine", "extra": extra}


GV = [topic("ed:gv:2027-06", "Emotional Sobriety", "gv", "2026-11-01", issue_key="2027-06"),
      topic("ed:gv:2027-07", "Annual Prison Issue", "gv", "2026-12-01", issue_key="2027-07"),
      topic("ed:gv:2027-08", "Fun in Sobriety", "gv", "2027-01-01", issue_key="2027-08"),
      topic("ed:gv:2027-04", "Too Late", "gv", "2026-09-01", issue_key="2027-04")]          # its deadline is over
LV_DATED = [topic("ed:lv:2027-05:recaidas", "Recaídas", "lv", "2026-10-17", issue_key="2027-05"),
            topic("ed:lv:2027-07:prisiones", "Prisiones", "lv", "2026-12-15", issue_key="2027-07")]
LV_TOPICS = [topic("ed:lv:any:miedo", "Cómo trato con el miedo hoy", "lv"), topic("ed:lv:any:rezo", "Como rezo", "lv"),
             topic("ed:lv:any:fiesta", "Tiempos de fiesta en sobriedad", "lv")]
GONE = dict(topic("ed:gv:gone", "Removed theme", "gv", "2026-10-20", issue_key="2027-05"), status="gone")


class Write(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {
            "all": GV + LV_DATED + LV_TOPICS + [GONE],
            "no_lv_dated": GV + LV_TOPICS,
            "one_gv": GV[:1] + LV_DATED + LV_TOPICS,
            "no_gv": LV_DATED + LV_TOPICS,
            "no_lv": GV,
            "lv_dated_only": GV + LV_DATED,
        }

    def setUp(self):
        if not getattr(Write, "_r", None):           # node once for the class (it is slow to start)
            Write._r = run_js(self, SCRIPT, data={"now": NOW, "cases": self.cases})
        self.r = Write._r

    def pubs(self, ids: list[str]) -> list[str]:
        return [i.split(":")[1] for i in ids]

    def test_la_vinas_deadline_is_la_vinas_half(self):
        # La Viña's soonest deadline (Oct 17) comes before Grapevine's, but takes La Viña's place, not Grapevine's:
        # Grapevine's next two deadlines, La Viña's next one and one of its open topics — the dated ones soonest first
        ids = self.r["all"]
        self.assertEqual(ids[:3], ["ed:lv:2027-05:recaidas", "ed:gv:2027-06", "ed:gv:2027-07"])
        self.assertIn(ids[3], [t["id"] for t in LV_TOPICS])
        self.assertEqual(sorted(self.pubs(ids)), ["gv", "gv", "lv", "lv"])
        self.assertNotIn("ed:gv:2027-04", ids)                                   # over
        self.assertNotIn("ed:gv:gone", ids)                                      # removed

    def test_without_la_vina_deadlines_as_before(self):
        ids = self.r["no_lv_dated"]
        self.assertEqual(ids[:2], ["ed:gv:2027-06", "ed:gv:2027-07"])
        self.assertTrue(set(ids[2:]) <= {t["id"] for t in LV_TOPICS})
        self.assertEqual(len(ids), 4)

    def test_a_magazine_with_too_few_fills_from_the_other(self):
        one = self.r["one_gv"]                                                    # one Grapevine deadline: La Viña gives 3
        self.assertEqual(sorted(self.pubs(one)), ["gv", "lv", "lv", "lv"])
        self.assertEqual(one[:2], ["ed:lv:2027-05:recaidas", "ed:gv:2027-06"])
        self.assertEqual(self.pubs(self.r["no_gv"]), ["lv"] * 4)                  # its next deadline + its open topics
        self.assertEqual(self.r["no_gv"][0], "ed:lv:2027-05:recaidas")
        self.assertEqual(self.r["no_lv"], ["ed:gv:2027-06", "ed:gv:2027-07", "ed:gv:2027-08"])
        # no open topics: La Viña's half is its next two deadlines
        self.assertEqual(self.r["lv_dated_only"], ["ed:lv:2027-05:recaidas", "ed:gv:2027-06", "ed:gv:2027-07", "ed:lv:2027-07:prisiones"])


COVER_JS = r"""
const pick = (issues) => { const r = filters.homeLatestIssue(input.items, "lv", 5, issues, "en"); return { key: r.key, cover: r.cover }; };
out({ banner_only: pick(input.banner_only), with_cover: pick(input.with_cover) });
"""
HERO = "https://www.aalavina.org/sites/default/files/styles/issue_feature_image/public/2026-10/Hero-LV-NovDic-2026.jpg"


class Cover(unittest.TestCase):
    """From the magazines: the column's cover is the portrait front cover the sync keeps (articles.json issues[].cover)
    — never the issue's `image`, the hub's wide hero banner (it showed, cropped, as La Viña's "cover" for
    November–December 2026 until the cover was found)."""

    def test_the_hero_banner_is_never_the_cover(self):
        meta = {"id": "lv:2026-11", "publication": "lv", "key": "2026-11", "label": "Noviembre / Diciembre 2026",
                "theme": "La alegría de vivir", "url": "https://www.aalavina.org/edicion-de-revista/noviembre-diciembre-2026",
                "image": HERO, "cover": None}
        story_ = {"id": "lv:2026-11:primeras-fiestas", "kind": "article", "status": "ok", "category": "lv", "source": "lavina",
                  "url": "https://www.aalavina.org/revista/noviembre-diciembre-2026/primeras-fiestas", "title": "Primeras fiestas",
                  "lang": "es", "date": "2026-10-16", "extra": {"publication": "lv", "issue_key": "2026-11"}}
        r = run_js(self, COVER_JS, data={"items": [story_], "banner_only": [meta],
                                         "with_cover": [dict(meta, cover="/assets/cache/articles/f516ec1fbfd667f4.webp")]})
        self.assertEqual(r["banner_only"], {"key": "2026-11", "cover": ""})     # the drawn grapes, not a cropped banner
        self.assertEqual(r["with_cover"]["cover"], "/assets/cache/articles/f516ec1fbfd667f4.webp")


def lv_story(key: str, slug: str, label: str = "", n: int = 1) -> dict:
    """A La Viña story of issue `key` ("2026-11"), its issue named `label` as the data names it."""
    extra = {"publication": "lv", "issue_key": key, "section": "Historias"}
    if label:
        extra["issue_label"] = label
    return {"id": f"lv:{key}:{slug}", "kind": "article", "status": "ok", "category": "lv", "source": "lavina",
            "url": f"https://www.aalavina.org/revista/{key}/{slug}", "title": slug.replace("-", " ").capitalize(),
            "lang": "es", "date": f"{key}-{n:02d}", "extra": extra}


NEW_ISSUE = {"id": "lv:2027-01", "publication": "lv", "key": "2027-01", "label": "Enero / Febrero 2027", "theme": "Tema nuevo",
             "url": "https://www.aalavina.org/edicion-de-revista/enero-febrero-2027", "cover": "/assets/cache/articles/aaaaaaaaaaaaaaaa.webp"}
OLD_ISSUE = {"id": "lv:2026-11", "publication": "lv", "key": "2026-11", "label": "Noviembre / Diciembre 2026", "theme": "La alegría de vivir",
             "url": "https://www.aalavina.org/edicion-de-revista/noviembre-diciembre-2026"}
OLD_STORIES = [lv_story("2026-11", s, "Noviembre / Diciembre 2026", i + 1) for i, s in enumerate(["uno", "dos", "tres", "cuatro", "cinco", "seis"])]
# (one of the earlier issue with no label of its own: its issue record names it)
OLD_STORIES[0]["extra"].pop("issue_label")

PADDED_JS = r"""
const col = (items, issues, lang) => {
  const r = filters.homeLatestIssue(items, "lv", 3, issues, lang);
  return { key: r.key, label: r.label, topic: r.topic, url: r.url, cover: r.cover, total: r.total, items: r.items.map((a) => a.id), from: r.from };
};
out({
  none: ["en", "es"].map((l) => col(input.old, [input.newIssue, input.oldIssue], l)),
  one: col([input.one, ...input.old], [input.newIssue, input.oldIssue], "en"),
  two: col([input.one, input.two, ...input.old], [input.newIssue, input.oldIssue], "en"),
  before: col(input.old, [input.oldIssue], "en"),
  orphan: col([input.one, input.orphan], [input.newIssue], "en"),
  event: filters.homeLatestIssue(input.old, "lv", 0, [input.newIssue, input.oldIssue], "en").from,
  words: ["en", "es"].map((l) => filters.t("home.mag_from_issue", l, { label: filters.homeIssueLabel("Noviembre / Diciembre 2026", l) })),
});
"""


class PaddedIssue(unittest.TestCase):
    """(review N1-5) A new issue whose record syncs before its stories: Home's column keeps the new issue's name, theme,
    cover and link, pads its few rows with the newest stories of earlier issues — and those rows say which issue they
    are from, so they never pass for the new issue's."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if PaddedIssue.r is None:
            PaddedIssue.r = run_js(self, PADDED_JS, data={
                "old": OLD_STORIES, "newIssue": NEW_ISSUE, "oldIssue": OLD_ISSUE,
                "one": lv_story("2027-01", "nuevo-uno"), "two": lv_story("2027-01", "nuevo-dos", n=2),
                "orphan": dict(lv_story("2026-05", "sin-nombre"), extra={"publication": "lv", "issue_key": "2026-05"})})
        self.r = PaddedIssue.r

    def test_no_story_of_the_new_issue_yet(self):
        for col in self.r["none"]:
            self.assertEqual((col["key"], col["label"], col["topic"], col["total"]), ("2027-01", "Enero / Febrero 2027", "Tema nuevo", 0))
            self.assertEqual(col["url"], NEW_ISSUE["url"])
            self.assertEqual(len(col["items"]), 3)
            self.assertTrue(all(i.startswith("lv:2026-11:") for i in col["items"]))
            self.assertEqual(col["from"], [{"label": "Noviembre / Diciembre 2026"}] * 3, "each padded row names its issue")

    def test_one_story_of_the_new_issue(self):
        one = self.r["one"]
        self.assertEqual(one["items"][0], "lv:2027-01:nuevo-uno")
        self.assertEqual(one["from"][0], None, "the new issue's own story")
        self.assertEqual(one["from"][1:], [{"label": "Noviembre / Diciembre 2026"}] * 2)

    def test_an_issue_with_its_stories_is_not_padded(self):
        self.assertEqual(self.r["two"]["items"], ["lv:2027-01:nuevo-uno", "lv:2027-01:nuevo-dos"])
        self.assertEqual(self.r["two"]["from"], [None, None])
        before = self.r["before"]
        self.assertEqual((before["key"], before["total"], before["from"]), ("2026-11", 6, [None, None, None]))
        self.assertEqual(self.r["event"], [], "an event's page asks for no stories (n = 0): nothing padded")

    def test_an_earlier_story_without_a_name(self):
        self.assertEqual(self.r["orphan"]["from"], [None, {"label": ""}], "the column says \"From an earlier issue\"")

    def test_the_words(self):
        self.assertEqual(self.r["words"], ["From the November–December 2026 issue", "De la edición de noviembre–diciembre de 2026"])


# Home alone (its ONLY switch), with these magazine stories and issue records (articles.json's)
HOME_JS = r"""
process.env.ONLY = "index.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-home-padded-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(c) {
      c.addGlobalData("eleventyComputed", { db: (data) => ({ ...data.db, articles: { ...(data.db.articles || {}), items: input.items, issues: input.issues } }) });
    },
  });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => p.url === "/" || p.url === "/es/").map((p) => [p.url, p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class PaddedIssueOnHome(unittest.TestCase):
    def test_the_padded_rows_say_their_issue(self):
        r = run_js(self, HOME_JS, data={"items": OLD_STORIES, "issues": [NEW_ISSUE, OLD_ISSUE]}, timeout=600,
                   env={"STRICT_BUILD": "", "ONLY": ""})
        for url, chip, row in (("/", "January–February 2027 issue", "From the November–December 2026 issue"),
                               ("/es/", "Edición de enero–febrero de 2027", "De la edición de noviembre–diciembre de 2026")):
            with self.subTest(url=url):
                page = r[url]
                i = page.index('aria-labelledby="mag-lv-title"')
                col = page[i:page.index("</article>", i)]
                self.assertIn(chip, col)
                self.assertIn("Tema nuevo", col)
                self.assertEqual(col.count(row), 3, "each of the three rows")
                self.assertIn(f'href="{NEW_ISSUE["url"]}"', col, "the new issue's link, as its name above")


if __name__ == "__main__":
    unittest.main()
