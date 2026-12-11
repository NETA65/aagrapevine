"""The Tracker's monthly "keep a copy" nudge (src/pages/tracker.njk .xp-nudge, src/assets/js/expenses.js nudgeDue /
nudgeLater, src/_i18n/expenses.json expenses.nudge.*): everything the Tracker holds lives only in the browser, so about
once a month it offers a CSV export and the full backup, in one quiet row above the tabs.

  * When      — never on an empty ledger, nor on a new one: 5 entries of the visitor's own (the examples do not
                count), or 3 days since the first of them; then whenever no copy was made within the backup reminder's
                days (Settings → Reminders, 30 by default) — a CSV export counts as much as a full backup —; never
                while saving fails (the storage alert says more then).
  * Not now   — puts it off for 30 days: the day ("2026-11-26") is kept in localStorage
                ("gv-expenses:v1:backup-nudge") — put off on November 30, it does not come back on December 1 (a
                month kept by the first version, "2026-11", counts from its first day); a browser that refuses storage
                hides it for the visit only, without an error.
  * A copy    — "Export CSV" (and the full backup) stamp the ledger, so the nudge goes at once.
  * The page  — the row is not an alert (nothing went wrong), it holds the two exports and "Not now", in English and
                in Spanish.
  * Safari    — N2-1: Safari's 7-day rule (a Safari tab, every browser on an iPhone or iPad, Safari on a Mac — not a
                Home Screen app: expenses.js sevenKind, a copy of report.js's): the backup reminder and the nudge come
                after 7 days at most ("Once a week"), "Not now" waits 6 days, and the hero, the device's facts and
                Settings → Data say why — also when the browser agreed to keep the data ("Yes, but not from the 7-day
                rule"). Chrome keeps its 30 days.

    python -m unittest tests.test_tracker_backup_nudge -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_expenses_app import app  # noqa: E402  (the Tracker app in Node.js: make(lang, seed, els, opts), add(), tick())

ROOT = Path(__file__).resolve().parents[1]
NOV26 = 1795694400000          # 2026-11-26T12:00:00Z (the Tracker's own clock: o.now)
NOV30 = 1796040000000          # 2026-11-30T12:00:00Z
DEC01 = 1796126400000          # 2026-12-01T12:00:00Z
DEC03 = 1796299200000          # 2026-12-03T12:00:00Z
DEC29 = 1798545600000          # 2026-12-29T12:00:00Z
JAN05 = 1799150400000          # 2027-01-05T12:00:00Z
DAY = 86400000

IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 "
          "Mobile/15E148 Safari/604.1")
IPHONE_CHROME = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0.6778.73 "
                 "Mobile/15E148 Safari/604.1")
MAC_SAFARI = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 "
              "Safari/605.1.15")
CHROME = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
          "Safari/537.36")
ANDROID = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile "
           "Safari/537.36")


class Nudge(unittest.TestCase):
    def test_not_on_a_new_ledger(self):
        r = app(self, r"""
          const res = {};
          const w = make("en", null, null, { now: input.nov });
          await tick();
          res.empty = w.a.nudgeDue();
          w.a.addExamples();
          res.examples = w.a.nudgeDue();
          add(w, "expense", { description: "Big Book", amount: "16" }, "books");
          res.first = w.a.nudgeDue();
          for (let i = 0; i < 3; i++) add(w, "expense", { description: "Grapevine " + i, amount: "4" }, "books");
          res.four = w.a.nudgeDue();
          add(w, "expense", { description: "La Viña", amount: "4" }, "books");
          res.five = w.a.nudgeDue();
          // one entry, a week later: the ledger is no longer new
          const one = make("en", null, null, { now: input.nov });
          await tick();
          add(one, "expense", { description: "Big Book", amount: "16" }, "books");
          const later = make("en", Object.fromEntries(one.store), null, { now: input.dec03 });
          await tick();
          res.weekLater = later.a.nudgeDue();
          out(res);""", data={"nov": NOV26, "dec03": DEC03})
        self.assertFalse(r["empty"], "never on an empty ledger")
        self.assertFalse(r["examples"], "the examples are not the visitor's own")
        self.assertFalse(r["first"], "not right after the first entry")
        self.assertFalse(r["four"])
        self.assertTrue(r["five"], "five entries: worth a copy")
        self.assertTrue(r["weekLater"], "the first entry a week old: worth a copy")

    def test_not_now_keeps_it_away_for_30_days(self):
        r = app(self, r"""
          const res = {};
          const w = make("en", null, null, { now: input.nov26 });
          await tick();
          for (let i = 0; i < 5; i++) add(w, "expense", { description: "Big Book " + i, amount: "16" }, "books");
          const at = async (store, now) => { const x = make("en", Object.fromEntries(store), null, { now }); await tick(); return x; };
          const nov30 = await at(w.store, input.nov30);
          res.before = nov30.a.nudgeDue();
          nov30.a.nudgeLater();
          res.later = [nov30.a.nudgeDue(), nov30.store.get(KEY + ":backup-nudge")];
          res.dec01 = (await at(nov30.store, input.dec01)).a.nudgeDue();
          res.dec29 = (await at(nov30.store, input.dec29)).a.nudgeDue();
          const jan = await at(nov30.store, input.jan05);
          res.jan05 = jan.a.nudgeDue();
          // a CSV export is a copy: gone at once, and for the reminder's days
          jan.a.exportAll();
          res.afterCsv = jan.a.nudgeDue();
          // what the first version kept: the month
          const old = new Map(w.store); old.set(KEY + ":backup-nudge", "2026-11");
          res.oldMonth = [(await at(old, input.nov26)).a.nudgeDue(), (await at(old, input.dec03)).a.nudgeDue()];
          out(res);""", data={"nov26": NOV26, "nov30": NOV30, "dec01": DEC01, "dec03": DEC03, "dec29": DEC29,
                              "jan05": JAN05})
        self.assertTrue(r["before"])
        self.assertEqual(r["later"], [False, "2026-11-30"])
        self.assertFalse(r["dec01"], "put off on November 30: not back on December 1")
        self.assertFalse(r["dec29"], "29 days later: still quiet")
        self.assertTrue(r["jan05"], "36 days later: due again (still no copy)")
        self.assertFalse(r["afterCsv"], "a CSV export counts as a copy")
        self.assertEqual(r["oldMonth"], [False, True], "a kept month counts from its first day")

    def test_a_browser_that_refuses_storage(self):
        r = app(self, r"""
          const w = make("es", null, null, { now: input.nov });
          await tick();
          for (let i = 0; i < 5; i++) add(w, "expense", { description: "Libro Grande " + i, amount: "16" }, "books");
          const before = w.a.nudgeDue();
          w.setFull(true);
          let err = null;
          try { w.a.nudgeLater(); } catch (e) { err = String(e); }
          out({ before, err, after: w.a.nudgeDue(), storageOk: w.a.storageOk });""", data={"nov": NOV26})
        self.assertTrue(r["before"])
        self.assertIsNone(r["err"])
        self.assertFalse(r["after"], "hidden for this visit")


class SevenDays(unittest.TestCase):
    """N2-1: Safari's 7-day rule — the reminders come weekly there, and the page says why."""

    def test_the_browser_decides_the_days(self):
        r = app(self, r"""
          const res = {};
          // five entries on November 26 (a backup that day), then the same ledger opened later in each browser
          const w = make("en", null, null, { now: input.nov26 });
          await tick();
          for (let i = 0; i < 5; i++) add(w, "expense", { description: "Big Book " + i, amount: "16" }, "books");
          w.store.set(KEY, JSON.stringify({ ...JSON.parse(w.store.get(KEY)), meta: { ...JSON.parse(w.store.get(KEY)).meta, lastBackup: new Date(input.nov26).toISOString() } }));
          const at = async (o, now) => { const x = make("en", Object.fromEntries(w.store), null, { ...o, now }); await tick(); return x; };
          for (const [name, o] of Object.entries(input.browsers)) {
            const d7 = await at(o, input.nov26 + 7 * input.day), d8 = await at(o, input.nov26 + 8 * input.day), d31 = await at(o, input.nov26 + 31 * input.day);
            res[name] = { kind: d8.a.sevenDays, days: d8.a.reminderDays(), d7: [d7.a.backupDue(), d7.a.nudgeDue()], d8: [d8.a.backupDue(), d8.a.nudgeDue()],
                          d31: [d31.a.backupDue(), d31.a.nudgeDue()] };
          }
          // "Not now" on an iPhone: 6 days, then the nudge is back (still no copy)
          const ip = await at({ ua: input.browsers.iphone.ua }, input.nov26 + 8 * input.day);
          ip.a.nudgeLater();
          const back = async (days) => { const x = make("en", Object.fromEntries(ip.store), null, { ua: input.browsers.iphone.ua, now: input.nov26 + (8 + days) * input.day }); await tick(); return x.a.nudgeDue(); };
          res.later = [await back(5), await back(6)];
          // a reminder set shorter than a week stays as it is
          const short = await at({ ua: input.browsers.iphone.ua }, input.nov26);
          short.a.setDays("backup_reminder_days", "3");
          res.short = short.a.reminderDays();
          // the browser agreed to keep the data: still under the rule (WebKit does not say a granted persist() lifts it)
          const kept = await at({ ua: input.browsers.iphone.ua, persisted: true }, input.nov26 + 8 * input.day);
          res.kept = [kept.a.persisted, kept.a.sevenDays, kept.a.backupDue()];
          out(res);""", data={"nov26": NOV26, "day": DAY, "browsers": {
            "iphone": {"ua": IPHONE}, "iphone_chrome": {"ua": IPHONE_CHROME}, "ipad_desktop": {"ua": MAC_SAFARI, "touch": 5},
            "mac": {"ua": MAC_SAFARI}, "home_screen": {"ua": IPHONE, "standalone": True}, "chrome": {"ua": CHROME},
            "android": {"ua": ANDROID}}})
        self.assertEqual(r["iphone"], {"kind": "safari", "days": 7, "d7": [False, False], "d8": [True, True], "d31": [True, True]})
        self.assertEqual(r["iphone_chrome"]["kind"], "browser")
        self.assertEqual(r["iphone_chrome"]["d8"], [True, True])
        self.assertEqual(r["ipad_desktop"]["kind"], "safari")         # an iPad asking for desktop sites: a Mac's user agent, with touch
        self.assertEqual(r["mac"]["kind"], "mac")
        self.assertEqual(r["mac"]["d8"], [True, True])
        for name in ("home_screen", "chrome", "android"):
            self.assertEqual(r[name], {"kind": "", "days": 30, "d7": [False, False], "d8": [False, False], "d31": [True, True]}, name)
        self.assertEqual(r["later"], [False, True], "'Not now' waits 6 days under the 7-day rule")
        self.assertEqual(r["short"], 3)
        self.assertEqual(r["kept"], [True, "safari", True])

    def test_the_two_copies_of_the_check_stay_the_same(self):
        import re
        def body(path):
            src = (ROOT / path).read_text(encoding="utf-8")
            m = re.search(r"\n  function sevenKind\(ua, touch, standalone\) \{\n.*?\n  \}\n", src, re.S)
            self.assertTrue(m, path)
            return m.group(0)
        self.assertEqual(body("src/assets/js/expenses.js"), body("src/assets/js/report.js"))

    def test_the_lines_and_their_words(self):
        page = (ROOT / "src" / "pages" / "tracker.njk").read_text(encoding="utf-8")
        words = json.loads((ROOT / "src" / "_i18n" / "expenses.json").read_text(encoding="utf-8"))
        for kind in ("safari", "browser", "mac"):
            for where in ("aside", "data"):
                key = f"expenses.{where}.seven_{kind}"
                self.assertIn(f"x-show=\"sevenDays === '{kind}'\"", page)
                self.assertIn(f'"{key}" | t(lang)', page)
                self.assertTrue(words[key]["en"] and words[key]["es"] and words[key]["en"] != words[key]["es"], key)
                self.assertIn("7", words[key]["en"])
                self.assertIn("7", words[key]["es"])
        self.assertIn("Home Screen", words["expenses.data.seven_safari"]["en"])
        self.assertIn("pantalla de inicio", words["expenses.data.seven_safari"]["es"])
        self.assertIn("Dock", words["expenses.data.seven_mac"]["en"])
        self.assertIn("clicking", words["expenses.data.seven_mac"]["en"])
        self.assertIn("tapping", words["expenses.data.seven_safari"]["en"])
        # the hero, the device's facts (phones) and Settings → Data: the short line twice, the long one once
        self.assertEqual(page.count('"expenses.aside.seven_safari" | t(lang)'), 2)
        self.assertEqual(page.count('"expenses.data.seven_safari" | t(lang)'), 1)
        # "Protected from automatic clean-up: Yes" is never said bare under the rule (the hero and Settings → Data)
        self.assertEqual(page.count("t(sevenDays ? 'aside.yes_seven' : 'aside.yes')"), 2)
        self.assertNotIn("persisted ? t('aside.yes') : t('aside.no')", page)
        # the weekly nudge and the Reminders' line
        self.assertIn('"expenses.nudge.text_week" | t(lang)', page)
        self.assertIn('"expenses.set.backup_reminder_seven" | t(lang)', page)
        for k in ("expenses.aside.yes_seven", "expenses.nudge.text_week", "expenses.set.backup_reminder_seven"):
            self.assertTrue(words[k]["en"] and words[k]["es"] and words[k]["en"] != words[k]["es"], k)
        self.assertIn("week", words["expenses.nudge.text_week"]["en"])
        self.assertIn("semana", words["expenses.nudge.text_week"]["es"])


class Page(unittest.TestCase):
    def test_the_row_and_its_words(self):
        page = (ROOT / "src" / "pages" / "tracker.njk").read_text(encoding="utf-8")
        row = page[page.index('<div class="xp-nudge"'):]
        row = row[:row.index("{#- the tab bar")]
        self.assertIn('x-show="nudgeDue()" x-cloak', row)
        self.assertNotIn('role="alert"', row)
        for bit in ('@click="exportAll()"', '@click="exportBackup()"', '@click="nudgeLater()"', '"expenses.nudge.title" | t(lang)',
                    '"expenses.nudge.text" | t(lang)', '"expenses.nudge.later" | t(lang)'):
            self.assertIn(bit, row)
        words = json.loads((ROOT / "src" / "_i18n" / "expenses.json").read_text(encoding="utf-8"))
        for k in ("expenses.nudge.title", "expenses.nudge.text", "expenses.nudge.later"):
            self.assertTrue(words[k]["en"] and words[k]["es"] and words[k]["en"] != words[k]["es"], k)
        js = (ROOT / "src" / "assets" / "js" / "expenses.js").read_text(encoding="utf-8")
        self.assertIn('var NUDGE_KEY = KEY + ":backup-nudge";', js)
        self.assertIn("try { seen = window.localStorage.getItem(NUDGE_KEY); } catch (e)", js)
        self.assertIn("try { window.localStorage.setItem(NUDGE_KEY, today()); } catch (e)", js)


if __name__ == "__main__":
    unittest.main()
