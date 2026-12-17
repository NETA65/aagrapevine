"""The version the committee meeting's presentation opens on, in a real browser on the built site (tests/browser/
__init__.py says how to run these; they share test_site_in_browser.py's site server and browser):

  * DefaultVersion — on a device where no version was ever chosen, a week before a meeting the site lists no guest
                     speaker for (December 16, 2026: config/site.yml `meeting.speakers`), the deck opens on "No
                     guest speaker": no guest speaker's slide in the overview (never "Welcome to our guest speaker
                     · none tonight"), Customize → Version has it picked and says it was chosen for you, in
                     English and in Spanish — and nothing is stored for it. A version picked there (the first one)
                     is kept: after a reload the deck opens on it, without that line; picking "No guest speaker"
                     again is none chosen (nothing stored, "Chosen for you" back). Reloaded at 8:02 PM, after the
                     meeting, the deck shows the slides it showed at 7:58 PM. A week before a meeting with a guest
                     speaker listed (January 20, 2027), the first version, with the speaker's slide. (Round 38) The
                     deck's card on /orientation/ says the number of slides the deck opens with, before and after
                     the moment its version changes by itself (the card swaps its line then).
The offline side (the core, the real deck at fixed clocks): tests/test_presentations_default_version.py.

Nothing here depends on today's date: the browser's clock (Playwright's) is stopped a week before meetings taken
from the built deck's own paperwork rows (the build's settings). When the built deck lists no meeting ahead without a
guest speaker (from December 17, 2026), or none with one, the deck and /orientation/ are built from the real templates
with a guest speaker list of the test's own and served in their place (tests/browser/fixture_pages.py, since round 39:
before, these checks skipped themselves; GV_BROWSER_FIXTURES=1 uses them on any day).
"""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone

from .fixture_pages import DECK_JSON, forced, meeting_pages, serving
from .test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401 (its site server)

STATE_KEY = "gv-presentations-v1"
DECK = "committee-meeting"
SPEAKER_TITLE = "Welcome to our guest speaker"


def built_deck() -> dict:
    return json.loads((S["site"] / "orientation" / "presentations" / f"{DECK}.json").read_text(encoding="utf-8"))


def ahead(deck: dict, no_speaker: bool) -> dict | None:
    """The deck's first meeting after it was built without a guest speaker (no_speaker), or with one — a meeting being
    the deck's own until the midnight after it ("over"), as fixture_pages.meeting_pages counts it: built on a meeting
    night after 7 PM, tonight's is still the next one."""
    return next((r for r in deck["paperwork"]["meetings"] if r["over"] > deck["built"]
                 and (r.get("no_speaker") if no_speaker else (r.get("speaker") or {}).get("name"))), None)


def week_before(iso: str) -> str:
    return (datetime.fromisoformat(iso.replace("Z", "+00:00")) - timedelta(days=7)).astimezone(timezone.utc).isoformat()


def stored(page) -> dict | None:
    return page.evaluate("(k) => JSON.parse(localStorage.getItem(k) || 'null')", STATE_KEY)


class DefaultVersion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # the day's deck when it lists a meeting ahead without a guest speaker AND one with one (until December 16,
        # 2026: then the last one without); else the deck and /orientation/ built from the real templates with a guest
        # speaker list of the test's own, served in their place while this class runs (fixture_pages.meeting_pages —
        # since round 39; these tests skipped themselves before)
        cls.deck, cls.serving = built_deck(), None
        if forced() or not (ahead(cls.deck, True) and ahead(cls.deck, False)):
            pages = meeting_pages(unittest.TestCase())
            cls.deck = json.loads(pages[S["server"].prefix.rstrip("/") + DECK_JSON].read_text(encoding="utf-8"))
            cls.serving = serving(pages)
            cls.serving.__enter__()

    @classmethod
    def tearDownClass(cls):
        if cls.serving is not None:
            cls.serving.__exit__(None, None, None)

    def meeting(self, no_speaker: bool) -> dict:
        row = ahead(self.deck, no_speaker)
        self.assertIsNotNone(row, "the deck lists a meeting ahead " + ("without a guest speaker" if no_speaker else "with one"))
        return row

    def overview_titles(self, ctx, lang: str, errors: list) -> list[str]:
        page = open_page(ctx, ("es/" if lang == "es" else "") + f"orientation/?present={DECK}&mode=overview", errors)
        page.locator("[data-gvp-ov-grid] .gvp-thumb").first.wait_for(timeout=30_000)
        titles = page.locator("[data-gvp-ov-grid] .gvp-thumb .gvp-slide").all_inner_texts()
        page.close()
        return titles

    def version_panel(self, ctx, lang: str, errors: list):
        page = open_page(ctx, ("es/" if lang == "es" else "") + f"orientation/?present={DECK}&mode=customize", errors)
        page.locator("[data-gvp-drawer]").wait_for(state="visible", timeout=30_000)
        page.locator('[data-gvp-tab="version"]').click()
        page.locator('[data-gvp-panel="version"] .gvp-radios').wait_for(timeout=10_000)
        return page

    def checked(self, page) -> str:
        return page.locator('[data-gvp-panel="version"] input[name="gvp-preset"]:checked').get_attribute("value")

    def test_a_meeting_without_a_guest_speaker(self):
        row = self.meeting(no_speaker=True)
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                ctx.clock.set_fixed_time(week_before(row["start"]))
                titles = self.overview_titles(ctx, lang, errors)
                self.assertTrue(titles, lang)
                self.assertFalse([t for t in titles if SPEAKER_TITLE in t or "none tonight" in t], (lang, titles))
                page = self.version_panel(ctx, lang, errors)
                self.assertEqual(self.checked(page), "no-speaker", lang)
                note = page.locator("[data-gvp-version-auto]")
                self.assertEqual(note.count(), 1, lang)
                text = note.inner_text()
                if lang == "en":
                    self.assertIn("Chosen for you: the Meetings page lists no guest speaker for " + row["label"], text)
                    self.assertIn("“No guest speaker (about 60 minutes)”", text)
                else:
                    self.assertIn("Elegida para ti", text)
                    self.assertIn(row["label_es"], text)
                    self.assertIn("«Sin orador(a) invitado(a) (unos 60 minutos)»", text)
                self.assertNotIn("pres.", text)
                self.assertFalse(((stored(page) or {}).get("decks") or {}).get(DECK, {}).get("preset"),
                                 "the default is not stored as a choice")
                # the first version picked is the presenter's: kept after a reload, without "Chosen for you"
                if lang == "en":
                    page.locator('[data-gvp-panel="version"] input[value="full"]').check()
                    self.assertEqual(stored(page)["decks"][DECK]["preset"], "full")
                    page.close()
                    page = self.version_panel(ctx, lang, errors)
                    self.assertEqual(self.checked(page), "full")
                    self.assertEqual(page.locator("[data-gvp-version-auto]").count(), 0)
                    page.close()
                    titles = self.overview_titles(ctx, lang, errors)
                    self.assertTrue([t for t in titles if SPEAKER_TITLE in t], titles)
                    # …and picking the one the deck opens on by itself is none chosen again: "Chosen for you"
                    page = self.version_panel(ctx, lang, errors)
                    page.locator('[data-gvp-panel="version"] input[value="no-speaker"]').check()
                    self.assertFalse(((stored(page) or {}).get("decks") or {}).get(DECK, {}).get("preset"),
                                     "the deck's default is never pinned by a pick")
                    self.assertEqual(page.locator("[data-gvp-version-auto]").count(), 1)
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_reload_after_the_meeting(self):
        """The chair at 7:58 PM, then the page reloaded at 8:02 PM (the meeting over, its day not: the speaker facts
        are tonight's until midnight): the same slides, never the guest speaker's back with "none tonight"."""
        row = self.meeting(no_speaker=True)
        errors: list[str] = []
        seen = []
        for minutes in (58, 62):
            ctx = new_context(1280, 900, lang="en")
            try:
                at = (datetime.fromisoformat(row["start"].replace("Z", "+00:00")) + timedelta(minutes=minutes))
                ctx.clock.set_fixed_time(at.astimezone(timezone.utc).isoformat())
                seen.append(self.overview_titles(ctx, "en", errors))
            finally:
                ctx.close()
        self.assertEqual(seen[1], seen[0])
        self.assertFalse([t for t in seen[1] if SPEAKER_TITLE in t or "none tonight" in t], seen[1])
        self.assertEqual(errors, [])

    def test_the_card_counts_the_slides_the_deck_opens_on(self):
        """The deck's card on /orientation/ (round 38: it said "23 slides" while the deck opened at "1 / 21") says the
        number of slides the deck opens with — a minute before the moment its version changes by itself (the card's
        first state ends then: data-gv-expire, the midnight after a meeting without a guest speaker) and a minute
        after it, when the page has swapped in the card's second state; a card with one state, a minute after the
        build. English and Spanish. The clocks come from the built card itself: nothing depends on today."""
        errors: list[str] = []
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_page(ctx, pre + "orientation/", errors)
                moment = page.evaluate(f"""() => {{ const s = document.querySelector('#pres-{DECK} .o101-pres-head [data-gv-expire]');
                    return s ? s.getAttribute('data-gv-expire') : ''; }}""")
                page.close()
            finally:
                ctx.close()
            if self.serving is not None:
                # the test's own speakers (fixture_pages.meeting_pages): the next meeting has none, the one after it
                # one — the card's two states, always
                self.assertTrue(moment, f"{lang}: the card of the deck built with the test's own speakers has two states")
            if moment:
                t = datetime.fromisoformat(moment.replace("Z", "+00:00"))
                clocks = [t - timedelta(minutes=1), t + timedelta(minutes=1)]
            else:
                clocks = [datetime.fromisoformat(self.deck["built"].replace("Z", "+00:00")) + timedelta(minutes=1)]
            for at in clocks:
                with self.subTest(lang=lang, at=at.isoformat()):
                    ctx = new_context(1280, 900, lang=lang)
                    try:
                        ctx.clock.set_fixed_time(at.astimezone(timezone.utc).isoformat())
                        page = open_page(ctx, pre + "orientation/", errors)
                        heads = page.locator(f"#pres-{DECK} .o101-pres-head .eyebrow").evaluate_all(
                            "(els) => els.filter((e) => e.getClientRects().length).map((e) => e.textContent.trim())")
                        self.assertEqual(len(heads), 1, heads)
                        page.close()
                        page = open_page(ctx, pre + f"orientation/?present={DECK}", errors)
                        count = page.locator("[data-gvp-count]")
                        count.filter(has_text="1 /").wait_for(timeout=30_000)
                        total = count.inner_text().split("/")[1].strip()
                        self.assertRegex(heads[0], rf"· {total} (?:slides|diapositivas)$")
                    finally:
                        ctx.close()
        self.assertEqual(errors, [])

    def test_a_meeting_with_a_guest_speaker(self):
        row = self.meeting(no_speaker=False)
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            ctx.clock.set_fixed_time(week_before(row["start"]))
            titles = self.overview_titles(ctx, "en", errors)
            self.assertTrue([t for t in titles if SPEAKER_TITLE in t], titles)
            page = self.version_panel(ctx, "en", errors)
            self.assertEqual(self.checked(page), "full")
            self.assertEqual(page.locator("[data-gvp-version-auto]").count(), 0)
        finally:
            ctx.close()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
