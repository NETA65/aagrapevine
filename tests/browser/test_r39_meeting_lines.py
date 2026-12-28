"""Round 39 (P3-7) · the "Next committee meeting" line on /bulletin/ and on every event and series page, in a real browser
(tests/browser/__init__.py says how to run these; they share test_site_in_browser.py's site server and browser):

  * MeetingLine — the build writes the next meeting of its day; once that meeting is over (the browser's clock stopped
                  a minute after its end, as Playwright's clock does) the line names the meeting after it, in the
                  build's own words: "Jan 20, 2027 · 7:00 – 8:00 PM CST" on /bulletin/, "Our next committee meeting:
                  Wednesday, January 20 · 7:00 PM CST" on an event's page — and "16 dic 2026 · 7:00–8:00 p. m. CST",
                  "Nuestra próxima reunión del comité: miércoles, 20 de enero · …" in Spanish. During the meeting the
                  build's line stays. No script error.

  * WeeklyLabel — (N4-19) /meetings/ and /es/meetings/: a weekly open meeting's card says "Live now" / "En vivo ahora"
                  only until the end time it shows (11:00 AM – 12:00 PM: an hour); ten minutes after it "Just ended" /
                  "Acaba de terminar", no longer marked live, with this week's date still (it rolls on 75 minutes after
                  the start: a meeting can run over).

Nothing here depends on today's date: the moments come from the built pages' own data-at (the meeting the build named)
and the rule they carry (data-gv-meeting), and the weekly cards' own next date (data-cm-weekly).
"""
from __future__ import annotations

import calendar
import html
import json
import re
import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .test_site_in_browser import S, new_context, setUpModule, tearDownModule, url  # noqa: F401 (its site server)

CHI = ZoneInfo("America/Chicago")
SPACES = re.compile(r"[\s   ]+")
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
             "diciembre"]


def plain(s: str) -> str:
    return SPACES.sub(" ", s).strip()


ATTR = re.compile(r"""([\w-]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\s>"']+)))?""")


def hook(path: str) -> dict:
    """The built page's line: its rule, the meeting the build named (data-at) and its text. (A build for GitHub Pages
    is minified: its attributes may be quoted either way, or not at all.)"""
    page = (S["site"] / path / "index.html").read_text(encoding="utf-8")
    m = re.search(r"<span\b([^>]*\bdata-gv-meeting\b[^>]*)>([^<]*)</span>", page)
    if not m:
        raise AssertionError(f"/{path}: no rolled-on meeting line (data-gv-meeting)")
    attrs = {a[0]: html.unescape(a[1] or a[2] or a[3]) for a in ATTR.findall(m.group(1))}
    return {"rule": json.loads(attrs["data-gv-meeting"]), "at": attrs["data-at"], "text": html.unescape(m.group(2))}


def nth_weekday(y: int, mo: int, weekday: int, n: int) -> int | None:
    """The day of the month of its nth weekday (weekday 0 = Sunday, as the site's rule; n −1 = the last)."""
    days = [d for d in range(1, calendar.monthrange(y, mo)[1] + 1) if (calendar.weekday(y, mo, d) + 1) % 7 == weekday]
    return days[-1] if n == -1 else days[n - 1] if n <= len(days) else None


def next_meeting(rule: dict, after: datetime) -> datetime:
    """The rule's first meeting that starts after `after` (Central time; skip dates honoured)."""
    h, mi = map(int, str(rule.get("start") or "19:00").split(":"))
    y, mo = after.astimezone(CHI).year, after.astimezone(CHI).month
    for _ in range(15):
        d = nth_weekday(y, mo, int(rule["weekday"]), int(rule["n"]))
        if d:
            start = datetime(y, mo, d, h, mi, tzinfo=CHI)
            if start > after and start.date().isoformat() not in (rule.get("skip") or []):
                return start
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    raise AssertionError("no next meeting in 15 months")


class MeetingLine(unittest.TestCase):
    PAGES = ("bulletin", "es/bulletin", "events/series/citywide-dallas", "es/events/series/citywide-dallas")

    def shown(self, path: str, moment: datetime) -> tuple[str, list]:
        lang = "es" if path.startswith("es/") else "en"
        ctx = new_context(1280, 900, lang=lang)
        errors: list[str] = []
        try:
            ctx.clock.set_fixed_time(moment)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.goto(url(path + "/"), wait_until="load", timeout=60_000)
            page.wait_for_function("() => !!window.GV && !!window.GVTime", timeout=10_000)
            text = page.evaluate("() => document.querySelector('[data-gv-meeting]').textContent")
            return text, errors
        finally:
            ctx.close()

    def test_the_line_rolls_on_once_the_meeting_is_over(self):
        for path in self.PAGES:
            with self.subTest(page=path):
                h = hook(path)
                built = datetime.fromisoformat(h["at"].replace("Z", "+00:00"))
                end_h, end_mi = map(int, str(h["rule"].get("end") or "20:00").split(":"))
                end = built.astimezone(CHI).replace(hour=end_h, minute=end_mi)
                during, errors = self.shown(path, built + timedelta(minutes=30))
                self.assertEqual(plain(during), plain(h["text"]), "during the meeting: the build's line")
                after, more = self.shown(path, end + timedelta(minutes=1))
                self.assertEqual(errors + more, [])
                nxt = next_meeting(h["rule"], end)
                text, was = plain(after), plain(h["text"])
                # the build's own time, with the next meeting's zone (CST / CDT): "7:00 – 8:00 PM CST", "7:00 p. m. CST"
                time = re.sub(r"\bC[SD]T$", nxt.tzname(), was.rsplit(" · ", 1)[1])
                if path == "bulletin":
                    self.assertEqual(text, f"{nxt.strftime('%b')} {nxt.day}, {nxt.year} · {time}")
                elif path == "es/bulletin":
                    self.assertTrue(text.startswith(f"{nxt.day} {MONTHS_ES[nxt.month - 1][:3]}"), text)
                    self.assertTrue(text.endswith(f" {nxt.year} · {time}"), text)
                elif path.startswith("es/"):
                    day = "lunes martes miércoles jueves viernes sábado domingo".split()[nxt.weekday()]
                    self.assertEqual(text, f"Nuestra próxima reunión del comité: {day}, {nxt.day} de {MONTHS_ES[nxt.month - 1]} · {time}")
                else:
                    self.assertEqual(text, f"Our next committee meeting: {nxt.strftime('%A, %B')} {nxt.day} · {time}")
                self.assertNotEqual(text, plain(h["text"]))


LABELS = """() => [...document.querySelectorAll('section [data-cm-weekly][data-cm-weekly-len]:not([data-cm-weekly-short])')].map((b) => ({
  label: b.querySelector('[data-cm-weekly-label]').textContent.trim(), live: b.classList.contains('is-live'),
  date: b.querySelector('[data-cm-weekly-date]').textContent.trim() }))"""


class WeeklyLabel(unittest.TestCase):
    def test_live_until_its_end_then_just_ended(self):
        for path, words in (("meetings", ("Live now", "Just ended")), ("es/meetings", ("En vivo ahora", "Acaba de terminar"))):
            page_html = (S["site"] / path / "index.html").read_text(encoding="utf-8")
            first = sorted(set(re.findall(r"""data-cm-weekly=["']?([^"'\s>]+)["']?[^>]*data-cm-weekly-len=["']?60\b""", page_html)))
            self.assertTrue(first, path)
            start = datetime.fromisoformat(first[0].replace("Z", "+00:00"))
            for minutes, label, live in ((30, words[0], True), (70, words[1], False)):
                with self.subTest(page=path, minutes=minutes):
                    ctx = new_context(1280, 900, lang="es" if path.startswith("es/") else "en")
                    errors: list[str] = []
                    try:
                        ctx.clock.set_fixed_time(start + timedelta(minutes=minutes))
                        page = ctx.new_page()
                        page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
                        page.goto(url(path + "/"), wait_until="load", timeout=60_000)
                        page.wait_for_function("() => !!window.GVTime", timeout=10_000)
                        cards = [c for c in page.evaluate(LABELS)]
                        mine = [c for c in cards if c["label"] in words]
                        self.assertTrue(mine, cards)
                        self.assertEqual({(c["label"], c["live"]) for c in mine}, {(label, live)})
                        self.assertEqual(errors, [])
                    finally:
                        ctx.close()


if __name__ == "__main__":
    unittest.main()
