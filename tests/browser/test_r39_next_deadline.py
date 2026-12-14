"""Round 39 (N4-22) · Share your story's "Next deadline" boxes (/contribute/: #next-deadlines and each magazine's card in
#deadlines) opened after their deadline passed — a cached, offline or not rebuilt copy — in a real browser with its
clock moved on (Playwright's page.clock; tests/browser/__init__.py says how to run these; the site server, the browser
and the helpers are test_site_in_browser.py's):

  * Moves on — the day after a box's deadline, the box shows the next deadline the page holds for it (hidden until
               then: data-deadline-alt), with its own days left — never "deadline passed · 0 days".
  * All past — after every deadline a box holds: #next-deadlines shows its "no dated deadline" words
               (data-deadline-none); a magazine's card keeps the last one, greyed (is-past).
  * Fresh    — on the build's day each box shows the build's next deadline, as before.
Read from the build's own data (a box needs two dated deadlines for the first check).
"""
from __future__ import annotations

import datetime as dt
import json
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, new_context, url, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
READ_STRINGS = json.loads((ROOT / "src" / "_i18n" / "read.json").read_text(encoding="utf-8"))

BOXES = """() => [...document.querySelectorAll('[data-deadline-next]')].map((b) => {
  const kids = [...b.children];
  const rows = kids.filter((c) => c.hasAttribute('data-deadline-row'));
  const none = kids.find((c) => c.hasAttribute('data-deadline-none'));
  return { where: b.closest('#next-deadlines') ? 'next-deadlines' : 'deadlines',
           rows: rows.map((r) => ({ ymd: r.dataset.deadline, hidden: r.hidden, past: r.classList.contains('is-past'),
                                    num: (r.querySelector('[data-days-num]') || {}).textContent || '',
                                    label: ((r.querySelector('[data-days-label]') || {}).textContent || '').trim() })),
           none: none ? { hidden: none.hidden } : null };
})"""


def noon(ymd: str, days: int = 0) -> dt.datetime:
    """Noon in Texas (18:00 UTC in winter, 17:00 in summer: 17:30 is noon-ish either way) `days` after a day."""
    d = dt.date.fromisoformat(ymd) + dt.timedelta(days=days)
    return dt.datetime(d.year, d.month, d.day, 17, 30, tzinfo=dt.timezone.utc)


class NextDeadline(unittest.TestCase):
    def boxes(self, lang: str, when: dt.datetime | None) -> list[dict]:
        ctx = new_context(lang=lang)
        try:
            page = ctx.new_page()
            if when:
                page.clock.install(time=when)
            page.goto(url(("es/" if lang == "es" else "") + "contribute/"), wait_until="load", timeout=60_000)
            page.wait_for_timeout(300)
            return page.evaluate(BOXES)
        finally:
            ctx.close()

    def test_a_box_moves_on_to_the_next_deadline(self):
        built = self.boxes("en", None)
        two = [b for b in built if len(b["rows"]) >= 2]
        if not two:
            self.skipTest("no magazine has two dated deadlines in this build's data")
        # on the soonest of the boxes' deadlines (every box's own next one still ahead or today): as built
        fresh = self.boxes("en", noon(min(b["rows"][0]["ymd"] for b in built)))
        for b in fresh:
            self.assertEqual([r["hidden"] for r in b["rows"]], [False] + [True] * (len(b["rows"]) - 1), b["where"])
        first = two[0]["rows"][0]["ymd"]
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                later = self.boxes(lang, noon(first, 1))
                for b in later:
                    if len(b["rows"]) < 2 or b["rows"][0]["ymd"] != first:
                        continue
                    shown = [r for r in b["rows"] if not r["hidden"]]
                    self.assertEqual([r["ymd"] for r in shown], [b["rows"][1]["ymd"]], b["where"])
                    self.assertFalse(shown[0]["past"])
                    self.assertNotEqual(shown[0]["label"], READ_STRINGS["read.contrib.due_past"][lang])
                    days = (dt.date.fromisoformat(b["rows"][1]["ymd"]) - dt.date.fromisoformat(first)).days - 1
                    self.assertEqual(shown[0]["num"].strip(), str(days))
                    if b["none"]:
                        self.assertTrue(b["none"]["hidden"])

    def test_after_every_deadline_it_holds(self):
        built = self.boxes("en", None)
        if not built:
            self.skipTest("no dated deadline in this build's data")
        last = max(r["ymd"] for b in built for r in b["rows"])
        after = self.boxes("en", noon(last, 1))
        for b in after:
            with self.subTest(where=b["where"], first=b["rows"][0]["ymd"]):
                if b["none"]:                                   # #next-deadlines: the "no dated deadline" words
                    self.assertFalse(b["none"]["hidden"])
                    self.assertTrue(all(r["hidden"] for r in b["rows"]))
                else:                                           # a magazine's card: the last one, greyed
                    self.assertEqual([r["hidden"] for r in b["rows"]], [True] * (len(b["rows"]) - 1) + [False])
                    self.assertTrue(b["rows"][-1]["past"])


if __name__ == "__main__":
    unittest.main()
