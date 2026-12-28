"""Round 39 (N4-1) · the Status page (/status/) opened days after it was built — the updates stopped, or an old, cached
or offline copy — in a real browser with its clock moved on (Playwright's page.clock; tests/browser/__init__.py says
how to run these; the site server, the browser and the helpers are test_site_in_browser.py's):

  * Later  — five days after the newest "last good update" on the page: every row the build drew "OK" shows "Delayed"
             (its badge's title "No successful update in 5 days" / "Sin actualización exitosa en 5 días"); while no
             source failed, the hero's card shows the clock and "N/N sources delayed or on hold" (its screen-reader
             words too) and the hero's line no longer says "nothing to do", in English and Spanish — all with the words
             the page holds (src/assets/js/community.js statusAges).
  * Fresh  — an hour after the build nothing changes: the rows and the card stay as built.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, new_context, url, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
STRINGS = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))

READ = """() => {
  const g = document.querySelector('[data-st-glance]');
  const rows = [...document.querySelectorAll('[data-st-row]')].map((r) => {
    const ok = r.querySelector('[data-st-ok]'), late = r.querySelector('[data-st-late]');
    // (each source twice: the table's row, drawn at this width, and the phone list's, hidden here)
    const drawn = (el) => !!el && el.getBoundingClientRect().width > 0;
    return { src: r.dataset.stRow, state: r.dataset.stState, updated: r.dataset.updated || '', table: !!r.closest('table'),
             okShown: !!ok && !ok.hidden, lateShown: !!late && !late.hidden,
             okDrawn: drawn(ok), lateDrawn: drawn(late), lateTitle: late ? late.title : '' };
  });
  return { state: g.dataset.state, value: g.querySelector('.hero-aside-value').textContent.trim(),
           label: g.querySelector('.hero-aside-label').textContent.trim(),
           sr: g.querySelector('.hero-aside-stat .sr-only').textContent.trim(),
           iconWarn: g.querySelector('.hero-aside-state').classList.contains('is-warn'),
           sub: document.querySelector('[data-st-sub]').textContent.trim(), rows };
}"""


def page_path(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "status/"


class StatusLater(unittest.TestCase):
    def built(self, lang: str) -> dict:
        """The page as built (no clock change): its rows' last good updates."""
        ctx = new_context(lang=lang)
        try:
            page = ctx.new_page()
            page.goto(url(page_path(lang)), wait_until="load", timeout=60_000)
            return page.evaluate(READ)
        finally:
            ctx.close()

    def at(self, lang: str, when: dt.datetime) -> dict:
        ctx = new_context(lang=lang)
        try:
            page = ctx.new_page()
            page.clock.install(time=when)
            page.goto(url(page_path(lang)), wait_until="load", timeout=60_000)
            page.wait_for_timeout(300)
            return page.evaluate(READ)
        finally:
            ctx.close()

    def test_days_later_the_rows_and_the_card_say_delayed(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                before = self.built(lang)
                ok_rows = [r for r in before["rows"] if r["state"] == "ok"]
                if not ok_rows:
                    self.skipTest("no source is up to date in this build's data")
                newest = max(dt.datetime.fromisoformat(r["updated"].replace("Z", "+00:00")) for r in before["rows"] if r["updated"])
                later = self.at(lang, newest + dt.timedelta(days=5, hours=1))
                for r in later["rows"]:
                    if r["state"] != "ok":
                        continue
                    self.assertFalse(r["okShown"], r["src"])
                    self.assertTrue(r["lateShown"], r["src"])
                    if r["table"]:          # (1280px: the table is the one on screen)
                        self.assertEqual((r["okDrawn"], r["lateDrawn"]), (False, True), r["src"])
                    self.assertRegex(r["lateTitle"], r"\b[5-9]\b|\b\d{2,}\b")
                    self.assertNotIn("{n}", r["lateTitle"])
                states = {r["src"]: r["state"] for r in before["rows"]}
                if "failed" in states.values():
                    self.assertEqual(later["state"], "alert", "a failed source keeps the card red")
                    continue
                n = sum(1 for s in states.values() if s in ("ok", "stale", "held"))
                total = len(states)
                self.assertEqual(later["state"], "warn")
                self.assertTrue(later["iconWarn"])
                self.assertEqual(later["value"], f"{n}/{total}")
                self.assertEqual(later["label"], STRINGS["community.status.stat_delayed"][lang])
                self.assertEqual(later["sr"], STRINGS["community.status.some_delayed"][lang].replace("{n}", str(n))
                                 .replace("{total}", str(total)))
                self.assertEqual(later["sub"], STRINGS["community.status.hero_sub_delayed"][lang])

    def test_an_hour_after_the_build_nothing_changes(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                before = self.built(lang)
                stamps = [r["updated"] for r in before["rows"] if r["updated"]]
                if not stamps:
                    self.skipTest("no source has a last good update in this build's data")
                newest = max(dt.datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps)
                if any(r["state"] == "ok" and dt.datetime.fromisoformat(r["updated"].replace("Z", "+00:00"))
                       < newest - dt.timedelta(days=2, hours=12) for r in before["rows"]):
                    self.skipTest("this build's data has a source near its delay already")
                soon = self.at(lang, newest + dt.timedelta(hours=1))
                strip = lambda d: {k: v for k, v in d.items() if k != "rows"}   # noqa: E731
                self.assertEqual(strip(soon), strip(before))
                self.assertEqual([(r["okShown"], r["lateShown"]) for r in soon["rows"]],
                                 [(r["okShown"], r["lateShown"]) for r in before["rows"]])
                self.assertTrue(re.search(r"\d+/\d+", soon["value"]))


if __name__ == "__main__":
    unittest.main()
