"""Round 38 · larger text on phones, in a real browser (tests/browser/__init__.py says how to run these; the site server,
the browser and the helpers are test_site_in_browser's). The Aa panel's text size (115 / 130 / 150 %) and relaxed
spacing, saved before the page loads:

  * HomeStart     — Home's "Where would you like to start?" (areas/home.css): at 130–150 % on a phone the words get the
                    button's whole width (the icon tile and the arrow step aside), no word breaks in two from 360px
                    and the page never scrolls sideways (320px too); at 100 % the icon and the arrow are there.
  * HomeSmall     — (round 38) the rest of Home on 320–414px phones, at 100 % and larger text and with relaxed spacing,
                    English and Spanish: no word breaks in two in the start buttons (below 360px their icon and arrow
                    step aside at any size), in "More on this site" (its icons step aside where its tiles are narrow:
                    areas/home.css 8; tests/browser/test_r43_home.py has every width), in Listen & watch's "Weekly open
                    meetings" link or in the Book of the Month card (its arrow steps aside below 400px at 115 %:
                    "descuento"); (round 38b) nor in the committee meeting's countdown ("HOUR|S" at 115 % on a 320px
                    phone: its tiles have no side padding there), the episode card's "Also on" buttons, the "More episodes" heading (its icon steps aside at 150 % with relaxed
                    spacing below 360px: "episodios") or the video strip; the next Grapevine meeting's date, wrapped,
                    keeps its first letter. (At 150 % with relaxed spacing on a 320px phone the start
                    buttons' "representante" is wider than the button itself: hyphenated there, not checked.) And
                    (round 38b) "Also on" (Apple Podcasts · Spotify · Amazon Music) stays one line that scrolls sideways
                    below 1024px, as designed: each button on one line at every setting, the page never sideways.
  * CommitteeDates — the committee meeting's dates page at larger text and relaxed spacing on phones: a guest
                    speaker's line has a line of its own (never beside "Google Meet"), no word breaks in two; and at
                    150 % on 640–800px tablets every "View flyer" stays. (Round 54) The page shows ONE flyer, large —
                    the next date's —, a full card only for a date with a guest speaker or a flyer of its own, and a
                    compact row for every other date: on 320–414px phones at 150 % (and with relaxed spacing) each
                    row's day keeps whole words, its "Add to calendar" and Share stay 44px targets inside the row and
                    the screen, and the one "View flyer" the rows share — when the meeting has a flyer — is a 44px
                    target (until then a flyer tile on every card, which stepped aside below 768px). (Round 54's
                    second review) At the default text size and spacing a full card's two buttons — "Calendar",
                    "View flyer" — share a row on 380–430px phones (8.4rem each is enough with no reading setting on:
                    the third review's number — with 8.5 the row was 0.2px short at 383px).
  * FooterHub     — the footer's link groups at 115–150 % and relaxed spacing, 480–1440px, English and Spanish: no word
                    breaks in two — (round 38b) the official sites' names too: "aagrapevine.org" breaks only before
                    ".org" (where "aagrapevine" has no room beside its grapes icon and arrow, they step aside) —, and
                    the page never scrolls sideways; the Stay updated column's first link loses its icon only at 115 %
                    with relaxed spacing on 640–719px, an official site's grapes only where its line is too narrow.
  * DrawerGroups  — the phone menu's folding groups (header.njk): at 150 % on a 320px phone each label keeps whole
                    words ("Get involved", "Committee", "Participa") — their icons step aside below 360px.
  * NextDeadlines — Share your story's "Next story deadlines" card: at 150 % on a 320px phone its title and its
                    "Add to my calendar" keep whole words; (round 38b) and its title with relaxed spacing on 320–414px
                    phones, at 100 % text too ("deadline|s" at 360px) (skipped when no deadline is open).
  * LibraryPill   — a Documents card's main button ("Open" / "Preview") at 130 % on a 390px phone, in the phone's list
                    view: still the wide pill, not a round icon (access.css .lib-btn.lib-btn-main, a cascade tie lost
                    when the Library got its own stylesheet).
  * EventPages    — (round 38b) EVERY event's own page and series' page in the build (English and Spanish, not the
                    old links' forwarders) at 150 % with relaxed spacing on a 320px phone: no sideways scroll ("Map",
                    "Online on Google Meet" and a section title pushed them 6–76px); the quick facts keep whole words
                    at 115–150 % on 320–390px phones (a value goes under its label when it would get less than 6rem —
                    it had 12px at 150 %, one letter per line), and at 100 % they stay side by side — on pages chosen
                    from the build (a Map link, the longest quick facts, "Online on Google Meet"; the bots' data
                    decides which events there are: a kind it lacks is skipped). (round 39) And a date's "new date" /
                    "nueva fecha" note — on EVERY pill of a series' dates (a series page's "All dates", /events/'
                    series), whatever dates the data has moved: at 150 % on 320–390px phones (relaxed spacing too,
                    light and dark) the pill wraps, the note under the date and inside the pill, the page never
                    sideways (the series page scrolled 34–51px, /events/' card cut the note off); with room (100 % on
                    390 and 1280px) each pill stays one line, as tall as before. (Round 54's second review) On
                    640–1024px the breadcrumb's series step is never cut — not by a fraction of a pixel, which drew
                    "…" over its last letters — while the page's own step beside it has room to give.
  * BoothStill    — (round 38b) the About page's booth preview with relaxed spacing (100–150 %, 320–1280px): the still
                    welcome slide's lines all inside its 16:9 card (2em under a paragraph pushed the last line out).
  * RecorderNoise — (round 38b) Share your story's recorder, "Reduce background noise", at 130–150 % with relaxed
                    spacing on 320–360px phones: its words stay inside the recorder's card, whole (cut by 18px).
  * OtherPages    — (round 38b) at 150 % (with relaxed spacing too) on 320–375px phones: GVR / RLV's two tool cards
                    (and at 115–130 % — at 100 % their icon stays beside the words), "Your first steps", the Bingo
                    list, the panel titles of /status/, /gvr/ and /stay-updated/ and the feeds' buttons (their
                    .lt-fold icon steps aside), and /events/' "Organizer ↗" / "Organizador ↗" (also with relaxed
                    spacing alone on a 390px phone, two buttons to a row; skipped when no event has an organizer's
                    page): no word broken in two — but a word wider than its whole card ("documentos" on /es/status/
                    at 150 % with relaxed spacing on a 320px phone), left to hyphenation. (Round 54's fifth review,
                    an older fault) /meetings/' timed agenda there — the evening with a guest speaker —: a step's time
                    ("hacia las 7:02 p. m.") wraps at its spaces, each word whole, and the page never scrolls
                    sideways (the Spanish one did, by 37px on a 320px phone at 150 % with relaxed spacing; the agenda
                    is shown for the check when the build's next date has no speaker, skipped when the committee has
                    none). Also /status/' three numbers
                    at 130–150 % on 640–880px tablets and its maintainer toggles on 320–390px phones (skipped when
                    no source has notes or failed), and the small event cards (Share your story's next workshops, an
                    event page's other events, a cancelled event's notice) at 115–150 % on 320–640px — no word that
                    fits its card broken in two (it had 28px at 150 % on a 320px phone, one letter per line);
                    (round 54's second review) with relaxed spacing at 100 % too and at 768 and 1024px, on the pages
                    that together show EVERY card with a flyer's thumbnail and, in each language, the page whose
                    cards hold the longest word ("coordinadores": the pages are read from the build, never the first
                    one of a kind), (round 55) each with its own titles and then with the longest ones
                    (long_titles.py). And
                    (round 38b review) /read/'s "Ways to subscribe" note at 130–150 % on 640–800px tablets: its button
                    goes under the words instead of 20–79px past the screen, no word broken in two; at 100 % and 115 %
                    it stays beside them.
  * DeckNotice    — a presentation's "details still blank" notice on 320–430px phones, 100–150 % text, relaxed
                    spacing on and off, English and Spanish: "Fill them in" and "Present anyway" whole and in sight,
                    also when the notice's words scroll (presentations.css: the buttons stay at its foot).

    GV_BROWSER_SITE=_site python -m unittest browser.test_r38_large_text -v     (from the tests folder)
"""
from __future__ import annotations

import json
import re
import unittest
from itertools import chain

from browser.long_titles import NEXT_UP, SMALL_CARDS, SMALL_HOLDS, broken, put_titles
from browser.test_r37_event_page import HERO_JOIN, HERO_MAP
from browser.test_site_in_browser import ROOT, S, SIDEWAYS, answered, new_context, open_page, setUpModule, tearDownModule, url  # noqa: F401

# Every word (a run without spaces) inside the elements `sel` matches that the browser drew on more than one line —
# a word broken in two. (A break after a dash, "July–" / "August", is a line break between two words, not counted.)
SPLIT_WORDS = r"""(sel) => {
  const out = [], rg = document.createRange();
  for (const root of document.querySelectorAll(sel)) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const el = n.parentElement;
      if (!el || el.closest('.sr-only') || !el.getClientRects().length) continue;
      for (const m of n.textContent.matchAll(/[^\s–—-]+/g)) {
        rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
        const tops = new Set([...rg.getClientRects()].filter((r) => r.width > 0.5).map((r) => Math.round(r.top)));
        if (tops.size > 1) out.push(m[0]);
      }
    }
  }
  return out;
}"""

# …only the words that would fit on one line of the box `sel` matches (its inside, the padding left out): a word wider
# than its whole box may break (hyphenated where the phone has the dictionary)
SPLIT_FITTING = r"""(sel) => {
  const out = [], rg = document.createRange();
  for (const box of document.querySelectorAll(sel)) {
    if (!box.getClientRects().length) continue;
    const bs = getComputedStyle(box), inner = box.clientWidth - parseFloat(bs.paddingLeft) - parseFloat(bs.paddingRight);
    const walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const el = n.parentElement;
      if (!el || el.closest('.sr-only') || !el.getClientRects().length) continue;
      for (const m of n.textContent.matchAll(/[^\s–—-]+/g)) {
        rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
        if (new Set([...rg.getClientRects()].filter((r) => r.width > 0.5).map((r) => Math.round(r.top))).size < 2) continue;
        const probe = document.createElement('span');
        probe.style.cssText = 'position:absolute;white-space:nowrap;visibility:hidden';
        probe.textContent = m[0]; el.appendChild(probe);
        const w = probe.getBoundingClientRect().width; probe.remove();
        if (w <= inner) out.push(m[0]);
      }
    }
  }
  return out;
}"""


def sideways(page) -> str:
    r = page.evaluate(SIDEWAYS)
    return f"scrolls {r['moved']} px sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}" if r["moved"] > 0 or r["scrollWidth"] > r["width"] else ""


class HomeStart(unittest.TestCase):
    def test_the_words_get_the_whole_button(self):
        problems = []
        for lang in ("en", "es"):
            for width in (320, 360, 390):
                for prefs in ({"text": 130}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                    ctx = new_context(width, 800, lang=lang, prefs=prefs)
                    try:
                        page = open_page(ctx, "es/" if lang == "es" else "")
                        if not page.locator(".home-choose-btn").count():
                            self.fail("no start buttons on Home")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                        hidden = page.evaluate("""() => [...document.querySelectorAll('.home-choose-icon, .home-choose-go')]
                            .every((e) => getComputedStyle(e).display === 'none')""")
                        if not hidden:
                            problems.append(f"{where}: the icon or the arrow still beside the words")
                        # the words' column fills the button (its padding aside)
                        narrow = page.evaluate("""() => [...document.querySelectorAll('.home-choose-btn')].filter((b) => {
                            const s = getComputedStyle(b), inner = b.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
                            return b.querySelector('.home-choose-body').getBoundingClientRect().width < inner - 1; }).length""")
                        if narrow:
                            problems.append(f"{where}: {narrow} button(s) with a narrower text column")
                        if width >= 360:
                            split = page.evaluate(SPLIT_WORDS, ".home-choose")
                            if split:
                                problems.append(f"{where}: words broken in two: {split}")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        page.close()
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])

    def test_at_100_percent_the_icons_stay(self):
        ctx = new_context(390, 800)
        try:
            page = open_page(ctx, "")
            shown = page.evaluate("""() => [...document.querySelectorAll('.home-choose-icon, .home-choose-go')]
                .map((e) => getComputedStyle(e).display)""")
            self.assertEqual(len(shown), 8)
            self.assertNotIn("none", shown)
        finally:
            ctx.close()


# the next Grapevine meeting's date on Home: a line of its words that starts left of its paragraph's visible edge (the
# row is pulled 0.75rem left inside the clipped paragraph, to cut the leading dot off — a wrapped line was cut too)
GVM_CUT = """() => { let cut = 0;
  for (const p of document.querySelectorAll('.home-gvm-when')) {
    const d = p.querySelector('.home-gvm-date');
    if (!d || !d.getClientRects().length) continue;
    const left = p.getBoundingClientRect().left;
    for (const n of d.childNodes) {
      if (n.nodeType !== 3) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      for (const r of rg.getClientRects()) if (r.width > 0.5 && r.left < left - 0.5) cut++;
    }
  }
  return cut; }"""


class HomeSmall(unittest.TestCase):
    def test_whole_words_on_small_phones(self):
        problems = []
        for lang in ("en", "es"):
            for width in (320, 360, 390, 414):
                for prefs in (None, {"spacing": "relaxed"}, {"text": 115}, {"text": 115, "spacing": "relaxed"}, {"text": 150},
                              {"text": 150, "spacing": "relaxed"}):
                    ctx = new_context(width, 800, lang=lang, prefs=prefs)
                    try:
                        page = open_page(ctx, "es/" if lang == "es" else "")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs or '100 %'}"
                        sel = (".home-more, .home-wo-link, .home-mag-more .shop-teaser, .home-meet-count, .home-episode .chip-row, "
                               ".home-more-eps .card-h, .home-video")
                        if not (width < 360 and prefs == {"text": 150, "spacing": "relaxed"}):
                            sel += ", .home-choose"
                        split = page.evaluate(SPLIT_WORDS, sel)
                        if split:
                            problems.append(f"{where}: words broken in two: {split}")
                        if cut := page.evaluate(GVM_CUT):
                            problems.append(f"{where}: the Grapevine meeting's date: {cut} line(s) start inside the cut-off strip")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        page.close()
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])

    def test_also_on_scrolls_sideways_with_whole_buttons(self):
        """(round 38b) the episode card's "Also on" row (index.njk: one line that scrolls sideways below 1024px, wraps from
        there — the row of Apple Podcasts · Spotify · Amazon Music is wider than a phone's card at 100 % already): below
        1024px each button keeps its label on one line at every text size and spacing (larger text let a label wrap
        inside the row's width and break "Pod|casts", "Spo|tify", "Ama|zon"), the row scrolls and the page does not"""
        problems = []
        for lang in ("en", "es"):
            for prefs in (None, {"spacing": "relaxed"}, {"text": 115}, {"text": 130, "spacing": "relaxed"}, {"text": 150},
                          {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, "es/" if lang == "es" else "")
                    if not page.locator(".home-episode .chip-row").count():
                        self.skipTest("no podcast links on Home in this build")
                    for width in (320, 360, 390, 430, 560, 768, 1023):
                        page.set_viewport_size({"width": width, "height": 800})
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs or '100 %'}"
                        r = page.evaluate("""() => { const row = document.querySelector('.home-episode .chip-row'), rg = document.createRange();
                          const lines = [...row.children].map((b) => { const tops = new Set();
                            for (const n of b.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { rg.selectNodeContents(n);
                              for (const x of rg.getClientRects()) if (x.width > 0.5) tops.add(Math.round(x.top)); }
                            return [b.textContent.trim(), tops.size]; });
                          const wide = [...row.children].reduce((s, b) => s + b.getBoundingClientRect().width, 0);
                          return { lines, scrolls: row.scrollWidth > row.clientWidth + 1, wide, room: row.clientWidth }; }""")
                        if more := [b for b, n in r["lines"] if n != 1]:
                            problems.append(f"{where}: a label on more than one line: {more}")
                        if r["wide"] > r["room"] and not r["scrolls"]:
                            problems.append(f"{where}: the buttons ({round(r['wide'])}px) are wider than the row ({r['room']}px), which does not scroll")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_icon_tiles_stay_where_there_is_room(self):
        ctx = new_context(414, 800)
        try:
            page = open_page(ctx, "")
            shown = page.evaluate("""() => [...document.querySelectorAll('.home-more-icon, .home-wo-icon, .home-wo-go')]
                .map((e) => getComputedStyle(e).display)""")
            self.assertGreaterEqual(len(shown), 7)
            self.assertNotIn("none", shown)
        finally:
            ctx.close()


# (round 54) the dates page's compact rows — a date with nothing of its own: its day and time, "Add to calendar" and
# Share —: {n: rows, out: the rows whose two buttons reach outside the row, small: the buttons under 44px, flyers: the
# "View flyer" links the rows share that are drawn, of: how many the page has}. The rows that are drawn: a date over
# since the build hides itself (data-cm-expire: a meeting night, after the meeting).
CM_ROWS = """() => { const rows = [...document.querySelectorAll('#evp-all-dates li.evp-cm-row')].filter((li) => li.getClientRects().length), out = [], small = [];
  for (const li of rows) { const r = li.getBoundingClientRect(), acts = li.querySelector('.evp-cm-acts');
    const a = acts ? acts.getBoundingClientRect() : null;
    if (!a || a.left < r.left - 0.5 || a.right > r.right + 0.5) out.push(li.id);
    for (const b of li.querySelectorAll('.evp-cm-acts > details > summary, .evp-cm-acts > button')) {
      const x = b.getBoundingClientRect(); if (x.width < 43.5 || x.height < 43.5) small.push(li.id + ' ' + Math.round(x.width) + 'x' + Math.round(x.height)); } }
  const shared = [...document.querySelectorAll('#evp-all-dates a.evp-cm-flyer')];
  return { n: rows.length, out: out.slice(0, 4), small: small.slice(0, 4), of: shared.length,
           flyers: shared.filter((f) => f.getClientRects().length && f.getBoundingClientRect().height >= 43.5).length }; }"""

# (round 54) the "View flyer" controls of the dates section (a full card's button, the rows' shared link): how many
# the page has and how many are drawn; whether the page's ONE large flyer is drawn; and the next date's card — the
# first date of the page, when it is a full card — has no second copy of that flyer. `gone`: the dates over since the
# build, which hide themselves with their buttons (data-cm-expired: a meeting night, after the meeting) — their
# controls are left out of both counts.
CM_FLYERS = """() => { const sec = document.getElementById('evp-all-dates');
  const all = [...sec.querySelectorAll('a[data-cm-preview]')].filter((a) => !a.closest('[data-cm-expired]'));
  const big = document.querySelector('.evp-page a.evp-flyer-big'), first = sec.querySelector('li[id^="ev-committee-"]');
  return { all: all.length, drawn: all.filter((a) => a.getClientRects().length).length, tiles: document.querySelectorAll('.evp-page a.cm-flyer-thumb').length,
           gone: sec.querySelectorAll('[data-cm-expired]').length, big: !!big, bigDrawn: !!big && big.getClientRects().length > 0,
           nextAgain: !!big && !!first && !!first.querySelector('.cm-event a[data-cm-preview]') }; }"""


class CommitteeDates(unittest.TestCase):
    def test_the_speaker_line_keeps_its_own_line(self):
        problems, seen = [], {"lines": 0, "rows": 0}
        for lang in ("en", "es"):
            for width in (320, 360, 414):
                for prefs in ({"spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                    ctx = new_context(width, 800, lang=lang, prefs=prefs)
                    try:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + "events/series/committee-meeting/")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                        lines = page.evaluate("""() => [...document.querySelectorAll('#evp-all-dates li[id] ul > li.basis-full')].map((li) =>
                            li.getBoundingClientRect().width >= li.parentElement.getBoundingClientRect().width - 1)""")
                        seen["lines"] += len(lines)
                        if lines.count(False):
                            problems.append(f"{where}: {lines.count(False)} of {len(lines)} speaker lines beside something")
                        # (round 54: the full cards' lines, and the compact rows with the line above them)
                        split = page.evaluate(SPLIT_WORDS, "#evp-all-dates :is(ul, ol.evp-cm-rows, .evp-cm-later)")
                        if split:
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        rows = page.evaluate(CM_ROWS)
                        seen["rows"] += rows["n"]
                        if rows["out"]:
                            problems.append(f"{where}: a row's buttons reach outside it: {rows['out']}")
                        if rows["small"]:
                            problems.append(f"{where}: a row's button under 44px: {rows['small']}")
                        # (the link is there only while the meeting has a flyer in the Drive — "no match = no flyer",
                        # config/site.yml —: its size is asked only of a page that has one. Asked of every page, a
                        # flyer renamed in the Drive turned this check red with no change of the code; that the link is
                        # printed when the rows do have a flyer: tests/test_r37_event_pages.py CommitteeDates)
                        if rows["of"] and rows["flyers"] != rows["of"]:
                            problems.append(f"{where}: the rows' \"View flyer\": {rows['flyers']} of {rows['of']} drawn at 44px")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        page.close()
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])
        # (what the day's page has: a date with a guest speaker is a full card with its line, any other a row — the
        # page has dates, so one of the two was looked at)
        self.assertGreater(seen["lines"] + seen["rows"], 0, "no speaker line and no row on the dates page")

    def test_at_100_percent_a_cards_two_buttons_share_a_row(self):
        """(round 54's second review) At the DEFAULT text size and spacing a full card's two buttons — "Calendar",
        "View flyer" — sit side by side on the commonest phones again (390–414px): inside the Dates card their row
        has 287–311px, 1px short of two buttons of 9.5rem at 414px, and they stood one per line on all eleven cards
        (side by side there before round 54; the page 570px longer at 390px). With no reading setting on they need
        8.4rem each: one row, whole words ("Calendario" keeps its room), inside their card, 44px tall.
        (round 54's third review) …from 380px: with 8.5rem the row was 0.2px short at 383px (two buttons and their
        gap need 280px there, the row has 279.8), and the two stood one per line up to 383px — side by side from
        378px before round 54. 380, 383 and 430px are read too."""
        problems, two = [], 0
        for lang in ("en", "es"):
            for width in (380, 383, 390, 393, 412, 414, 430):
                ctx = new_context(width, 800, lang=lang)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/series/committee-meeting/")
                    where = f"/{'es/' if lang == 'es' else ''} {width}px"
                    cards = page.evaluate("""() => [...document.querySelectorAll('#evp-all-dates .evp-cm-card')].filter((c) => c.getClientRects().length).map((c) => {
                        const cb = c.getBoundingClientRect(), bs = [...c.querySelectorAll('.cm-ev-btns > a, .cm-ev-btns > details > summary')].filter((b) => b.getClientRects().length).map((b) => b.getBoundingClientRect());
                        return { n: bs.length, row: bs.length === 2 && Math.abs(bs[0].top - bs[1].top) < 2,
                                 out: bs.filter((r) => r.left < cb.left - 0.5 || r.right > cb.right + 0.5 || r.height < 43.5).length }; }).filter((c) => c.n === 2)""")
                    two += len(cards)
                    if apart := sum(1 for c in cards if not c["row"]):
                        problems.append(f"{where}: {apart} of {len(cards)} cards with their two buttons one per line")
                    if sum(c["out"] for c in cards):
                        problems.append(f"{where}: a button outside its card or under 44px")
                    if split := page.evaluate(SPLIT_WORDS, "#evp-all-dates .cm-ev-btns"):
                        problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                    if s_ := sideways(page):
                        problems.append(f"{where}: {s_}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        if not two:
            self.skipTest("no date with a full card and a flyer (two buttons) on the dates page of this build")

    def test_a_cards_buttons_keep_whole_words(self):
        """(round 54's review) A full card's two buttons — "Calendar", "View flyer" — share a row on a phone only where
        each has the 9.5rem of every event card's buttons, else they are one per line: for a while in round 54 they
        shared it from 7rem, and "Calendari|o" broke in two on all eleven cards of a 390px phone at 130 % text
        ("Calendar" with relaxed spacing). EVERY word of the dates section, at the sizes the review found — and no
        button outside its card. (round 54's second review: with NO reading setting on — the default text size and
        spacing — 8.4rem each is enough, and the two share their row again on 380–430px phones: the check above;
        every state here has larger text or relaxed spacing, where the 9.5rem stand — the rule behind the settings'
        gate, right after the default's.)"""
        problems, cards = [], 0
        for lang, width, prefs in (("es", 390, {"text": 130}), ("es", 360, {"spacing": "relaxed"}), ("en", 390, {"text": 115, "spacing": "relaxed"}),
                                   ("en", 390, {"text": 130, "spacing": "relaxed"}), ("es", 414, {"text": 130, "spacing": "relaxed"}),
                                   ("es", 390, {"text": 115, "spacing": "relaxed"}), ("en", 360, {"text": 115}), ("es", 320, {"text": 130})):
            ctx = new_context(width, 800, lang=lang, prefs=prefs)
            try:
                page = open_page(ctx, ("es/" if lang == "es" else "") + "events/series/committee-meeting/")
                where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                if split := page.evaluate(SPLIT_WORDS, "#evp-all-dates"):
                    problems.append(f"{where}: words broken in two: {sorted(set(split))[:6]}")
                out = page.evaluate("""() => [...document.querySelectorAll('#evp-all-dates .evp-cm-card')].filter((c) => c.getClientRects().length).map((c) => {
                    const cb = c.getBoundingClientRect(); return [...c.querySelectorAll('.cm-ev-btns > a, .cm-ev-btns > details > summary')].filter((b) => b.getClientRects().length)
                      .filter((b) => { const r = b.getBoundingClientRect(); return r.left < cb.left - 0.5 || r.right > cb.right + 0.5 || r.height < 43.5; }).length; })""")
                cards += len(out)
                if sum(out):
                    problems.append(f"{where}: {sum(out)} button(s) outside their card or under 44px")
                if s_ := sideways(page):
                    problems.append(f"{where}: {s_}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        if not cards:
            self.skipTest("no date with a full card (a guest speaker, a flyer of its own) on the dates page of this build")

    def test_whole_words_on_a_laptop_at_larger_text(self):
        """(round 54's review) 1024–1280px screens at the site's 130 % and 150 % text, with relaxed spacing too: the
        Details column (22rem: it grows with the text) left the dates 382px at 150 % on a 1024px screen, and a guest
        speaker's line broke its words ("representatives", "Alabama/Northwest", "hispanohablantes"). At 150 % the two
        columns wait for 80rem; at 130 % Details take a third of the row at most."""
        problems = []
        for lang in ("en", "es"):
            for width, prefs in ((1024, {"text": 150}), (1024, {"text": 150, "spacing": "relaxed"}), (1100, {"text": 150, "spacing": "relaxed"}),
                                 (1024, {"text": 130}), (1024, {"text": 130, "spacing": "relaxed"}), (1100, {"text": 130}), (1280, {"text": 150, "spacing": "relaxed"})):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/series/committee-meeting/")
                    where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                    if split := page.evaluate(SPLIT_WORDS, "main .evp-page"):
                        problems.append(f"{where}: words broken in two: {sorted(set(split))[:6]}")
                    if s_ := sideways(page):
                        problems.append(f"{where}: {s_}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_whole_words_at_150_percent_on_tablets(self):
        """(round 38) at 150 % on 640–767px the cards left out the flyer tile (committee.css, the end): beside the date
        tile and the flyer the words had 174–280px and broke in two ("representatives", "hispanohablantes",
        "Wednesday,"); each card's "View flyer" button was still there. (round 54) No card has a flyer tile at any
        width: the page shows ONE flyer, large — the next date's, whose card has no second copy of it —, and every
        "View flyer" of the dates (a full card's button, the rows' shared link) is drawn at every width."""
        problems = []
        built = (S["site"] / "events" / "series" / "committee-meeting" / "index.html").read_text(encoding="utf-8")
        dates = built[built.index('id="evp-all-dates"'):]
        want = dates[:dates.index("</section>")].count("data-cm-preview=")
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(1280, 900, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "events/series/committee-meeting/")
                    for width in (640, 656, 664, 680, 696, 712, 728, 744, 767, 768, 800):
                        page.set_viewport_size({"width": width, "height": 900})
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                        split = page.evaluate(SPLIT_WORDS, "#evp-all-dates")
                        if split:
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        r = page.evaluate(CM_FLYERS)
                        if r["drawn"] != r["all"] or (not r["gone"] and r["all"] != want):
                            problems.append(f"{where}: {r['drawn']} of {r['all']} \"View flyer\" controls drawn (the page has {want})")
                        if r["tiles"]:
                            problems.append(f"{where}: {r['tiles']} flyer tile(s) on the dates page")
                        if r["big"] and not r["bigDrawn"]:
                            problems.append(f"{where}: the large flyer is not drawn")
                        if r["nextAgain"]:
                            problems.append(f"{where}: the next date's card repeats the large flyer")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


class FooterHub(unittest.TestCase):
    def test_whole_words_in_the_link_groups(self):
        """(round 38) the footer's link groups (Explore, Get involved, Committee, Stay updated) keep whole words at larger
        text and relaxed spacing on tablets and laptops: at 115 % with relaxed spacing on 640–719px, where the four
        groups share a row, the Stay updated column's first link loses its icon ("mantenert|e" in "Todas las formas de
        mantenerte al día"). (round 38b) The official sites' names too ("aagrapevi|ne" at 640–768px with 115 % text or
        relaxed spacing): each breaks only at its <wbr> before ".org" — a text node of its own, so the check below never
        counts that break — and the page never scrolls sideways."""
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"spacing": "relaxed"}, {"text": 115}, {"text": 115, "spacing": "relaxed"}, {"text": 130},
                          {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(1280, 900, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, "es/" if lang == "es" else "")
                    if page.locator("footer .site-footer-official").count() != 2:
                        problems.append(f"/{'es/' if lang == 'es' else ''}: not the two official sites in the footer")
                    for width in (480, 640, 656, 672, 688, 704, 720, 736, 752, 768, 1024, 1088, 1100, 1280, 1440):
                        page.set_viewport_size({"width": width, "height": 900})
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs}"
                        split = page.evaluate(SPLIT_WORDS, "footer .site-footer-groups :is(h2, a)")
                        if split:
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_its_icon_stays_where_there_is_room(self):
        for prefs, width in (({"text": 115, "spacing": "relaxed"}, 720), ({"text": 115}, 640), (None, 640)):
            with self.subTest(prefs=prefs, width=width):
                ctx = new_context(width, 900, lang="es", prefs=prefs)
                try:
                    page = open_page(ctx, "es/")
                    shown = page.evaluate("() => getComputedStyle(document.querySelector('footer .site-footer-hub > .icon')).display")
                    self.assertNotEqual(shown, "none")
                    page.close()
                finally:
                    ctx.close()

    def test_the_official_sites_icons_step_aside_only_where_needed(self):
        """(round 38b) an official site's grapes icon and arrow step aside only where its line is too narrow for
        "aagrapevine" beside them (areas/access.css: a size container, in em): at 100 % and 115 % on wide screens both
        are there, and at 115 % on a 320px phone the grapes (the arrow is never shown below 360px: footer.njk); at 115 %
        on a 640px tablet the grapes go; with relaxed spacing there the arrow too"""
        icons = """() => [...document.querySelectorAll('footer .site-footer-official > a')].map((a) => [
            getComputedStyle(a.querySelector(':scope > svg:first-child')).display !== 'none',
            getComputedStyle(a.querySelector(':scope > svg:last-of-type')).display !== 'none'])"""
        for lang in ("en", "es"):
            for prefs, width, grapes, arrow in ((None, 640, True, True), (None, 1280, True, True), ({"text": 115}, 320, True, False),
                                                ({"text": 115}, 1280, True, True), ({"text": 115}, 640, False, True),
                                                ({"text": 115, "spacing": "relaxed"}, 640, False, False)):
                with self.subTest(lang=lang, prefs=prefs, width=width):
                    ctx = new_context(width, 900, lang=lang, prefs=prefs)
                    try:
                        page = open_page(ctx, "es/" if lang == "es" else "")
                        shown = page.evaluate(icons)
                        self.assertEqual(len(shown), 2)
                        # "aagrapevine.org" (the second link on /es/, where La Viña's comes first)
                        self.assertEqual(shown[1 if lang == "es" else 0], [grapes, arrow])
                        page.close()
                    finally:
                        ctx.close()


class DrawerGroups(unittest.TestCase):
    def test_whole_words_at_150_percent_on_a_small_phone(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"}):
                ctx = new_context(320, 780, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "meetings/")
                    page.locator(".site-menu-btn").first.click()
                    page.wait_for_selector("#mobile-drawer .site-drawer-group", state="attached")
                    page.evaluate("() => document.querySelectorAll('#mobile-drawer details').forEach((d) => { d.open = true; })")
                    split = page.evaluate(SPLIT_WORDS, "#mobile-drawer nav summary")
                    if split:
                        problems.append(f"{lang} {prefs}: {split}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


class NextDeadlines(unittest.TestCase):
    def test_whole_words_at_150_percent_on_a_small_phone(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 780, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "contribute/")
                    if not page.locator("#next-deadlines details.ct-dl-cal").count():
                        self.skipTest("no open story deadline in this build")
                    split = page.evaluate(SPLIT_WORDS, "#nd-title, #next-deadlines .ct-dl-cal > summary")
                    if split:
                        problems.append(f"{lang} {prefs}: {split}")
                    if s := sideways(page):
                        problems.append(f"{lang} {prefs}: {s}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_title_keeps_whole_words_with_relaxed_spacing(self):
        """(round 38b) relaxed spacing turns main.css's text-column rule on at 100 % text too: the title was squeezed to
        7em beside "All deadlines ↓" and broke as "deadline|s" on a 360px phone; it keeps 11em there too (access.css)"""
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"spacing": "relaxed"}, {"text": 115, "spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"}):
                ctx = new_context(320, 780, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "contribute/")
                    if not page.locator("#nd-title").count():
                        self.skipTest("no open story deadline in this build")
                    for width in (320, 344, 360, 375, 390, 414):
                        page.set_viewport_size({"width": width, "height": 780})
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
                        if split := page.evaluate(SPLIT_WORDS, "#nd-title"):
                            problems.append(f"{lang} {width}px {prefs}: {split}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


class LibraryPill(unittest.TestCase):
    def test_the_main_button_stays_a_wide_pill(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(390, 800, lang=lang, prefs={"text": 130})
                try:
                    # (the Library's cards: the Documents page's since round 41)
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "documents/")
                    btn = page.locator(".lib-results .lib-btn-main").first
                    btn.wait_for(state="visible")
                    self.assertEqual(page.locator(".lib-results").first.get_attribute("data-view"), "list", "the phone's list view")
                    box = btn.bounding_box()
                    self.assertGreater(box["width"], 1.6 * box["height"], f"a pill, not a round icon: {box}")
                    page.close()
                finally:
                    ctx.close()


def settle(page) -> None:
    """Two frames after a window resize, so the layout has caught up."""
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")


def event_pages() -> list[str]:
    """Every event's own page and series' page in the build, English and Spanish ("events/<…>/", "es/events/<…>/"): not
    /events/ itself, and not the forwarders of old links (a page that only refreshes to another)."""
    site, out = S["site"], []
    for f in sorted([*site.glob("events/**/index.html"), *site.glob("es/events/**/index.html")]):
        rel = f.parent.relative_to(site).as_posix() + "/"
        if rel not in ("events/", "es/events/") and 'http-equiv="refresh"' not in f.read_text(encoding="utf-8"):
            out.append(rel)
    return out


def small_card_pages(kind: str, lang: str = "en") -> list[str]:
    """Event pages for the small cards' whole-words check, read from the build (never a page chosen by its place in a
    list: which cards a page shows changes with the calendar):
      "thumbs"   the fewest English pages (the build's order) that together show EVERY small card with a flyer's
                 thumbnail — a past workshop's card, on its fellows' pages: [] when the build has none;
      "longest"  in `lang`, the page whose small cards hold the longest word (a title's, a place's — "coordinadores",
                 "Duncanville": the word a narrow card breaks first), as [its path with its /es/ prefix].
    (round 54's third review) A picker that finds nothing where the page SAYS it has such a card is a failure, never
    an empty list (which the checks take for "none in this build" and skip): the cards are read by their markup as
    the template writes it today, and counted again by their marks alone — the classes "cm-mini-card" and
    "evp-mini-thumb", wherever they stand in their attribute. A page on which the two counts differ — the template
    writes the same classes another way — is named here, in a red run, not in a green one that looked at nothing."""
    site = S["site"]
    cards_of, missed = {}, []
    for path in event_pages():
        if path.startswith("es/") != (lang == "es" and kind == "longest"):
            continue
        html_ = (site / path / "index.html").read_text(encoding="utf-8")
        cards_of[path] = re.findall(r'<a href="([^"]*)" class="card card-link cm-mini-card[^"]*"[^>]*>(.*?)</a>', html_, re.S)
        marked = (len(re.findall(r'<a\b[^>]*\bclass="[^"]*\bcm-mini-card\b', html_)), len(re.findall(r'\bclass="[^"]*\bevp-mini-thumb\b', html_)))
        if marked != (len(cards_of[path]), sum('class="evp-mini-thumb"' in body for _, body in cards_of[path])):
            missed.append(f"/{path}: {marked[0]} small cards, {marked[1]} with a thumbnail")
    if missed:
        raise AssertionError(f"small_card_pages reads the small cards by a markup these pages no longer write ({len(missed)} pages; "
                             f"bring its pattern up to date): {missed[:3]}")
    if kind == "thumbs":
        left = {href for cards in cards_of.values() for href, body in cards if 'class="evp-mini-thumb"' in body}
        chosen = []
        for path, cards in cards_of.items():
            mine = {href for href, body in cards if 'class="evp-mini-thumb"' in body} & left
            if mine:
                chosen.append(path)
                left -= mine
        return chosen
    best = (0, "")
    for path, cards in cards_of.items():
        for _, body in cards:
            words = re.findall(r"[^\s–—-]+", re.sub(r"<svg\b.*?</svg>|<[^>]+>", " ", body, flags=re.S))
            n = max((len(w) for w in words), default=0)
            if n > best[0]:
                best = (n, path)
    return [best[1]] if best[1] else []


# a Details line that says an event is held online — "Online on Google Meet" as the whole of its Where, "On Zoom" at the
# head of its Join row (round 54: the first line of its value; until then class="evp-fact-line" alone, which is now
# also a series' rule under "Part of")
ONLINE_LINE = re.compile(r'<span class="evp-fact-line is-first">')


def fact_pages() -> dict[str, str]:
    """The kinds of quick facts the round-38 measurements named, each on a page chosen from the build — the bots' data
    decides which event pages there are (a "Map" link is there only while its event is still to come, the build keeps
    12 past events, a renamed event changes its address): {kind: English path}. "map": the first event with a Map link
    (a street address: the Fort Worth workshop of December 12, 2026 when this was written); "longest": the page whose
    quick facts have the most text (a CityWide booth date in Dallas, then); "online": the Grapevine Meeting's series
    page ("Online on Google Meet"), or else the first page with an "Online on …" line (ONLINE_LINE). A kind the build
    lacks is left out (its check is skipped)."""
    site, out, longest = S["site"], {}, (0, "")
    for path in event_pages():
        if path.startswith("es/"):
            continue
        m = re.search(r'<dl class="evp-facts">(.*?)</dl>', (site / path / "index.html").read_text(encoding="utf-8"), re.S)
        if not m:
            continue
        # (the Map link itself, by its address: the class is also the "Part of" row's "All dates" link — round 54 —,
        # and by the class alone the first match was an online event that is over, with no map at all)
        if 'class="evp-map" href="https://www.google.com/maps' in m.group(1):
            out.setdefault("map", path)
        if ONLINE_LINE.search(m.group(1)):
            out.setdefault("online", path)
        if (n := len(" ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split()))) > longest[0]:
            longest = (n, path)
    gvm = site / "events/series/grapevine-meeting/index.html"
    if gvm.is_file() and ONLINE_LINE.search(gvm.read_text(encoding="utf-8")):
        out["online"] = "events/series/grapevine-meeting/"
    if longest[1]:
        out["longest"] = longest[1]
    return out


def chosen_fact_pages(test: unittest.TestCase) -> list[str]:
    """fact_pages()' pages, each once; a kind the build lacks is a skipped subtest, and no page at all skips the test.
    (Round 54) A kind is "lacking" only when the pages themselves say so: an event page whose hero offers Directions
    has a Map link in its Details, one whose hero has a button to a meeting's room says where it is held online
    (test_r37_event_page.py HERO_MAP, HERO_JOIN). With such a page in the build and no page of the kind found, the
    kind's mark was renamed, and its check fails — four checks skipped themselves that way until round 54."""
    pages = fact_pages()
    says = {"map": [], "online": []}
    for path in event_pages():
        if not path.startswith("es/"):
            html = (S["site"] / path / "index.html").read_text(encoding="utf-8")
            for kind, mark in (("map", HERO_MAP), ("online", HERO_JOIN)):
                if mark.search(html):
                    says[kind].append(path)
    for kind in ("map", "longest", "online"):
        if kind not in pages:
            with test.subTest(kind=kind):
                test.assertEqual(says.get(kind, [])[:3], [], f"these pages have this kind of Details ({kind}), and none was found by its mark")
                test.skipTest(f"no event page with this kind of quick facts ({kind}) in this build")
    if not pages:
        test.assertEqual(event_pages()[:3], [], "the build has event pages, and none has its Details (dl.evp-facts)")
        test.skipTest("no event page with quick facts in this build")
    return list(dict.fromkeys(pages.values()))


# the quick facts: how many, how many have their value beside the label, how many of those values are narrower than
# 6rem; the words broken in two in the values (an e-mail address may break anywhere)
FACTS = r"""() => { const rem = parseFloat(getComputedStyle(document.documentElement).fontSize), rg = document.createRange(), split = [];
  const rows = [...document.querySelectorAll('.evp-facts > div')].map((d) => { const dt = d.querySelector('dt').getBoundingClientRect(),
    dd = d.querySelector('dd').getBoundingClientRect(); return { beside: Math.abs(dt.top - dd.top) < 2, narrow: dd.width < 6 * rem - 1 }; });
  for (const dd of document.querySelectorAll('.evp-facts dd')) {
    const walk = document.createTreeWalker(dd, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const el = n.parentElement;
      if (!el || el.closest('.sr-only, a[href^="mailto:"]') || !el.getClientRects().length) continue;
      for (const m of n.textContent.matchAll(/[^\s–—-]+/g)) {
        rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
        if (new Set([...rg.getClientRects()].filter((r) => r.width > 0.5).map((r) => Math.round(r.top))).size > 1) split.push(m[0]);
      }
    }
  }
  return { n: rows.length, beside: rows.filter((r) => r.beside).length, narrow: rows.filter((r) => r.beside && r.narrow).length, split }; }"""

# (round 39) every shown pill of the series' date lists given the "new date" note the build writes for a moved date
# (event-page.njk, events.njk: the date, a space, the note, then any old link's anchor), whatever the bots' data has
# moved: {n: pills, before: a pill's height before, after: [each one's height with its note], out: what reaches past
# its pill or its pill past its list}
MOVED_NOTE = r"""(label) => {
  const pills = [...document.querySelectorAll('.ev-series-dates .ev-series-date')].filter((p) => p.getClientRects().length);
  const before = Math.round(Math.max(0, ...pills.map((p) => p.getBoundingClientRect().height)));
  // (round 43: the rest of a pill's words for who hears only those, sr-only — one pixel in the pill's corner, out of the
  // layout; a range's box would count its clipped text)
  for (const s of document.querySelectorAll('.ev-series-date > .sr-only')) s.style.display = 'none';
  for (const p of pills) {
    if (p.querySelector('.ev-series-moved')) continue;
    const s = document.createElement('span'), at = [...p.children].find((c) => c.id && !c.className) || null;
    s.className = 'ev-series-moved'; s.textContent = label;
    p.insertBefore(document.createTextNode(' '), at); p.insertBefore(s, at);
  }
  const out = [], rg = document.createRange();
  for (const p of pills) {
    const r = p.getBoundingClientRect(), list = p.closest('.ev-series-dates').getBoundingClientRect();
    rg.selectNodeContents(p);
    const words = rg.getBoundingClientRect(), what = p.textContent.replace(/\s+/g, ' ').trim();
    if (r.right > list.right + 0.5) out.push(`${what}: its pill ${Math.round(r.right - list.right)}px past the list`);
    else if (words.right > r.right + 0.5 || words.bottom > r.bottom + 0.5) out.push(`${what}: its words past the pill`);
  }
  return { n: pills.length, before, after: pills.map((p) => Math.round(p.getBoundingClientRect().height)), out: out.slice(0, 5) }; }"""


class EventPages(unittest.TestCase):
    def test_no_event_page_scrolls_sideways(self):
        """(round 38b) at 150 % with relaxed spacing on a 320px phone — where the quick facts' "Map" link, the series'
        "Online on Google Meet" and a section's title beside its icon reached 6–76px past the screen.
        (round 54's review) …and on 640–834px screens (a tablet, a phone held sideways), where the breadcrumb is ONE
        line: "Home › Events › La Viña Monthly Virtual Workshop (in Spanish) ›" could not give way, and every date of
        a series scrolled up to 244px sideways at larger text. The same page, resized to each width."""
        pages = event_pages()
        self.assertGreater(len(pages), 20, "the event pages of the build")
        problems = []
        for lang in ("en", "es"):
            ctx = new_context(320, 800, lang=lang, prefs={"text": 150, "spacing": "relaxed"})
            try:
                page = ctx.new_page()
                for path in pages:
                    if path.startswith("es/") != (lang == "es"):
                        continue
                    page.set_viewport_size({"width": 320, "height": 800})
                    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
                    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                    if s := sideways(page):
                        problems.append(f"/{path}: {s}")
                    for width in (640, 700, 768, 834):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        if s := sideways(page):
                            problems.append(f"/{path} at {width}px: {s}")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])

    def test_the_breadcrumb_is_one_line_on_tablets(self):
        """(round 54's review) From 640px the breadcrumb is one line at ANY text size: the page's own step gives way
        first (the title is right above it), then a series' name is cut with "…" — every step inside the screen, on
        one line, at 100 % as at 150 % with relaxed spacing. With room nothing is cut."""
        dates: dict[str, str] = {}
        for path in event_pages():
            # (round 55: never a cancelled date — its notice's trail is Home › Events › the notice, no series' step)
            if not path.startswith("es/") and "/ev-recurring-" in "/" + path \
                    and "data-ev-cancelled" not in (S["site"] / path / "index.html").read_text(encoding="utf-8"):
                dates.setdefault(re.sub(r"-\d{4}-\d{2}-\d{2}/$", "", path), path)
        if not dates:
            self.skipTest("no date of a monthly series in this build")
        crumbs = """() => { const vw = document.documentElement.clientWidth, ls = [...document.querySelectorAll('.evp-crumbs li')];
            const series = ls.length > 3 ? ls[ls.length - 2].querySelector('a') : null, rg = document.createRange();
            if (series) rg.selectNodeContents(series);
            return { vw, n: ls.length, right: Math.max(...ls.map((l) => l.getBoundingClientRect().right)), tops: new Set(ls.map((l) => Math.round(l.getBoundingClientRect().top))).size,
                     cut: series ? series.scrollWidth > series.clientWidth + 1 : false, here: ls[ls.length - 1].getBoundingClientRect().width,
                     // (how much of the series' name its box does not hold: any fraction of a pixel draws "…")
                     short: series ? rg.getBoundingClientRect().width - series.getBoundingClientRect().width : 0,
                     rem: parseFloat(getComputedStyle(document.documentElement).fontSize) }; }"""
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150, "spacing": "relaxed"}, {"text": 150}, {"text": 115, "spacing": "relaxed"}, None):
                ctx = new_context(640, 800, lang=lang, prefs=prefs)
                try:
                    for path in dates.values():
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        for width in (640, 700, 768, 834, 1024):
                            page.set_viewport_size({"width": width, "height": 800})
                            settle(page)
                            c = page.evaluate(crumbs)
                            where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs or '100 %'}"
                            if c["n"] != 4:
                                problems.append(f"{where}: Home › Events › its series › the page: {c['n']} steps")
                            if c["tops"] != 1:
                                problems.append(f"{where}: the breadcrumb on {c['tops']} lines")
                            if c["right"] > c["vw"] + 0.5:
                                problems.append(f"{where}: the breadcrumb reaches {c['right'] - c['vw']:.0f}px past the screen")
                            if c["here"] < 2.75 * c["rem"] - 1:
                                problems.append(f"{where}: the page's own step is {c['here']:.0f}px wide")
                            if prefs is None and width >= 1024 and c["cut"]:
                                problems.append(f"{where}: the series' name cut with room to spare")
                            # (round 54's second review) the page's own step gives way FIRST: while it is wider than its
                            # 2.75rem the series' name is whole. It gave up a thousandth of every shortage — a fraction
                            # of a pixel, and the browser drew "…" over its last letters beside an own step of 300px
                            # ("Reunión de Grapevine (en ingl…": 94 of 146 dates at 768px, at the default text size)
                            if c["short"] > 0.01 and c["here"] > 2.75 * c["rem"] + 1:
                                problems.append(f"{where}: the series' name is cut (by {c['short']:.3f}px: \"…\") while the page's own step is {c['here']:.0f}px wide")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_whole_words_on_a_laptop_at_larger_text(self):
        """(round 54's review, its one high finding) 1024–1180px screens at the site's 130 % and 150 % text: the
        Details column, 22rem, grows with the text while the 64rem of its media query does not — at 150 % on a 1024px
        screen it took 528px and left the main column 382px, and a row of "Useful links" printed its title and its
        line ONE LETTER PER LINE beside its button (the button's column took its whole width, the words 0px: a row
        1,700px tall, the page 13,000px). The row's button goes beside the words only where the CARD has room, and the
        two columns wait until the words have theirs: every word of the page whole, each row's words 7em wide at least."""
        site = S["site"]
        paths: dict[str, str] = {}
        for path in event_pages():
            if path.startswith("es/"):
                continue
            html = (site / path / "index.html").read_text(encoding="utf-8")
            if "evp-row-act" not in html:
                continue
            kind = "series" if path.startswith("events/series/") else "date" if "/ev-recurring-" in "/" + path else "event"
            paths.setdefault(kind + (" long" if html.count('<li class="evp-row') > 6 else ""), path)
        if not paths:
            self.skipTest("no event page with a row that has a button in this build")
        problems = []
        for lang in ("en", "es"):
            for width, prefs in ((1024, {"text": 150}), (1100, {"text": 150}), (1180, {"text": 150}), (1024, {"text": 130}), (1100, {"text": 130}),
                                 (1280, {"text": 150}), (1024, {"text": 150, "spacing": "relaxed"}), (1024, {"text": 115})):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    for path in paths.values():
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs}"
                        page.evaluate("() => document.querySelectorAll('details.evp-rows-more').forEach((d) => { d.open = true; })")
                        settle(page)
                        if split := page.evaluate(SPLIT_WORDS, "main .evp-page"):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))[:6]}")
                        rows = page.evaluate("""() => { const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
                            return [...document.querySelectorAll('.evp-row-main')].map((e) => e.getBoundingClientRect().width / rem); }""")
                        if rows and min(rows) < 7:
                            problems.append(f"{where}: a row's words have {min(rows):.1f}rem")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_a_cancelled_notice_keeps_whole_words(self):
        """(round 54's review) A cancelled event's notice on small phones at larger text: its own sentence — "This
        event has been cancelled. It will not take place." beside its icon — broke "cancelle|d." / "realizar|á." at
        150 % with relaxed spacing on a 320px phone (165px left for 30px letters). Its words are the row's text column
        now (main.css's rule: under the icon when they'd get less than 7em beside it). Skipped while the build has no
        notice (a cancelled event keeps its page only until its day)."""
        notice = next((p for p in event_pages() if not p.startswith("es/")
                       and "data-ev-cancelled" in (S["site"] / p / "index.html").read_text(encoding="utf-8")), None)
        if not notice:
            self.skipTest("no cancelled event's notice in this build")
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 130}, {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + notice)
                    for width in (320, 360, 390):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        where = f"/{'es/' if lang == 'es' else ''}{notice} {width}px {prefs}"
                        if split := page.evaluate(SPLIT_WORDS, "[data-ev-cancelled] > p"):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        # at 100 % the icon stays beside the sentence
        ctx = new_context(320, 800)
        try:
            page = open_page(ctx, notice)
            beside = page.evaluate("""() => { const p = document.querySelector('[data-ev-cancelled] > p.flex'), i = p.querySelector('svg').getBoundingClientRect(),
              s = p.querySelector('span').getBoundingClientRect(); return s.left >= i.right - 1 && s.top < i.bottom; }""")
            self.assertTrue(beside, "the icon beside the sentence at 100 %")
        finally:
            ctx.close()

    def test_the_quick_facts_keep_their_words(self):
        """(round 38b) on the pages fact_pages() chooses (a Map link, the longest quick facts, "Online on Google Meet")"""
        fact_paths = chosen_fact_pages(self)
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 115}, {"text": 130}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    for path in fact_paths:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        for width in (320, 360, 390):
                            page.set_viewport_size({"width": width, "height": 800})
                            settle(page)
                            where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs}"
                            r = page.evaluate(FACTS)
                            if not r["n"]:
                                problems.append(f"{where}: no quick facts")
                            if r["narrow"]:
                                problems.append(f"{where}: {r['narrow']} value(s) narrower than 6rem beside their label")
                            if r["split"]:
                                problems.append(f"{where}: words broken in two: {sorted(set(r['split']))[:8]}")
                            if s := sideways(page):
                                problems.append(f"{where}: {s}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_at_100_percent_the_facts_stay_side_by_side(self):
        fact_paths = chosen_fact_pages(self)
        for width in (320, 414, 768):
            with self.subTest(width=width):
                ctx = new_context(width, 800)
                try:
                    for path in fact_paths:
                        page = open_page(ctx, path)
                        r = page.evaluate(FACTS)
                        self.assertGreater(r["n"], 0, f"/{path}: its quick facts")
                        self.assertEqual(r["beside"], r["n"], f"/{path}: every label beside its value")
                        page.close()
                finally:
                    ctx.close()

    def test_a_new_date_note_stays_in_its_pill(self):
        """(round 39) "new date" / "nueva fecha" beside a moved date (at 150 % with relaxed spacing on a 320px phone the
        LV workshop's series page scrolled 34–51px sideways) — on every pill, so the check stays when no date is moved"""
        label = json.loads((ROOT / "src" / "_i18n" / "evlist.json").read_text(encoding="utf-8"))["evlist.moved"]
        # (a series' page lists its dates as pills: ul.ev-series-dates — with .evp-chip-list since round 54)
        hubs = sorted(p.parent.name for p in (S["site"] / "events" / "series").glob("*/index.html")
                      if p.parent.name != "committee-meeting")          # (its dates are cards and rows: CommitteeDates)
        series = [k for k in hubs if re.search(r'<ul class="ev-series-dates[ "]',
                                               (S["site"] / "events" / "series" / k / "index.html").read_text(encoding="utf-8"))]
        if not series:
            # (a monthly series' page lists its dates: with such a page and no pill found, the list's mark was renamed
            # — this check skipped itself that way through round 54's rework)
            self.assertEqual(hubs, [], "these series' pages list no date as a pill (ul.ev-series-dates)")
            self.skipTest("no series page with its dates in this build")
        paths = (f"events/series/{series[0]}/", "events/")
        problems = []
        for lang in ("en", "es"):
            # (prefs, width, theme, one line: with room, each pill with its note stays one line, as tall as before)
            for prefs, width, theme, one_line in (({"text": 150}, 320, "light", False),
                                                  ({"text": 150, "spacing": "relaxed"}, 320, "light", False),
                                                  ({"text": 150, "spacing": "relaxed"}, 320, "dark", False),
                                                  ({"text": 150, "spacing": "relaxed"}, 360, "light", False),
                                                  ({"text": 150, "spacing": "relaxed"}, 390, "dark", False),
                                                  (None, 390, "light", True),
                                                  (None, 1280, "dark", True)):
                ctx = new_context(width, 800, lang=lang, theme=theme, prefs=prefs)
                try:
                    for path in paths:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs or '100 %'} {theme}"
                        # (round 55: /events/ with the longest titles in "Next up" — the page scrolled sideways here
                        # only on the days "coordinadores" was among them)
                        next(put_titles(page, NEXT_UP, lang), None)
                        r = page.evaluate(MOVED_NOTE, label[lang])
                        if not r["n"]:
                            problems.append(f"{where}: no date pills")
                        if r["out"]:
                            problems.append(f"{where}: {r['out']}")
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        if split := page.evaluate(SPLIT_WORDS, ".ev-series-date"):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))[:8]}")
                        if one_line and any(abs(h - r["before"]) > 1 for h in r["after"]):
                            problems.append(f"{where}: a pill with its note is {sorted(set(r['after']))}px tall, one line is {r['before']}px")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# the booth preview's still slide: its text lines that reach outside the slide (it clips them, inside the 16:9 card)
BOOTH_CUT = r"""() => { const f = document.querySelector('[data-gvb-pv-frame]'), s = f && f.querySelector('[data-gvb-still]');
  if (!s || !s.getClientRects().length) return null;
  const box = s.querySelector('.gvb-slide').getBoundingClientRect(), rg = document.createRange(), out = [];
  const walk = document.createTreeWalker(s.querySelector('.gvb-stage'), NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    if (!n.textContent.trim()) continue;
    rg.selectNodeContents(n);
    for (const r of rg.getClientRects()) if (r.width > 0.5 && (r.bottom > box.bottom + 0.5 || r.top < box.top - 0.5 || r.right > box.right + 0.5 || r.left < box.left - 0.5)) {
      out.push(n.textContent.trim().slice(0, 40) + ' (' + Math.round(r.bottom - box.bottom) + 'px)'); break; }
  }
  return out; }"""


class BoothStill(unittest.TestCase):
    def test_the_welcome_slide_fits_its_card_with_relaxed_spacing(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "about/")
                    for width in (320, 390, 768, 1280):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        cut = page.evaluate(BOOTH_CUT)
                        if cut is None:
                            problems.append(f"/{lang} about {width}px {prefs}: no still welcome slide in the preview")
                        elif cut:
                            problems.append(f"/{lang} about {width}px {prefs}: lines outside the card: {cut}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# the recorder's "Reduce background noise": how far its words reach past the deck's inner edge (px), its words broken
# in two
NOISE = r"""() => { const l = document.querySelector('#recorder .cm-switch').closest('label'), deck = l.closest('.cm-rec-deck');
  const cs = getComputedStyle(deck), d = deck.getBoundingClientRect(), right = d.right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
  const rg = document.createRange(), split = []; let past = 0;
  const walk = document.createTreeWalker(l, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    rg.selectNodeContents(n); for (const r of rg.getClientRects()) if (r.width > 0.5) past = Math.max(past, r.right - right);
    for (const m of n.textContent.matchAll(/\S+/g)) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
      if (new Set([...rg.getClientRects()].filter((r) => r.width > 0.5).map((r) => Math.round(r.top))).size > 1) split.push(m[0]); }
  }
  return { past: Math.round(past), split, text: l.textContent.trim() }; }"""


class RecorderNoise(unittest.TestCase):
    def test_its_words_stay_in_the_card(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "contribute/")
                    page.wait_for_selector("#recorder .cm-switch", state="attached")
                    for width in (320, 340, 360):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        r = page.evaluate(NOISE)
                        where = f"/{'es/' if lang == 'es' else ''}contribute/ {width}px {prefs}"
                        if not r["text"]:
                            problems.append(f"{where}: no noise option")
                        if r["past"] > 1:
                            problems.append(f"{where}: '{r['text']}' {r['past']}px past the recorder's inner edge")
                        if r["split"]:
                            problems.append(f"{where}: words broken in two: {r['split']}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# GVR / RLV's two tool cards (GVR / RLV 101, the Tracker), an event card's "Organizer ↗" (the button with a phone's
# short label), then the other places the round-38b rules keep whole
GVR_TOOLS = "li.card.card-link.group:has(> div.min-w-0 a[href*='/orientation/'], > div.min-w-0 a[href*='/tracker/'])"
ORGANIZER = '.cm-ev-btns > a:has(> [class~="sm:hidden"])'
OTHER = (
    ("gvr/", GVR_TOOLS + ", .read-check-body, #bingo ul.grid > li, .sticky-aside .card-h"),
    ("status/", ".cm-st-side .card-h"),
    ("stay-updated/", "#feeds .card-h, #feeds a.btn-sm"),
    ("events/", ORGANIZER),
)
# a word wider than its whole card is left to hyphenation (where the phone has the dictionary): "documentos" of
# "Biblioteca de documentos" at 150 % with relaxed spacing on a 320px phone (212px in the card's 210px)
WIDER_THAN_ITS_CARD = {("es/status/", 320, True): {"documentos"}}
# /meetings/' timed agenda (the evening with a guest speaker: src/pages/meetings.njk, .cm-steps.is-timed) shown — the
# build hides it when its next date has no speaker — → how many of its steps' times (.cm-step-at) are drawn
TIMED_AGENDA = """() => { const ol = document.querySelector('.cm-steps.is-timed'); if (!ol) return 0;
  const box = ol.parentElement; box.removeAttribute('x-cloak'); box.style.display = '';
  return [...ol.querySelectorAll('.cm-step-at')].filter((e) => e.getClientRects().length).length; }"""


class OtherPages(unittest.TestCase):
    def test_whole_words_at_150_percent_on_small_phones(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    for path, sel in OTHER:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + path)
                        if not page.locator(sel).count():
                            if sel == ORGANIZER:          # the bots' data: no event with an organizer's page today
                                with self.subTest(lang=lang, prefs=prefs, page=path):
                                    self.skipTest("no event card with an Organizer button in this build")
                                page.close()
                                continue
                            problems.append(f"/{lang} {path}: nothing matches {sel}")
                        for width in (320, 340, 360, 375):
                            page.set_viewport_size({"width": width, "height": 800})
                            settle(page)
                            pre = "es/" if lang == "es" else ""
                            wider = WIDER_THAN_ITS_CARD.get((pre + path, width, "spacing" in prefs), set())
                            if split := [w for w in page.evaluate(SPLIT_WORDS, sel) if w not in wider]:
                                problems.append(f"/{pre}{path} {width}px {prefs}: words broken in two: {sorted(set(split))}")
                        page.close()
                    # the meetings page's timed agenda: a step's time wraps at its spaces, the page stays in place
                    pre = "es/" if lang == "es" else ""
                    page = open_page(ctx, pre + "meetings/")
                    if not page.evaluate(TIMED_AGENDA):
                        with self.subTest(lang=lang, prefs=prefs, page="meetings/"):
                            self.skipTest("no timed agenda on /meetings/ in this build (no guest speakers)")
                    else:
                        for width in (320, 340, 360, 375):
                            page.set_viewport_size({"width": width, "height": 800})
                            settle(page)
                            if moved := sideways(page):
                                problems.append(f"/{pre}meetings/ {width}px {prefs}: {moved}")
                            if split := page.evaluate(SPLIT_WORDS, ".cm-step-at"):
                                problems.append(f"/{pre}meetings/ {width}px {prefs}: a step's time broken in two: {sorted(set(split))}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_gvr_tool_cards_at_115_and_130_percent(self):
        problems = []
        for lang in ("en", "es"):
            for prefs in ({"text": 115, "spacing": "relaxed"}, {"text": 130}, {"text": 130, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, ("es/" if lang == "es" else "") + "gvr/")
                    for width in (320, 360, 390, 414):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        if split := page.evaluate(SPLIT_WORDS, GVR_TOOLS):
                            problems.append(f"/{lang} gvr/ {width}px {prefs}: words broken in two: {sorted(set(split))}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_organizer_button_with_relaxed_spacing_two_to_a_row(self):
        ctx = new_context(390, 800, lang="es", prefs={"spacing": "relaxed"})
        try:
            page = open_page(ctx, "es/events/")
            if not page.locator(ORGANIZER).count():
                self.skipTest("no event card with an Organizer button in this build")
            self.assertEqual(page.evaluate(SPLIT_WORDS, ORGANIZER), [])
            page.close()
        finally:
            ctx.close()

    def test_at_100_percent_the_icons_stay(self):
        """the round-38b rules act only at larger text: at 100 % on phones the tool cards keep their icon beside the
        words (three columns), the panel titles and the feeds' buttons their icon, "Organizer ↗" its icon"""
        for lang in ("en", "es"):
            for width in (320, 414):
                with self.subTest(lang=lang, width=width):
                    ctx = new_context(width, 800, lang=lang)
                    pre = "es/" if lang == "es" else ""
                    try:
                        for path, sel in (("gvr/", ".lt-fold"), ("stay-updated/", ".lt-fold"), ("status/", ".lt-fold"),
                                          ("events/", ".ev-org-btn > svg")):
                            page = open_page(ctx, pre + path)
                            if path == "gvr/":
                                cols = page.evaluate("(sel) => [...document.querySelectorAll(sel)].map((li) => "
                                                     "getComputedStyle(li).gridTemplateColumns.split(' ').length)", GVR_TOOLS)
                                self.assertEqual(cols, [3, 3], "the tool cards: icon · words · arrow")
                            shown = page.evaluate("(sel) => [...document.querySelectorAll(sel)].map((e) => getComputedStyle(e).display)", sel)
                            if not shown and path == "events/":     # (as above)
                                with self.subTest(page=path):
                                    self.skipTest("no event card with an Organizer button in this build")
                                page.close()
                                continue
                            self.assertTrue(shown, f"/{pre}{path}: {sel}")
                            self.assertNotIn("none", shown, f"/{pre}{path}: {sel}")
                            page.close()
                    finally:
                        ctx.close()

    def test_the_status_numbers_and_toggles(self):
        """/status/ at 130–150 %: the three numbers under the hero (.cm-st-stats) on 640–880px — three to a row their
        words had 125–180px, and "4,208", "minutes", "Encontrados", "registrados" broke in two; they go one under the
        other below 896px —; and on 320–390px phones a source's maintainer toggles (details.cm-preview.ml-6, "Notes
        from the last update", "Technical details": "maintaine|r", "actualizació|n") — they lose their indent and part
        of their padding, and the source's words go under its icon below 9em. (The toggles are there only while a
        source has notes or failed: that part is skipped when none is.)"""
        problems, toggles = [], 0
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for prefs in ({"text": 130}, {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(1024, 800, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, pre + "status/")
                    if not page.locator(".cm-st-stats").count():
                        problems.append(f"/{pre}status/: no .cm-st-stats")
                    for width in (640, 720, 768, 880):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        if split := page.evaluate(SPLIT_WORDS, ".cm-st-stats"):
                            problems.append(f"/{pre}status/ {width}px {prefs}: the numbers' words broken in two: {split}")
                    for width in (320, 340, 360, 375, 390):
                        page.set_viewport_size({"width": width, "height": 800})
                        settle(page)
                        toggles += page.evaluate("() => [...document.querySelectorAll('details.cm-preview.ml-6 > summary')]"
                                                 ".filter((e) => e.getClientRects().length).length")
                        if split := page.evaluate(SPLIT_WORDS, "details.cm-preview.ml-6 > summary"):
                            problems.append(f"/{pre}status/ {width}px {prefs}: a maintainer toggle's words broken in two: "
                                            f"{sorted(set(split))}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        if not toggles:
            self.skipTest("the numbers checked; no source has notes or failed in this build, so no maintainer toggle")

    def test_the_small_event_cards_keep_their_words(self):
        """the small event cards (.cm-mini-card) at 115–150 % on phones and in the two-column grid at 640px: Share your
        story's next workshops (28px for the words at 150 % on a 320px phone, one letter per line), an event page's
        other events beside a flyer's thumbnail (75–82px at 115 %: "Worksho|p"), a cancelled event's notice — pages
        chosen from the build, skipped when it has none. A word wider than the card's whole inside (at 150 % with
        relaxed spacing on a 320px phone "Workshop", 160px in 145px) is left to hyphenation.
        (round 54's second review) …with relaxed spacing at 100 % text too, and at 768 and 1024px (two and three
        cards to a row): beside a thumbnail "Information", "Información" and "Duncanville" broke there, and
        "coordinadores" — the Area Chairs meeting's card — at 115 % with relaxed spacing on 16 Spanish pages. The
        check opened ONE page with thumbnail cards, whose cards did not hold that meeting until January 6, 2027: it
        would have turned red by itself that evening. It opens the pages that together show EVERY card with a
        thumbnail, and in each language the page whose cards hold the longest word (small_card_pages).
        (round 55) …and then the same cards with the longest titles in them (long_titles.py: the build's, the Area
        Chairs meeting's, words longer than any title had yet — "Conmemoración", "administradores" broke at 115 %): a
        title too long for a card is found on any day, not in the weeks its event is one of the next. A word of 14 letters
        or more is past what these cards hold at every size (long_titles.py SMALL_HOLDS)."""
        site, pages = S["site"], []
        if "data-ws-list" in (site / "contribute/index.html").read_text(encoding="utf-8"):
            pages.append("contribute/")
        thumbs = small_card_pages("thumbs")
        notice = next((p for p in event_pages()
                       if not p.startswith("es/") and 'id="ev-cancel-next"' in (site / p / "index.html").read_text(encoding="utf-8")), None)
        for kind, found in (("thumbs", thumbs), ("cancelled", [notice] if notice else [])):
            pages += found
            if not found:
                with self.subTest(kind=kind):
                    self.skipTest(f"no event page with small cards of this kind ({kind}) in this build")
        # (round 54's third review: the pages with the longest word are pages with small cards too — without a
        # thumbnail card, a notice and the workshops' list the check went home here, before it looked at them)
        if not pages and not small_card_pages("longest", "en") and not small_card_pages("longest", "es"):
            self.skipTest("no small event cards in this build")
        once = {"contribute/", *thumbs[:1], *([notice] if notice else []), *(p.removeprefix("es/") for ln in ("en", "es") for p in small_card_pages("longest", ln))}
        problems = []
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            longest = small_card_pages("longest", lang)
            for prefs in ({"spacing": "relaxed"}, {"text": 115}, {"text": 115, "spacing": "relaxed"}, {"text": 130}, {"text": 130, "spacing": "relaxed"},
                          {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 800, lang=lang, prefs=prefs)
                try:
                    for path in list(dict.fromkeys([*pages, *(p[len(pre):] for p in longest)])):
                        page = open_page(ctx, pre + path)
                        # (the longest titles: on one page of each kind, at the widths with the narrowest cards)
                        filled = put_titles(page, SMALL_CARDS, lang) if path in once else ()
                        for titles, widths in chain([("", (320, 340, 360, 390, 414, 640, 768, 1024))], ((t, (320, 360, 640, 1024)) for t in filled)):
                            for width in widths:
                                page.set_viewport_size({"width": width, "height": 800})
                                settle(page)
                                if split := broken(page.evaluate(SPLIT_FITTING, "a.cm-mini-card"), SMALL_HOLDS):
                                    problems.append(f"/{pre}{path} {width}px {prefs}: words broken in two: {split} {titles}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_read_pages_subscribe_note_on_tablets(self):
        """(round 38b review) /read/'s "Ways to subscribe" note (from 640px one row: the key, the words, the button —
        read.njk) at 130–150 % with relaxed spacing too, on 640–800px tablets: the page never scrolls sideways (the
        button kept its whole width and ran 20–79px past the screen at 640–720px: "Formas de suscribirte"), the button
        stays inside the note — it goes under the words —, and no word of the note breaks in two ("suscriptores",
        "autosuficiente," beside it); at 100 % and 115 % the button stays beside the words, as before."""
        problems = []
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for prefs in (None, {"text": 115}, {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(640, 900, lang=lang, prefs=prefs)
                try:
                    page = open_page(ctx, pre + "read/")
                    for width in (640, 656, 672, 688, 704, 720, 752, 800):
                        page.set_viewport_size({"width": width, "height": 900})
                        settle(page)
                        where = f"/{pre}read/ {width}px {prefs or '100 %'}"
                        if s := sideways(page):
                            problems.append(f"{where}: {s}")
                        r = page.evaluate(READ_NOTE)
                        if not r:
                            problems.append(f"{where}: no Ways to subscribe note")
                            continue
                        if r["btn"]["right"] > r["box"]["right"] + 0.5:
                            problems.append(f"{where}: the button runs {round(r['btn']['right'] - r['box']['right'])}px past its note")
                        if prefs in (None, {"text": 115}) and r["btn"]["top"] >= r["words"]["bottom"]:
                            problems.append(f"{where}: the button went under the words")
                        if split := page.evaluate(SPLIT_WORDS, READ_NOTE_SEL):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# /read/'s "Ways to subscribe" note (read.njk: the key, the words, the button), found by its button: the note's box, the
# button's and the words' column's
READ_NOTE_SEL = 'section.page-start > div:has(> a.btn-primary[href*="#subscriptions"])'
READ_NOTE = """() => {
  const box = document.querySelector('section.page-start > div:has(> a.btn-primary[href*="#subscriptions"])');
  if (!box) return null;
  const rect = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; };
  return { box: rect(box), btn: rect(box.querySelector(':scope > a.btn-primary')), words: rect(box.querySelector(':scope > div')) };
}"""


# Each button of the open notice: where it is against the notice's own box (which scrolls) and the control bar, and
# whether the button itself is what a tap at its middle and near each end reaches (nothing over it, not scrolled away)
NOTICE_BUTTONS = """() => {
  const box = document.querySelector('[data-gvp-notice]:not([hidden])'), bar = document.querySelector('.gvp-bar');
  if (!box) return null;
  const nb = box.getBoundingClientRect(), bb = bar.getBoundingClientRect();
  return [...box.querySelectorAll('.gvp-notice-actions button')].map((b) => {
    const r = b.getBoundingClientRect();
    const hit = [[0.5, 0.5], [0.5, 0.08], [0.5, 0.92], [0.08, 0.5], [0.92, 0.5]].every(([fx, fy]) => {
      const e = document.elementFromPoint(r.left + r.width * fx, r.top + r.height * fy);
      return !!e && (e === b || b.contains(e)); });
    return { text: b.textContent.trim(), top: Math.round(r.top), bottom: Math.round(r.bottom), inBox: r.top >= nb.top - 0.5 && r.bottom <= nb.bottom + 0.5,
             overBar: r.bottom > bb.top + 0.5, hit, scrolls: box.scrollHeight > box.clientHeight + 1 };
  });
}"""


class DeckNotice(unittest.TestCase):
    """A presentation's "details still blank" notice (presentations.js fillNotice: the Grapevine Meeting's deck opened
    with its blanks empty) on a phone held upright — the stage reflowed —, 320–430px, at 100–150 % text with and
    without relaxed spacing, English and Spanish: its buttons ("Fill them in", "Present anyway") are whole and in
    sight, inside the notice's box and above the control bar, also when its words are taller than the room and it
    scrolls (round 38: at 150 % with relaxed spacing on a 320px phone they were below the notice's fold —
    presentations.css keeps them at its foot)."""

    def test_its_buttons_stay_in_sight(self):
        problems = []
        for lang in ("en", "es"):
            for width in (320, 360, 430):
                for prefs in ({}, {"text": 130, "spacing": "relaxed"}, {"text": 150}, {"text": 150, "spacing": "relaxed"}):
                    ctx = new_context(width, 800, lang=lang, prefs=prefs)
                    try:
                        page = open_page(ctx, ("es/" if lang == "es" else "") + "orientation/?present=grapevine-meeting")
                        page.locator("[data-gvp-notice]:not([hidden]) .gvp-notice-actions button").first.wait_for(timeout=30_000)
                        page.wait_for_timeout(300)
                        where = f"/{'es/' if lang == 'es' else ''} {width}px {prefs or '100 %'}"
                        self.assertTrue(page.evaluate("() => document.querySelector('.gvp').classList.contains('is-reflow')"), where)
                        buttons = page.evaluate(NOTICE_BUTTONS)
                        self.assertEqual(len(buttons or []), 2, where)
                        for b in buttons:
                            if not (b["inBox"] and not b["overBar"] and b["hit"]):
                                problems.append(f"{where}: {b}")
                        page.close()
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
