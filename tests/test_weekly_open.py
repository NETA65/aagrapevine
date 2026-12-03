"""scripts/sync/weekly_open.py — the Grapevine Weekly Open AA Meeting page (join details) → data/raw/weekly_open.json.

Saved pages in tests/fixtures/weekly_open/ (offline — nothing here goes to the network), shaped like
https://www.aagrapevine.org/grapevine-weekly-open:
  gv_weekly_open.html            the page as it reads today: "…Wednesdays at Noon Eastern, use Zoom code 871 2036 8287
                                 with password 238047", the page's blurb and the podcast player
  gv_weekly_open_protected.html  the join sentence written another way: "…password protected; the passcode is 238047"
                                 (the word after "password" is not the code — review item P1-10), a Zoom link
Run:  python -m unittest tests.test_weekly_open -v   (CI: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import common  # noqa: E402
from scripts.sync import weekly_open as W  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "weekly_open"
URL = "https://www.aagrapevine.org/grapevine-weekly-open"


def page(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class SavedPages(unittest.TestCase):
    def test_the_page_as_it_reads(self):
        p = W.parse_page(page("gv_weekly_open.html"), URL)
        self.assertEqual(p["title"], "Grapevine Weekly Open AA Meeting")
        self.assertEqual((p["zoom_id"], p["zoom_url"]), ("871 2036 8287", "https://zoom.us/j/87120368287"))
        self.assertEqual(p["passcode"], "238047")
        self.assertEqual((p["day"], p["weekday"], p["weekday_num"]), ("Wednesdays", "wednesday", 2))
        self.assertEqual((p["time"], p["clock"], p["timezone"]), ("Noon Eastern", (12, 0), "America/New_York"))
        self.assertEqual(p["player_url"], "https://player.captivate.fm/show/ba06341c-a708-43df-a334-1cc9f7266f63")
        self.assertTrue(p["sentence"].startswith("To join the meeting live on Wednesdays at Noon Eastern"))
        self.assertTrue(p["summary"].startswith("Each week AA Grapevine holds an open virtual AA meeting"))

    def test_password_protected_then_the_passcode(self):
        """P1-10: "This meeting is password protected; the passcode is 238047" — the first word after "password"
        is "protected" (what the page would have shown as the passcode); the code is the one with digits."""
        p = W.parse_page(page("gv_weekly_open_protected.html"), URL)
        self.assertEqual(W.PASS_RE.search(p["sentence"])["code"], "protected")      # the trap is really in the page
        self.assertEqual(p["passcode"], "238047")
        self.assertEqual(p["zoom_id"], "871 2036 8287")
        self.assertEqual((p["time"], p["clock"]), ("12:00 PM Eastern", (12, 0)))
        self.assertEqual(p["title"], "Grapevine Weekly Open AA Meeting")        # its <title>: there is no og:title

    def test_the_item_and_its_central_time(self):
        it = W.build_item(W.parse_page(page("gv_weekly_open.html"), URL), URL)
        ex = it["extra"]
        self.assertEqual((it["id"], it["kind"], it["lang"]), ("weekly_open", "meeting", "en"))
        self.assertEqual((ex["start_local"], ex["time_central"]), ("12:00", "11 AM Central"))
        start = datetime.fromisoformat(ex["next_start"].replace("Z", "+00:00"))
        self.assertEqual(start.weekday(), 2)                                     # a Wednesday …
        self.assertIn(start.astimezone(timezone.utc).hour, (16, 17))            # … at noon Eastern (EDT / EST)
        self.assertGreater(start, datetime.now(timezone.utc))


class Passcode(unittest.TestCase):
    def test_a_code_with_digits_wins(self):
        self.assertEqual(W.find_passcode("This meeting is password protected; the passcode is 238047"), "238047")
        self.assertEqual(W.find_passcode("Passcode: 238047"), "238047")
        self.assertEqual(W.find_passcode("Reunión protegida. Contraseña: abc123"), "abc123")
        self.assertEqual(W.find_passcode("password required", "Zoom code 871 2036 8287, passcode 238047"), "238047")

    def test_a_word_of_the_sentence_is_never_the_code(self):
        self.assertIsNone(W.find_passcode("This meeting is password protected."))
        self.assertIsNone(W.find_passcode("A passcode is required to join."))
        self.assertIsNone(W.find_passcode("No details here"))

    def test_a_code_of_letters_only(self):
        self.assertEqual(W.find_passcode("Passcode: Serenity"), "Serenity")
        self.assertEqual(W.find_passcode("password protected — passcode: Serenity"), "Serenity")
        self.assertEqual(W.find_passcode("The passcode is Serenity."), "Serenity")
        self.assertEqual(W.find_passcode("Contraseña: Serenidad"), "Serenidad")
        self.assertEqual(W.find_passcode("Passcode: GV*open"), "GV*open")          # a symbol, no digit: the same rule

    def test_a_code_of_letters_only_in_the_pages_own_sentence(self):
        """The Grapevine page writes "…use Zoom code 871 2036 8287 with password 238047", with no "Passcode:" or
        "is" before the code. A code without a digit written the same way, at the end of its sentence, is the code
        (not a missing one, which would keep yesterday's on the site)."""
        gv = "To join the meeting live on Wednesdays at Noon Eastern, use Zoom code 871 2036 8287 with password {}"
        self.assertEqual(W.find_passcode(gv.format("Serenity")), "Serenity")
        self.assertEqual(W.find_passcode(gv.format("Serenity.")), "Serenity")
        self.assertEqual(W.find_passcode(gv.format("AA-Vine")), "AA-Vine")
        self.assertEqual(W.find_passcode("Únase por Zoom, ID 871 2036 8287, con la contraseña Serenidad."), "Serenidad")
        # longer than Zoom's 10 characters: no Zoom passcode, written any way
        self.assertIsNone(W.find_passcode(gv.format("AA-Grapevine")))
        p = W.parse_page(page("gv_weekly_open.html").replace("with password 238047", "with password Serenity"), URL)
        self.assertEqual(p["passcode"], "Serenity")

    def test_zooms_symbols_are_part_of_the_code(self):
        """P1-10 / N5-13: Zoom's passcodes may hold @ * _ - . (at most 10 characters) — read whole, never cut,
        and a sentence's full stop after the code is not part of it."""
        self.assertEqual(W.find_passcode("The passcode is Gv@2026"), "Gv@2026")
        self.assertEqual(W.find_passcode("passcode Gv@2026."), "Gv@2026")
        self.assertEqual(W.find_passcode("Passcode: open-24"), "open-24")
        self.assertEqual(W.find_passcode("Passcode: GV*24"), "GV*24")
        self.assertEqual(W.find_passcode("Passcode: 1A2b.3"), "1A2b.3")
        self.assertEqual(W.find_passcode("Passcode: gv_2026, Meeting ID: 871 2036 8287"), "gv_2026")
        self.assertEqual(W.find_passcode("Passcode: 238047"), "238047")
        self.assertEqual(W.find_passcode("Passcode = 238047"), "238047")
        # longer than Zoom allows: not a Zoom passcode (→ none read, and main() says so on /status/)
        self.assertIsNone(W.find_passcode("Passcode: 238047-just-ask"))

    def test_words_of_a_sentence_are_never_the_code(self):
        """P1-10 / N5-13: "Passcode provided on request" must not publish "provided" as the passcode."""
        for s in ("Passcode provided on request", "Passcode available on request.", "Contraseña disponible a pedido",
                  "Contraseña disponible por correo.", "Passcode: see the flyer", "Passcode: ask a member",
                  "Passcode on request", "Passcode by email", "Contraseña: ver el volante", "Código de acceso: solicitud",
                  "Passcode: request it from the host", "Password: e-mail us", "Passcode sent by e-mail."):
            with self.subTest(s=s):
                self.assertIsNone(W.find_passcode(s))
        # a letters-only word after "passcode" with more of its sentence after it is not a code
        self.assertIsNone(W.find_passcode("Join with passcode Serenity and your camera on"))
        # nor a link of the page's menus ("Log in — password reset"), even at the end of its line
        self.assertIsNone(W.find_passcode("Log in — password reset"))
        self.assertIsNone(W.find_passcode("Forgot your password? Password reset."))
        # … but a code with a digit is, written any way
        self.assertEqual(W.find_passcode("This meeting is password protected; the passcode is 238047"), "238047")
        self.assertEqual(W.find_passcode("Passcode: TBA", "Zoom code 871 2036 8287, passcode 238047"), "238047")

    def test_a_placeholder_is_never_the_code(self):
        """A page that has no passcode yet says so with a stand-in word ("TBA", "pronto") or a run of x's: none is
        published (yesterday's stays, and /status/ says so)."""
        for word in ("TBA", "TBD", "TBC", "tba.", "pending", "Pending", "soon", "later", "coming", "changing",
                     "pendiente", "pronto", "proximamente", "próximamente", "luego", "después", "despues",
                     "XXXXXX", "xxxx", "XXXX-XX"):
            for s in (f"Passcode: {word}", f"The passcode is {word}.", f"use Zoom code 871 2036 8287 with password {word}",
                      f"Contraseña: {word}"):
                with self.subTest(s=s):
                    self.assertIsNone(W.find_passcode(s))
        self.assertEqual(W.find_passcode("Passcode provided on request", "Zoom code 871 2036 8287, passcode 238047"),
                         "238047")

    def test_the_passcode_phrase_is_kept_for_the_note(self):
        """A passcode word with no code read: passcode_phrase is the bit of text main() quotes on /status/."""
        self.assertEqual(W.passcode_phrase("Join us. Passcode: see the flyer on our page, thank you."),
                         "Passcode: see the flyer on our page, thank you.")
        self.assertIsNone(W.passcode_phrase("To join, use Zoom code 871 2036 8287"))


class Run(unittest.TestCase):
    """main() over the saved pages: the envelope it writes (data/raw redirected to a temporary folder)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-test-"))
        p = mock.patch.object(common, "RAW_DIR", self.tmp)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_main(self, html: str) -> dict:
        f = self.tmp / "page.html"
        f.write_text(html, encoding="utf-8")
        W.main(["--html", str(f)])
        return json.loads((self.tmp / "weekly_open.json").read_text(encoding="utf-8"))

    def test_written_with_la_vina_second(self):
        env = self.run_main(page("gv_weekly_open.html"))
        self.assertTrue(env["ok"])
        self.assertEqual(env["stats"]["missing"], [])
        gv = env["items"][0]
        self.assertEqual(gv["id"], "weekly_open")                    # always first: templates read items[0]
        self.assertEqual((gv["extra"]["zoom_id"], gv["extra"]["passcode"]), ("871 2036 8287", "238047"))
        # then La Viña's meeting (config/site.yml lavina_weekly_open), when the settings show one
        self.assertIn([i["id"] for i in env["items"]][1:], ([], ["weekly_open_lv"]))

    def test_a_join_detail_missing_today_keeps_yesterdays(self):
        self.run_main(page("gv_weekly_open.html"))
        no_code = page("gv_weekly_open.html").replace(" with password 238047", "")
        env = self.run_main(no_code)
        self.assertTrue(env["ok"])
        self.assertEqual(env["stats"]["missing"], ["passcode"])
        self.assertEqual(env["stats"]["kept_from_previous"], ["passcode"])
        self.assertEqual(env["items"][0]["extra"]["passcode"], "238047")

    def test_a_page_that_changed_shape_keeps_the_item(self):
        self.run_main(page("gv_weekly_open.html"))
        env = self.run_main("<html><body><main><h1>Page not found</h1></main></body></html>")
        self.assertFalse(env["ok"])
        self.assertIn("could not find the Zoom ID or meeting day", env["error"])
        self.assertEqual(env["items"][0]["extra"]["passcode"], "238047")

    def test_a_passcode_word_without_a_code_keeps_yesterdays_and_says_so(self):
        """P1-10 / N5-13: "…with password provided on request" — the word is not published as the passcode;
        yesterday's passcode stays, and stats.warnings (→ /status/) says so, quoting the page's words."""
        self.run_main(page("gv_weekly_open.html"))
        env = self.run_main(page("gv_weekly_open.html").replace("with password 238047",
                                                                "with password provided on request"))
        ex = env["items"][0]["extra"]
        self.assertEqual(ex["passcode"], "238047")
        self.assertEqual(env["stats"]["kept_from_previous"], ["passcode"])
        notes = env["stats"].get("warnings") or []
        self.assertTrue(any("password provided on request" in n and "passcode" in n and "earlier" in n for n in notes),
                        notes)
        since = env["stats"]["passcode_kept_since"]
        self.assertRegex(since, r"^\d{4}-\d{2}-\d{2}$")
        # the next day still without one: the same "since" day (no new date on the note every day)
        with mock.patch.object(W, "site_day", return_value="2099-01-01"):
            env = self.run_main(page("gv_weekly_open.html").replace("with password 238047",
                                                                    "with password provided on request"))
        self.assertEqual(env["stats"]["passcode_kept_since"], since)
        # a code read again: no note, no "since"
        env = self.run_main(page("gv_weekly_open.html"))
        self.assertNotIn("passcode_kept_since", env["stats"])
        self.assertFalse(any("passcode" in n for n in env["stats"].get("warnings") or []))

    def test_no_passcode_on_the_page_today_is_on_the_status_page(self):
        self.run_main(page("gv_weekly_open.html"))
        env = self.run_main(page("gv_weekly_open.html").replace(" with password 238047", ""))
        self.assertEqual(env["items"][0]["extra"]["passcode"], "238047")
        self.assertTrue(any("no passcode" in n for n in env["stats"].get("warnings") or []), env["stats"])

    def test_a_symbol_passcode_is_published_whole(self):
        env = self.run_main(page("gv_weekly_open.html").replace("with password 238047", "with password Gv@2026."))
        self.assertEqual(env["items"][0]["extra"]["passcode"], "Gv@2026")
        self.assertEqual(env["stats"]["missing"], [])

    def test_a_la_vina_start_day_that_does_not_exist_never_stops_the_update(self):
        """N2-9: lavina_weekly_open `starts: "2026-11-31"` (no such day) — Grapevine's item is still written,
        La Viña's card too (without a first day), and stats.warnings says the setting was ignored."""
        cfg = common.load_config()
        cfg = {**cfg, "lavina_weekly_open": {**(cfg.get("lavina_weekly_open") or {}), "enabled": True,
                                             "day": "thursday", "time": "12:00", "starts": "2026-11-31"}}
        with mock.patch.object(W, "load_config", return_value=cfg):
            env = self.run_main(page("gv_weekly_open.html"))
        self.assertTrue(env["ok"])
        self.assertEqual([i["id"] for i in env["items"]], ["weekly_open", "weekly_open_lv"])
        self.assertNotIn("starts", env["items"][1]["extra"])
        self.assertTrue(any("2026-11-31" in n and "not a date" in n for n in env["stats"].get("warnings") or []),
                        env["stats"])


class LaVinaStarts(unittest.TestCase):
    CFG = {"day": "thursday", "time": "12:00", "timezone": "America/New_York", "zoom_id": "871 2036 8287"}
    NOW = datetime(2026, 11, 20, 15, 0, tzinfo=timezone.utc)

    def test_a_day_that_does_not_exist(self):
        for bad in ("2026-11-31", "2027-02-29", "2026-13-01"):
            with self.subTest(bad=bad):
                notes: list[str] = []
                it = W.lavina_item({**self.CFG, "starts": bad}, self.NOW, notes=notes)
                self.assertIsNotNone(it)
                self.assertNotIn("starts", it["extra"])
                self.assertEqual(it["extra"]["next_start"][:10], "2026-11-26")      # the next Thursday
                self.assertEqual(len(notes), 1)
                self.assertIn(f'starts "{bad}" is not a date', notes[0])

    def test_a_real_day_and_a_yaml_date(self):
        from datetime import date
        it = W.lavina_item({**self.CFG, "starts": "2026-12-03"}, self.NOW)
        self.assertEqual(it["extra"]["starts"], "2026-12-03")
        self.assertEqual(it["extra"]["next_start"][:10], "2026-12-03")
        # an unquoted 2026-12-03 in the YAML is a date object
        it = W.lavina_item({**self.CFG, "starts": date(2026, 12, 3)}, self.NOW)
        self.assertEqual(it["extra"]["starts"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
