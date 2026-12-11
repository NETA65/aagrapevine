"""Round 46 · an online event whose link is shared on request (a content/events file's `online: zoom` and `contact:` —
the four Grapevine Area Chairs Service Meetings of 2027), in a real browser (tests/browser/__init__.py says how to run
these; the site server, the browser and the helpers are test_site_in_browser.py's; the data, the code and the built pages
on their own: tests/test_r46_events.py).

The checks run on the day's build — such an event's own page, the first one still to come whose hero has the "Ask by
e-mail for the Zoom link" button (data-ev-ask), and /events/ when a card there has it — else (none in the build, or
GV_BROWSER_FIXTURES=1) on pages built from the real templates for a made-up one a month ahead (fixture_pages.build_pages
from site data of its own, `site_data`: its page and /events/, built once for both checks).

  * AskButton  — on a phone at 320 px with 150 % text, in English and Spanish, light and dark: nothing scrolls sideways,
                 the button is in the window above the fold's other actions, its words are the label a screen reader
                 reads ("Ask by e-mail for the Zoom link"), it is an e-mail link to the contact with a subject (mailto:…?subject=),
                 the keyboard reaches it before "Add to calendar", and its focus ring shows.
  * Card       — (round 46's review) the /events/ card's button, English and Spanish: on a phone (390 px, and 320 px
                 with 150 % text) the words it shows ("Ask by e-mail" / "Pedir por correo": what it does, never "Zoom
                 link" — the final review's UX-2) are a part of its accessible name ("Ask by e-mail for the Zoom link" —
                 WCAG 2.5.3 Label in Name: a voice-control user says what they see) and fit the button; from 640 px it
                 shows the whole name.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r46_events -v     (from the tests folder)
"""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from browser.fixture_pages import build_pages, forced, serving
from browser.test_site_in_browser import S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "src" / "_i18n" / "committee.json").read_text(encoding="utf-8"))
SLUG = "zz-r46-ask-for-the-link"


def made_up_event() -> dict:
    """An events.json item of the check's own: on Zoom a month ahead, its link on request (as the sync writes a
    content/events file with `online: zoom` and `contact:` — tests/test_r46_events.py checks that it does)."""
    day = (datetime.now(timezone.utc) + timedelta(days=30)).replace(hour=21, minute=0, second=0, microsecond=0)
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    return {"id": f"ev:manual:{SLUG}", "source": "committee", "kind": "event", "category": "manual",
            "url": f"/events/#{SLUG}", "title": "ZZ Chairs Meeting", "summary": "A test event on Zoom.", "lang": "en",
            "date": iso(day), "status": "ok", "tags": [], "machine": [], "is_new": False,
            "i18n": {"title": {"en": "ZZ Chairs Meeting", "es": "Reunión ZZ de coordinadores"},
                     "summary": {"en": "A test event on Zoom.", "es": "Un evento de prueba por Zoom."},
                     "body_md": {"en": "A test event on Zoom.", "es": "Un evento de prueba por Zoom."}},
            "extra": {"start": iso(day), "end": iso(day + timedelta(hours=1)), "all_day": False, "location": None,
                      "online_url": None, "online": True, "platform": "Zoom", "contact": "zz@example.org", "host": "gv",
                      "slug": SLUG, "body_md": "A test event on Zoom.", "file": f"content/events/{SLUG}.md",
                      "own_i18n": {"title": {"es": "Reunión ZZ de coordinadores"},
                                   "summary": {"es": "Un evento de prueba por Zoom."},
                                   "body_md": {"es": "Un evento de prueba por Zoom."}}}}


def built_page() -> str:
    """The first event page of the day's build (English) whose hero has the ask button, as its path ("" for none)."""
    for f in sorted((S["site"] / "events").glob("*/index.html")):
        if "data-ev-ask" in f.read_text(encoding="utf-8"):
            return f"events/{f.parent.name}/"
    return ""


def built_list() -> bool:
    """The day's /events/ (English and Spanish) has a card with the ask button."""
    return all("data-ev-ask" in (S["site"] / pre / "events" / "index.html").read_text(encoding="utf-8")
               for pre in ("", "es"))


_PAGES: dict = {}


def fixture(case: unittest.TestCase) -> dict:
    """The made-up event's page and /events/, English and Spanish, built once for the module's checks (build_pages)."""
    if not _PAGES:
        data = S["tmp"] / "r46-site-data"
        data.mkdir(exist_ok=True)
        (data / "events.json").write_text(json.dumps({"items": [made_up_event()], "cancelled": []}), encoding="utf-8")
        _PAGES.update(build_pages(case, "events.njk,event-share",
                                  [f"/events/{SLUG}/", f"/es/events/{SLUG}/", "/events/", "/es/events/"],
                                  folder="r46-ask", site_data=data))
    return _PAGES


# where the keyboard is: on the ask button, on the hero's "Add to calendar", elsewhere
FOCUSED = """() => {
  const a = document.activeElement;
  if (!a || a === document.body) return "none";
  if (a.hasAttribute("data-ev-ask")) return "ask";
  return a.closest(".evp-hero-actions details") ? "add" : "other";
}"""
# the focused element's ring: its outline (style, width) and box shadow
RING = "() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, parseFloat(s.outlineWidth), s.boxShadow]; }"
# the words an element shows: its text, without what is not drawn (display: none) or only read out (the sr-only clip)
SHOWN = r"""(el) => {
  const out = [];
  const walk = (n) => {
    for (const c of n.childNodes) {
      if (c.nodeType === 3) { out.push(c.textContent); continue; }
      if (c.nodeType !== 1 || c.tagName.toLowerCase() === "svg") continue;
      const s = getComputedStyle(c), r = c.getBoundingClientRect();
      if (s.display === "none" || s.visibility === "hidden" || (s.position === "absolute" && r.width <= 1 && r.height <= 1)) continue;
      walk(c);
    }
  };
  walk(el);
  return out.join("").replace(/\s+/g, " ").trim();
}"""


class AskButton(unittest.TestCase):
    def check(self, path: str) -> None:
        problems = []
        for lang in ("en", "es"):
            for theme in ("light", "dark"):
                ctx = new_context(320, 700, lang=lang, theme=theme, prefs={"text": 150})
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                    page.wait_for_timeout(300)
                    where = f"/{'es/' if lang == 'es' else ''}{path} ({theme})"
                    r = page.evaluate(SIDEWAYS)
                    if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                        problems.append(f"{where}: scrolls {r['moved']} px sideways: {r['wide']}")
                    ask = page.locator("a[data-ev-ask]")
                    self.assertEqual(ask.count(), 1, where)
                    label = WORDS["committee.events.ask_link"][lang].replace("{platform}", "Zoom")
                    # its words are its name for a screen reader too
                    self.assertEqual(page.get_by_role("link", name=label, exact=True).count(), 1, where)
                    href = ask.get_attribute("href")
                    self.assertRegex(href, r"^mailto:[^?\s]+@[^?\s]+\?subject=\S+$", where)
                    box = ask.bounding_box()
                    self.assertTrue(box and box["x"] >= 0 and box["x"] + box["width"] <= 320 + 0.5, f"{where}: {box}")
                    add = page.locator(".evp-hero-actions summary").first
                    self.assertLess(box["y"], add.bounding_box()["y"] + 1, f"{where}: before Add to calendar")
                    # the keyboard: from the top, Tab reaches it — before Add to calendar — and its ring shows
                    page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
                    order = []
                    for _ in range(60):
                        page.keyboard.press("Tab")
                        now = page.evaluate(FOCUSED)
                        order.append(now)
                        if now in ("ask", "add"):
                            break
                    self.assertEqual(order[-1], "ask", f"{where}: Tab reached {order[-1]} first")
                    ring = page.evaluate(RING)
                    self.assertTrue(ring[0] != "none" and ring[1] > 0 or ring[2] not in ("", "none"),
                                    f"{where}: no focus ring {ring}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_ask_button_on_a_phone(self):
        path = "" if forced() else built_page()
        if path:
            self.check(path)
            return
        with serving(fixture(self)):
            self.check(f"events/{SLUG}/")


class Card(unittest.TestCase):
    def check(self) -> None:
        for lang in ("en", "es"):
            label = WORDS["committee.events.ask_link"][lang].replace("{platform}", "Zoom")
            # (a phone's words say what it does — "Ask by e-mail", never "Zoom link": round 46's final review UX-2)
            short = WORDS["committee.events.ask_link_short"][lang]
            for width, prefs, shows in ((390, None, short), (320, {"text": 150}, short), (1024, None, label)):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/")
                    page.wait_for_timeout(300)
                    where = f"/{'es/' if lang == 'es' else ''}events/ at {width}px{' 150 %' if prefs else ''}"
                    ask = page.locator("li[data-group] a[data-ev-ask]").first
                    ask.scroll_into_view_if_needed()
                    seen = ask.evaluate(SHOWN)
                    self.assertEqual(seen, shows, where)
                    # its accessible name (the aria snapshot's: - link "Ask by e-mail for the Zoom link") holds the words shown
                    snap = ask.aria_snapshot()
                    self.assertIn(f'link "{label}"', snap, f"{where}: {snap}")
                    self.assertIn(seen.casefold(), label.casefold(), f"{where}: {seen!r} is not in the name {label!r}")
                    # what voice control does with the words: the link is found by them
                    card = page.locator("li[data-group]").filter(has=page.locator("a[data-ev-ask]")).first
                    self.assertEqual(card.get_by_role("link", name=seen).count(), 1, f"{where}: no link named with {seen!r}")
                    # the words fit the button (no clipped or overflowing text)
                    fits = ask.evaluate("(a) => a.scrollWidth <= a.clientWidth + 1")
                    self.assertTrue(fits, f"{where}: the button's words overflow it")
                    r = page.evaluate(SIDEWAYS)
                    self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"{where}: scrolls sideways {r['wide']}")
                    page.close()
                finally:
                    ctx.close()

    def test_the_cards_button_shows_words_of_its_name(self):
        if not forced() and built_list():
            self.check()
            return
        with serving(fixture(self)):
            self.check()


if __name__ == "__main__":
    unittest.main()
