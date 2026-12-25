"""Round 39 · accessibility, CSS and print fixes in a real browser (tests/browser/__init__.py says how to run these; the
site server, the browser and the helpers are test_site_in_browser's). The CSS and the templates on their own:
tests/test_r39_a11y.py.

  * ChipClick     — a tap at 390px and a click at 853px on a chip at a row's faded edge work the first time: the
                    row does not move under them (a filter chip toggles, a month link opens).
  * ChipFocus     — keyboard focus in a row that scrolls sideways (a chip row, the committee pages' sub-nav) is
                    never left under the row's faded edges (app.js): Tab forward and back on /events/, /meetings/,
                    /about/, /contribute/ and (round 40) /es/games/ on a phone (390px, English and Spanish; 320px at
                    150 % text) and on an 853px laptop — each focused chip at least 90 % in the clear (a chip wider
                    than the clear middle covers all of it, its start in sight). The rows still start flush left,
                    the sub-nav with the page you are on in sight. (0 of 131px of "Committee" was in sight at 853px.)
  * PreviewName   — the committee pages' preview dialog on a phone: the link it focuses first is named "Open" /
                    "Abrir" (only its icon shows there; it had no name), the note under the preview shows Open's
                    icon. (Round 41) The Documents page's own preview (the Portfolio's files open there): it focuses
                    its named Close button, every link in it has a name, Esc gives the focus back to the card.
  * FieldRing     — text boxes and dropdowns (main.css input, the search and Documents boxes) draw the site's 3px focus
                    ring, at least 3 : 1 against what is around it, in light and dark (a faint halo at 30–35 % it was).
  * DisabledRing  — a button that is aria-disabled but keeps keyboard focus (Monthly's "Move up" on the first section,
                    the Tracker's) draws its focus ring in full (3 : 1 at least), not faded with the button.
  * HighContrast  — Windows High Contrast (forced colours): the committee sub-nav marks the page you are on (a frame
                    and an underline: the blue fill was all it had), and the solid buttons have an edge.
  * OnPaper       — printed: the committee sub-nav and Events' month jumps are left out, the chip rows that stay
                    (Meetings' AA offices) wrap inside the sheet — nothing wider than the paper (Meetings printed at
                    two thirds of its size: the browser shrank it to fit the row) — and the page's last section ends
                    1rem above the footer's notice.
  * SmallPhone    — at 150 % text on a 320px phone (relaxed spacing too): the Bingo builder's "How many cards"
                    stepper fits (its + ended 20px off the screen) and the search results never scroll sideways, the
                    search box keeping at least 120px for the words typed (78px it had); at 100–150 % the builder's
                    "Choose squares yourself" keeps whole words, also with a square chosen by hand (its count beside
                    it left the title 0px at 150 %, and covered "squares" at 100 %).

    GV_BROWSER_SITE=_site python -m unittest browser.test_r39_a11y -v     (from the tests folder)
"""
from __future__ import annotations

import io
import unittest

from browser.test_r38_large_text import SPLIT_WORDS
from browser.test_site_in_browser import (S, SIDEWAYS, contrast, episode_search, new_context, open_page,  # noqa: F401
                                          ring_contrast, setUpModule, tearDownModule, url)

# ----------------------------------------------------------------------------------------------- chip focus
# The focused element, when it is inside a row that scrolls sideways: how much of it is clear of the row's fades —
# a chip row's are as wide as its padding-right (the left one once scrolled: .is-scrolled), the sub-nav's 2.5rem, at most a
# tenth of the row and no more than what is hidden on that side (committee.css) — and how wide the clear middle is.
IN_ROW = r"""async () => {
  // (two frames later: the row's scroll event has set its fade classes — what the visitor sees)
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const row = el.closest('.chip-row, .chip-row-nowrap, .cm-subnav-scroll');
  if (!row) return { out: true };
  const cs = getComputedStyle(row);
  if (cs.overflowX === 'visible' || row.scrollWidth <= row.clientWidth + 1) return { out: true };
  const nav = row.classList.contains('cm-subnav-scroll');
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  let item = el; while (item.parentElement !== row) item = item.parentElement;
  const rr = row.getBoundingClientRect(), er = item.getBoundingClientRect();
  const fade = nav ? Math.min(2.5 * rem, row.clientWidth / 10) : parseFloat(cs.paddingRight);
  let l = rr.left + row.clientLeft, r = l + row.clientWidth;
  if (nav) { l += Math.min(fade, row.scrollLeft); r -= Math.min(fade, row.scrollWidth - row.clientWidth - row.scrollLeft); }
  else { if (row.classList.contains('is-scrolled')) l += fade; r -= fade; }
  r = Math.min(r, document.documentElement.clientWidth);
  const what = (el.getAttribute('aria-label') || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40);
  return { what, row: nav ? 'sub-nav' : (row.getAttribute('aria-label') || row.className.split(' ')[0]),
           clear: Math.max(0, Math.min(er.right, r) - Math.max(er.left, l)), w: er.width, band: r - l,
           startSeen: er.left >= l - 1 && er.left < r };
}"""
ROWS_AT_LOAD = r"""() => [...document.querySelectorAll('.chip-row, .chip-row-nowrap, .cm-subnav-scroll')]
  .filter((r) => r.getClientRects().length && r.scrollWidth > r.clientWidth + 1 && getComputedStyle(r).overflowX !== 'visible')
  .map((r) => { const cur = r.querySelector('.is-current'), rr = r.getBoundingClientRect(), c = cur && cur.getBoundingClientRect();
    return { nav: r.classList.contains('cm-subnav-scroll'), left: Math.round(r.scrollLeft),
             current: c ? c.left >= rr.left - 1 && c.right <= rr.right + 1 : null }; })"""


class ChipFocus(unittest.TestCase):
    def walk(self, width: int, lang: str, path: str, prefs: dict | None = None) -> tuple[list, int]:
        """Tab forward through the page; each time the focus leaves a scrolling row, Shift+Tab back through that row
        (from its far end: the chips off to the left) and Tab out again — every element focused in a row, each way."""
        ctx = new_context(width, 800, lang=lang, prefs=prefs)
        try:
            page = open_page(ctx, ("es/" if lang == "es" else "") + path)
            page.wait_for_timeout(300)
            hidden, seen = [], set()
            for r in page.evaluate(ROWS_AT_LOAD):
                if r["nav"] and not r["current"]:
                    hidden.append("at load: the sub-nav does not show the page you are on")
                if not r["nav"] and r["left"] != 0:
                    hidden.append(f"at load: a chip row starts {r['left']}px scrolled, not flush left")

            def check(key: str):
                v = page.evaluate(IN_ROW)
                if not v or v.get("out"):
                    return v
                if (key, v["what"], v["row"]) not in seen:
                    seen.add((key, v["what"], v["row"]))
                    need = min(0.9 * v["w"], v["band"] - 2)
                    if v["clear"] < need or not v["startSeen"]:
                        hidden.append(f"{key} “{v['what']}” ({v['row']}): {v['clear']:.0f} of {v['w']:.0f}px clear "
                                      f"of the fades (clear middle {v['band']:.0f}px)")
                return v

            in_row = 0                                   # (how many steps the focus has been in the current row)
            for i in range(160):
                page.keyboard.press("Tab")
                v = check("Tab")
                if not v and i > 5:
                    break                                # (past the end of the page)
                if v and not v.get("out"):
                    in_row += 1
                    continue
                if in_row:                               # just left a row: back through it, then out again
                    back = min(in_row, 12)
                    for _ in range(back):
                        page.keyboard.press("Shift+Tab")
                        check("Shift+Tab")
                    for _ in range(back):
                        page.keyboard.press("Tab")
                    in_row = 0
            return hidden, len(seen)
        finally:
            ctx.close()

    def test_a_focused_chip_is_clear_of_the_fades(self):
        problems, checked = [], 0
        for width, lang, path, prefs in ((390, "en", "events/", None), (390, "es", "events/", None),
                                         (853, "en", "events/", None), (390, "en", "meetings/", None),
                                         (390, "es", "meetings/", None), (390, "en", "about/", None),
                                         (390, "es", "contribute/", None), (320, "en", "events/", {"text": 150}),
                                         (390, "es", "games/", None)):
            with self.subTest(width=width, lang=lang, page=path, prefs=prefs):
                hidden, n = self.walk(width, lang, path, prefs)
                checked += n
                problems += [f"{width}px /{lang} {path}{' ' + str(prefs) if prefs else ''}: {h}" for h in hidden]
        self.assertGreater(checked, 40, "chips in scrolling rows were focused (else nothing was checked)")
        self.assertEqual(problems, [])


# A chip in a scrolling row that sits partly under the row's right fade, in sight (the first one, in the row that
# holds `inside`): its row's index, its own index in the row, where to press (a little inside its visible start).
PARTLY_FADED = r"""(inside) => {
  const rows = [...document.querySelectorAll('.chip-row, .chip-row-nowrap, .cm-subnav-scroll')];
  for (let ri = 0; ri < rows.length; ri++) {
    const row = rows[ri];
    if (!row.closest(inside) || !row.getClientRects().length || row.scrollWidth <= row.clientWidth + 1
        || getComputedStyle(row).overflowX === 'visible') continue;
    const rr = row.getBoundingClientRect(), nav = row.classList.contains('cm-subnav-scroll');
    const fade = nav ? Math.min(2.5 * parseFloat(getComputedStyle(document.documentElement).fontSize), row.clientWidth / 10) : parseFloat(getComputedStyle(row).paddingRight);
    const chips = [...row.querySelectorAll('a, button')];
    for (let ci = 0; ci < chips.length; ci++) {
      const r = chips[ci].getBoundingClientRect(), right = Math.min(rr.right, document.documentElement.clientWidth);
      if (r.left < right - fade - 12 && r.right > right - fade + 4)
        return { ri, ci, x: Math.max(r.left, rr.left) + 6, y: r.top + r.height / 2, left: row.scrollLeft,
                 pressed: chips[ci].getAttribute('aria-pressed'), href: chips[ci].getAttribute('href'),
                 what: chips[ci].textContent.replace(/\s+/g, ' ').trim() };
    }
  }
  return null;
}"""
AFTER = r"""([ri, ci]) => { const row = document.querySelectorAll('.chip-row, .chip-row-nowrap, .cm-subnav-scroll')[ri];
  const chip = row.querySelectorAll('a, button')[ci];
  return { left: row.scrollLeft, pressed: chip.getAttribute('aria-pressed'), hash: location.hash }; }"""


class ChipClick(unittest.TestCase):
    """A tap or a click on a chip at a row's faded edge works the first time: the focus it gives (as the finger or the
    button goes down) is not keyboard focus, so the row does not move under it (it did: the tap landed on the row —
    the filter did not toggle, the month link did not open)."""

    def find(self, page, inside: str):
        page.evaluate("(s) => { const el = document.querySelector(s); "
                      "window.scrollTo(0, window.scrollY + el.getBoundingClientRect().top - 200); }", inside)
        page.wait_for_timeout(300)
        c = page.evaluate(PARTLY_FADED, inside)
        if c is None:
            self.skipTest(f"no chip at the faded edge of a row in {inside} in this build")
        return c

    def test_a_tap_on_a_phone_toggles_the_filter(self):
        ctx = S["browser"].new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                       reduced_motion="reduce", service_workers="block", timezone_id="America/Chicago",
                                       locale="en-US")
        try:
            page = open_page(ctx, "events/")
            page.wait_for_timeout(300)
            c = self.find(page, '[role="group"].chip-row')
            page.touchscreen.tap(c["x"], c["y"])
            page.wait_for_timeout(300)
            a = page.evaluate(AFTER, [c["ri"], c["ci"]])
            self.assertEqual(a["left"], c["left"], f"the row moved under the tap on “{c['what']}”")
            self.assertNotEqual(a["pressed"], c["pressed"], f"the tap on “{c['what']}” toggled the filter")
        finally:
            ctx.close()

    def test_a_click_on_a_laptop_opens_the_month(self):
        ctx = new_context(853, 800)
        try:
            page = open_page(ctx, "events/")
            page.wait_for_timeout(300)
            c = self.find(page, ".ev-months")
            self.assertTrue((c["href"] or "").startswith("#"), f"“{c['what']}” jumps to a place on the page")
            page.mouse.click(c["x"], c["y"])
            page.wait_for_timeout(300)
            a = page.evaluate(AFTER, [c["ri"], c["ci"]])
            self.assertEqual(a["hash"], c["href"][c["href"].index("#"):], f"the click on “{c['what']}” opened its month")
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- preview dialog
class PreviewName(unittest.TestCase):
    def test_the_first_link_has_a_name_on_a_phone(self):
        for lang, word in (("en", "Open"), ("es", "Abrir")):
            with self.subTest(lang=lang):
                ctx = new_context(390, 800, lang=lang)
                try:
                    page = None
                    # (the Portfolio's files open in the Documents page's own dialog since round 41: the test below)
                    for path in ("events/", "meetings/"):
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        if page.locator("[data-cm-preview]:visible").count():
                            break
                        page.close()
                        page = None
                    if page is None:
                        self.skipTest("no document or flyer to preview in this build")
                    trigger = page.locator("[data-cm-preview]:visible").first
                    trigger.scroll_into_view_if_needed()
                    trigger.click()
                    page.wait_for_function("document.getElementById('cm-preview').open", timeout=5000)
                    page.wait_for_timeout(200)
                    focus = page.evaluate("""() => { const a = document.activeElement;
                      return { open: a.matches('[data-cm-open]'),
                               shown: [...a.querySelectorAll('span')].some((s) => s.getBoundingClientRect().width > 1) }; }""")
                    self.assertTrue(focus["open"], "the dialog focuses its Open link first")
                    self.assertFalse(focus["shown"], "on a phone only its icon shows (the title keeps the room)")
                    snap = page.locator("#cm-preview").aria_snapshot()
                    self.assertIn(f'link "{word}"', snap)
                    self.assertNotRegex(snap, r"- link:\s*\n", "every link of the dialog has a name")
                    self.assertEqual(page.locator("#cm-preview > div > p svg").count(), 1, "the note shows Open's icon")
                finally:
                    ctx.close()

    def test_the_documents_dialog_names_its_buttons_on_a_phone(self):
        # /documents/ (the Library and the Portfolio in one page, round 41) has ONE preview, library.js's #lib-preview:
        # a committee file's Preview opens it. On a phone its header's Open and Download hide (the title keeps the
        # room): the Open at its foot is the one, and it has its name; the dialog starts on its named Close button.
        for lang, word, close in (("en", "Open", "Close"), ("es", "Abrir", "Cerrar")):
            with self.subTest(lang=lang):
                ctx = new_context(390, 800, lang=lang)
                try:
                    # (the committee's files: Source "NETA 65" — the list the script draws once its index is in)
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "documents/?src=neta")
                    # (the list the script drew — its cards are .is-fresh —, so the card clicked stays on the page)
                    page.wait_for_function("document.querySelector('#lib-results .lib-card.is-fresh, #lib-empty:not([hidden])')",
                                           timeout=20_000)
                    trigger = page.locator(".lib-results [data-lib-preview]:visible").first
                    if not page.locator(".lib-results [data-lib-preview]:visible").count():
                        self.skipTest("no committee file to preview in this build")
                    trigger.scroll_into_view_if_needed()
                    trigger.click()
                    page.wait_for_function("document.getElementById('lib-preview').open", timeout=5000)
                    page.wait_for_function("document.activeElement && document.activeElement.matches('[data-lib-close]')",
                                           timeout=5000)
                    self.assertEqual(page.evaluate("document.activeElement.getAttribute('aria-label')"), close)
                    snap = page.locator("#lib-preview").aria_snapshot()
                    self.assertIn(f'link "{word}"', snap)
                    self.assertIn(f'button "{close}"', snap)
                    self.assertNotRegex(snap, r"- link:\s*\n", "every link of the dialog has a name")
                    self.assertNotRegex(snap, r"- button:\s*\n", "every button of the dialog has a name")
                    page.keyboard.press("Escape")
                    page.wait_for_function("!document.getElementById('lib-preview').open", timeout=5000)
                    page.wait_for_function("document.activeElement && document.activeElement.matches('[data-lib-preview]')",
                                           timeout=5000)
                finally:
                    ctx.close()


# ----------------------------------------------------------------------------------------------- focus rings
def _ring(test, page, sel: str, label: str, failures: list, measured: list, keyboard: bool = True):
    """Focus `sel` as a keyboard user does and measure its ring's band, focused against not focused."""
    from PIL import Image
    page.evaluate("(s) => { if (document.activeElement) document.activeElement.blur(); "     # (Search focuses its box)
                  "document.querySelector(s).scrollIntoView({ block: 'center' }); }", sel)
    page.wait_for_timeout(150)
    box = page.evaluate("(s) => { const r = document.querySelector(s).getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }", sel)
    clip = {"x": max(0, box["x"] - 16), "y": max(0, box["y"] - 16), "width": box["width"] + 32, "height": box["height"] + 32}
    shot = lambda: Image.open(io.BytesIO(page.screenshot(clip=clip, animations="disabled"))).convert("RGB")
    before = shot()
    if keyboard:
        page.keyboard.press("Shift")                     # (the browser shows focus rings for the keyboard)
    page.evaluate("(s) => document.querySelector(s).focus()", sel)
    page.wait_for_timeout(100)                           # (read a frame later: at once a field still had the UA's offset)
    f = page.evaluate("""(s) => { const el = document.querySelector(s);
      const cs = getComputedStyle(el), r = el.getBoundingClientRect();
      return { visible: el.matches(':focus-visible'), style: cs.outlineStyle, width: parseFloat(cs.outlineWidth) || 0,
               offset: parseFloat(cs.outlineOffset) || 0, radius: parseFloat(cs.borderTopLeftRadius) || 0, opacity: cs.opacity,
               box: { x: r.x - Math.max(0, r.x - 16), y: r.y - Math.max(0, r.y - 16), width: r.width, height: r.height } }; }""", sel)
    if not f["visible"] or f["style"] == "none" or f["width"] < 3:
        failures.append(f"{label}: no 3px focus ring ({f['style']} {f['width']}px)")
        return f
    ratio, n = ring_contrast(shot(), before, f["box"], f["offset"], f["width"], f["radius"])
    measured.append(f"{label}: {ratio:.2f}")
    if n < 20 or ratio < 3.0:
        failures.append(f"{label}: {ratio:.2f} : 1 over {n} pixels")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    return f


class FieldRing(unittest.TestCase):
    def test_text_boxes_and_dropdowns_draw_the_ring(self):
        failures, measured = [], []
        for theme in ("light", "dark"):
            for width, path, sel in ((1280, "search/", "#ss-q"), (390, "documents/", "#lib-q"), (1280, "games/bingo/", "#bgo-title"),
                                     (1280, "events/", "select.input[data-ev-facet]"), (1280, "monthly/", "#rp-district")):
                ctx = new_context(width, 800, theme=theme)
                try:
                    page = open_page(ctx, path)
                    if not page.locator(sel).count():
                        if "data-ev-facet" in sel:              # (the day's events: a menu shows only with 2+ choices)
                            continue
                        failures.append(f"/{path}: nothing matches {sel}")
                        continue
                    page.evaluate("(s) => { const d = document.querySelector(s).closest('details'); if (d) d.open = true; }", sel)
                    _ring(self, page, sel, f"/{path} {sel} {theme}", failures, measured)
                finally:
                    ctx.close()
        self.assertEqual(failures, [], "measured: " + "; ".join(measured))


class DisabledRing(unittest.TestCase):
    def test_the_ring_is_drawn_in_full(self):
        failures, measured = [], []
        for theme in ("light", "dark"):
            ctx = new_context(1280, 800, theme=theme)
            try:
                page = open_page(ctx, "monthly/")
                page.wait_for_selector('.rp-icon-btn[aria-disabled="true"]', state="attached", timeout=10_000)
                sel = '.rp-icon-btn[aria-disabled="true"]'
                f = _ring(self, page, sel, f"/monthly/ Move up, {theme}", failures, measured)
                self.assertEqual(f["opacity"], "1", "the button itself is not faded: its ring would fade with it")
                self.assertEqual(page.evaluate("(s) => getComputedStyle(document.querySelector(s + ' > svg')).opacity", sel),
                                 "0.3", "its arrow is (aria-disabled: nowhere to move)")
                # the Tracker's settings: the first category's "Move up"
                page = open_page(ctx, "tracker/#settings")
                page.wait_for_selector("#xp-panel-settings", state="visible", timeout=15_000)
                chip = page.locator("#xp-panel-settings button.chip", has_text="Categories")
                chip.first.click()
                page.wait_for_selector('.xp-icon-btn[aria-disabled="true"]', timeout=10_000)
                f = _ring(self, page, '.xp-icon-btn[aria-disabled="true"]', f"/tracker/ Move up, {theme}", failures, measured)
                self.assertEqual(f["opacity"], "1")
            finally:
                ctx.close()
        self.assertEqual(failures, [], "measured: " + "; ".join(measured))


# ----------------------------------------------------------------------------------------------- forced colours
SUBNAV = r"""() => [...document.querySelectorAll('.cm-subnav-link')].map((a) => { const cs = getComputedStyle(a), s = a.querySelector('span');
  return { current: a.getAttribute('aria-current') === 'page', outline: cs.outlineStyle, width: parseFloat(cs.outlineWidth) || 0,
           underline: getComputedStyle(s).textDecorationLine }; })"""


class HighContrast(unittest.TestCase):
    def test_the_current_tab_and_the_solid_buttons(self):
        for lang, path in (("en", "events/"), ("es", "meetings/")):
            with self.subTest(lang=lang, page=path):
                ctx = new_context(1280, 800, lang=lang)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                    page.emulate_media(forced_colors="active")
                    page.wait_for_timeout(100)
                    tabs = page.evaluate(SUBNAV)
                    cur = [t for t in tabs if t["current"]]
                    self.assertEqual(len(cur), 1, tabs)
                    self.assertEqual((cur[0]["outline"], cur[0]["underline"]), ("solid", "underline"), cur[0])
                    self.assertGreaterEqual(cur[0]["width"], 2)
                    for t in tabs:
                        if not t["current"]:
                            self.assertEqual((t["outline"], t["underline"]), ("none", "none"), "only the current tab is marked")
                    edges = page.evaluate("""() => [...document.querySelectorAll('.btn-primary, .btn-lv, .btn-light')]
                      .filter((b) => b.getClientRects().length).map((b) => { const cs = getComputedStyle(b);
                        return [b.textContent.trim().slice(0, 30), cs.borderTopStyle, parseFloat(cs.borderTopWidth)]; })""")
                    self.assertTrue(edges, "solid buttons on the page")
                    self.assertEqual([e for e in edges if e[1] != "solid" or e[2] < 1], [], "every solid button has an edge")
                finally:
                    ctx.close()
        ctx = new_context(1280, 800)                      # (and none of it without forced colours)
        try:
            page = open_page(ctx, "events/")
            self.assertEqual({(t["outline"], t["underline"]) for t in page.evaluate(SUBNAV)}, {("none", "none")})
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.btn-primary')).borderTopWidth"), "0px")
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- print
PRINTED = r"""() => {
  const W = document.documentElement.clientWidth, shown = (s) => [...document.querySelectorAll(s)].some((e) => e.getClientRects().length);
  const clip = (el) => { for (let n = el.parentElement; n && n !== document.body; n = n.parentElement) {
      if (getComputedStyle(n).overflowX !== 'visible') return n.getBoundingClientRect().right; } return W; };
  const cut = [...document.querySelectorAll('.chip-row a, .chip-row-nowrap a, a.chip')].filter((a) => a.getClientRects().length)
    .filter((a) => a.getBoundingClientRect().right > Math.min(W, clip(a)) + 1).map((a) => a.textContent.trim().slice(0, 30));
  // the page's last section: main's last child (scripts, templates and dialogs aside), or that one's last child
  const SEC = '.section, .section-tight, .page-start, .section-band';
  const kids = (el) => [...el.children].filter((k) => !['SCRIPT', 'TEMPLATE', 'DIALOG', 'STYLE'].includes(k.tagName));
  let last = kids(document.querySelector('main')).pop();
  if (last && !last.matches(SEC)) last = kids(last).pop();
  if (last && !last.matches(SEC)) last = null;
  return { subnav: shown('.cm-subnav'), months: shown('.ev-months'), cut, wide: document.documentElement.scrollWidth - W,
           lastPad: last ? getComputedStyle(last).paddingBottom : null };
}"""


def on_paper(page) -> None:
    """Print media, every style worked out again (the browser's print does: emulated, a :has() rule could keep the
    screen's answer — the last section's 4rem)."""
    page.emulate_media(media="print")
    page.evaluate("() => { const b = document.body; b.style.display = 'none'; void b.offsetHeight; b.style.display = ''; void b.offsetHeight; }")
    page.wait_for_timeout(100)


class OnPaper(unittest.TestCase):
    def test_committee_pages_on_paper(self):
        for lang in ("en", "es"):
            for path in ("events/", "meetings/", "photos/"):
                with self.subTest(lang=lang, page=path):
                    ctx = new_context(740, 1000, lang=lang)        # (a Letter sheet's width inside the print margins)
                    try:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        self.assertTrue(page.evaluate("!!document.querySelector('.cm-subnav')"), "the sub-nav is on the screen")
                        on_paper(page)
                        p = page.evaluate(PRINTED)
                        self.assertFalse(p["subnav"], "the committee sub-nav is not printed")
                        self.assertFalse(p["months"], "nor Events' month jumps")
                        self.assertEqual(p["cut"], [], "no link chip cut off at the sheet's edge")
                        self.assertLessEqual(p["wide"], 0, "nothing wider than the sheet (the browser would shrink the page)")
                        # (when the page ends with a section — Meetings; Events and Photos end with a fold) — since round 50
                        # with no bottom padding: the footer's notice prints at the top, and padding that does not fit a
                        # sheet's foot was a sheet of its own
                        self.assertIn(p["lastPad"], (None, "0px"), "the last section ends with its last lines")
                        if path == "meetings/":
                            self.assertEqual(p["lastPad"], "0px")
                    finally:
                        ctx.close()

    def test_meetings_prints_its_office_links(self):
        ctx = new_context(740, 1000)
        try:
            page = open_page(ctx, "meetings/")
            on_paper(page)
            rows = page.evaluate("""() => [...document.querySelectorAll('[data-tts-read].chip-row')].filter((r) => r.getClientRects().length)
              .map((r) => [...r.querySelectorAll('a.chip')].filter((a) => a.getClientRects().length).length)""")
            self.assertTrue(rows and rows[0] >= 2, f"the AA offices' chips print: {rows}")
        finally:
            ctx.close()


# ----------------------------------------------------------------------------------------------- small phones
class SmallPhone(unittest.TestCase):
    def test_the_bingo_stepper_fits(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 130}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "games/bingo/")
                    page.wait_for_timeout(300)
                    parts = page.evaluate("""() => [...document.querySelectorAll('.bgo-stepper > *')].map((e) => {
                      const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width)]; })""")
                    where = f"/{lang} games/bingo/ 320px {prefs}"
                    if len(parts) != 3:
                        problems.append(f"{where}: the stepper has {len(parts)} parts")
                        continue
                    if parts[2][1] > 320:
                        problems.append(f"{where}: + ends at {parts[2][1]}px")
                    rem = page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
                    if parts[1][2] < 3.5 * rem - 1:
                        problems.append(f"{where}: the number box is {parts[1][2]}px")
                    s = page.evaluate(SIDEWAYS)
                    if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                        problems.append(f"{where}: scrolls {s['moved']}px sideways: {s['wide']}")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_bingo_pick_title_keeps_whole_words(self):
        """The builder's "Choose squares yourself" / "Elige tú las casillas" on a 320px phone, also with a square chosen
        by hand (its count shows): every word whole, nothing covering the title (at 150 % it had 82px, and 0px with the
        count beside it — a letter a line; at 100 % the count covered "squares")."""
        problems = []
        for lang in ("en", "es"):
            for prefs in (None, {"text": 130}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "games/bingo/")
                    page.wait_for_timeout(300)
                    for chosen in (False, True):
                        where = f"/{lang} games/bingo/ 320px {prefs or ''}{' with a square chosen' if chosen else ''}"
                        if chosen:
                            page.click("summary.bgo-pick-sum")
                            page.locator(".bgo-pick-head").first.click()
                            page.locator(".bgo-pick-use").first.click()
                            page.click("summary.bgo-pick-sum")
                            page.wait_for_timeout(200)
                        split = page.evaluate(SPLIT_WORDS, ".bgo-pick-sum")
                        if split:
                            problems.append(f"{where}: words broken in two: {split}")
                        v = page.evaluate("""() => { const t = document.querySelector('.bgo-pick-sum-t'), n = document.querySelector('.bgo-pick-sum-n');
                          const a = t.getBoundingClientRect(), b = n.getBoundingClientRect();
                          return { over: t.scrollWidth - t.clientWidth, count: b.width > 0,
                                   covers: b.width > 0 && b.left < a.right - 1 && b.right > a.left + 1 && b.top < a.bottom - 1 && b.bottom > a.top + 1 }; }""")
                        if v["over"] > 1:
                            problems.append(f"{where}: the title's words run {v['over']}px out of its box")
                        if v["covers"]:
                            problems.append(f"{where}: the count covers the title")
                        if chosen and not v["count"]:
                            problems.append(f"{where}: no count shown")
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_search_results_and_box(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    pre = "es/" if lang == "es" else ""
                    for path in [pre + "search/?q=grapevine", episode_search(lang)]:
                        if not path:
                            continue
                        page = open_page(ctx, path)
                        page.wait_for_selector("#ss-results .ss-result", timeout=20_000)
                        page.wait_for_timeout(300)
                        s = page.evaluate(SIDEWAYS)
                        if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                            problems.append(f"/{path} {prefs}: scrolls {s['moved']}px sideways: {s['wide']}")
                        room = page.evaluate("""() => { const e = document.querySelector('#ss-q'), cs = getComputedStyle(e);
                          return e.getBoundingClientRect().width - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth)
                                 - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight); }""")
                        if room < 120:
                            problems.append(f"/{path} {prefs}: {room:.0f}px left for the words typed")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
