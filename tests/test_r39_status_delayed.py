"""Round 39 (N4-1) · the Status page (/status/) never says "16/16 sources up to date" while its sources are delayed or
on hold — when the page is built, and in the browser of a visitor who opens an old copy (the updates stopped, or a
cached or offline one: tests/browser/test_r39_status_delayed.py).

  * Counts   — eleventy/filters/community.js statusView (the cmStatus filter): okCount counts only the sources whose
               last update was fine, recent (STATUS_STALE_DAYS) and not on hold; staleCount and heldCount the others,
               each once (a source both on hold and delayed is on hold).
  * Page     — src/pages/status.njk built with Eleventy from a status.json of the test's own (SITE_DATA), at a fixed
               moment: the hero's card has four states — "warn" (the clock, "2/4 sources delayed or on hold", the
               hero's line no longer "nothing to do unless something shows red") when none failed but some are
               delayed or on hold; "ok" only when every source is up to date; "alert" when one failed (as before) —
               and every row carries what the browser's check needs (its last good update, its state, the Delayed
               badge held for an OK row, the card's words for the warning), in both languages.

    python -m unittest tests.test_r39_status_delayed -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STRINGS = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))
NOW = "2026-12-08T18:00:00Z"


def src(key: str, updated: str, **kw) -> dict:
    """A status.json sources[] row as build_data.py writes it."""
    return {"source": key, "label": key.title(), "ok": kw.pop("ok", True), "updated": updated, "attempted": updated,
            "count": kw.pop("count", 12), "new_7d": 0, **kw}


FRESH = "2026-12-08T10:00:00Z"
CASES = {
    # two up to date, one with no good update for 5 days (delayed), one on hold
    "mixed": [src("drive", FRESH), src("articles", "2026-12-03T10:00:00Z"),
              src("youtube", FRESH, held={"kept": 3, "since": "2026-12-07T10:00:00Z"}), src("pdfs", FRESH)],
    "fresh": [src("drive", FRESH), src("articles", FRESH), src("youtube", FRESH), src("pdfs", FRESH)],
    "failed": [src("drive", FRESH), src("articles", "2026-12-03T10:00:00Z"),
               src("youtube", "2026-12-06T10:00:00Z", ok=False, error="HTTP 500"), src("pdfs", FRESH)],
}

COUNTS_JS = r"""
const C = await imp("eleventy/filters/community.js");
out(Object.fromEntries(Object.entries(input.cases).map(([k, sources]) => {
  const v = C.statusView({ generated: input.now, sources }, Date.parse(input.now));
  return [k, { ok: v.okCount, failed: v.failedCount, stale: v.staleCount, held: v.heldCount, days: v.staleDays,
               rows: v.sources.map((s) => [s.source, s.state, s.stale, !!s.held]) }];
})));
"""

# (one Node.js run per case: the site's data folder, SITE_DATA, is read once per run)
PAGE_JS = r"""
process.env.ONLY = "status";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const res = {};
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r39-status-"));
try {
  const pages = await new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" }).toJSON();
  for (const p of pages) if (/\/status\/$/.test(p.url || "")) res[p.url.startsWith("/es/") ? "es" : "en"] = p.content;
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
out(res);
"""


def words(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el else ""


class Counts(unittest.TestCase):
    def test_up_to_date_means_recent_and_not_on_hold(self):
        r = run_js(self, COUNTS_JS, data={"cases": CASES, "now": NOW})
        self.assertEqual({k: (v["ok"], v["failed"], v["stale"], v["held"]) for k, v in r.items()},
                         {"mixed": (2, 0, 1, 1), "fresh": (4, 0, 0, 0), "failed": (2, 1, 1, 0)})
        self.assertEqual(r["mixed"]["days"], 3)
        self.assertEqual(r["mixed"]["rows"], [["drive", "ok", False, False], ["articles", "ok", True, False],
                                              ["youtube", "ok", False, True], ["pdfs", "ok", False, False]])


class Page(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if Page.built is None:
            built = {}
            for name, sources in CASES.items():
                with tempfile.TemporaryDirectory(prefix="gv-r39-status-data-") as folder:
                    Path(folder, "status.json").write_text(json.dumps({"generated": NOW, "sources": sources}), encoding="utf-8")
                    for lang, page in run_js(self, PAGE_JS, now=NOW, timeout=600,
                                             env={"SITE_DATA": folder, "WRITERS_ARCHIVE": ""}).items():
                        built[f"{name}-{lang}"] = page
            Page.built = built
        self.p = {k: BeautifulSoup(v, "lxml") for k, v in Page.built.items()}

    def t(self, key: str, lang: str, **v) -> str:
        s = STRINGS[key][lang]
        for k, x in v.items():
            s = s.replace("{" + k + "}", str(x))
        return s

    def glance(self, name: str, lang: str):
        return self.p[f"{name}-{lang}"].select_one("[data-st-glance]")

    def test_the_hero_says_delayed_or_on_hold(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                g = self.glance("mixed", lang)
                self.assertEqual(g["data-state"], "warn")
                self.assertIn("is-warn", g.select_one(".hero-aside-state")["class"])
                self.assertEqual(words(g.select_one(".hero-aside-value")), "2/4")
                self.assertEqual(words(g.select_one(".hero-aside-label")), self.t("community.status.stat_delayed", lang))
                self.assertEqual(words(g.select_one(".hero-aside-stat .sr-only")),
                                 self.t("community.status.some_delayed", lang, n=2, total=4))
                sub = self.p[f"mixed-{lang}"].select_one("[data-st-sub]")
                self.assertEqual(words(sub), self.t("community.status.hero_sub_delayed", lang))
                self.assertNotIn(self.t("community.status.stat_ok", lang), words(g))

    def test_up_to_date_and_failed_as_before(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                g = self.glance("fresh", lang)
                self.assertEqual((g["data-state"], words(g.select_one(".hero-aside-value"))), ("ok", "4/4"))
                self.assertEqual(words(g.select_one(".hero-aside-label")), self.t("community.status.stat_ok", lang))
                self.assertEqual(words(self.p[f"fresh-{lang}"].select_one("[data-st-sub]")), self.t("community.status.hero_sub", lang))
                g = self.glance("failed", lang)
                self.assertEqual((g["data-state"], words(g.select_one(".hero-aside-value"))), ("alert", "1/4"))

    def test_what_the_browser_needs(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                page = self.p[f"fresh-{lang}"]
                g = self.glance("fresh", lang)
                self.assertEqual((g["data-total"], g["data-stale-days"]), ("4", "3"))
                self.assertEqual(g["data-warn-label"], self.t("community.status.stat_delayed", lang))
                self.assertEqual(g["data-warn-sr"], STRINGS["community.status.some_delayed"][lang])
                self.assertIsNotNone(page.select_one("template[data-st-warn-icon]"))
                self.assertEqual(page.select_one("[data-st-sub]")["data-warn"], self.t("community.status.hero_sub_delayed", lang))
                rows = page.select("[data-st-row]")
                self.assertEqual(len(rows), 8, "each source twice: the table and the phone's list")
                for r in rows:
                    self.assertEqual((r["data-st-state"], r["data-updated"]), ("ok", "2026-12-08T10:00:00.000Z"))
                    late = r.select_one("[data-st-late]")
                    self.assertTrue(late.has_attr("hidden"))
                    self.assertEqual(words(late), self.t("community.status.state_stale", lang))
                    self.assertEqual(late["data-tpl"], STRINGS["community.status.stale_help"][lang])
                    self.assertEqual(words(r.select_one("[data-st-ok]")), self.t("community.status.state_ok", lang))
                # a delayed or held row is drawn so already, with nothing for the browser to swap
                states = {r["data-st-row"]: r["data-st-state"] for r in self.p[f"mixed-{lang}"].select("[data-st-row]")}
                self.assertEqual(states, {"drive": "ok", "articles": "stale", "youtube": "held", "pdfs": "ok"})


if __name__ == "__main__":
    unittest.main()
