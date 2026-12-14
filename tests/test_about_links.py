"""About's contact card: where to find a meeting (the owner, 2026-11-29) — AA's own finder in the page's language
(config/site.yml links.aa_find / aa_find_es, the same as Home's and the "New to AA?" card's), the Area's meeting list
(links.area_meetings, https://neta65.org/meetings/) and its Spanish-language meetings (links.area_meetings_spanish,
https://neta65.org/meetings/?type=spanish), each with its words in both languages. It reads config/site.yml, so the
publish gate leaves it to the Code check (scripts/ops/gate_tests.py CONTENT_TESTS)."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


class AboutMeetingLinks(unittest.TestCase):
    def setUp(self):
        self.links = (yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8")) or {}).get("links") or {}
        self.page = (ROOT / "src" / "pages" / "about.njk").read_text(encoding="utf-8")
        self.words = json.loads((ROOT / "src" / "_i18n" / "read.json").read_text(encoding="utf-8"))

    def test_the_three_addresses(self):
        self.assertEqual(self.links.get("area_meetings"), "https://neta65.org/meetings/")
        self.assertEqual(self.links.get("area_meetings_spanish"), "https://neta65.org/meetings/?type=spanish")
        self.assertEqual(self.links.get("aa_find"), "https://www.aa.org/find-aa")
        self.assertEqual(self.links.get("aa_find_es"), "https://www.aa.org/es/find-aa")

    def test_the_contact_card_links_them_in_that_order(self):
        card = self.page[self.page.index('id="contact"'):self.page.index('id="how"')]
        found = [m.group(0) for m in re.finditer(r"langLink\('aa_find', lang\)|site\.links\.area_meetings_spanish|site\.links\.area_meetings(?!_)", card)]
        self.assertEqual(found, ["langLink('aa_find', lang)", "site.links.area_meetings", "site.links.area_meetings_spanish"])
        self.assertNotIn("aa_org", card, "aa.org's front page is no longer the meeting link")
        self.assertEqual(card.count('target="_blank" rel="noopener"'), 4, "the Area's site and the three meeting links open apart")

    def test_their_words_in_both_languages(self):
        for key in ("read.about.find_meeting", "read.about.area_meetings", "read.about.area_meetings_spanish"):
            with self.subTest(key=key):
                w = self.words[key]
                self.assertTrue(w.get("en") and w.get("es") and w["en"] != w["es"], w)
                self.assertIn(key, self.page)
        self.assertIn("neta65.org", self.words["read.about.area_meetings"]["es"])
        self.assertIn("español", self.words["read.about.area_meetings_spanish"]["es"])


if __name__ == "__main__":
    unittest.main()
