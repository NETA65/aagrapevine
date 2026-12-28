"""Round 54 · the reworked event pages in a real browser (tests/browser/__init__.py says how to run these; the site
server, the browser and the helpers are test_site_in_browser.py's; the pages' markup and model on their own:
tests/test_r37_event_pages.py, tests/test_r37_spine.py). The owner: "the event pages look so unorganized … or have extra
unneeded information" — an event's page, a series' date, a series' page and the committee meeting's dates page are ONE
family since then: a compact hero, the Details first, "About this event", the flyer (large while the event is to come),
compact rows, one list of other events. What only a browser can say of them, on the day's build:

  * Everywhere   — EVERY event page and series page of the build, English and Spanish (of a monthly series' dates the
                   first and the last), on a 390 × 844 phone:
                   the Details (.evp-facts-card) come FIRST — right under the lede, above the "About" card, the flyer,
                   the dates, "Useful links", "More events" … — and END within the page's first 1,700px (two screens
                   of that phone: until round 54 the quick facts STARTED at about 1,700px, under the card);
                   the hero has THREE actions at most — Join online or "Ask by e-mail for the link" (the one solid
                   button, first), "Add to calendar" (a series' page: "Add the next date"), Directions, a series'
                   "Subscribe to every date" (last) —, none once the event is over, and no way back in it ("See all
                   events" and "All dates" left the hero: the page's foot and its Details have them);
                   the Details say the hero's way in — the same room behind "Join on Zoom", the same e-mail behind
                   "Ask by e-mail for the link" — and, once the event is over, no way in at all (no link, no meeting
                   ID); a value of the Details that is a link (Organized by, Questions, Part of) starts on its
                   label's line, as a value in plain words does, and is still a 44px target (it sat 10px under its
                   label); the hero is compact — it ends 2.5rem under its last line, no tall band of art under its
                   buttons (also at 1280 and 1920px, where a page hero keeps 9rem there: Desktop); nothing scrolls
                   sideways.
  * Phone320     — an event still to come, one that is over, a monthly series' page, a date of it and the committee
                   meeting's dates page, English and Spanish, on a 320px phone: nothing scrolls sideways, the hero's
                   actions are inside the screen, every button is a finger's target (44px), and a series' "Add the
                   next date to calendar" menu opens whole on the screen.
  * JoinLink     — the Details' "Join on Zoom" / "Join on Google Meet" (a real link since round 54: until then the
                   hero's alone; the hero's own words since the review) opens the
                   meeting — a new tab with the address of the hero's button, the page itself stays —, on an
                   event's page, a series' page and the committee meeting's dates page; it is a finger's target, and
                   it and the meeting's ID are kept out of search snippets and of translation.
  * FlyerViewer  — an event's flyer, large: a tap on it opens the site's viewer (no new tab) with that flyer, its title
                   and its "Open" link; Close gives the keyboard back to the flyer; Enter opens it and Escape closes
                   it; a tile of a workshop's "Similar events" opens the viewer with ITS flyer. A portrait flyer keeps
                   to 28rem; a landscape one takes the column's width (its picture is never cropped either way).
                   (round 54's second review) With Data saver on the flyer's empty box is 8rem tall, not a 3:4 box of
                   420–600px, and "Show images" brings the picture in its own shape.
  * FlyerTiles   — (round 54's second review) the title under a flyer's tile of "Similar events" on 320–390px phones
                   at 100 % and 115 % text, English and Spanish: never cut (its last words are its city), no line that
                   starts with the long dash, "(in Spanish)" in one piece. (round 54's fourth review) Whole on as many
                   lines as it needs: the title has no limit of lines (four cut a title of five). (round 54's fifth
                   review) And inside its tile at 130 % and 150 % text with relaxed spacing on 320–390px phones, with
                   a longer word glued to the long dash than the day's titles have ("Anniversary —" reached 27px past
                   its tile and the page scrolled sideways).
  * SeriesIntro  — (round 54's second review) a series' page's intro ends with its next date's time: the time, its
                   zone and the full stop are one box, on ONE line at 320–430px ("7:00 – 8:00" | "PM CST." until then).
  * Desktop      — from 1024px the Details are the right column, level with the "About" card, and stay in view while
                   the main column scrolls (sticky under the header: on a page whose main column has more than the
                   "About" card) — but not at 130–150 % text or with relaxed
                   spacing, where a tall card under the fixed header would hide its own end; the hero ends 2.5rem
                   under its last line at 1280 and 1920px too; at 150 % text on a 640–1280px screen the small cards
                   of "More events" keep their words right under the date tile (in a row of cards of one height the
                   shorter ones had a hole of 40–180px there); a small card with its flyer's thumbnail keeps 10rem for
                   its words at every width (the thumbnail goes under the date tile in a narrow cell: the words had
                   104–132px between the two). (round 54's second review) "Narrow" is under 24.5rem of the cell — a
                   390–414px phone's card, 768–834px and 1180–1280px screens too —, and the rule holds at 115 % text
                   and with relaxed spacing: on EVERY page with such cards no word on two lines ("Informatio|n",
                   "Duncanvill|e"), the thumbnail in one of its three places, 12em for the words with relaxed spacing
                   or the words under the tile.
  * LargeText    — the first date of each monthly series at 130–150 % text (with relaxed spacing too, and relaxed
                   spacing alone) on 320–390px phones, English and Spanish: every step of the breadcrumb is inside the
                   screen and 44px both ways — the series' name takes a line of its own when "Home › Events ›" leaves
                   it less than 6rem ("Inicio › Eventos ›" left it 27px, and its link pushed every Spanish date of a
                   series 15px sideways; with relaxed spacing it was 32px tall) —, and every chip of "Dates near this
                   one" stays inside its card with its words inside it, whole (a past date with its year was 273px in
                   a 212px list). At 100 % on 360–414px phones the three steps are one line, each chip one line.
                   (round 54's second review) With relaxed spacing the Details keep whole words on 320–414px phones
                   at 100–130 % text: a value needs 9rem beside its label there, and goes under it with less (the
                   "Part of" row's rule broke "Wednesda|y", "noviembr|e").
  * UsefulFold   — (round 54's review, amendment A6) a long list of "Useful links" — more than six rows: a workshop's,
                   the booth's — shows five rows and folds the rest under "More resources (N)": a native <details>,
                   closed; a tap opens it and a tap closes it, Enter and the space bar too, its summary a 44px target
                   with the site's focus ring and a chevron that turns; nothing sideways on a 320px phone, open or
                   closed, and whole words at 150 % text. A list of six rows or fewer has no fold. (round 54's second
                   review) With the fold open a tap on the bar's lowest pixels closes it — it opened the first folded
                   row's link, whose 44px target lay over the bar.
  * Narrow       — the rows of "Useful links" on 320–390px phones at 130–150 % text, English and Spanish: a row's
                   button ("Start the presentation (in Spanish)", "Iniciar la pantalla") and the fold's summary keep
                   whole words (the button's label had 60–80px beside the row's icon: "presentati|on"), and every word
                   of a row that fits its line is whole. (round 54's second review) The "About" card's link button
                   ("Website: citywidedallasaa.org") and its heading "More information" keep whole words on a 320px
                   phone at 150 % text.
  * Rows         — (round 54's second review) a row's title that is a link shows it — a quiet underline, light and dark
                   theme; the one title that is no link has none; the link is its words, never the whole row —, and a
                   row's own links (the workshop guides) stand further apart on a phone than the two lines of one link.
  * Laptop       — the Details column on a 1366 × 650 laptop window: it stays in view by the site's rule for a side
                   column (sticky-aside) and is never taller than the window — its end is inside the window and every
                   row can be reached (an 824px card kept "Organized by", "Questions" and "Part of" below the screen
                   for the whole scroll); with the language banner shown it ends above the banner; in a window under
                   640px high it scrolls with the page. (round 54's second review) Beside the "About" card ALONE the
                   Details are whole, as the page — no column of their own capped at the window's height (the Area
                   Chairs meetings' card ended under the fade on that laptop) —, and every page's markup follows the
                   rule; a link of the scrolling column that the keyboard reaches rests clear of the column's fade
                   (24px or more above its foot), and none is cut at its top on the way back.
  * PastBanner   — (round 54's second review) the banner of EVERY page that is over, on 320–430px phones, English and
                   Spanish: its lines stand one line height apart — the line with its link too (a 44px box in the
                   sentence made it 34px high among lines of 23px) —, and the link is still a finger's target.
  * PastFlyer    — (a privacy ruling) the flyer of an event that is over is SMALL — a tile about 7.5rem wide with
                   "View flyer" beside it, each opening the viewer —, never large enough to read in place; the large
                   flyer is for events still to come. (round 54's second review) Its picture is Google's 320px one on
                   every past page, and a landscape flyer's tile takes the picture's own shape (a 58px strip in a
                   160px tile until then); on EVERY past page with a small flyer each button of its row starts beside
                   the tile — a page with two (its flyer is all it has: "View flyer" and Share) had them under it.
                   (round 54's fourth review) At larger text a single button's label is on ONE line: beside the tile
                   where one line fits there, else under it ("Ver" | "volante" beside the tile until then).
  * Magazines    — (round 54's second review) the magazines' tiles at 130–150 % text and with relaxed spacing on
                   320–375px phones and a phone held sideways: whole words ("GRAPE|VINE", "Januar|y" until then);
                   at 100 % the cover stays beside the words. (Round 54's third review) The words go under the cover
                   only where the tile's own longest word would not fit beside it — never by a fixed width, which
                   sent them under it in half of the tiles where nothing would have broken —, with the longest labels
                   a tile will ever carry set into it (every month in both languages, a double issue, the longest
                   theme words): no word in two. (round 54's fourth review) The page's own labels are read at every
                   size, and a word of the tile's link ("See this issue") counts with its arrow.
  * Keyboard     — the hero's "Add to calendar" menu closes when Tab moves past its last item: the next stops are
                   never hidden behind its panel (WCAG 2.4.11); the focus ring of a row's title and of a link of the
                   Details hugs its words — it ran through the line under it —, and a tap 9px above or under the
                   words still opens the link. (round 54's second review — the menu was dead in Safari's engine: a
                   press there sends the focus to <main>, which holds the menu, and the rule above took that for
                   leaving) The menu STAYS open when the focus goes to <main> or its own note is pressed — an event's
                   hero, a series', the committee meeting's dates page (its hero, a date's menu), /events/ and
                   /meetings/ —, and with WebKit's press acted out in Chrome (the Code check has no WebKit) a tap and
                   a click on "Google Calendar" open its new tab and on the .ics item make its file. An item of the
                   hero's menu shows its focus ring on the menu's white panel (the hero's white ring was 1.0:1 there):
                   3:1 at least, in the light theme, the dark one and with high contrast.
  * NoScript     — without JavaScript on a 360–414px phone the opened calendar menu stays inside the screen (it ran
                   24px past the right edge beside "Join on Zoom"), and a landscape flyer takes its own shape (a
                   152px strip in a 421px grey box until then).
  * Notice       — a cancelled event's notice (pages built for it from the real templates, for a made-up workshop a
                   month ahead with two more like it to come: the day's build has such a page only while a cancelled
                   event's day is not over — fixture_pages.py), English and Spanish, on 320 and 390px phones, at
                   150 % text with relaxed spacing too: nothing sideways, the compact hero, every button a finger's
                   target, nothing that invites anyone to come (no Join, no "Add to calendar", no flyer, no Details
                   to join by), "Coming up instead" as small cards whose date tile and words start level (in Spanish
                   no day of the week in the tile), and the way back to the events list; (round 54's second review)
                   its own sentence in whole words at 150 % with relaxed spacing ("cancelle|d." — on any day: the
                   round-38 check of it needs a real notice in the day's build).
  * Passcode     — an event file's `passcode:` line (pages built for it from the real templates, for a made-up
                   orientation held at a place and on Zoom and a made-up talk held online only, a month ahead, with
                   a passcode of ten wide characters — fixture_pages.py), English and Spanish, on 320 and 360px
                   phones, at 130 % and 150 % text and with relaxed spacing too: the Details' "Join online" row still
                   fits with its one more line — nothing sideways; the link, the meeting ID and under it the passcode,
                   each value whole on one line inside the card, out of search snippets and of translation; every
                   button a finger's target —, and "About this event" says how to join no more.

The checks read which pages to open from the BUILD (its sitemap, its files): an event is "still to come" or "over" as
the build says — the pages hide nothing by the clock (no data-cm-expire on them) —, so the hour and the day of the run
change nothing. The browser reaches no other site: a meeting's room, Google Drive's preview and a flyer's picture are
answered by stand-ins here.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r54_event_pages -v     (from the tests folder)
"""
from __future__ import annotations

import io
import json
import re
import unittest
from datetime import datetime, timedelta, timezone

from browser.fixture_pages import build_pages, serving
from browser.test_r35_ev_page import event_pages
from browser.test_r37_event_page import BUTTONS, HERO_JOIN, PAPER_FLYER
from browser.test_r38_large_text import FACTS, SPLIT_FITTING, SPLIT_WORDS, small_card_pages
from browser.test_site_in_browser import ROOT, S, SIDEWAYS, contrast, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

# (the lesson of round 52) with motion reduced the site's 0.01 ms transitions run on every property: a part that
# becomes visible TRANSITIONS to it, and on a cold start Chrome held those at their start — a link that takes no tap,
# words innerText reads as "". After every page open: no visibility transition left.
SETTLED = "() => !document.getAnimations().some((a) => a.transitionProperty === 'visibility')"
# two frames drawn (page.evaluate awaits the promise; wait_for_function never polls an async function)
FRAMES = "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))"
OUTSIDE = re.compile(r"^https?://(?!127\.0\.0\.1[:/])")
ROOM = "<!doctype html><meta charset=\"utf-8\"><title>A meeting's room (a stand-in)</title><p>A meeting's room.</p>"
FAKE_DRIVE = "<!doctype html><meta charset=\"utf-8\"><title>A flyer (a stand-in)</title><p>A flyer.</p><a href=\"#\">a link of Drive's</a>"


def opened(ctx, path: str, errors: list | None = None):
    """The page open, its fonts in, nothing still on its way into sight."""
    page = open_page(ctx, path, errors)
    page.wait_for_function(SETTLED, timeout=20_000)
    return page


def touch_phone(lang: str = "en", width: int = 390, height: int = 844, prefs: dict | None = None):
    """A phone a finger taps (the screen at 1×: at 2× DevTools lays another site's frame out at half — __init__.py);
    `prefs`: the site's own settings (text size, spacing), saved before any page script — as new_context does."""
    ctx = S["browser"].new_context(viewport={"width": width, "height": height}, has_touch=True, reduced_motion="reduce",
                                   service_workers="block", timezone_id="America/Chicago",
                                   locale="es-US" if lang == "es" else "en-US")
    if prefs:
        ctx.add_init_script("(s => { try { for (const k in s) localStorage.setItem(k, s[k]); } catch (e) {} })("
                            + json.dumps({"gvlv-prefs": json.dumps(prefs)}) + ");")
    return ctx


def stand_ins(ctx, picture: bytes | None = None) -> list[str]:
    """The other sites the pages reach for, answered here: a page asked of one (a meeting's room in a new tab, Google
    Drive's preview in the viewer's frame) gets a small page of the test's own, a flyer's picture `picture` (a PNG) when
    there is one — anything else nothing. → the list every address asked for is added to."""
    asked: list[str] = []

    def answer(route):
        req = route.request
        asked.append(req.url)
        if req.resource_type == "document":
            body = FAKE_DRIVE if "drive.google.com" in req.url else ROOM
            return route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=body)
        if picture is not None and req.resource_type == "image" and "googleusercontent.com" in req.url:
            return route.fulfill(status=200, headers={"content-type": "image/png"}, body=picture)
        return route.fulfill(status=404, body="")
    ctx.route(OUTSIDE, answer)
    return asked


def scan() -> list[dict]:
    """The English event pages and series pages of the build, as their files say: [{path, past, series, date (a date of
    a monthly series), online (its hero has a button to a meeting's room: HERO_JOIN), join (a real link to join in its
    Details), paper (it prints its flyer's address — it has a flyer: PAPER_FLYER), flyer (its flyer, large), tiles
    ("Similar events" with other events' flyers), chips, size (of its file)}] — not the forwarders of old addresses,
    not a cancelled event's notice. A check of the Details' link or of the large flyer picks its pages by `online` and
    `paper` — what the page says it has, whatever its markup shows of it (test_r37_event_page.py) —, so a page that
    lost the link or the flyer FAILS the check instead of skipping it.
    (round 54's second review) `beside`: its main column has MORE than the "About" card — its flyer's section, a
    series' date's chips, useful links, a series' page's dates —: the Details stay in view beside it; `solo`: no main
    column at all; `sticky`: its Details column carries the site's sticky-aside (what the page's markup says: checked
    against the two — Laptop); `facts`: how many rows its Details have.
    (round 54's fourth review) `small`, `flyer`, `tiles` and `fold` are read by the exact markup the templates write
    today (class="evp-flyer-small" …). A page that marks one of these parts by its class in another way — one more
    class beside it, say — is a page the exact reading misses: scan() RAISES there, with the page's name. Read as a
    page "without" the part, every check that picks its pages by it skipped ("no event that is over with a flyer in
    this build"), and the run stayed green."""
    site, out = S["site"], []
    for f in sorted((site / "events").glob("**/index.html")):
        rel = f.parent.relative_to(site).as_posix() + "/"
        html = f.read_text(encoding="utf-8")
        if rel == "events/" or 'http-equiv="refresh"' in html or "data-ev-cancelled" in html or "evp-crumbs" not in html:
            continue
        out.append({"path": rel, "past": 'class="evp-banner is-past"' in html, "series": rel.startswith("events/series/"),
                    "date": "/ev-recurring-" in "/" + rel, "online": bool(HERO_JOIN.search(html)),
                    "join": 'class="btn-primary btn-sm evp-join"' in html, "paper": bool(PAPER_FLYER.search(html)),
                    "flyer": 'class="evp-flyer-big"' in html, "small": 'class="evp-flyer-small"' in html,
                    "tiles": 'class="evp-flyers"' in html, "chips": "evp-chips" in html,
                    # (round 54's review) "Useful links": its rows, whether a long list is folded; the cards of the
                    # other events; a hero whose calendar menu shares its row with a Join button
                    "rows": html.count('<li class="evp-row'), "fold": '<details class="evp-rows-more">' in html,
                    "cards": html.count("cm-mini-card evp-mini"), "size": len(html),
                    "solo": 'class="evp-top is-solo"' in html, "sticky": 'class="evp-top-facts sticky-aside"' in html,
                    "facts": len(re.findall(r"<dt>", html))})
        p = out[-1]
        # (round 54's fourth review) the same four parts once more, by the class alone — wherever it stands in a class
        # attribute, whatever tag carries it (a whole class name: "evp-flyer-small-row" is not "evp-flyer-small"). A
        # part this second reading finds and the exact one above missed is a failure, never a page without the part.
        for key, mark in (("small", "evp-flyer-small"), ("flyer", "evp-flyer-big"), ("tiles", "evp-flyers"), ("fold", "evp-rows-more")):
            if not p[key] and mark in html and re.search(r'\sclass="(?:[^"]*\s)?' + re.escape(mark) + r'(?:\s[^"]*)?"', html):
                raise AssertionError(f"scan() reads \"{mark}\" by a markup that /{rel} no longer writes: the page has the class and "
                                     f"scan() did not see it (bring scan()'s exact pattern for it up to date)")
        p["beside"] = bool(p["series"] or p["flyer"] or p["small"] or p["chips"] or p["rows"])
    return out


def first(pages: list[dict], **want) -> str:
    """The first page of scan() with these marks, "" for none."""
    return next((p["path"] for p in pages if all(p[k] == v for k, v in want.items())), "")


# ------------------------------------------------------------------------------------------------- every page, a phone
# How far the hero runs under its last line (its title, the line under it, its buttons), in rem: the compact hero of
# these pages ends 2.5rem under it (committee.css .gv-hero.evp-hero) — a page hero elsewhere keeps a band of art there
# (3.5rem on a phone, 9rem on a desktop: main.css's 24–30rem minimum).
HERO_FOOT = """() => { const hero = document.querySelector('.gv-hero'); if (!hero) return null;
  const parts = [...hero.querySelectorAll('.gv-hero-copy :is(h1, .gv-hero-sub, .gv-hero-eyebrow, .hero-actions > *)')].filter((e) => e.getClientRects().length);
  // (round 56: beside a very short title the grapes may end lower than the words do, and the hero right under them: the room
  // that a phone's words leave them, or the hero's least height on a computer — there 2rem more at most, and the height of
  // the label above the title where a page has none)
  const copy = hero.querySelector('.gv-hero-copy'), words = Math.max(...parts.map((e) => (e.matches('details') ? e.querySelector('summary') : e).getBoundingClientRect().bottom));
  const room = copy.getBoundingClientRect().top + (parseFloat(getComputedStyle(copy, '::before').height) || 0) - 40, least = hero.getBoundingClientRect().top + (parseFloat(getComputedStyle(hero).minHeight) || 0) - 40;
  const last = Math.max(words, room, Math.min(least, words + (hero.querySelector('.gv-hero-eyebrow') ? 32 : 72)));
  return { compact: hero.classList.contains('evp-hero'),
           under: (hero.getBoundingClientRect().bottom - last) / parseFloat(getComputedStyle(document.documentElement).fontSize) }; }"""
COMPACT = 3                 # rem: 2.5 under the hero's last line, and room for a rounded pixel
# The Details' rows whose value starts with plain words (kind "text") or with a link ("link"): how far the middle of
# the value's first line is under the middle of its label's (the label is smaller: the same few tenths of a pixel for
# every row), and a link's own height. (A row that starts with the Join button or an icon's line is neither.)
FACT_ROWS = """() => { const rg = document.createRange();
  const mid = (el) => { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) { const p = n.parentElement;
      if (!n.textContent.trim() || !p || p.closest('.sr-only') || !p.getClientRects().length) continue;
      rg.selectNodeContents(n); const r = [...rg.getClientRects()].find((x) => x.width > 0.5); if (r) return r.top + r.height / 2; }
    return null; };
  // (a link's target: its own box and the room above and below it that is its own — its ::after, round 54's review)
  const room = (a) => { const s = getComputedStyle(a, '::after');
    return s.content === 'none' || s.position !== 'absolute' ? 0 : -(parseFloat(s.top) || 0) - (parseFloat(s.bottom) || 0); };
  return [...document.querySelectorAll('.evp-facts > div')].map((d) => { const dt = d.querySelector('dt'), dd = d.querySelector('dd');
    const first = [...dd.childNodes].find((n) => n.nodeType === 1 || n.textContent.trim());
    const link = first && first.nodeType === 1 && first.matches('a.tap-link');
    const kind = !first ? '' : first.nodeType === 3 || first.tagName === 'TIME' ? 'text' : link ? 'link' : '';
    return { label: dt.textContent.trim(), kind, off: mid(dd) - mid(dt), height: link ? first.getBoundingClientRect().height + room(first) : null }; })
    .filter((r) => r.kind); }"""
# One page's measures: is it a cancelled event's notice, is the event over; the page's width against the screen's; its
# hero's foot (HERO_FOOT) and its Details' rows (FACT_ROWS); the Details' box (page px) and rows; the lede's foot; the
# tops of everything that must come AFTER the Details; the hero's actions as drawn, in order — what each is, whether it
# is the solid one —, every address the hero links to, and the ways in: the hero's and the Details'.
MEASURE = """() => { const de = document.documentElement, q = (s) => document.querySelector(s), heroFoot = """ + HERO_FOOT + """, factRows = """ + FACT_ROWS + """;
  const drawn = (e) => e.getClientRects().length > 0, y = (v) => Math.round(v + scrollY);
  const facts = q('.evp-facts-card'), lede = q('.evp-lede'), hero = q('.gv-hero');
  const later = [...document.querySelectorAll('.evp-page :is(article.evp-card, .evp-flyer-sec, .evp-dates, .evp-chips, .evp-useful, .evp-more, .evp-similar, .evp-month, #subscribe)')]
    .filter(drawn).map((e) => y(e.getBoundingClientRect().top));
  const kind = (a) => a.matches('details.cm-menu') ? 'menu' : a.matches('a[data-ev-ask]') ? 'ask' : a.matches('a[href="#subscribe"]') ? 'subscribe'
    : a.matches('a[href*="google.com/maps"]') ? 'directions' : a.matches('a[target="_blank"]') ? 'join' : 'other';
  const acts = [...document.querySelectorAll('.evp-hero-actions > *')].filter(drawn).map((a) => {
    const b = a.matches('details') ? a.querySelector('summary') : a, r = b.getBoundingClientRect();
    return { kind: kind(a), solid: b.classList.contains('btn-light'), left: r.left, right: r.right, height: r.height }; });
  const href = (s) => { const a = q(s); return a ? a.getAttribute('href') : null; };
  const words = (s) => { const a = q(s); if (!a) return null; const c = a.cloneNode(true); c.querySelectorAll('.sr-only, svg').forEach((e) => e.remove());
    return c.textContent.replace(/\\s+/g, ' ').trim(); };
  return { notice: !!q('[data-ev-cancelled]'), past: !!q('.evp-banner.is-past'), scroll: de.scrollWidth, width: de.clientWidth,
    hero: heroFoot(), factRows: factRows(),
    facts: facts && { top: y(facts.getBoundingClientRect().top), bottom: y(facts.getBoundingClientRect().bottom),
                      rows: document.querySelectorAll('.evp-facts > div').length },
    lede: lede && y(lede.getBoundingClientRect().bottom), later, acts,
    heroLinks: hero ? [...hero.querySelectorAll('.gv-hero-copy a[href]')].map((a) => a.getAttribute('href')) : [],
    // the ways in: the hero's (a room, or an e-mail to ask for the link) and the Details' (their Join row)
    way: { heroJoin: href('.evp-hero-actions > a.btn-light[target="_blank"]:not([href*="google.com/maps"])'), heroAsk: href('.evp-hero-actions > a[data-ev-ask]'),
           join: href('.evp-facts .evp-fact-join a.evp-join[target="_blank"]'), ask: href('.evp-facts .evp-fact-join a[data-ev-ask]'),
           // (the two buttons' own words, without what only a screen reader hears: "Join on Zoom" in both places)
           heroWords: words('.evp-hero-actions > a.btn-light[target="_blank"]:not([href*="google.com/maps"])'), joinWords: words('.evp-facts .evp-fact-join a.evp-join[target="_blank"]'),
           rows: document.querySelectorAll('.evp-facts .evp-fact-join').length, links: document.querySelectorAll('.evp-facts a.evp-join').length,
           codes: document.querySelectorAll('.evp-facts .evp-fact-code').length } }; }"""
TWO_SCREENS = 1700          # the Details end within the first 1,700px of a 390 × 844 phone's page (two of its screens)
ORDER = ("join", "ask", "menu", "directions", "subscribe")


class Everywhere(unittest.TestCase):
    """One visit of every event page and series page, English and Spanish, on a 390 × 844 phone (setUpClass); each
    check reads what it measured."""
    rows: dict[str, dict] = {}

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import TimeoutError as Stalled
        cls.rows = {}
        paths = event_pages()
        for lang in ("en", "es"):
            ctx = new_context(390, 844, lang=lang)
            try:
                page = ctx.new_page()
                for path in paths:
                    if path.startswith("es/") != (lang == "es"):
                        continue
                    # (round 54's second review: ONE more try of a page load that stalled — on a busy computer a
                    # single load out of 220 ran past its minute twice, and all six checks of the class were lost
                    # with it; a page that does not answer twice is a failure)
                    try:
                        r = page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
                    except Stalled:
                        r = page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
                    if not r or r.status != 200:
                        raise AssertionError(f"/{path} answered {r.status if r else 'nothing'}, not 200")
                    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                    page.wait_for_function(SETTLED, timeout=20_000)
                    cls.rows[path] = page.evaluate(MEASURE)
                page.close()
            finally:
                ctx.close()

    def pages(self) -> dict[str, dict]:
        """The pages measured — but a cancelled event's notice (a short notice: no Details, no actions)."""
        rows = {p: r for p, r in self.rows.items() if not r["notice"]}
        if not rows:
            self.skipTest("no event page in this build")
        return rows

    def test_the_details_come_first_within_two_screens(self):
        problems = []
        for path, r in self.pages().items():
            f = r["facts"]
            if not f or f["rows"] < 2:
                problems.append(f"/{path}: no Details ({f})")
                continue
            if r["lede"] is None or f["top"] < r["lede"] - 1:
                problems.append(f"/{path}: the Details ({f['top']}px) are not under the lede ({r['lede']}px)")
            if not r["later"] or min(r["later"]) < f["bottom"] - 1:
                problems.append(f"/{path}: something comes before the Details end ({f['bottom']}px): {sorted(r['later'])[:3]}")
            if f["bottom"] > TWO_SCREENS:
                problems.append(f"/{path}: the Details end at {f['bottom']}px, past the first {TWO_SCREENS}px")
        self.assertEqual(problems, [])

    def test_the_hero_has_three_actions_at_most(self):
        problems, seen = [], {"over": 0, "to come": 0, "series": 0}
        for path, r in self.pages().items():
            acts, kinds = r["acts"], [a["kind"] for a in r["acts"]]
            series = "/series/" in "/" + path
            if r["past"]:
                seen["over"] += 1
                if acts:
                    problems.append(f"/{path}: it is over, yet its hero offers {kinds}")
                continue
            seen["series" if series else "to come"] += 1
            if not 1 <= len(acts) <= 3:
                problems.append(f"/{path}: {len(acts)} actions in its hero: {kinds}")
            if "other" in kinds or len(set(kinds)) != len(kinds) or kinds != sorted(kinds, key=ORDER.index):
                problems.append(f"/{path}: its hero's actions, in this order: {kinds} (each once, as {ORDER})")
            if kinds.count("menu") != 1:
                problems.append(f"/{path}: no \"Add to calendar\" (or two) in its hero: {kinds}")
            if ("subscribe" in kinds) != series:
                problems.append(f"/{path}: \"Subscribe to every date\" is a series' page's button: {kinds}")
            if [a["solid"] for a in acts] != [True] + [False] * (len(acts) - 1):
                problems.append(f"/{path}: ONE solid button, the first: {[(a['kind'], a['solid']) for a in acts]}")
            if any(a["left"] < -0.5 or a["right"] > r["width"] + 0.5 or a["height"] < 43.5 for a in acts):
                problems.append(f"/{path}: an action outside the screen or under 44px: {acts}")
            # the ways back left the hero: "See all events" (the events list) and "All dates" (a series' own list)
            back = [h for h in r["heroLinks"] if re.search(r"/events/(?:#[^/]*)?$", h) or "#evp-all-dates" in h]
            if back:
                problems.append(f"/{path}: a way back in its hero: {back}")
        self.assertEqual(problems, [])
        self.assertGreater(seen["to come"] + seen["series"], 0, f"no event page with a hero's actions looked at: {seen}")

    def test_a_link_in_the_details_starts_on_its_labels_line(self):
        """A value that is a link — Organized by, Questions, Part of — is a 44px target on a phone (.tap-link); as a
        box with its words in the middle it sat 10px under the label beside it. It starts on its label's line, as a
        value in plain words does: the same distance from its label, to 2px (the row's own plain values are the
        measure, on every page) — and keeps its 44px (its box and the room that is its own above and below it:
        Keyboard checks that a tap there opens it)."""
        problems, links = [], 0
        for path, r in self.pages().items():
            plain = sorted(x["off"] for x in r["factRows"] if x["kind"] == "text")
            if not plain:
                problems.append(f"/{path}: no value in plain words in its Details (When …)")
                continue
            level = plain[len(plain) // 2]
            if plain[-1] - plain[0] > 2:
                problems.append(f"/{path}: its plain values are not level with their labels: {plain}")
            for x in r["factRows"]:
                if x["kind"] == "link":
                    links += 1
                    if abs(x["off"] - level) > 2:
                        problems.append(f"/{path}: \"{x['label']}\" — its link {x['off'] - level:+.1f}px off its label's line")
                    if x["height"] < 43.5:
                        problems.append(f"/{path}: \"{x['label']}\" — its link is {x['height']:.0f}px tall")
        self.assertEqual(problems, [])
        self.assertGreater(links, 0, "no Details row with a link looked at (Organized by …)")

    def test_the_hero_is_compact(self):
        tall = {p: r["hero"] for p, r in self.rows.items() if not r["hero"] or not r["hero"]["compact"] or r["hero"]["under"] > COMPACT}
        self.assertEqual(tall, {}, f"a hero that runs more than {COMPACT}rem under its last line")

    def test_the_details_say_the_heros_way_in(self):
        """How to join is said ONCE in full, in the Details: the room behind the hero's "Join on Zoom" is the room of
        the Details' button of the same words, the e-mail behind "Ask by e-mail for the link" the same e-mail — one link, never two —,
        and a page with neither has no Join row to press. Once the event is over there is nothing to join: no link,
        no meeting ID (the guard of rounds 37 and 50, on what the browser shows)."""
        problems, seen = [], {"join": 0, "ask": 0, "over": 0}
        for path, r in self.pages().items():
            w = r["way"]
            if r["past"]:
                seen["over"] += 1
                if w["rows"] or w["links"] or w["codes"] or w["heroJoin"] or w["heroAsk"]:
                    problems.append(f"/{path}: it is over, yet it says how to join: {w}")
                continue
            if w["heroJoin"]:
                seen["join"] += 1
                if w["join"] != w["heroJoin"] or w["links"] != 1:
                    problems.append(f"/{path}: its Details' link ({w['join']}, {w['links']} of them) is not its hero's ({w['heroJoin']})")
                # (round 54's review: ONE name for the way in — it was "Join on Google Meet" in a series' hero, "Join
                # online" in its dates' and "Join the meeting" in the Details)
                if not w["heroWords"] or w["joinWords"] != w["heroWords"]:
                    problems.append(f"/{path}: the hero says \"{w['heroWords']}\", the Details \"{w['joinWords']}\"")
            elif w["heroAsk"]:
                seen["ask"] += 1
                if w["ask"] != w["heroAsk"] or w["links"] != 1:
                    problems.append(f"/{path}: its Details ask at {w['ask']} ({w['links']} links), its hero at {w['heroAsk']}")
            elif w["links"]:
                problems.append(f"/{path}: a link to join in its Details and none in its hero: {w}")
        self.assertEqual(problems, [])
        if not seen["join"] + seen["ask"]:
            self.skipTest(f"no event held online still to come in this build ({seen})")

    def test_no_page_scrolls_sideways(self):
        wide = {p: (r["scroll"], r["width"]) for p, r in self.rows.items() if r["scroll"] > r["width"]}
        self.assertEqual(wide, {})


# ------------------------------------------------------------------------------------------------- a 320px phone
# the hero's actions (their buttons' boxes) and, once a menu is open, its panel
HERO_BOXES = """() => [...document.querySelectorAll('.evp-hero-actions > *')].filter((e) => e.getClientRects().length).map((a) => {
  const r = (a.matches('details') ? a.querySelector('summary') : a).getBoundingClientRect();
  return { left: Math.round(r.left), right: Math.round(r.right), t: (a.textContent || '').trim().slice(0, 30) }; })"""
PANEL = """() => { const p = document.querySelector('.evp-hero-actions details.cm-menu[open] .cm-menu-panel');
  if (!p) return null; p.scrollIntoView({ block: 'center' }); const b = p.getBoundingClientRect();
  return { left: b.left, right: b.right, vw: document.documentElement.clientWidth,
    hits: [...p.querySelectorAll('a, button')].map((el) => { const r = el.getBoundingClientRect();
      const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!(h && el.contains(h)); }) }; }"""


class Phone320(unittest.TestCase):
    def chosen(self) -> dict[str, str]:
        """An event still to come (with a link to join and its flyer when the build has such a page), one that is
        over (a workshop with its similar events when there is one), a monthly series' page, a date of it still to
        come, the committee meeting's dates page: {what: English path}."""
        found = scan()
        ahead = [p for p in found if not p["past"] and not p["series"] and not p["date"]]
        over = [p for p in found if p["past"]]
        out = {"to come": first(ahead, join=True, flyer=True) or first(ahead, join=True) or first(ahead),
               "over": first(over, tiles=True) or first(over, flyer=True) or first(over),
               "a series": next((p["path"] for p in found if p["series"] and "committee-meeting" not in p["path"]), ""),
               "a date": first(found, date=True, past=False),
               "the committee meeting's dates": first(found, path="events/series/committee-meeting/")}
        return {k: v for k, v in out.items() if v}

    def test_nothing_sideways_at_320(self):
        pages = self.chosen()
        for must in ("to come", "over", "a series"):
            if must not in pages:
                self.skipTest(f"no event page {must} in this build")
        problems = []
        for lang in ("en", "es"):
            ctx = new_context(320, 700, lang=lang)
            try:
                for what, path in pages.items():
                    errors: list[str] = []
                    page = opened(ctx, ("es/" if lang == "es" else "") + path, errors)
                    where = f"/{'es/' if lang == 'es' else ''}{path} ({what})"
                    r = page.evaluate(SIDEWAYS)
                    if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                        problems.append(f"{where}: scrolls {r['moved']}px sideways ({r['scrollWidth']} in {r['width']}): {r['wide']}")
                    out = [b for b in page.evaluate(HERO_BOXES) if b["left"] < 0 or b["right"] > 320]
                    if out:
                        problems.append(f"{where}: a hero action outside the screen: {out}")
                    if small := page.evaluate(BUTTONS):
                        problems.append(f"{where}: buttons under 44px: {small[:4]}")
                    if errors:
                        problems.append(f"{where}: {errors}")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])

    def test_a_series_calendar_menu_opens_whole(self):
        """"Add the next date to calendar" on a series' page and on the committee meeting's dates page (round 54: the
        menu adds that date and nothing else): its panel inside a 320px screen, every choice in reach."""
        pages = {k: v for k, v in self.chosen().items() if k in ("a series", "the committee meeting's dates")}
        if not pages:
            self.skipTest("no series page in this build")
        for lang in ("en", "es"):
            for what, path in pages.items():
                with self.subTest(lang=lang, page=what):
                    ctx = new_context(320, 700, lang=lang)
                    try:
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        page.locator(".evp-hero-actions details.cm-menu > summary").click()
                        page.wait_for_function("() => !!document.querySelector('.evp-hero-actions details.cm-menu[open]')", timeout=5000)
                        page.evaluate(FRAMES)
                        r = page.evaluate(PANEL)
                        self.assertIsNotNone(r, "the menu opened")
                        self.assertGreaterEqual(r["left"], 0, r)
                        self.assertLessEqual(r["right"], r["vw"], r)
                        self.assertTrue(r["hits"] and all(r["hits"]), r)
                        self.assertEqual(page.locator(".evp-hero-actions details.cm-menu a[href='#subscribe']").count(), 0,
                                         "the subscription is the hero's own button, never a line of this menu")
                    finally:
                        ctx.close()


# ------------------------------------------------------------------------------------------------- the Join link
# the Details' Join row: its link, the hero's own Join button, the codes under it
JOIN = """() => { const row = document.querySelector('.evp-facts .evp-fact-join'), a = row && row.querySelector('a.evp-join[target="_blank"]');
  const hero = document.querySelector('.evp-hero-actions > a.btn-light[target="_blank"]');
  if (!a) return null; const r = a.getBoundingClientRect();
  return { href: a.getAttribute('href'), rel: a.getAttribute('rel') || '', nosnippet: a.hasAttribute('data-nosnippet'), translate: a.getAttribute('translate'),
    hero: hero ? hero.getAttribute('href') : null, links: row.querySelectorAll('a.evp-join').length,
    width: r.width, height: r.height, left: r.left, right: r.right, vw: document.documentElement.clientWidth,
    codes: [...row.querySelectorAll('.evp-fact-code > span')].map((s) => ({ text: s.textContent.trim(), nosnippet: s.hasAttribute('data-nosnippet'),
                                                                              translate: s.getAttribute('translate') })) }; }"""


class JoinLink(unittest.TestCase):
    def test_the_details_link_opens_the_meeting(self):
        # the pages whose HERO has a button to a meeting's room (an event still to come, a series' page, the committee
        # meeting's dates page): each must say the same way in in its Details
        found = scan()
        pages = {"an event": first(found, online=True, past=False, series=False, date=False) or first(found, online=True, past=False, series=False),
                 "a series": next((p["path"] for p in found if p["series"] and p["online"] and "committee-meeting" not in p["path"]), ""),
                 "the committee meeting's dates": first(found, path="events/series/committee-meeting/", online=True)}
        pages = {k: v for k, v in pages.items() if v}
        if not pages:
            self.skipTest("no event page with a button to a meeting's room in this build")
        for what, path in pages.items():
            for lang in (("en", "es") if what == "an event" else ("en",)):
                with self.subTest(page=what, path=path, lang=lang):
                    ctx = touch_phone(lang)
                    try:
                        asked = stand_ins(ctx)
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        j = page.evaluate(JOIN)
                        self.assertIsNotNone(j, "a real link to join in the Details")
                        self.assertEqual(j["links"], 1, "one link to join in the row")
                        self.assertRegex(j["href"], r"^https://[^/\s]+\.[a-z]{2,}/\S+$")
                        self.assertNotIn("127.0.0.1", j["href"])
                        # the room of the hero's own button — the page says ONE way in
                        self.assertEqual(j["hero"], j["href"], "the same room as the hero's Join button")
                        self.assertIn("noopener", j["rel"])
                        self.assertTrue(j["nosnippet"], "never quoted by a search engine")
                        self.assertEqual(j["translate"], "no", "never \"translated\"")
                        self.assertGreaterEqual(j["height"], 43.5, f"a finger's target: {j}")
                        self.assertTrue(j["left"] >= 0 and j["right"] <= j["vw"] + 0.5, j)
                        for code in j["codes"]:
                            self.assertTrue(code["text"] and code["nosnippet"] and code["translate"] == "no", code)
                        link = page.locator('.evp-facts .evp-fact-join a.evp-join[target="_blank"]')
                        link.scroll_into_view_if_needed()
                        here = page.url
                        with page.expect_popup(timeout=15_000) as pop:
                            link.tap()
                        room = pop.value
                        room.wait_for_load_state("domcontentloaded", timeout=15_000)
                        self.assertEqual(room.url, j["href"], "the new tab is the meeting")
                        self.assertIn("stand-in", room.title())
                        self.assertIn(j["href"], asked)
                        self.assertEqual(page.url, here, "the event's page stays where it is")
                        room.close()
                    finally:
                        ctx.close()


# ------------------------------------------------------------------------------------------------- the flyer
VIEWER = """() => { const d = document.getElementById('cm-preview'), f = d.querySelector('iframe');
  return { open: d.open, src: f.getAttribute('src') || '', title: d.querySelector('#cm-preview-title').textContent.trim(),
           openHref: d.querySelector('[data-cm-open]').getAttribute('href'), frameTitle: f.getAttribute('title') || '' }; }"""
IS_OPEN = "() => document.getElementById('cm-preview').open"
# open at its full size: the viewer opens with a small zoom (committee.css cm-pop, from 98%), and `open` is true before
# its first frame — on GitHub's runner (round 55) the 44px Close was measured there, 43.12px
IS_FULL_SIZE = "() => { const d = document.getElementById('cm-preview'); return d.open && !d.getAnimations().length; }"
IS_SHUT = "() => !document.getElementById('cm-preview').open"
# …and its "close" handler done (committee.js wireDialog: it empties the frame, lets the page scroll again and gives
# the keyboard back). A dialog's "close" EVENT comes a task after dialog.close(): "not open" alone can be seen before
# the handler has run, so a check of what the handler does waits for its first effect, the emptied frame (the check
# right after IS_SHUT found the flyer still in the frame once, on a busy computer — the gate's run of round 54).
IS_EMPTIED = """() => { const d = document.getElementById('cm-preview');
  return !d.open && d.querySelector('iframe').getAttribute('src') === 'about:blank'; }"""
LOADED = "() => document.getElementById('cm-preview').classList.contains('is-loaded')"
BIG = 'main section[aria-labelledby="evp-flyer-h"] a.evp-flyer-big'


def png(width: int, height: int) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (238, 236, 228)).save(buf, "PNG")
    return buf.getvalue()


class FlyerViewer(unittest.TestCase):
    def flyer_page(self) -> str:
        """An event's page with its flyer, large — one still to come first. The build's pages that print a flyer's
        address have a flyer: when none of them shows it large, that is a failure, not a day without flyers."""
        found = scan()
        path = first(found, flyer=True, past=False, series=False) or first(found, flyer=True)
        if not path:
            # (an event that is over shows its flyer small — PastFlyer: only a page still to come owes the large one)
            have = [p["path"] for p in found if p["paper"] and not p["past"]]
            self.assertEqual(have, [], "these pages have a flyer, and none shows it large (a.evp-flyer-big)")
            self.skipTest("no event page still to come with a flyer in this build")
        return path

    def test_a_tap_on_the_flyer_opens_the_viewer(self):
        path = self.flyer_page()
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = touch_phone(lang)
                try:
                    stand_ins(ctx)
                    errors: list[str] = []
                    page = opened(ctx, ("es/" if lang == "es" else "") + path, errors)
                    link = page.locator(BIG)
                    self.assertEqual(link.count(), 1, "the flyer once, large")
                    want = {k: link.get_attribute(k) for k in ("href", "data-cm-preview", "data-cm-title", "data-cm-open", "target")}
                    # without JavaScript it is a plain link to the flyer, in a new tab
                    self.assertRegex(want["href"], r"^https://drive\.google\.com/file/d/[\w-]+/view")
                    self.assertEqual((want["target"], want["data-cm-open"]), ("_blank", want["href"]))
                    self.assertRegex(want["data-cm-preview"], r"^https://drive\.google\.com/file/d/[\w-]+/preview")
                    self.assertFalse(page.evaluate(IS_OPEN))
                    here = page.url
                    link.scroll_into_view_if_needed()
                    link.tap()
                    page.wait_for_function(IS_OPEN, timeout=10_000)
                    page.wait_for_function(LOADED, timeout=15_000)
                    v = page.evaluate(VIEWER)
                    self.assertEqual(v["src"], want["data-cm-preview"], "the viewer shows this flyer")
                    self.assertEqual(v["title"], want["data-cm-title"])
                    self.assertEqual(v["frameTitle"], want["data-cm-title"])
                    self.assertEqual(v["openHref"], want["href"], "its \"Open\" is the flyer itself")
                    self.assertEqual(len(ctx.pages), 1, "no new tab: the site's own viewer")
                    self.assertEqual(page.url, here)
                    self.assertEqual(page.evaluate("document.documentElement.style.overflow"), "hidden", "the page behind holds still")
                    # Close: the viewer shut, its frame emptied, the keyboard back on the flyer (IS_EMPTIED: the "close"
                    # handler has run — a frame it never emptied ends this wait, and fails the check)
                    page.locator("#cm-preview [data-cm-close]").tap()
                    page.wait_for_function(IS_EMPTIED, timeout=5000)
                    self.assertEqual(page.evaluate("document.querySelector('#cm-preview iframe').getAttribute('src')"), "about:blank")
                    self.assertTrue(page.evaluate("(sel) => document.activeElement === document.querySelector(sel)", BIG),
                                    "the keyboard goes back to the flyer")
                    self.assertEqual(page.evaluate("document.documentElement.style.overflow"), "")
                    # the keyboard: Enter opens it, Escape closes it
                    page.keyboard.press("Enter")
                    page.wait_for_function(IS_OPEN, timeout=10_000)
                    self.assertEqual(page.evaluate(VIEWER)["src"], want["data-cm-preview"])
                    page.keyboard.press("Escape")
                    page.wait_for_function(IS_SHUT, timeout=5000)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()

    def test_a_similar_events_flyer_opens_in_the_viewer_too(self):
        path = first(scan(), tiles=True)
        if not path:
            self.skipTest("no event page whose \"Similar events\" show other events' flyers in this build")
        ctx = touch_phone()
        try:
            stand_ins(ctx)
            page = opened(ctx, path)
            own = page.locator(BIG).get_attribute("data-cm-preview") if page.locator(BIG).count() else ""
            tiles = page.locator("main .evp-similar ul.evp-flyers a.evp-flyer[data-cm-preview]")
            self.assertGreater(tiles.count(), 0)
            previews = [t.get_attribute("data-cm-preview") for t in tiles.all()]
            self.assertEqual(len(previews), len(set(previews)), "no flyer twice among the tiles")
            self.assertNotIn(own, previews, "never the event's own flyer among the similar ones")
            tile = tiles.first
            want = (tile.get_attribute("data-cm-preview"), tile.get_attribute("data-cm-title"), tile.get_attribute("href"))
            tile.scroll_into_view_if_needed()
            tile.tap()
            page.wait_for_function(IS_OPEN, timeout=10_000)
            page.wait_for_function(LOADED, timeout=15_000)
            v = page.evaluate(VIEWER)
            self.assertEqual((v["src"], v["title"], v["openHref"]), want)
            self.assertEqual(len(ctx.pages), 1, "no new tab")
            page.keyboard.press("Escape")
            page.wait_for_function(IS_SHUT, timeout=5000)
        finally:
            ctx.close()

    def test_a_landscape_flyer_takes_the_column_a_portrait_one_28rem(self):
        """The flyer's picture is Google's (never reached from here): a stand-in of each shape. Loaded, the tile takes
        the picture's own shape — whole, never cropped —: a portrait flyer up to 28rem wide, a landscape one (wider
        than tall: is-wide) the column's width."""
        path = self.flyer_page()
        for shape, size in (("portrait", (750, 1000)), ("landscape", (1000, 700))):
            with self.subTest(shape=shape):
                ctx = new_context(1280, 900)
                try:
                    stand_ins(ctx, picture=png(*size))
                    page = opened(ctx, path)
                    link = page.locator(BIG)
                    link.scroll_into_view_if_needed()            # (its picture is loaded when it comes near: loading="lazy")
                    page.wait_for_function("(sel) => document.querySelector(sel + ' .evp-flyer-big-pic').classList.contains('is-loaded')",
                                           arg=BIG, timeout=15_000)
                    page.evaluate(FRAMES)
                    m = page.evaluate("""(sel) => { const a = document.querySelector(sel), i = a.querySelector('img'), r = i.getBoundingClientRect();
                        const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
                        return { wide: a.classList.contains('is-wide'), width: a.getBoundingClientRect().width, rem,
                                 column: a.parentElement.clientWidth - parseFloat(getComputedStyle(a.parentElement).paddingLeft) - parseFloat(getComputedStyle(a.parentElement).paddingRight),
                                 drawn: r.width / r.height, own: i.naturalWidth / i.naturalHeight, broken: a.querySelector('.is-broken') !== null }; }""", BIG)
                    self.assertFalse(m["broken"], m)
                    self.assertAlmostEqual(m["drawn"], m["own"], delta=0.02, msg=f"the picture in its own shape, whole: {m}")
                    self.assertEqual(m["wide"], shape == "landscape", m)
                    if shape == "portrait":
                        self.assertLessEqual(m["width"], 28 * m["rem"] + 1, m)
                    else:
                        self.assertGreater(m["width"], 28 * m["rem"] + 1, f"wider than a portrait flyer's 28rem: {m}")
                        self.assertLessEqual(m["width"], m["column"] + 1, m)
                        self.assertGreaterEqual(m["width"], min(m["column"], 1000) - 1, f"the column's width (the picture's own 1000px at most): {m}")
                finally:
                    ctx.close()

    def test_with_data_saver_on_the_flyers_empty_box_is_small(self):
        """(round 54's second review) With Data saver on — the visitor's choice, or the site's own on a slow connection
        and offline — pictures are hidden until "Show images". The large flyer's box then kept its 3:4 shape: an empty
        grey box with an icon, 420px tall on a phone and 600px on a desktop (a 120 × 160px tile before round 54). It is
        8rem tall, with its icon; "Show images" brings the picture, in its own shape."""
        path = self.flyer_page()
        look = """(sel) => { const p = document.querySelector(sel + ' .evp-flyer-big-pic'), i = p.querySelector('img'), r = p.getBoundingClientRect(), b = i.getBoundingClientRect();
            return { saver: document.documentElement.getAttribute('data-saver'), height: r.height, width: r.width, picture: getComputedStyle(i).display,
                     icon: p.querySelector('.evp-flyer-fallback').getClientRects().length > 0, drawn: b.height ? b.width / b.height : 0,
                     rem: parseFloat(getComputedStyle(document.documentElement).fontSize) }; }"""
        for width in (390, 1280):
            with self.subTest(width=width):
                ctx = new_context(width, 900, prefs={"saver": "on"})
                try:
                    stand_ins(ctx, picture=png(750, 1000))
                    page = opened(ctx, path)
                    page.locator(BIG).scroll_into_view_if_needed()
                    page.evaluate(FRAMES)
                    m = page.evaluate(look, BIG)
                    self.assertEqual((m["saver"], m["picture"]), ("on", "none"), f"Data saver is on: no picture ({m})")
                    self.assertTrue(m["icon"], f"its icon in the picture's place: {m}")
                    self.assertLessEqual(m["height"], 8 * m["rem"] + 2, f"an empty box of 8rem, not a 3:4 box: {m}")
                    self.assertGreaterEqual(m["height"], 8 * m["rem"] - 2, m)
                    # "Show images" (the notice's own button): the picture, whole and in its own shape
                    show = page.locator('.pwa-toast-actions [data-pwa-act="show-images"]')
                    show.wait_for(state="visible", timeout=15_000)
                    show.click()
                    page.locator(BIG).scroll_into_view_if_needed()
                    page.wait_for_function("(sel) => document.querySelector(sel + ' .evp-flyer-big-pic').classList.contains('is-loaded')", arg=BIG, timeout=15_000)
                    page.evaluate(FRAMES)
                    s = page.evaluate(look, BIG)
                    self.assertNotEqual(s["picture"], "none", s)
                    self.assertAlmostEqual(s["drawn"], 750 / 1000, delta=0.02, msg=f"the picture in its own shape: {s}")
                    self.assertGreater(s["height"], 8 * s["rem"] + 2, f"…and its box the picture's own: {s}")
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------- the flyer tiles' titles
# Each tile's title under "Similar events": is it cut (its box clips it), and the first word of each of its lines — a
# word drawn on two lines says so
TILE_TITLES = """() => [...document.querySelectorAll('.evp-flyers .evp-flyer-title')].map((t) => {
  const rg = document.createRange(), starts = []; let prev = null, split = false;
  const w = document.createTreeWalker(t, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const re = /\\S+/g; let m;
    while ((m = re.exec(n.textContent))) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
      const rects = [...rg.getClientRects()].filter((r) => r.width > 0.5); if (!rects.length) continue;
      if (rects.length > 1) split = true;
      if (!prev || rects[0].top > prev.bottom - 2) starts.push(m[0]); prev = rects[rects.length - 1]; } }
  return { text: t.textContent.trim().replace(/\\s+/g, ' '), cut: t.scrollHeight > t.clientHeight + 1, starts, split }; })"""
# A word set into every tile's title as the build writes the piece that stays whole — the word before the long dash,
# glued to it (cmGlueRange: an inline-block): how far each title's box and its glued piece reach past their tile's
# right edge (px), and the page's sideways scroll
TILE_GLUED = """(word) => { const titles = [...document.querySelectorAll('.evp-flyers .evp-flyer-title')];
  for (const t of titles) t.innerHTML = 'La Viña <span class="inline-block">' + word + ' —</span> Tyler';
  const over = titles.map((t) => { const edge = t.closest('li').getBoundingClientRect().right;
    return Math.max(t.getBoundingClientRect().right, t.querySelector('.inline-block').getBoundingClientRect().right) - edge; });
  window.scrollTo(100000, scrollY); const moved = scrollX; window.scrollTo(0, scrollY);
  return { over, moved, wider: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }"""


class FlyerTiles(unittest.TestCase):
    def test_a_tiles_title_is_whole(self):
        """(round 54's second review) The title under a flyer's tile ("Similar events") on 320–390px phones at 100 %
        and 115 % text, English and Spanish: never cut — its last words are its city, all that tells two tiles apart
        ("La Viña Writing Workshop (in Spanish) —…" lost "Mansfield" and "Fort Worth" at 115 %) —, no line that
        starts with the long dash, the language note in one piece ("(in" | "Spanish)"), no word on two lines.
        (round 54's fourth review) "Never cut" on as many lines as the title needs: it has no limit of lines (with
        four, the five lines of "La Viña Writing Workshop - Grupo La Nueva Esperanza, Fort Worth" — a flyer whose
        event has left the site's lists stands under its file's own name — lost "Fort Worth" on a 320px phone, and
        this check failed from the day that event left).
        (round 54's fifth review) …and INSIDE its tile at every reading setting: with the limit of lines the title's
        clipping went too, and a piece that stays whole (the word glued to the long dash) is as wide as its longest
        word at larger text or with relaxed spacing. No title of the day shows it (their glued word is "Workshop"), so
        a longer one is set into every tile as the build writes it — "Anniversary —" reached 27px past its tile on a
        320px phone at 150 % with relaxed spacing, and the page scrolled sideways: no title reaches past its tile,
        the page does not move."""
        pages = [p["path"] for p in scan() if p["tiles"]]
        if not pages:
            self.skipTest("no event page whose \"Similar events\" show other events' flyers in this build")
        problems, seen = [], 0
        for lang in ("en", "es"):
            for width in (320, 360, 390):
                for prefs in (None, {"text": 115}):
                    ctx = new_context(width, 844, lang=lang, prefs=prefs)
                    try:
                        for path in pages[:3]:
                            page = opened(ctx, ("es/" if lang == "es" else "") + path)
                            where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs or '100 %'}"
                            for t in page.evaluate(TILE_TITLES):
                                seen += 1
                                if t["cut"]:
                                    problems.append(f"{where}: cut — {t['text']!r}")
                                if t["split"]:
                                    problems.append(f"{where}: a word on two lines — {t['text']!r}")
                                if [s for s in t["starts"] if s.startswith("—")]:
                                    problems.append(f"{where}: a line starts with the dash — {t['starts']}")
                                if [s for s in t["starts"] if re.fullmatch(r"(?:Spanish|English|inglés|español)\)[,.;:]?", s)]:
                                    problems.append(f"{where}: the language note on two lines — {t['starts']}")
                            page.close()
                    finally:
                        ctx.close()
        # inside its tile at the largest settings, with a longer glued word than the day's titles have
        glued = 0
        for lang in ("en", "es"):
            for prefs in ({"text": 150, "spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"}):
                ctx = new_context(320, 844, lang=lang, prefs=prefs)
                try:
                    page = opened(ctx, ("es/" if lang == "es" else "") + pages[0])
                    for width in (320, 344, 390):
                        page.set_viewport_size({"width": width, "height": 844})
                        for word in ("Anniversary", "Información", "Confraternidad"):
                            got = page.evaluate(TILE_GLUED, word)
                            glued += len(got["over"])
                            where = f"/{'es/' if lang == 'es' else ''}{pages[0]} {width}px {prefs}: \"{word} —\" in a tile's title"
                            if [o for o in got["over"] if o > 0.5]:
                                problems.append(f"{where} reaches {max(got['over']):.1f}px past its tile")
                            if got["moved"] > 0 or got["wider"] > 0:
                                problems.append(f"{where}: the page scrolls sideways ({max(got['moved'], got['wider'])}px)")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(seen, 0, "no tile's title looked at")
        self.assertGreater(glued, 0, "no tile's title given the longer word")


# ------------------------------------------------------------------------------------------------- a series' intro
class SeriesIntro(unittest.TestCase):
    def test_the_next_dates_time_stays_on_one_line(self):
        """(round 54's second review) A series' page's intro ends with its next date: "… Next: Wednesday, January 6,
        2027, 7:00 – 8:00 PM CST." On a phone the time broke in two — "7:00 – 8:00" | "PM CST.", "2:00–3:00 p." | "m.
        CST." —, in the one sentence of these pages whose time was plain words. The time, its zone and the full stop
        are ONE box (the model says which words are the time): on one line at 320–430px, English and Spanish."""
        found = scan()
        pages = [p["path"] for p in found if p["series"] and "committee-meeting" not in p["path"]]
        if not pages:
            self.skipTest("no series' page in this build")
        boxes = 0
        for lang in ("en", "es"):
            for width in (320, 360, 390, 412, 430):
                ctx = new_context(width, 844, lang=lang)
                try:
                    for path in pages:
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        m = page.evaluate("""() => { const p = document.querySelector('.evp-lede'), s = p.querySelector(':scope > span.inline-block');
                            return { text: p.textContent.replace(/\\s+/g, ' ').trim(), time: s ? s.textContent : null,
                                     lines: s ? new Set([...s.getClientRects()].map((r) => Math.round(r.top))).size : 0, last: s ? !s.nextSibling : null,
                                     inside: s ? s.getBoundingClientRect().right <= document.documentElement.clientWidth + 0.5 : null }; }""")
                        page.close()
                        if m["time"] is None:
                            # (a next date given without its time, or one the host moved, ends the sentence with none)
                            self.assertNotRegex(m["text"], r"\d:\d\d.{0,12}(?:CST|CDT)\.$", f"/{path}: a time at the sentence's end, and no box round it")
                            continue
                        boxes += 1
                        with self.subTest(page=("es/" if lang == "es" else "") + path, width=width):
                            self.assertRegex(m["time"], r"^\d{1,2}:\d{2}.*C[SD]T\.$", m)
                            self.assertTrue(m["last"] and m["text"].endswith(m["time"]), f"the sentence's last words: {m}")
                            self.assertEqual(m["lines"], 1, f"the time on ONE line: {m}")
                            self.assertTrue(m["inside"], m)
                finally:
                    ctx.close()
        self.assertGreater(boxes, 0, "no series' page whose intro ends with a time looked at")


# ------------------------------------------------------------------------------------------------- a desktop
# (.evp-top-facts carries the site's sticky-aside: its box reaches 0.25rem above and 0.5rem beside its card — room for
# the card's shadow and focus rings —, so "level" and "beside" are the CARD's)
BESIDE = """() => { const f = document.querySelector('.evp-top-facts'), m = document.querySelector('.evp-top-main'), c = f.querySelector('.evp-facts-card');
  const fb = f.getBoundingClientRect(), mb = m.getBoundingClientRect(), cb = c.getBoundingClientRect(), h = document.querySelector('.site-header').getBoundingClientRect();
  return { position: getComputedStyle(f).position, factsLeft: cb.left, factsTop: fb.top, factsBottom: fb.bottom, factsHeight: cb.height, cardTop: cb.top,
           mainRight: mb.right, mainTop: mb.top, mainBottom: mb.bottom, mainHeight: mb.height, header: h.bottom, y: scrollY, vh: innerHeight,
           scrolls: f.scrollHeight > f.clientHeight + 1, rem: parseFloat(getComputedStyle(document.documentElement).fontSize) }; }"""


class Desktop(unittest.TestCase):
    def candidates(self) -> list[str]:
        """Events' own pages, the longest first (its words, its flyer, its useful links: a main column much taller than
        its Details at 1280px) — pages whose main column has more than the "About" card: beside that card alone the
        Details do not stay in view (round 54's second review: Laptop)."""
        found = sorted((p for p in scan() if not p["series"] and p["beside"]), key=lambda p: -p["size"])
        if not found:
            self.skipTest("no event page with more than its \"About\" card in this build")
        return [p["path"] for p in found[:6]]

    def test_the_details_stay_in_view_beside_the_words(self):
        ctx = new_context(1280, 800)
        try:
            scrolled = 0
            for path in self.candidates():
                page = opened(ctx, path)
                b = page.evaluate(BESIDE)
                with self.subTest(path=path):
                    self.assertGreaterEqual(b["factsLeft"], b["mainRight"], f"the Details are the right column: {b}")
                    self.assertLessEqual(abs(b["cardTop"] - b["mainTop"]), 2, f"level with the main column's first card: {b}")
                    self.assertEqual(b["position"], "sticky")
                    if b["mainHeight"] >= b["factsHeight"] + 400:
                        # 300px further down the Details would be half gone — they stay under the header instead
                        # (round 54's second review: + 400 and 300px, as the laptop check — at + 700 and 600px ONE
                        # page of the six qualified, by 19px, and without it the check ended as a skip)
                        page.evaluate("(y) => window.scrollTo({ top: y, behavior: 'instant' })", b["factsTop"] + b["y"] + 300)
                        page.evaluate(FRAMES)
                        s = page.evaluate(BESIDE)
                        self.assertLess(s["mainTop"], 0, "(the main column scrolled)")
                        self.assertGreaterEqual(s["factsTop"], s["header"] - 1, f"under the header, not behind it: {s}")
                        self.assertLessEqual(s["factsTop"], s["header"] + 2 * s["rem"], f"in view at the top: {s}")
                        scrolled += 1
                page.close()
                if scrolled:
                    break
            if not scrolled:
                self.skipTest("no event page whose main column is 400px taller than its Details in this build")
        finally:
            ctx.close()

    def test_the_hero_ends_under_its_last_line(self):
        """No tall band of art under the hero's buttons on a desktop either (9rem there on a page hero, 170px until
        round 54): an event to come, one that is over, a series' page, the committee meeting's dates page."""
        found = scan()
        paths = [p for p in (first(found, past=False, series=False), first(found, past=True),
                             next((x["path"] for x in found if x["series"] and "committee-meeting" not in x["path"]), ""),
                             first(found, path="events/series/committee-meeting/")) if p]
        if not paths:
            self.skipTest("no event page in this build")
        for width in (1280, 1920):
            ctx = new_context(width, 900)
            try:
                for path in paths:
                    page = opened(ctx, path)
                    h = page.evaluate(HERO_FOOT)
                    with self.subTest(width=width, path=path):
                        self.assertTrue(h and h["compact"], h)
                        self.assertLessEqual(h["under"], COMPACT, h)
                        self.assertGreaterEqual(h["under"], 1.5, f"…and room under it all the same: {h}")
                    page.close()
            finally:
                ctx.close()

    def test_the_small_cards_keep_their_words_under_the_tile(self):
        """(round 54's review) At larger text the words of a small card go under its date tile (the card wraps). In a
        row of cards of ONE height the shorter ones shared their spare height between the two lines: a hole of 40–180px
        between the tile and the title. The lines stay together at the card's top — the same small gap on every card."""
        found = [p for p in scan() if p["cards"] >= 2]
        paths = [x for x in (first(found, past=False, series=False, date=False), first(found, past=True), first(found, series=True)) if x]
        if not paths:
            self.skipTest("no event page with two small cards in this build")
        problems, wrapped = [], 0
        for width, prefs in ((640, {"text": 150}), (1280, {"text": 150}), (640, {"text": 150, "spacing": "relaxed"}), (1024, {"text": 130}), (768, {"text": 130})):
            ctx = new_context(width, 900, prefs=prefs)
            try:
                for path in paths:
                    page = opened(ctx, path)
                    gaps = page.evaluate("""() => [...document.querySelectorAll('a.evp-mini')].map((a) => { const t = a.querySelector('.cm-date-tile').getBoundingClientRect(),
                        w = a.querySelector('.cm-date-tile + span').getBoundingClientRect(); return w.top >= t.bottom - 1 ? w.top - t.bottom : null; }).filter((x) => x !== null)""")
                    wrapped += len(gaps)
                    rem = page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
                    if [g for g in gaps if g > 1.5 * rem + 1]:
                        problems.append(f"/{path} {width}px {prefs}: the words start {[round(g) for g in gaps]}px under the tile")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(wrapped, 0, "no card with its words under its tile looked at")

    def test_a_card_with_a_thumbnail_keeps_room_for_its_words(self):
        """(round 54's review) A small card with its flyer's thumbnail ("Similar events"): the date tile on one side and
        the thumbnail on the other left the words 104–132px where two cards share a 640–700px row or three a
        1024–1100px row — a title on six lines, the card past 400px. In a narrow cell the thumbnail goes under the date
        tile: the words keep 10rem at least at every width; in a wide cell the thumbnail stays on the right.
        (round 54's second review) "Narrow" is under 24.5rem of the cell (21.5 until then): a 390–414px phone's card
        and those of 768–834px and 1180–1280px screens put the thumbnail under the tile too — beside it the words had
        10–13rem, a title on four or five lines; from 24.5rem (a 430px phone, 900px, 1366px) it stays on the right."""
        site = S["site"]
        path = next((p["path"] for p in scan() if 'class="evp-mini-thumb"' in (site / p["path"] / "index.html").read_text(encoding="utf-8")
                     and (site / p["path"] / "index.html").read_text(encoding="utf-8").count('class="evp-mini-thumb"') >= 2), "")
        if not path:
            self.skipTest("no event page with two small cards that have a flyer's thumbnail in this build")
        look = """() => [...document.querySelectorAll('a.evp-mini')].filter((a) => a.querySelector(':scope > .evp-mini-thumb')).map((a) => {
          const w = a.querySelector(':scope > .min-w-0').getBoundingClientRect(), t = a.querySelector('.evp-mini-thumb').getBoundingClientRect(),
            tile = a.querySelector('.cm-date-tile').getBoundingClientRect(), c = a.getBoundingClientRect();
          return { words: w.width, cell: a.parentElement.getBoundingClientRect().width, under: t.top >= tile.bottom - 1, right: t.left >= w.right - 1,
                   inside: t.left >= c.left - 0.5 && t.right <= c.right + 0.5 && t.bottom <= c.bottom + 0.5 }; })"""
        problems, seen = [], {"under": 0, "right": 0}
        for width in (640, 700, 768, 1024, 1100, 1200, 1280, 390, 414, 430, 900, 1366):
            ctx = new_context(width, 900)
            try:
                page = opened(ctx, path)
                rem = page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
                for d in page.evaluate(look):
                    seen["under" if d["under"] else "right"] += 1
                    if d["words"] < 10 * rem - 1:
                        problems.append(f"/{path} {width}px: the words have {d['words']:.0f}px")
                    if not d["inside"] or not (d["under"] or d["right"]):
                        problems.append(f"/{path} {width}px: the thumbnail is out of place: {d}")
                    if d["under"] != (d["cell"] < 24.5 * rem):
                        problems.append(f"/{path} {width}px: a {d['cell']:.0f}px cell with its thumbnail {'under the tile' if d['under'] else 'on the right'}")
                    # (beside the thumbnail the words keep 12.9rem: 24.5 less the card's sides, the tile, the
                    # thumbnail and the two gaps — 13.6rem with a phone's smaller thumbnail)
                    if not d["under"] and d["words"] < 12.9 * rem - 1:
                        problems.append(f"/{path} {width}px: the words have {d['words']:.0f}px beside the thumbnail")
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertTrue(seen["under"] and seen["right"], f"both layouts looked at: {seen}")

    def test_a_card_with_a_thumbnail_at_115_percent_and_with_relaxed_spacing(self):
        """(round 54's second review) The rule above was switched off at 115 % text and with relaxed spacing, and the
        site's own wrapping rules left the words 7em between the date tile and the thumbnail: "Informatio|n",
        "Duncanvill|e", "Informació|n", a title on six to eight lines, a card of 445–577px (1024px with relaxed
        spacing; 768 and 1180px at 115 % with it; a 320px phone). On the pages that together show EVERY such card
        (read from the build: test_r38_large_text.py small_card_pages), English and Spanish:
        no word on two lines; the thumbnail inside its card and in one of its three places — on the right of the
        words, under the date tile, or (relaxed spacing, a cell too narrow for 12em of words beside the tile) beside
        the tile with the words under both —; with relaxed spacing the words have 12em or stand under the tile, at
        115 % alone never less than 8rem; nothing sideways.
        (round 54's third review) …with relaxed spacing at 130 % and 150 % text too: the two rules left those sizes
        out, the 12em sent the words under the date tile there all the same, and the thumbnail stood ALONE on a line
        at the card's foot, under a date tile alone on its line (a card of 531–591px on a tablet)."""
        pages = small_card_pages("thumbs")
        if not pages:
            self.skipTest("no event page with a small card that has a flyer's thumbnail in this build")
        look = """() => { const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
          return [...document.querySelectorAll('a.evp-mini')].filter((a) => a.querySelector(':scope > .evp-mini-thumb')).map((a) => {
            const words = a.querySelector(':scope > .min-w-0'), w = words.getBoundingClientRect(), t = a.querySelector('.evp-mini-thumb').getBoundingClientRect(),
              tile = a.querySelector('.cm-date-tile').getBoundingClientRect(), c = a.getBoundingClientRect();
            const under = w.top >= tile.bottom - 1;
            return { words: w.width, em: parseFloat(getComputedStyle(words).fontSize), rem, under,
                     place: t.left >= w.right - 1 && t.top < w.bottom ? 'right' : t.top >= tile.bottom - 1 && t.left < w.left && !under ? 'under the tile'
                       : under && t.left >= tile.right - 1 && t.top < tile.bottom && t.bottom <= w.top + 1 ? 'beside the tile' : '',
                     inside: t.left >= c.left - 0.5 && t.right <= c.right + 0.5 && t.top >= c.top - 0.5 && t.bottom <= c.bottom + 0.5 }; }); }"""
        problems, seen = [], {"right": 0, "under the tile": 0, "beside the tile": 0}
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for prefs, widths in (({"spacing": "relaxed"}, (320, 700, 1024)), ({"text": 115, "spacing": "relaxed"}, (320, 390, 768, 1180)),
                                  ({"text": 115}, (390, 1180, 1536)), ({"text": 130, "spacing": "relaxed"}, (390, 834, 844, 1180)),
                                  ({"text": 150, "spacing": "relaxed"}, (390, 834, 1180, 1536))):
                ctx = new_context(widths[0], 900, lang=lang, prefs=prefs)
                try:
                    for path in pages:
                        page = opened(ctx, pre + path)
                        for width in widths:
                            page.set_viewport_size({"width": width, "height": 900})
                            page.evaluate(FRAMES)
                            where = f"/{pre}{path} {width}px {prefs}"
                            if split := page.evaluate(SPLIT_WORDS, "a.evp-mini:has(> .evp-mini-thumb)"):
                                problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                            for d in page.evaluate(look):
                                if not d["inside"] or not d["place"]:
                                    problems.append(f"{where}: the thumbnail is out of place: {d}")
                                    continue
                                seen[d["place"]] += 1
                                if "spacing" in prefs and not d["under"] and d["words"] < 12 * d["em"] - 1:
                                    problems.append(f"{where}: the words have {d['words'] / d['em']:.1f}em beside the tile (12em with relaxed spacing)")
                                if "spacing" not in prefs and d["words"] < 8 * d["rem"] - 1:
                                    problems.append(f"{where}: the words have {d['words'] / d['rem']:.1f}rem")
                            r = page.evaluate(SIDEWAYS)
                            if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                                problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertTrue(all(seen.values()), f"the three places of the thumbnail looked at: {seen}")

    def test_not_sticky_at_larger_text(self):
        path = self.candidates()[0]
        for prefs in ({"text": 150}, {"text": 130}, {"spacing": "relaxed"}):
            with self.subTest(prefs=prefs):
                ctx = new_context(1280, 800, prefs=prefs)
                try:
                    page = opened(ctx, path)
                    self.assertEqual(page.evaluate(BESIDE)["position"], "static")
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------- larger text
# the breadcrumb's links as drawn, and the page's own step (out of sight below 40rem, still in the page)
CRUMBS = """() => ({ vw: document.documentElement.clientWidth,
  links: [...document.querySelectorAll('.evp-crumbs li:not(.evp-crumb-here) > a')].map((a) => { const r = a.getBoundingClientRect();
    return { t: a.textContent.trim().slice(0, 40), left: r.left, right: r.right, top: Math.round(r.top), w: r.width, h: r.height }; }),
  here: (document.querySelector('.evp-crumbs [aria-current="page"]') || {}).textContent || '' })"""
# the chips of "Dates near this one": those that reach past their list — or whose words reach past the chip itself
# (the words a visitor sees: the rest of a link's name, for who hears it alone, is one clipped pixel in its corner) —,
# the list past its card; the shortest chip; the tallest (one line: as tall as the shortest)
CHIPS = """() => { const card = document.querySelector('.evp-chips'), list = card && card.querySelector('.evp-chip-list');
  if (!list) return null; const lb = list.getBoundingClientRect(), cb = card.getBoundingClientRect(), rg = document.createRange();
  for (const s of list.querySelectorAll('.ev-series-date > .sr-only')) s.style.display = 'none';
  const chips = [...list.querySelectorAll('.ev-series-date')].map((c) => { rg.selectNodeContents(c);
    return { r: c.getBoundingClientRect(), w: rg.getBoundingClientRect(), t: c.textContent.trim().slice(0, 30) }; });
  const all = card.querySelector('.evp-chip-all'), ab = all ? all.getBoundingClientRect() : null;
  return { n: chips.length, out: chips.filter((c) => c.r.right > lb.right + 0.5 || c.r.left < lb.left - 0.5).map((c) => c.t),
           spilt: chips.filter((c) => c.w.right > c.r.right + 0.5 || c.w.left < c.r.left - 0.5 || c.w.bottom > c.r.bottom + 0.5).map((c) => c.t),
           listOut: lb.right > cb.right + 0.5, low: Math.min(...chips.map((c) => c.r.height)), high: Math.max(...chips.map((c) => c.r.height)),
           all: ab ? { right: ab.right, height: ab.height, cardRight: cb.right } : null }; }"""


class LargeText(unittest.TestCase):
    def dates(self) -> list[str]:
        """The first date still to come of each monthly series (its breadcrumb has the series' step, its page the
        dates near it — one of them may be a past date with its year, or a date the host moved, with its note)."""
        out: dict[str, str] = {}
        for p in scan():
            if p["date"] and not p["past"]:
                out.setdefault(re.sub(r"-\d{4}-\d{2}-\d{2}/$", "", p["path"]), p["path"])
        if not out:
            self.skipTest("no date of a monthly series still to come in this build")
        return list(out.values())

    def test_the_breadcrumb_and_the_chips_stay_inside(self):
        problems = []
        for lang in ("en", "es"):
            # (relaxed spacing alone, at 100 % text, is among them: it sets every line's height itself — the series'
            # step, 44px tall by a line height of its own, was 32px with it)
            for width, prefs in ((320, {"text": 150, "spacing": "relaxed"}), (320, {"text": 150}), (320, {"text": 130, "spacing": "relaxed"}),
                                 (360, {"text": 150, "spacing": "relaxed"}), (390, {"text": 130}), (390, {"spacing": "relaxed"})):
                ctx = new_context(width, 740, lang=lang, prefs=prefs)
                try:
                    for path in self.dates():
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs}"
                        c = page.evaluate(CRUMBS)
                        if len(c["links"]) != 3 or not c["here"].strip():
                            problems.append(f"{where}: Home › Events › its series › the page: {c}")
                        for a in c["links"]:
                            if a["left"] < -0.5 or a["right"] > c["vw"] + 0.5:
                                problems.append(f"{where}: the breadcrumb's \"{a['t']}\" reaches from {a['left']:.0f} to {a['right']:.0f}px")
                            if min(a["w"], a["h"]) < 43.5:
                                problems.append(f"{where}: the breadcrumb's \"{a['t']}\" is {a['w']:.0f} × {a['h']:.0f}px")
                        k = page.evaluate(CHIPS)
                        if not k or not k["n"]:
                            problems.append(f"{where}: no chips of the dates near it")
                        else:
                            if k["out"] or k["listOut"]:
                                problems.append(f"{where}: chips past their list: {k}")
                            if k["spilt"]:
                                problems.append(f"{where}: a chip's words reach past the chip: {k['spilt']}")
                            if k["low"] < 43.5:
                                problems.append(f"{where}: a chip under 44px: {k}")
                            if k["all"] and (k["all"]["right"] > k["all"]["cardRight"] + 0.5 or k["all"]["height"] < 43.5):
                                problems.append(f"{where}: \"All dates\": {k['all']}")
                        if split := page.evaluate(SPLIT_WORDS, ".evp-chips .ev-series-date, .evp-crumbs a"):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))[:6]}")
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_the_details_keep_whole_words_with_relaxed_spacing(self):
        """(round 54's second review) With relaxed spacing the letters and the words stand further apart, and a value
        of the Details beside its label had too little room: the "Part of" row's rule, beside its icon, broke
        "Wednesda|y", "noviembr|e", "miércole|s" on 320–414px phones at 100–130 % text. There a value needs 9rem
        beside its label (6 at the default spacing), and goes under it with less: no word of the Details on two
        lines (an e-mail address may break anywhere), no value under 6rem beside its label, nothing sideways — the
        first date of each monthly series, English and Spanish."""
        problems, rows = [], 0
        for lang in ("en", "es"):
            for width, prefs in ((320, {"spacing": "relaxed"}), (360, {"text": 115, "spacing": "relaxed"}), (375, {"text": 115, "spacing": "relaxed"}),
                                 (414, {"text": 130, "spacing": "relaxed"}), (390, {"spacing": "relaxed"})):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    for path in self.dates():
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs}"
                        r = page.evaluate(FACTS)
                        rows += r["n"]
                        if r["split"]:
                            problems.append(f"{where}: words broken in two: {sorted(set(r['split']))[:8]}")
                        if r["narrow"]:
                            problems.append(f"{where}: {r['narrow']} value(s) narrower than 6rem beside their label")
                        s_ = page.evaluate(SIDEWAYS)
                        if s_["moved"] > 0 or s_["scrollWidth"] > s_["width"]:
                            problems.append(f"{where}: scrolls {s_['moved']}px sideways: {s_['wide']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(rows, 0, "no row of the Details looked at")

    def test_at_100_percent_one_line_each(self):
        """With room nothing changed: the breadcrumb's three steps on ONE line (the series' name cut with "…" where it
        is long), each chip one line."""
        for lang in ("en", "es"):
            for width in (360, 390, 414):
                ctx = new_context(width, 844, lang=lang)
                try:
                    for path in self.dates():
                        with self.subTest(lang=lang, width=width, path=path):
                            page = opened(ctx, ("es/" if lang == "es" else "") + path)
                            c = page.evaluate(CRUMBS)
                            self.assertEqual(len(c["links"]), 3, c)
                            self.assertEqual(len({a["top"] for a in c["links"]}), 1, f"one line: {c}")
                            for a in c["links"]:
                                self.assertTrue(a["left"] >= 0 and a["right"] <= c["vw"] + 0.5 and min(a["w"], a["h"]) >= 43.5, a)
                            k = page.evaluate(CHIPS)
                            self.assertTrue(k and k["n"] >= 1, k)
                            self.assertEqual((k["out"], k["spilt"]), ([], []), k)
                            self.assertLess(k["high"], k["low"] + 4, f"every chip one line, as tall as the next: {k}")
                            page.close()
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------- the fold of a long list
# "Useful links": its rows as drawn (those in sight), its fold — open? its summary's box and words, what it holds
FOLD = """() => { const sec = document.querySelector('section.evp-useful'), d = sec && sec.querySelector('details.evp-rows-more');
  if (!d) return null; const sum = d.querySelector('summary'), sb = sum.getBoundingClientRect(), chev = sum.querySelector('.evp-rows-more-chev');
  // (in sight: a closed <details> keeps its content's boxes but draws none of it — checkVisibility says so)
  const drawn = (e) => e.checkVisibility() && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  return { open: d.open, rows: sec.querySelectorAll('li.evp-row').length, shown: [...sec.querySelectorAll('li.evp-row')].filter(drawn).length,
           inside: d.querySelectorAll('li.evp-row').length, before: sec.querySelectorAll(':scope > ul.evp-rows > li.evp-row').length,
           text: sum.textContent.replace(/\\s+/g, ' ').trim(), height: sb.height, left: sb.left, right: sb.right, vw: document.documentElement.clientWidth,
           chevron: chev ? getComputedStyle(chev).transform : '', focused: document.activeElement === sum,
           ring: getComputedStyle(sum).outlineStyle + ' ' + getComputedStyle(sum).outlineWidth, links: [...d.querySelectorAll('a')].filter(drawn).length }; }"""
SUMMARY = "section.evp-useful details.evp-rows-more > summary"
IS_UNFOLDED = "() => document.querySelector('details.evp-rows-more').open"
IS_FOLDED = "() => !document.querySelector('details.evp-rows-more').open"


class UsefulFold(unittest.TestCase):
    def pages(self) -> list[str]:
        """Pages whose "Useful links" are folded (more than six rows): a workshop's and the booth's, when the build has
        them — the longest list and the shortest folded one."""
        found = sorted((p for p in scan() if p["fold"]), key=lambda p: -p["rows"])
        if not found:
            # (a list of more than six rows without its fold is a failure, not a build without long lists)
            self.assertEqual([p["path"] for p in scan() if p["rows"] > 6], [], "these pages list more than six rows and fold none")
            self.skipTest("no event page with more than six useful links in this build")
        return list(dict.fromkeys([found[0]["path"], found[-1]["path"]]))

    def test_no_fold_for_six_rows_or_fewer(self):
        seen = 0
        for p in scan():
            self.assertEqual(p["fold"], p["rows"] > 6, f"/{p['path']}: {p['rows']} rows")
            seen += p["rows"] > 0
        if not seen:
            self.skipTest("no event page with useful links in this build")

    def test_a_tap_opens_and_closes_it(self):
        for lang in ("en", "es"):
            for path in self.pages():
                where = f"/{'es/' if lang == 'es' else ''}{path}"
                with self.subTest(page=where):
                    ctx = touch_phone(lang, 320, 700)
                    try:
                        errors: list[str] = []
                        page = opened(ctx, ("es/" if lang == "es" else "") + path, errors)
                        f = page.evaluate(FOLD)
                        self.assertIsNotNone(f, "its fold")
                        self.assertFalse(f["open"], "closed until asked")
                        self.assertEqual((f["before"], f["shown"]), (5, 5), f"five rows in sight, the rest folded: {f}")
                        self.assertEqual(f["inside"], f["rows"] - 5)
                        self.assertGreaterEqual(f["inside"], 2, "never a fold for one row")
                        self.assertEqual(f["text"], {"en": f"More resources ({f['inside']})", "es": f"Más recursos ({f['inside']})"}[lang])
                        self.assertGreaterEqual(f["height"], 43.5, f"a finger's target: {f}")
                        self.assertTrue(f["left"] >= 0 and f["right"] <= f["vw"] + 0.5, f)
                        r = page.evaluate(SIDEWAYS)
                        self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"closed, it scrolls sideways: {r}")
                        summary = page.locator(SUMMARY)
                        summary.scroll_into_view_if_needed()
                        summary.tap()
                        page.wait_for_function(IS_UNFOLDED, timeout=5000)
                        page.evaluate(FRAMES)
                        o = page.evaluate(FOLD)
                        self.assertEqual(o["shown"], o["rows"], f"every row in sight once it is open: {o}")
                        self.assertGreaterEqual(o["links"], o["inside"], "each folded row's link can be reached")
                        self.assertNotEqual(o["chevron"], f["chevron"], "its chevron turns")
                        r = page.evaluate(SIDEWAYS)
                        self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"open, it scrolls sideways: {r}")
                        self.assertEqual(page.evaluate(BUTTONS), [], "every button at least 44 px tall")
                        summary.tap()
                        page.wait_for_function(IS_FOLDED, timeout=5000)
                        page.evaluate(FRAMES)
                        self.assertEqual(page.evaluate(FOLD)["shown"], 5)
                        self.assertEqual(errors, [])
                    finally:
                        ctx.close()

    def test_a_tap_on_the_bars_lower_edge_closes_it(self):
        """(round 54's second review) With the fold open, the first folded row's title has its 44px target — 0.7rem
        above its words — and the list began 0.4rem under the bar: the target lay over the bar's lowest 5–8px, and a
        tap there, meant to close the fold, opened that row's link and left the page. A tap 2px and 5px above the
        bar's lower edge, over the first folded title, closes the fold and the page stays; the title's target ends
        under the bar and is whole — its 0.7rem above the words, its top row its own (the room is the list's, nothing
        is taken from the link: a bar laid over it would have).
        (round 54's third review) …and it begins at least 2px under the bar's foot: at 0.8px (the list's 0.75rem less
        the target's 0.7rem) Chrome on a phone still gave a tap on the bar's lowest sliver — the last 0.2–0.5px, at
        any pixel density — to the first folded link on some pages, and the page was left. A tap is no point: the
        browser's hit test reaches across less than a pixel. With 0.875rem the target begins 2.8px under the bar."""
        path = self.pages()[0]
        geometry = """() => { const d = document.querySelector('details.evp-rows-more'), sb = d.querySelector('summary').getBoundingClientRect();
            const a = d.querySelector('.evp-rows .evp-res-link'), ab = a.getBoundingClientRect(), s = getComputedStyle(a, '::after');
            const up = -(parseFloat(s.top) || 0), x = ab.left + Math.min(40, ab.width / 2), e = document.elementFromPoint(x, ab.top - up + 1.5);
            return { bar: { left: sb.left, right: sb.right, top: sb.top, bottom: sb.bottom }, x, targetTop: ab.top - up, up,
                     rem: parseFloat(getComputedStyle(document.documentElement).fontSize), topIsTheLinks: !!e && (e === a || a.contains(e)) }; }"""
        for lang, width, prefs in (("en", 390, None), ("es", 360, {"text": 150}), ("en", 320, {"text": 130})):
            where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs or '100 %'}"
            with self.subTest(page=where):
                ctx = touch_phone(lang, width, 844, prefs=prefs)
                try:
                    page = opened(ctx, ("es/" if lang == "es" else "") + path)
                    here = page.url
                    summary = page.locator(SUMMARY)
                    for above in (2, 5):
                        page.evaluate("(sel) => document.querySelector(sel).scrollIntoView({ block: 'center' })", SUMMARY)
                        summary.tap()
                        page.wait_for_function(IS_UNFOLDED, timeout=5000)
                        page.evaluate(FRAMES)
                        g = page.evaluate(geometry)
                        self.assertGreaterEqual(g["targetTop"], g["bar"]["bottom"] + 2, f"the first title's target begins 2px or more under the bar: {g}")
                        self.assertTrue(g["up"] >= 0.7 * g["rem"] - 0.5 and g["topIsTheLinks"], f"…and is whole, its top row its own: {g}")
                        page.touchscreen.tap(g["x"], g["bar"]["bottom"] - above)
                        try:
                            page.wait_for_function(IS_FOLDED, timeout=4000)
                        except Exception:  # noqa: BLE001 — the page left, or the fold stayed open: either way the tap did not close it
                            self.fail(f"a tap {above}px above the bar's lower edge did not close the fold (the page is now {page.url})")
                        self.assertEqual(page.url, here, "the page stays")
                finally:
                    ctx.close()

    def test_the_keyboard_opens_and_closes_it(self):
        path = self.pages()[0]
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(320, 700, lang=lang)
                try:
                    page = opened(ctx, ("es/" if lang == "es" else "") + path)
                    # Tab reaches it: right after the fifth row's last link, before anything of "More events"
                    page.locator("section.evp-useful > ul.evp-rows > li.evp-row:last-child a").last.focus()
                    page.keyboard.press("Tab")
                    f = page.evaluate(FOLD)
                    self.assertTrue(f["focused"], "the next Tab stop after the fifth row")
                    self.assertRegex(f["ring"], r"^solid [3-9]", "the site's focus ring round it")
                    page.keyboard.press("Enter")
                    page.wait_for_function(IS_UNFOLDED, timeout=5000)
                    page.evaluate(FRAMES)
                    self.assertEqual(page.evaluate(FOLD)["shown"], f["rows"])
                    # the next Tab goes INTO the fold, to its first row
                    page.keyboard.press("Tab")
                    self.assertTrue(page.evaluate("() => !!document.activeElement.closest('details.evp-rows-more li.evp-row')"), "into its first row")
                    page.locator(SUMMARY).focus()
                    page.keyboard.press("Space")
                    page.wait_for_function(IS_FOLDED, timeout=5000)
                    page.evaluate(FRAMES)
                    self.assertEqual(page.evaluate(FOLD)["shown"], 5)
                finally:
                    ctx.close()

    def test_whole_words_at_larger_text_and_in_the_dark(self):
        path = self.pages()[0]
        problems = []
        for lang in ("en", "es"):
            for width, prefs, theme in ((320, {"text": 150}, "light"), (320, {"text": 150, "spacing": "relaxed"}, "dark"), (390, {"text": 130}, "dark"),
                                        (1280, {"text": 150}, "light")):
                ctx = new_context(width, 800, lang=lang, prefs=prefs, theme=theme)
                try:
                    page = opened(ctx, ("es/" if lang == "es" else "") + path)
                    where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs} {theme}"
                    for state in ("closed", "open"):
                        if state == "open":
                            page.locator(SUMMARY).click()
                            page.wait_for_function(IS_UNFOLDED, timeout=5000)
                            page.evaluate(FRAMES)
                        f = page.evaluate(FOLD)
                        if f["height"] < 43.5 or f["left"] < 0 or f["right"] > f["vw"] + 0.5:
                            problems.append(f"{where} ({state}): its summary {f}")
                        if split := page.evaluate(SPLIT_WORDS, SUMMARY):
                            problems.append(f"{where} ({state}): words broken in two: {sorted(set(split))}")
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{where} ({state}): scrolls {r['moved']}px sideways: {r['wide']}")
                    # its words never in the colour of its own surface, whatever the theme
                    c = page.evaluate("(sel) => { const s = document.querySelector(sel); return [getComputedStyle(s).color, getComputedStyle(s.parentElement).backgroundColor]; }", SUMMARY)
                    if c[0] == c[1]:
                        problems.append(f"{where}: its words in the colour of its surface: {c}")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])


# ------------------------------------------------------------------------------------------------- narrow cards
class Narrow(unittest.TestCase):
    def pages(self) -> list[str]:
        """Pages with a row that has a button ("Start the presentation", "Start the display"): the longest list (a
        workshop's: its presentation in the other language says so on its button), a series' page and a date of it."""
        found = [p for p in scan() if p["rows"]]
        if not found:
            self.skipTest("no event page with useful links in this build")
        longest = max(found, key=lambda p: p["rows"])["path"]
        return list(dict.fromkeys(x for x in (longest, first(found, series=True), first(found, date=True, past=False)) if x))

    def test_whole_words_in_the_rows_on_small_phones(self):
        """(round 54's review) 320–390px phones at the site's 130 % and 150 % text: a row's button and the fold's
        summary keep WHOLE words, and so does every word of a row that fits its line (a word wider than its whole line
        — a long title in the display type at 150 % with relaxed spacing on a 320px phone — may break)."""
        problems, buttons = [], 0
        for lang in ("en", "es"):
            for width, prefs in ((320, {"text": 130}), (320, {"text": 150}), (360, {"text": 150}), (390, {"text": 150, "spacing": "relaxed"}),
                                 (320, {"text": 150, "spacing": "relaxed"}), (390, {"text": 130})):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    for path in self.pages():
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px {prefs}"
                        page.evaluate("() => document.querySelectorAll('details.evp-rows-more').forEach((d) => { d.open = true; })")
                        page.evaluate(FRAMES)
                        buttons += page.locator(".evp-row-act").count()
                        if split := page.evaluate(SPLIT_WORDS, ".evp-row-act, .evp-rows-more > summary"):
                            problems.append(f"{where}: a button's words broken in two: {sorted(set(split))}")
                        if split := page.evaluate(SPLIT_FITTING, ".evp-row-main"):
                            problems.append(f"{where}: a row's words broken in two: {sorted(set(split))[:6]}")
                        out = page.evaluate("""() => [...document.querySelectorAll('.evp-row-act')].map((a) => { const r = a.getBoundingClientRect(), row = a.closest('.evp-row').getBoundingClientRect();
                            return r.left < row.left - 0.5 || r.right > row.right + 0.5 || r.height < 43.5 ? Math.round(r.width) + 'x' + Math.round(r.height) : null; }).filter(Boolean)""")
                        if out:
                            problems.append(f"{where}: a row's button outside its row or under 44px: {out}")
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(buttons, 0, "no row with a button looked at")

    def about_pages(self) -> dict[str, list[str]]:
        """Pages whose "About" card has a link button to an outside page — one for each of its words, the longest
        words first ("Website: citywidedallasaa.org", "Event website: setaconvention.org") — and pages whose card is
        headed "More information" (no text of its own: a listing of a magazine's calendar): {kind: [English paths]}.
        (round 54's third review) A picker that finds nothing where the page SAYS it has the part is a failure,
        never an empty list that the check skips on: each page is read by its markup as the template writes it today,
        and again by its marks alone — the card's buttons by their class "evp-card-btns" (wherever it stands in its
        attribute) and a link that opens a new tab, the heading by its id and its words. A page where the first
        reading misses what the second finds is named, in a red run."""
        site = S["site"]
        info = json.loads((ROOT / "src" / "_i18n" / "evpage.json").read_text(encoding="utf-8"))["evpage.sec.info"]["en"]
        buttons: dict[str, str] = {}
        headed, missed = [], []
        for p in scan():
            html_ = (site / p["path"] / "index.html").read_text(encoding="utf-8")
            row = re.search(r'<div class="evp-btns evp-card-btns">(.*?)</div>', html_, re.S)
            labels = re.findall(r'<a class="btn-secondary btn-sm[^"]*" href="https?://[^"]*" target="_blank"[^>]*>.*?<span>([^<]+)</span>', row.group(1) if row else "", re.S)
            for label in labels:
                buttons.setdefault(label.strip(), p["path"])
            head = re.search(r'<h2 id="evp-about-h" class="card-h">.*?</span>([^<]*)</h2>', html_, re.S)
            is_headed = bool(head and head.group(1).strip() == info)
            if is_headed:
                headed.append(p["path"])
            marked_row = re.search(r'<div\b[^>]*\bclass="[^"]*\bevp-card-btns\b[^"]*"[^>]*>(.*?)</div>', html_, re.S)
            marked_head = re.search(r'<h2\b[^>]*\bid="evp-about-h"[^>]*>(.*?)</h2>', html_, re.S)
            if marked_row and re.search(r'<a\b[^>]*\btarget="_blank"', marked_row.group(1)) and not labels:
                missed.append(f"/{p['path']}: the card's link button")
            if marked_head and re.sub(r"<svg\b.*?</svg>|<[^>]+>", "", marked_head.group(1), flags=re.S).strip() == info and not is_headed:
                missed.append(f"/{p['path']}: the heading \"{info}\"")
        self.assertEqual(missed[:3], [], f"about_pages reads the \"About\" card by a markup these pages no longer write ({len(missed)} parts; "
                                         "bring its patterns up to date)")
        longest = sorted(buttons, key=lambda t: -max(len(w) for w in t.split()))
        return {"button": [buttons[t] for t in longest[:3]], "heading": headed[:2]}

    def test_the_about_cards_button_and_heading_keep_whole_words(self):
        """(round 54's second review) Two parts round 54 added still broke inside a word on the smallest phone at the
        largest text: the "About" card's link button — "Website: citywidedallasaa.o|rg", "Event website:
        setaconvention.or|g", its arrow alone on a third line (29 pages a language) — and the card's heading "More
        informatio|n" / "Más informació|n" beside its icon. The button has smaller sides there (a phone under 30rem at
        130 % or 150 % text or with relaxed spacing) and the heading's icon steps aside (150 % under 24rem, the
        site's .lt-fold): whole words at 320px / 150 % for both, at 320px / 130 % with relaxed spacing for the button
        and at 360px / 150 % with relaxed spacing for the heading; at 100 % the icon is there and the button as it was.
        (round 54's third review) …and at 320px / 130 % with relaxed spacing for the heading too: the letters stand
        as far apart there as at 150 %, and "Más informació|n" still broke on the Spanish pages of the two convention
        listings — the icon steps aside at that setting as well (it would fit without it).
        (round 55) An address too long for a line of its own even with those smaller sides — "dallasgatheringofeagles.org",
        27 letters — may break, as every web address of the site may: only one with room for it is asked for whole."""
        # (the words that would fit the button at the card's whole width, with its smaller sides, 0.5rem, and its border)
        fits = """([sel, words]) => { const a = document.querySelector(sel), el = a.querySelector(':scope > span') || a, p = document.createElement('span');
            p.style.cssText = 'position:absolute;white-space:nowrap;visibility:hidden';
            const room = a.parentElement.clientWidth - parseFloat(getComputedStyle(document.documentElement).fontSize) - 2;
            return words.filter((w) => { p.textContent = w; el.append(p); const n = p.getBoundingClientRect().width; p.remove(); return n <= room; }); }"""
        pages = self.about_pages()
        if not pages["button"]:
            self.skipTest("no event page whose \"About\" card links an outside page in this build")
        problems, seen = [], {"button": 0, "heading": 0}
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for width, prefs, parts in ((320, {"text": 150}, ("button", "heading")), (320, {"text": 130, "spacing": "relaxed"}, ("button", "heading")),
                                        (360, {"text": 150, "spacing": "relaxed"}, ("heading",)), (320, None, ("button", "heading"))):
                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                try:
                    for part in parts:
                        sel = ".evp-card-btns > a" if part == "button" else "#evp-about-h"
                        for path in pages[part]:
                            page = opened(ctx, pre + path)
                            where = f"/{pre}{path} {width}px {prefs or '100 %'}"
                            seen[part] += page.locator(sel).count()
                            split = page.evaluate(SPLIT_WORDS, sel)
                            if split and part == "button":
                                split = page.evaluate(fits, [sel, split])
                            if split:
                                problems.append(f"{where}: the {part}'s words broken in two: {sorted(set(split))}")
                            if part == "button":
                                out = page.evaluate("""() => [...document.querySelectorAll('.evp-card-btns > a')].map((a) => { const r = a.getBoundingClientRect(), c = a.closest('.evp-card').getBoundingClientRect();
                                    return r.left < c.left - 0.5 || r.right > c.right + 0.5 || r.height < 43.5 ? Math.round(r.width) + 'x' + Math.round(r.height) : null; }).filter(Boolean)""")
                                if out:
                                    problems.append(f"{where}: the button outside its card or under 44px: {out}")
                            elif prefs is None:
                                icon = page.evaluate("() => { const i = document.querySelector('#evp-about-h > span'); return !!i && i.getClientRects().length > 0; }")
                                if not icon:
                                    problems.append(f"{where}: the heading lost its icon at 100 %")
                            r = page.evaluate(SIDEWAYS)
                            if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                                problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                            page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(seen["button"], 0, "no link button of an \"About\" card looked at")
        if not pages["heading"]:
            self.skipTest("the button checked; no event page headed \"More information\" in this build (a calendar listing without a text)")
        self.assertGreater(seen["heading"], 0)

    def test_at_100_percent_a_row_keeps_its_icon(self):
        """With room nothing changed: at 100 % every phone from 320px keeps a row's icon beside its words and the
        button under them; from 32rem of the card the button is at the row's right, the words with room beside it."""
        path = self.pages()[0]
        for width, beside in ((320, False), (390, False), (1280, True)):
            with self.subTest(width=width):
                ctx = new_context(width, 800)
                try:
                    page = opened(ctx, path)
                    r = page.evaluate("""() => { const row = document.querySelector('.evp-row.has-act'); if (!row) return null;
                        const ic = row.querySelector('.evp-res-icon'), m = row.querySelector('.evp-row-main').getBoundingClientRect(), a = row.querySelector('.evp-row-act').getBoundingClientRect();
                        return { icon: ic.getClientRects().length > 0, beside: a.left >= m.right - 1, under: a.top >= m.bottom - 1, words: m.width,
                                 rem: parseFloat(getComputedStyle(document.documentElement).fontSize) }; }""")
                    self.assertIsNotNone(r, "a row with a button")
                    self.assertTrue(r["icon"], "its icon")
                    self.assertEqual((r["beside"], r["under"]), (beside, not beside), r)
                    self.assertGreaterEqual(r["words"], 7 * r["rem"], f"the words keep their room: {r}")
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------- the rows' links
# The titles of the rows of "Useful links": is each a link, how its words are underlined (the line, its colour's
# opacity), and — for a link — whether the row's icon answers a press for it (the link is its words, never the row)
ROW_TITLES = """() => [...document.querySelectorAll('.evp-rows .evp-res-h')].filter((h) => h.getClientRects().length && h.checkVisibility()).map((h) => {
  const a = h.querySelector(':scope > a.evp-res-link'), s = getComputedStyle(a || h);
  const alpha = (c) => { const m = c.match(/[\\d.]+/g) || []; return /^color\\(/.test(c) ? (c.includes('/') ? parseFloat(c.split('/')[1]) : 1) : m.length > 3 ? parseFloat(m[3]) : 1; };
  const icon = h.closest('.evp-row').querySelector('.evp-res-icon'), ib = icon && icon.getClientRects().length ? icon.getBoundingClientRect() : null;
  let iconIsLink = false;
  if (a && ib) { icon.scrollIntoView({ block: 'center' }); const b = icon.getBoundingClientRect(), e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); iconIsLink = !!e && (e === a || a.contains(e)); }
  return { text: h.textContent.trim().slice(0, 40), link: !!a, line: s.textDecorationLine, alpha: alpha(s.textDecorationColor), iconIsLink,
           wide: a ? a.getBoundingClientRect().width : 0, title: h.getBoundingClientRect().width }; })"""
# The lists of a row's own links (the workshop guides): between two links that follow each other on different lines,
# the white from the last line of one to the first line of the next — and the white between two lines INSIDE a link
GUIDE_LINKS = """() => [...document.querySelectorAll('.evp-rows .evp-res-links')].filter((u) => u.getClientRects().length && u.checkVisibility()).map((ul) => {
  const rg = document.createRange();
  const lines = (a) => { rg.selectNodeContents(a); const out = [];
    for (const r of [...rg.getClientRects()].filter((x) => x.width > 0.5 && x.height > 4).sort((x, y) => x.top - y.top)) {
      const last = out[out.length - 1]; if (last && r.top < last.bottom - 2) { last.bottom = Math.max(last.bottom, r.bottom); } else out.push({ top: r.top, bottom: r.bottom }); }
    return out; };
  const links = [...ul.querySelectorAll(':scope > li > a')].map(lines).filter((l) => l.length);
  let inside = 0; const between = [];
  for (const l of links) for (let i = 1; i < l.length; i++) inside = Math.max(inside, l[i].top - l[i - 1].bottom);
  for (let i = 1; i < links.length; i++) { const a = links[i - 1], b = links[i]; if (b[0].top >= a[a.length - 1].bottom - 1) between.push(b[0].top - a[a.length - 1].bottom); }
  return { n: links.length, inside, between }; })"""


class Rows(unittest.TestCase):
    def pages(self) -> list[str]:
        """The page with the longest list of "Useful links" (a workshop's: its guides are a row with links of its
        own, and a title that is no link) and a page whose list has a linked title with nothing else (an agenda)."""
        found = [p for p in scan() if p["rows"]]
        if not found:
            self.skipTest("no event page with useful links in this build")
        longest = max(found, key=lambda p: p["rows"])["path"]
        return list(dict.fromkeys(x for x in (longest, first(found, past=False, series=False, date=False), first(found, series=True)) if x))

    def test_a_title_that_is_a_link_shows_it(self):
        """(round 54's second review) A row's title is its link — and nothing showed it: the same ink and weight as
        the one title that is no link ("Workshop guides (PDF)"), no underline, while only its own words answer a tap
        (an orientation's agenda: a bare word 58px wide). A linked title is underlined, quietly (its line a third of
        the ink), in the light theme and the dark; a title that is no link has no line; and the link stays its
        words — the row's icon is no part of it (the row's own links and its button are separate targets)."""
        seen = {"linked": 0, "plain": 0}
        for theme in ("light", "dark"):
            for width in (390, 1280):
                ctx = new_context(width, 844, theme=theme)
                try:
                    for path in self.pages():
                        page = opened(ctx, path)
                        page.evaluate("() => document.querySelectorAll('details.evp-rows-more').forEach((d) => { d.open = true; })")
                        page.evaluate(FRAMES)
                        for t in page.evaluate(ROW_TITLES):
                            with self.subTest(theme=theme, width=width, path=path, title=t["text"]):
                                if t["link"]:
                                    seen["linked"] += 1
                                    self.assertIn("underline", t["line"], f"a linked title is underlined: {t}")
                                    self.assertGreaterEqual(t["alpha"], 0.2, f"…with a line one can see: {t}")
                                    self.assertFalse(t["iconIsLink"], f"the link is its words, never the row: {t}")
                                    self.assertLessEqual(t["wide"], t["title"] + 0.5, t)
                                else:
                                    seen["plain"] += 1
                                    self.assertEqual(t["line"], "none", f"a title that is no link has no line: {t}")
                        page.close()
                finally:
                    ctx.close()
        self.assertGreater(seen["linked"], 0, "no linked title looked at")

    def test_the_links_of_a_row_stand_apart_on_a_phone(self):
        """(round 54's second review) The workshop guides' links on a phone: a link of two lines — a guide marked "(in
        Spanish)" / "(en inglés)" — fills its 44px box, and the next one began 4px under it, as close as its own two
        lines: three guides read as six lines of one text. Between two links there is more white than between two
        lines of one — 8px at least, and 6px more than inside a link (10px as built) —, English and Spanish, on 320
        and 390px phones."""
        site = S["site"]
        pages = [p["path"] for p in scan() if re.search(r'<ul class="evp-res-links"[^>]*>(?:\s*<li>.*?</li>){2,}', (site / p["path"] / "index.html").read_text(encoding="utf-8"), re.S)]
        if not pages:
            self.skipTest("no row with two links of its own (the workshop guides) in this build")
        problems, lists = [], 0
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for width in (320, 390):
                ctx = new_context(width, 844, lang=lang)
                try:
                    for path in pages[:3]:
                        page = opened(ctx, pre + path)
                        page.evaluate("() => document.querySelectorAll('details.evp-rows-more').forEach((d) => { d.open = true; })")
                        page.evaluate(FRAMES)
                        for g in page.evaluate(GUIDE_LINKS):
                            if g["n"] < 2 or not g["between"]:
                                continue
                            lists += 1
                            if min(g["between"]) < max(8, g["inside"] + 6):
                                problems.append(f"/{pre}{path} {width}px: {[round(x) for x in g['between']]}px between its links, {round(g['inside'])}px between two lines of one")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(lists, 0, "no list of a row's links looked at")


# ------------------------------------------------------------------------------------------------- a laptop window
# the Details column while the page is scrolled past its start: where it is, whether it scrolls on its own, and — its
# own scroll at its start, then at its end — where its first and its last row are; the language banner's top when shown
STUCK = """async () => { const f = document.querySelector('.evp-top-facts'), frames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  window.scrollTo({ top: f.getBoundingClientRect().top + scrollY + 300, behavior: 'instant' }); await frames();
  const head = document.querySelector('.site-header').getBoundingClientRect().bottom, fb = f.getBoundingClientRect(), bn = document.querySelector('.cm-lang-banner-card');
  const rows = [...f.querySelectorAll('.evp-facts > div')];
  f.scrollTop = 0; await frames(); const firstTop = rows[0].getBoundingClientRect().top;
  f.scrollTop = 1e6; await frames(); const lastBottom = rows[rows.length - 1].getBoundingClientRect().bottom;
  return { position: getComputedStyle(f).position, top: fb.top, bottom: fb.bottom, header: head, vh: innerHeight, card: f.querySelector('.evp-facts-card').getBoundingClientRect().height,
           scrolls: f.scrollHeight > f.clientHeight + 1, firstTop, lastBottom, rows: rows.length,
           banner: bn && bn.getClientRects().length ? bn.getBoundingClientRect().top : null,
           main: document.querySelector('.evp-top-main').getBoundingClientRect().height }; }"""


class Laptop(unittest.TestCase):
    def tall(self) -> list[str]:
        """The pages with the most rows in their Details and a main column long enough to scroll past: a date of a
        monthly series held online (its "Part of" row last), an event with a link to join, a series' page."""
        found = scan()
        picks = [first(found, date=True, past=False, online=True), first(found, online=True, past=False, series=False, date=False),
                 next((p["path"] for p in found if p["series"] and p["online"]), "")]
        picks = list(dict.fromkeys(p for p in picks if p))
        if not picks:
            self.skipTest("no event page held online still to come in this build")
        return picks

    def test_every_row_of_the_details_can_be_reached(self):
        """A 1366 × 768 laptop leaves the page about 650px. The Details stay in view, never taller than the window:
        the column ends inside the window and scrolls on its own when its card is taller — its last row can be brought
        into sight while it is stuck (an 824px card kept its last three rows below the screen for the whole scroll)."""
        taller = 0
        for lang in ("en", "es"):
            ctx = new_context(1366, 650, lang=lang)
            try:
                for path in self.tall():
                    page = opened(ctx, ("es/" if lang == "es" else "") + path)
                    s = page.evaluate(STUCK)
                    page.close()
                    if s["main"] < s["card"] + 400:
                        continue                      # (nothing to scroll beside: the column is as tall as the page)
                    with self.subTest(page=("es/" if lang == "es" else "") + path):
                        self.assertEqual(s["position"], "sticky", s)
                        self.assertGreaterEqual(s["top"], s["header"] - 1, f"under the header: {s}")
                        self.assertLessEqual(s["bottom"], s["vh"] + 0.5, f"its end inside the window: {s}")
                        self.assertGreaterEqual(s["firstTop"], s["header"] - 1, f"its first row under the header: {s}")
                        self.assertLessEqual(s["lastBottom"], s["vh"] + 0.5, f"its last row can be reached: {s}")
                        if s["card"] > s["vh"] - s["header"]:
                            taller += 1
                            self.assertTrue(s["scrolls"], f"a card taller than the window scrolls inside its column: {s}")
            finally:
                ctx.close()
        self.assertGreater(taller, 0, "no Details card taller than a 650px window looked at (a series' date has one)")

    def test_beside_the_about_card_alone_the_details_are_whole(self):
        """(round 54's second review) The Details stay in view only where the main column has MORE than the "About"
        card to stay beside (its flyer, a series' date's chips, useful links, a series' page). Beside that card alone
        the main column is the shorter one: nothing scrolls beside the Details, and the rule only capped their column
        at the window's height — on a 1366 × 650 laptop the four Area Chairs meetings' card ended under the fade, with
        a scrollbar of its own, where the whole card was in the page before round 54. Every page's markup follows the
        rule; and such a page, in the browser: its Details column is as the page, whole."""
        found = scan()
        for p in found:
            with self.subTest(page=p["path"]):
                self.assertEqual(p["sticky"], p["beside"] and not p["solo"],
                                 "the Details stay in view exactly where the main column has more than the \"About\" card")
        # (those with the most rows in their Details first: the tallest cards — the Area Chairs meetings', 562px)
        alone = [p["path"] for p in sorted(found, key=lambda p: -p["facts"]) if not p["beside"] and not p["solo"]]
        if not alone:
            self.skipTest("no event page whose main column is its \"About\" card alone in this build")
        looked = 0
        for lang, prefs in (("en", None), ("es", None), ("en", {"text": 115})):
            ctx = new_context(1366, 650, lang=lang, prefs=prefs)
            try:
                for path in alone[:3]:
                    page = opened(ctx, ("es/" if lang == "es" else "") + path)
                    s = page.evaluate("""() => { const f = document.querySelector('.evp-top-facts'), c = f.querySelector('.evp-facts-card'), cs = getComputedStyle(f);
                        const rows = [...f.querySelectorAll('.evp-facts > div')], last = rows[rows.length - 1].getBoundingClientRect(), fb = f.getBoundingClientRect();
                        return { position: cs.position, maxHeight: cs.maxHeight, overflowY: cs.overflowY, mask: cs.maskImage || cs.webkitMaskImage,
                                 scrolls: f.scrollHeight > f.clientHeight + 1, column: fb.height, card: c.getBoundingClientRect().height,
                                 lastRowInside: last.bottom <= fb.bottom + 0.5, beside: document.querySelector('.evp-top-main').getBoundingClientRect().right <= fb.left + 0.5 }; }""")
                    page.close()
                    looked += 1
                    with self.subTest(page=("es/" if lang == "es" else "") + path, prefs=prefs):
                        self.assertTrue(s["beside"], f"still the right column: {s}")
                        self.assertEqual(s["position"], "static", f"it scrolls with the page: {s}")
                        self.assertEqual((s["maxHeight"], s["scrolls"]), ("none", False), f"never capped at the window's height: {s}")
                        self.assertIn(s["mask"], ("none", ""), f"no fade over its last row: {s}")
                        self.assertGreaterEqual(s["column"], s["card"] - 0.5, f"the whole card: {s}")
                        self.assertTrue(s["lastRowInside"], f"its last row in the page, not cut: {s}")
            finally:
                ctx.close()
        self.assertGreater(looked, 0)

    def test_a_focused_link_of_the_details_rests_clear_of_the_fade(self):
        """(round 54's second review) The column that scrolls on its own fades out over its last 1.5rem (the site's
        rule for a side column). A link the keyboard reaches by scrolling it — "Organized by", "Questions", "Part
        of" — was brought only just inside the box: its words washed out by the fade, the lower half of its ring cut
        at the box's edge. The column leaves room (scroll-padding): a focused link ends 24px or more above the
        column's foot, and going back up none is cut at its top."""
        seen = 0
        for lang in ("en", "es"):
            for size in ((1366, 650), (1280, 800)):
                ctx = new_context(*size, lang=lang)
                try:
                    for path in self.tall():
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        r = page.evaluate("""async () => { const f = document.querySelector('.evp-top-facts'), frames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
                            window.scrollTo({ top: f.getBoundingClientRect().top + scrollY + 300, behavior: 'instant' }); await frames();
                            const links = [...f.querySelectorAll('a[href], button')].filter((a) => a.getClientRects().length), down = [], up = [];
                            f.scrollTop = 0; await frames();
                            const where = (a) => { const r = a.getBoundingClientRect(), b = f.getBoundingClientRect(); return { t: a.textContent.trim().slice(0, 30), foot: b.bottom - r.bottom, top: r.top - b.top }; };
                            for (const a of links) { a.focus(); await frames(); down.push(where(a)); }
                            for (const a of links.slice().reverse()) { a.focus(); await frames(); up.push(where(a)); }
                            return { position: getComputedStyle(f).position, scrolls: f.scrollHeight > f.clientHeight + 1, down, up }; }""")
                        page.close()
                        if r["position"] != "sticky" or not r["scrolls"]:
                            continue                  # (its card fits the window: nothing to scroll to)
                        seen += 1
                        with self.subTest(page=("es/" if lang == "es" else "") + path, window=size):
                            self.assertEqual([d for d in r["down"] if d["foot"] < 24], [], "a focused link inside the column's fade")
                            self.assertEqual([d for d in r["up"] if d["top"] < 5], [], "a focused link's ring cut at the column's top")
                finally:
                    ctx.close()
        self.assertGreater(seen, 0, "no Details column that scrolls on its own looked at (a series' date at 1366 × 650 has one)")

    def test_it_ends_above_the_language_banner(self):
        path = self.tall()[0]
        ctx = new_context(1366, 650)
        try:
            page = opened(ctx, path)
            # (the banner as its own script shows it to a browser set to the other language; a test browser is never
            # offered it — navigator.webdriver)
            page.wait_for_function("() => !!(window.Alpine && document.querySelector('.cm-lang-banner'))", timeout=20_000)
            page.evaluate("() => { window.Alpine.$data(document.querySelector('.cm-lang-banner')).show = true; }")
            page.wait_for_function("() => document.documentElement.classList.contains('has-lang-banner') && "
                                   "!!getComputedStyle(document.documentElement).getPropertyValue('--banner-h').trim()", timeout=10_000)
            page.wait_for_function(SETTLED, timeout=20_000)
            s = page.evaluate(STUCK)
            self.assertEqual(s["position"], "sticky", s)
            self.assertIsNotNone(s["banner"], "the banner is shown")
            self.assertLessEqual(s["bottom"], s["banner"] + 0.5, f"the column ends above the banner: {s}")
            self.assertLessEqual(s["lastBottom"], s["banner"] + 0.5, f"its last row can be reached above the banner: {s}")
        finally:
            ctx.close()

    def test_a_short_window_lets_it_scroll_with_the_page(self):
        """Under 40rem of window height (the site's rule for every side column) nothing sticks: under the fixed header
        a column would have next to no room of its own."""
        path = self.tall()[0]
        ctx = new_context(1366, 600)
        try:
            page = opened(ctx, path)
            self.assertEqual(page.evaluate(BESIDE)["position"], "static")
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------- a past event's flyer
SMALL = 'main section[aria-labelledby="evp-flyer-h"] a.evp-flyer-small'
SMALL_BUTTON = 'main section[aria-labelledby="evp-flyer-h"] .evp-btns a[data-cm-preview]'


# A past event's banner: the tops of its lines of words (how far apart they stand), its own line height, and its
# link's target — its box and the room above and below that is its own (::after)
BANNER_LINES = """() => { const b = document.querySelector('.evp-banner.is-past > span'), a = b.querySelector('a.tap-link'), rg = document.createRange();
  rg.selectNodeContents(b); const tops = [];
  for (const r of [...rg.getClientRects()].filter((x) => x.width > 0.5 && x.height > 4).sort((x, y) => x.top - y.top)) if (!tops.length || r.top > tops[tops.length - 1] + 4) tops.push(r.top);
  const s = getComputedStyle(a, '::after'), room = s.content === 'none' || s.position !== 'absolute' ? 0 : -(parseFloat(s.top) || 0) - (parseFloat(s.bottom) || 0);
  return { lines: tops.length, pitch: tops.slice(1).map((t, i) => t - tops[i]), line: parseFloat(getComputedStyle(b).lineHeight),
           target: a.getBoundingClientRect().height + room, text: b.textContent.replace(/\\s+/g, ' ').trim().slice(-50) }; }"""


class PastBanner(unittest.TestCase):
    def test_its_lines_are_evenly_spaced_on_a_phone(self):
        """(round 54's second review) "This event took place on …" and its way on — "See what is coming up", "The
        next one: …" — are one short paragraph. Its link, a 44px box in the middle of the sentence (.tap-link), made
        the line it stood on 34px high among lines of 23px: an uneven gap, wherever the wrap left words beside the
        link. The link keeps its 44px as room of its own, the line its height: on EVERY page that is over, English
        and Spanish, on 320–430px phones, each line stands one line height under the one before (to 2px) and the
        link is still a finger's target."""
        over = [p["path"] for p in scan() if p["past"]]
        if not over:
            self.skipTest("no event page that is over in this build")
        problems, seen = [], 0
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            ctx = new_context(320, 844, lang=lang)
            try:
                for path in over:
                    page = opened(ctx, pre + path)
                    for width in (320, 360, 390, 414, 430):
                        page.set_viewport_size({"width": width, "height": 844})
                        page.evaluate(FRAMES)
                        m = page.evaluate(BANNER_LINES)
                        seen += 1
                        uneven = [round(x, 1) for x in m["pitch"] if abs(x - m["line"]) > 2]
                        if uneven:
                            problems.append(f"/{pre}{path} {width}px: lines {uneven}px apart among lines of {m['line']:.1f}px (…{m['text']})")
                        if m["target"] < 43.5:
                            problems.append(f"/{pre}{path} {width}px: its link's target is {m['target']:.0f}px tall")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(seen, 0)


class PastFlyer(unittest.TestCase):
    def test_large_to_come_small_once_over(self):
        """What the build says of every page with a flyer's picture: large while the event is to come, small once it
        is over — never both, never the large one on a page that is over."""
        seen = {"large": 0, "small": 0}
        for p in scan():
            with self.subTest(page=p["path"]):
                self.assertFalse(p["flyer"] and p["small"], "one flyer, one form")
                self.assertFalse(p["past"] and p["flyer"], "a page that is over never shows its flyer large")
                self.assertFalse(p["small"] and not p["past"], "the small form is a past page's")
                seen["large"] += p["flyer"]
                seen["small"] += p["small"]
        if not seen["large"] + seen["small"]:
            self.skipTest("no event page with a flyer in this build")

    def test_the_small_flyer_opens_the_viewer(self):
        """The small flyer of a page that is over: a tile about 7.5rem wide with "View flyer" beside it, each opening
        the site's viewer. (round 54's second review) On EVERY past page with a small flyer, not the first one alone:
        a page whose flyer is all it has (the Committee Crash) carries Share beside "View flyer" — two buttons —, and
        on a 344–430px phone both stood UNDER the tile, two thirds of the card blank; the check read the first page
        only, and would have failed by itself once that page became the first (the sync keeps the twelve newest past
        events). Every button of the row starts beside the tile, on a phone, English and Spanish; the viewer is
        opened on the first page."""
        pages = [p["path"] for p in scan() if p["small"]]
        if not pages:
            self.skipTest("no event that is over with a flyer in this build")
        row = """([sel, btnSel]) => { const a = document.querySelector(sel), r = a.getBoundingClientRect(), i = a.querySelector('img').getBoundingClientRect();
            const btn = document.querySelector(btnSel), b = btn.getBoundingClientRect();
            const all = [...a.closest('.evp-flyer-small-row').querySelectorAll('.evp-btns > *')].filter((e) => e.getClientRects().length).map((e) => { const x = e.getBoundingClientRect();
              return { text: e.textContent.trim().slice(0, 20), beside: x.left >= r.right - 1 && x.top < r.bottom - 1, height: x.height }; });
            return { width: r.width, height: r.height, picture: i.width, rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
                     name: a.getAttribute('aria-label') || '', src: a.querySelector('img').getAttribute('src'), buttons: all,
                     button: { text: btn.textContent.replace(/\\s+/g, ' ').trim(), height: b.height, preview: btn.getAttribute('data-cm-preview'), beside: b.left >= r.right - 1 } }; }"""
        two = 0
        for lang in ("en", "es"):
            ctx = touch_phone(lang)
            try:
                stand_ins(ctx, picture=png(750, 1000))
                for n, path in enumerate(pages):
                    with self.subTest(lang=lang, page=path):
                        page = opened(ctx, ("es/" if lang == "es" else "") + path)
                        tile = page.locator(SMALL)
                        self.assertEqual(tile.count(), 1, "its flyer once, small")
                        self.assertEqual(page.locator("main a.evp-flyer-big").count(), 0)
                        tile.scroll_into_view_if_needed()
                        page.wait_for_function("(sel) => document.querySelector(sel + ' .evp-flyer-pic').classList.contains('is-loaded')", arg=SMALL, timeout=15_000)
                        m = page.evaluate(row, [SMALL, SMALL_BUTTON])
                        two += len(m["buttons"]) > 1
                        # about the 120px of the card's flyer tile before round 54 — not readable in place
                        self.assertLessEqual(m["width"], 7.5 * m["rem"] + 1, m)
                        self.assertGreaterEqual(m["height"], 43.5, f"a finger's target: {m}")
                        self.assertTrue(m["name"], "the tile has a name for who listens")
                        self.assertNotIn("=w1000", m["src"], "its card's small picture, never the large one")
                        self.assertEqual(m["button"]["text"], {"en": "View flyer", "es": "Ver volante"}[lang])
                        self.assertGreaterEqual(m["button"]["height"], 43.5, m)
                        self.assertTrue(m["button"]["beside"], f"\"View flyer\" beside the tile: {m}")
                        self.assertTrue(m["buttons"] and all(b["beside"] and b["height"] >= 43.5 for b in m["buttons"]),
                                        f"EVERY button of the row beside the tile, a finger's target: {m['buttons']}")
                        want = tile.get_attribute("data-cm-preview")
                        self.assertEqual(m["button"]["preview"], want, "the button opens the same flyer")
                        if n == 0:
                            for control in (tile, page.locator(SMALL_BUTTON)):
                                control.tap()
                                page.wait_for_function(IS_OPEN, timeout=10_000)
                                v = page.evaluate(VIEWER)
                                self.assertEqual((v["src"], v["openHref"]), (want, tile.get_attribute("href")))
                                self.assertEqual(len(ctx.pages), 1, "no new tab: the site's own viewer")
                                # (round 54's review: Close is a 44px target on a phone — 40px until then)
                                close = page.locator("#cm-preview [data-cm-close]")
                                page.wait_for_function(IS_FULL_SIZE, timeout=10_000)
                                box = close.bounding_box()
                                self.assertTrue(box and min(box["width"], box["height"]) >= 43.5, box)
                                close.tap()
                                page.wait_for_function(IS_SHUT, timeout=5000)
                        r = page.evaluate(SIDEWAYS)
                        self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], r)
                        page.close()
            finally:
                ctx.close()
        # (a page with two buttons beside its small flyer is there only while the data has an event whose flyer is all
        # its page has: said, not failed, when none is)
        if not two:
            self.skipTest("every past page checked; none has two buttons beside its small flyer in this build")

    def test_its_buttons_at_larger_text(self):
        """(round 54's third review) The rule that keeps TWO buttons beside the small flyer (a flex basis of 8rem)
        acted on the pages with ONE button too: at 115 % text on a 375–390px phone and at 130 % on a 428–430px one
        the single "View flyer" dropped under the tile where it had stood beside it — the card 64–73px taller, two
        thirds of it blank (twenty past pages). Only two buttons need 8rem: on EVERY past page with a small flyer,
        at those sizes, a single button stands beside the tile; and no word of the row breaks in two at the sizes
        where 7rem for two buttons broke "Compartir" (115 % with relaxed spacing at 375px, 130 % with it at
        428–430px), nothing leaves the section, nothing scrolls sideways.
        (round 54's fourth review) What ONE button asks for is its label on ONE line. With a flex basis of 7rem — a
        little less than the label: "View flyer" 7.03rem, "Ver volante" 7.48rem — it stood beside the tile also where
        only two lines of the label fit there: "Ver" | "volante" at 115 % on a 375px phone and at 130 % on a
        428–430px one; in both languages at 115 % with relaxed spacing on 375–390px and at 130 % with it on 430px.
        At each of those sizes too, a single button's label is on ONE line (unless its whole row is narrower than
        the label itself), and the button stands beside the tile exactly where that one line fits the room beside
        the tile, under it where it does not. The label's own width decides, as drawn by the browser that runs the
        check: "View flyer" at 115 % on a 375px phone has 129.2px beside the tile and is 129.0px wide in Chrome on
        Windows — a browser that draws it half a pixel wider rightly puts it under the tile, on one line."""
        pages = [p["path"] for p in scan() if p["small"]]
        if not pages:
            self.skipTest("no event that is over with a flyer in this build")
        # each button drawn in the row: where it is, on how many lines its words are, how wide those words are on ONE
        # line (the button asked for all the room it wants, and put back), the row's own width and the room beside
        # the tile (the row without the tile and the gap between the two)
        row = """(sel) => { const a = document.querySelector(sel), r = a.getBoundingClientRect(), sec = a.closest('section').getBoundingClientRect(), rg = document.createRange();
            const line = a.closest('.evp-flyer-small-row'), ls = getComputedStyle(line), px = (v) => parseFloat(v) || 0;
            // (the row's width to the fraction of a pixel — clientWidth is a whole number, and "View flyer" at 115 % on a 375px phone fits by 0.2px)
            const width = line.getBoundingClientRect().width - px(ls.paddingLeft) - px(ls.paddingRight) - px(ls.borderLeftWidth) - px(ls.borderRightWidth);
            const lines = (e) => { const tops = []; const walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
              for (let n = walk.nextNode(); n; n = walk.nextNode()) { const p = n.parentElement; if (!p || p.closest('.sr-only') || !n.textContent.trim()) continue;
                rg.selectNodeContents(n); for (const x of rg.getClientRects()) if (x.width > 0.5 && !tops.some((t) => Math.abs(t - x.top) < 4)) tops.push(x.top); }
              return tops.length; };
            const oneLine = (e) => { const old = e.style.cssText; e.style.cssText = old + ';flex:none !important;width:max-content !important;max-width:none !important;white-space:nowrap !important';
              const w = e.getBoundingClientRect().width; e.style.cssText = old; return w; };
            return [...line.querySelectorAll('.evp-btns > *')].filter((e) => e.getClientRects().length).map((e) => { const x = e.getBoundingClientRect();
              return { text: e.textContent.trim().slice(0, 20), beside: x.left >= r.right - 1 && x.top < r.bottom - 1, height: x.height, inside: x.left >= sec.left - 0.5 && x.right <= sec.right + 0.5,
                       lines: lines(e), label: oneLine(e), row: width, room: width - r.width - (parseFloat(ls.columnGap) || 0) }; }); }"""
        # (language, settings, the widths looked at: the third review's sizes — 115 % on 375–390px, 130 % on
        # 428–430px, the relaxed ones where "Compartir" broke — and those where a label stood on two lines)
        cases = (("en", {"text": 115}, (375, 390)), ("es", {"text": 115}, (375, 390)), ("en", {"text": 130}, (428, 430)), ("es", {"text": 130}, (428, 430)),
                 ("en", {"text": 115, "spacing": "relaxed"}, (375, 390)), ("es", {"text": 115, "spacing": "relaxed"}, (375,)),
                 ("en", {"text": 130, "spacing": "relaxed"}, (430,)), ("es", {"text": 130, "spacing": "relaxed"}, (428, 430)),
                 ("en", {"text": 150, "spacing": "relaxed"}, (320,)))
        problems, seen = [], {"one": 0, "two": 0, "beside": 0, "under": 0}
        for lang, prefs, widths in cases:
            pre = "es/" if lang == "es" else ""
            ctx = new_context(widths[0], 844, lang=lang, prefs=prefs)
            try:
                for path in pages:
                    page = opened(ctx, pre + path)
                    for width in widths:
                        page.set_viewport_size({"width": width, "height": 844})
                        page.evaluate(FRAMES)
                        where = f"/{pre}{path} {width}px {prefs}"
                        buttons = page.evaluate(row, SMALL)
                        seen["one" if len(buttons) == 1 else "two"] += 1
                        if not buttons:
                            problems.append(f"{where}: no button beside the small flyer")
                        if len(buttons) == 1:
                            b = buttons[0]
                            if b["label"] <= b["row"] + 0.5 and b["lines"] != 1:
                                problems.append(f"{where}: its one button's label is on {b['lines']} lines in a row with room for one: {buttons}")
                            # (a tenth of a pixel either way is a tie: the browser's own sum decides there)
                            if abs(b["label"] - b["room"]) > 0.1:
                                seen["beside" if b["beside"] else "under"] += 1
                                if b["beside"] != (b["label"] < b["room"]):
                                    problems.append(f"{where}: its one button is {'beside' if b['beside'] else 'under'} the tile, where its label needs "
                                                    f"{b['label']:.1f}px on one line and has {b['room']:.1f}px beside the tile: {buttons}")
                        if any(b["height"] < 43.5 or not b["inside"] for b in buttons):
                            problems.append(f"{where}: a button under 44px or outside its section: {buttons}")
                        if split := page.evaluate(SPLIT_WORDS, ".evp-flyer-small-row"):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                    page.close()
            finally:
                ctx.close()
        self.assertEqual(problems[:12], [], f"{len(problems)} problems")
        # (which pages have one button and which two is the day's data: said, not failed, when a build has none of one)
        if not seen["one"]:
            self.skipTest("every past page checked; none has ONE button beside its small flyer in this build")
        self.assertTrue(seen["beside"] and seen["under"], f"a single button looked at in both places: {seen}")


    def test_a_landscape_flyer_small_takes_its_own_shape(self):
        """(round 54's second review) A landscape flyer in the small tile (La Viña's monthly workshop's): the tile takes
        the picture's own shape once it is loaded — in the 3:4 tile it was a strip 58px tall in the middle of a 160px
        tile, two thirds of it empty. A portrait flyer keeps the 3:4 tile. Either way it stays small (7.5rem wide,
        never under 44px tall) and its picture is the 320px one: not readable in place."""
        found = [p["path"] for p in scan() if p["small"]]
        if not found:
            self.skipTest("no event that is over with a flyer in this build")
        for p in found:
            # (every past page's small flyer draws Google's 320px picture, whatever width its record's own has)
            html_ = (S["site"] / p / "index.html").read_text(encoding="utf-8")
            src = re.search(r'<a class="evp-flyer-small"[^>]*>\s*<span class="evp-flyer-pic"><img src="([^"]+)"', html_).group(1)
            with self.subTest(page=p):
                if "googleusercontent.com" in src:
                    self.assertRegex(src, r"=w320$", "its 320px picture — never one a pinch reads in place")
        for shape, size in (("landscape", (600, 290)), ("portrait", (750, 1000))):
            for width in (390, 1280):
                with self.subTest(shape=shape, width=width):
                    ctx = new_context(width, 844)
                    try:
                        stand_ins(ctx, picture=png(*size))
                        page = opened(ctx, found[0])
                        page.locator(SMALL).scroll_into_view_if_needed()
                        page.wait_for_function("(sel) => document.querySelector(sel + ' .evp-flyer-pic').classList.contains('is-loaded')", arg=SMALL, timeout=15_000)
                        page.evaluate(FRAMES)
                        m = page.evaluate("""(sel) => { const a = document.querySelector(sel), pic = a.querySelector('.evp-flyer-pic'), i = a.querySelector('img');
                            const b = pic.getBoundingClientRect(), r = i.getBoundingClientRect(), rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
                            return { wide: pic.classList.contains('is-wide'), box: [b.width, b.height], drawn: r.width / r.height, own: i.naturalWidth / i.naturalHeight,
                                     tile: a.getBoundingClientRect().width, rem }; }""", SMALL)
                        self.assertEqual(m["wide"], shape == "landscape", m)
                        self.assertLessEqual(m["tile"], 7.5 * m["rem"] + 1, f"still small: {m}")
                        self.assertGreaterEqual(m["box"][1], 43.5, f"a finger's target: {m}")
                        if shape == "landscape":
                            self.assertAlmostEqual(m["drawn"], m["own"], delta=0.03, msg=f"the picture in its own shape: {m}")
                            self.assertLessEqual(m["box"][1], m["box"][0] / m["own"] + 3, f"its tile no taller than the picture: {m}")
                        else:
                            self.assertAlmostEqual(m["box"][0] / m["box"][1], 3 / 4, delta=0.02, msg=f"a portrait flyer's 3:4 tile: {m}")
                    finally:
                        ctx.close()


# ------------------------------------------------------------------------------------------------- the magazines' tiles
ISSUES = '[aria-labelledby="evp-month-h"] .evp-issue'


class Magazines(unittest.TestCase):
    def pages(self) -> list[str]:
        """Pages with the magazines' tiles (the issue of an event's month, Grapevine's newest on the Grapevine
        Meeting's pages): two of different kinds — a date of a series, a series' page, else an event's."""
        site = S["site"]
        found = [p for p in scan() if 'aria-labelledby="evp-month-h"' in (site / p["path"] / "index.html").read_text(encoding="utf-8")]
        if not found:
            self.skipTest("no event page with the magazines' tiles in this build")
        return list(dict.fromkeys(x for x in (first(found, date=True), first(found, series=True), first(found, series=False, date=False), found[0]["path"]) if x))[:2]

    def test_the_tiles_keep_whole_words_at_larger_text(self):
        """(round 54's second review; older than the round) Beside its 4.5rem cover a tile's words had 90–130px on a
        small phone at the site's larger text, and in the two-column row of a phone held sideways: the magazine's own
        name broke — "GRAPE|VINE", "Januar|y", "Februa|ry", "edici|ón" —, the largest source of broken words left on
        the event pages. At 130 % and 150 % text and with relaxed spacing the words go under the cover when one of
        them would break beside it: no word on two lines, nothing sideways, English and Spanish."""
        problems, tiles = [], 0
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for (width, height), prefs in (((320, 568), {"text": 150}), ((360, 740), {"text": 150}), ((320, 568), {"text": 130, "spacing": "relaxed"}),
                                           ((375, 667), {"text": 150, "spacing": "relaxed"}), ((667, 375), {"text": 150}), ((320, 568), {"text": 130})):
                ctx = new_context(width, height, lang=lang, prefs=prefs)
                try:
                    for path in self.pages():
                        page = opened(ctx, pre + path)
                        where = f"/{pre}{path} {width}px {prefs}"
                        tiles += page.locator(ISSUES).count()
                        if split := page.evaluate(SPLIT_WORDS, ISSUES):
                            problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                        out = page.evaluate("""(sel) => [...document.querySelectorAll(sel)].filter((t) => { const r = t.getBoundingClientRect(), w = t.querySelector(':scope > .min-w-0').getBoundingClientRect();
                            return w.left < r.left - 0.5 || w.right > r.right + 0.5; }).length""", ISSUES)
                        if out:
                            problems.append(f"{where}: {out} tile(s) whose words reach outside the tile")
                        r = page.evaluate(SIDEWAYS)
                        if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                            problems.append(f"{where}: scrolls {r['moved']}px sideways: {r['wide']}")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])
        self.assertGreater(tiles, 0, "no magazine tile looked at")

    # Each tile of the page: are its words beside its cover, how much room they have (or would have) there, and how
    # much the longest word of the tile needs (each word set alone, unwrapped, in the element that carries it — a
    # double issue's first half with its dash, where a line may end: "January–" | "February").
    # (round 54's fourth review) A word of the tile's link needs its arrow too: "See this issue" and its arrow are a
    # row that does not wrap (a.inline-flex), so beside the link's longest word stand the arrow and the gap between
    # them. The measure took the word alone: "Recaídas" 110px where the link needed 122px.
    TILE_ROOM = """(sel) => [...document.querySelectorAll(sel)].map((t) => { const cover = t.querySelector('.evp-issue-cover').getBoundingClientRect(), col = t.querySelector(':scope > .min-w-0'),
      w = col.getBoundingClientRect(), s = getComputedStyle(t), inner = t.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
      let need = 0, word = '';
      const walk = document.createTreeWalker(col, NodeFilter.SHOW_TEXT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) { const el = n.parentElement; if (!el || el.closest('.sr-only')) continue;
        const row = el.closest('a'), icons = row && getComputedStyle(row).display.includes('flex') ? [...row.children].filter((k) => k.tagName.toLowerCase() === 'svg' && k.getClientRects().length) : [];
        const arrow = icons.reduce((sum, k) => sum + k.getBoundingClientRect().width + (parseFloat(getComputedStyle(row).columnGap) || 0), 0);
        for (const m of n.textContent.matchAll(/[^\\s–—-]+[–—-]*/g)) { const probe = document.createElement('span'); probe.style.cssText = 'position:absolute;white-space:nowrap;visibility:hidden';
          probe.textContent = m[0]; el.appendChild(probe); const x = probe.getBoundingClientRect().width + arrow; probe.remove(); if (x > need) { need = x; word = m[0]; } } }
      return { beside: w.left >= cover.right - 1 && w.top < cover.bottom, room: inner - cover.width - (parseFloat(s.columnGap) || 0), need, word, inner,
               inside: w.left >= t.getBoundingClientRect().left - 0.5 && w.right <= t.getBoundingClientRect().right + 0.5 }; })"""
    # The longest labels a tile will ever carry, set into the page's two tiles — [the first tile's issue, the second
    # tile's, the first tile's theme, the second's, the "Coming soon" tail]: every month's name in both languages, the
    # double issues (La Viña's: they break at their dash), and the longest words of the magazines' themes so far
    # ("Apadrinamiento": La Viña, March–April 2027) and of the site's own texts (16 letters)
    EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    ES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
    SET_LABELS = """([sel, h1, h2, t1, t2, soon]) => { const ts = [...document.querySelectorAll(sel)];
      ts.forEach((t, i) => { const col = t.querySelector(':scope > .min-w-0'); col.querySelector('h3').textContent = i ? h2 : h1;
        let p = col.querySelector('p.text-sm.text-ink'); if (!p) { p = document.createElement('p'); p.className = 'mt-1 text-sm leading-relaxed text-ink'; col.querySelector('h3').after(p); }
        p.textContent = i ? t2 : t1; if (soon) { p.append(' — '); const b = document.createElement('span'); b.className = 'font-semibold'; b.textContent = soon; p.append(b); } });
      return ts.length; }"""

    def label_sets(self) -> list[list[str]]:
        themes = ("Newcomers", "Apadrinamiento", "hispanohablantes", "¡Miembros de mucho tiempo!")
        sets = [[f"{m} 2027", f"{self.ES[i]} de 2027", themes[i % 4], themes[(i + 1) % 4], "Próximamente" if i % 3 == 0 else ""] for i, m in enumerate(self.EN)]
        return sets + [["January–February 2027", "Septiembre–Octubre 2027", "hispanohablantes", "Apadrinamiento", "Coming soon"],
                       ["enero-febrero", "Noviembre–Diciembre 2027", "Apadrinamiento", "Newcomers", ""]]

    # (round 54's fourth review) …and the SHORTEST ones: an issue whose every label is short — La Viña's of May–June
    # 2028, "AA and the Family" / "AA y la familia", in the second tile —, so that the tile's widest piece is its LINK
    # ("See this issue" / "Ver esta edición" with its arrow). On a 320–344px phone at 150 % text such a tile kept its
    # words beside the cover, and the link broke there ("issu|e", "edici|ón"): under 30rem a link with an icon may
    # break anywhere (areas/access.css), so it weighed nothing in the tile's smallest width. The rule right after
    # that one makes the tile's link count as words again; without it the check below fails on these two sets.
    SHORT = (["May 2028", "May–June 2028", "Newcomers", "AA and the Family", ""],
             ["Mayo de 2028", "Mayo–Junio 2028", "Nuevos", "AA y la familia", ""])

    def test_the_longest_labels_stay_whole(self):
        """(round 54's third review) What a tile carries changes with the month: its magazine's name ("GRAPEVINE" in the
        eyebrow's capitals, "La Viña"), its issue — every month's name, in English and in Spanish; a double issue —,
        its theme. With the longest of them set into the page's tiles — "Septiembre", "September", "Noviembre",
        "Diciembre", "enero-febrero", "Newcomers", the themes' longest word so far ("Apadrinamiento") and a word of
        16 letters — no word stands on two lines at 130 % and 150 % text and with relaxed spacing, on 320–430px
        phones, a phone held sideways and a tablet; nothing leaves its tile, nothing scrolls sideways."""
        path = self.pages()[0]
        problems, seen = [], 0
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for prefs in ({"text": 130}, {"text": 150}, {"spacing": "relaxed"}, {"text": 115, "spacing": "relaxed"}, {"text": 130, "spacing": "relaxed"},
                          {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 568, lang=lang, prefs=prefs)
                try:
                    page = opened(ctx, pre + path)
                    for width, height in ((320, 568), (344, 882), (360, 740), (390, 844), (430, 932), (667, 375), (768, 1024)):
                        page.set_viewport_size({"width": width, "height": height})
                        for labels in self.label_sets():
                            self.assertGreater(page.evaluate(self.SET_LABELS, [ISSUES, *labels]), 0)
                            page.evaluate(FRAMES)
                            seen += 1
                            where = f"/{pre}{path} {width}px {prefs} {labels[:2]}"
                            if split := page.evaluate(SPLIT_WORDS, ISSUES):
                                problems.append(f"{where}: words broken in two: {sorted(set(split))}")
                            if any(not t["inside"] for t in page.evaluate(self.TILE_ROOM, ISSUES)):
                                problems.append(f"{where}: a tile's words reach outside the tile")
                            r = page.evaluate(SIDEWAYS)
                            if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                                problems.append(f"{where}: scrolls {r['moved']}px sideways")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems[:12], [], f"{len(problems)} problems")
        self.assertGreater(seen, 0)

    def test_the_words_go_under_the_cover_only_where_a_word_would_break(self):
        """(round 54's third review) The rule of the second review sent a tile's words under its cover whenever they
        had less than 9em beside it — also where every word had room: half of the tiles where nothing had been broken
        stood with a blank half beside the cover, the block up to 285px longer on a 390–430px phone at 130 % or 150 %
        text. The measure is the tile's OWN longest word: with the page's real labels and with the longest ones, at
        every size, a tile's words are beside its cover exactly where that word fits the room there, and under it
        where it does not (a tie of a pixel or two either way is left alone).
        (round 54's fourth review) "The page's real labels … at every size" was true of the first size only: the
        longest labels set into the tiles at one size were still there at the next, and the pass meant for the real
        ones read them again. Each tile's own words are kept when the page opens and put back before that pass. And
        a word of the tile's link counts with its arrow (TILE_ROOM): with the link read as its words alone, a tile
        whose other words are all short stood "under the cover" where the measure said its longest word had room —
        and a link that broke beside the cover ("issu|e", "edici|ón": the labels of May–June 2028) passed. Those
        short labels are set into the tiles too (SHORT), and in every pass no word of a tile stands on two lines."""
        path = self.pages()[0]
        problems, seen = [], {"beside": 0, "under": 0}
        # (a tile's own words, as the page wrote them — and back into the tile)
        keep = "(sel) => [...document.querySelectorAll(sel)].map((t) => t.querySelector(':scope > .min-w-0').innerHTML)"
        restore = "([sel, own]) => document.querySelectorAll(sel).forEach((t, i) => { t.querySelector(':scope > .min-w-0').innerHTML = own[i]; })"
        for lang in ("en", "es"):
            pre = "es/" if lang == "es" else ""
            for prefs in ({"text": 130}, {"text": 150}, {"text": 115, "spacing": "relaxed"}, {"text": 150, "spacing": "relaxed"}):
                ctx = new_context(320, 568, lang=lang, prefs=prefs)
                try:
                    page = opened(ctx, pre + path)
                    own = page.evaluate(keep, ISSUES)
                    self.assertTrue(own and all(own), f"/{pre}{path}: its tiles' words")
                    for width, height in ((320, 568), (360, 740), (390, 844), (430, 932), (667, 375), (768, 1024)):
                        page.set_viewport_size({"width": width, "height": height})
                        for labels in (None, *self.label_sets()[8:11], *self.SHORT):
                            if labels:
                                page.evaluate(self.SET_LABELS, [ISSUES, *labels])
                            else:
                                page.evaluate(restore, [ISSUES, own])
                            page.evaluate(FRAMES)
                            if split := page.evaluate(SPLIT_WORDS, ISSUES):
                                problems.append(f"/{pre}{path} {width}px {prefs} {labels[:2] if labels else 'its own labels'}: words broken in two: {sorted(set(split))}")
                            for t in page.evaluate(self.TILE_ROOM, ISSUES):
                                if abs(t["need"] - t["room"]) < 2:
                                    continue
                                seen["beside" if t["beside"] else "under"] += 1
                                if t["beside"] != (t["need"] < t["room"]):
                                    problems.append(f"/{pre}{path} {width}px {prefs}: the words are {'beside' if t['beside'] else 'under'} the cover, where "
                                                    f"\"{t['word']}\" needs {t['need']:.0f}px and has {t['room']:.0f}px beside it")
                    page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems[:12], [], f"{len(problems)} problems")
        self.assertTrue(seen["beside"] and seen["under"], f"both looked at: {seen}")

    def test_at_100_percent_the_cover_stays_beside_the_words(self):
        """With room nothing changed: at the default text size and spacing a tile's cover stands beside its words, on
        a 320px phone as on a desktop."""
        path = self.pages()[0]
        for width in (320, 390, 1280):
            with self.subTest(width=width):
                ctx = new_context(width, 800)
                try:
                    page = opened(ctx, path)
                    beside = page.evaluate("""(sel) => [...document.querySelectorAll(sel)].map((t) => { const c = t.querySelector('.evp-issue-cover').getBoundingClientRect(),
                        w = t.querySelector(':scope > .min-w-0').getBoundingClientRect(); return w.left >= c.right - 1 && w.top < c.bottom; })""", ISSUES)
                    self.assertTrue(beside and all(beside), f"each cover beside its words: {beside}")
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------- the keyboard, no script
MENU = ".evp-hero-actions details.cm-menu"
MENU_OPEN = "(m) => document.querySelector(m).open"
MENU_SHUT = "(m) => !document.querySelector(m).open"
# (round 54's second review) The "Add to calendar" menus of the pages that load committee.js — an event's and a series'
# hero, the committee meeting's dates page (its hero, a date's own menu), /events/' cards, /meetings/ —: the first one
# DRAWN among a selector's (its button has a box) gets the mark the checks below press it by. → how many items it has.
TEST_MENU = "details.cm-menu[data-test-menu]"
MARK_MENU = """(sel) => { const d = [...document.querySelectorAll(sel)].find((m) => { const s = m.querySelector(':scope > summary'); return !!s && s.getClientRects().length > 0; });
  if (!d) return 0; d.setAttribute('data-test-menu', ''); return d.querySelectorAll('.cm-menu-panel :is(a, button)').length; }"""
# WebKit's press, acted out in Chrome (the Code check has no WebKit). Safari on a Mac and every browser on an iPhone or
# iPad give a pressed link or button NO focus: on mousedown the focus goes to the nearest ancestor that can take it — on
# these pages the layout's <main id="main" tabindex="-1">, the skip link's target. This does the same to a calendar
# menu's items, ahead of the page's own scripts, and counts the presses it acted out (window.__asWebKit).
AS_WEBKIT = """document.addEventListener('mousedown', (e) => {
  if (e.target.closest && e.target.closest('.cm-menu-panel :is(a, button)')) {
    e.preventDefault(); document.getElementById('main').focus(); window.__asWebKit = (window.__asWebKit || 0) + 1; }
}, true);"""


class Keyboard(unittest.TestCase):
    def menus(self) -> dict[str, tuple[str, str]]:
        """The calendar menus of the site, one of each place: {what: (its page, a selector of its menus)} — an event's
        hero (one still to come), a series' hero, the committee meeting's dates page (its hero, and a date's own
        menu), /events/ and /meetings/."""
        found = scan()
        committee = first(found, path="events/series/committee-meeting/")
        out = {"an event's hero": (first(found, past=False, series=False), MENU),
               "a series' hero": (next((x["path"] for x in found if x["series"] and "committee-meeting" not in x["path"]), ""), MENU),
               "the committee meeting's hero": (committee, MENU),
               "a date of the committee meeting": (committee, "#evp-all-dates details.cm-menu"),
               "the events list": ("events/", "main details.cm-menu"),
               "the meetings page": ("meetings/", "main details.cm-menu")}
        return {what: v for what, v in out.items() if v[0]}

    def test_the_calendar_menu_stays_open_when_the_focus_goes_to_what_holds_it(self):
        """(round 54's second review) The focus handed to something that CONTAINS the menu is no leaving. WebKit —
        Safari on a Mac, every browser on an iPhone or iPad — gives a pressed link or button no focus: the nearest
        ancestor that can take it gets it, <main id="main" tabindex="-1">. The rule "the menu closes when the focus
        leaves it" took that for leaving and shut the menu before the press reached its item: no item of any "Add to
        calendar" menu worked there (186 pages). Here, in Chrome: the menu open, the focus put on <main> — the menu
        is STILL open; a press on the menu's own note (it sends the focus to <main> in every engine) leaves it open
        too; and the focus going from the menu to another control of the page still closes it."""
        menus = self.menus()
        if "an event's hero" not in menus:
            self.skipTest("no event page still to come in this build")
        ctx = new_context(1280, 800)
        try:
            for what, (path, sel) in menus.items():
                with self.subTest(menu=what, path=path):
                    page = opened(ctx, path)
                    self.assertGreaterEqual(page.evaluate(MARK_MENU, sel), 2, f"a calendar menu drawn on /{path} ({sel})")
                    summary = page.locator(TEST_MENU + " > summary")
                    summary.scroll_into_view_if_needed()
                    summary.click()
                    page.wait_for_function(MENU_OPEN, arg=TEST_MENU, timeout=5000)
                    self.assertTrue(page.evaluate("() => { const m = document.getElementById('main'); m.focus(); return document.activeElement === m && m.getAttribute('tabindex') === '-1'; }"),
                                    "<main id=\"main\" tabindex=\"-1\"> takes the focus (it is the skip link's target)")
                    page.evaluate(FRAMES)
                    self.assertTrue(page.evaluate(MENU_OPEN, TEST_MENU), "the focus on <main>, which holds the menu: the menu is still open")
                    note = page.locator(TEST_MENU + " .cm-menu-note")
                    if note.count() and note.first.is_visible():
                        note.first.click()
                        page.evaluate(FRAMES)
                        self.assertTrue(page.evaluate(MENU_OPEN, TEST_MENU), "a press on the menu's own note leaves it open")
                    # …and leaving it for another control still closes it (the focus back in the menu first)
                    summary.focus()
                    self.assertTrue(page.evaluate(MENU_OPEN, TEST_MENU))
                    page.evaluate("() => document.querySelector('footer a[href]').focus()")
                    page.wait_for_function(MENU_SHUT, arg=TEST_MENU, timeout=5000)
                    page.close()
        finally:
            ctx.close()

    def test_a_press_the_way_webkit_presses_reaches_the_menus_item(self):
        """(round 54's second review) The press itself, acted out the way WebKit does it (AS_WEBKIT: on mousedown on an
        item of the menu the focus goes to <main>, never to the item): a tap on "Google Calendar" opens its new tab
        and a tap on "Apple / Outlook (.ics file)" makes its file — on an event's hero, on a date of the committee
        meeting and on a card of /events/, by a finger on a phone and by the mouse on a desktop. As the menu was
        built in round 54's first review both did nothing at all (the menu shut on mousedown, the press landed on
        what was under its panel)."""
        from playwright.sync_api import TimeoutError as NothingHappened
        menus = {what: v for what, v in self.menus().items() if what in ("an event's hero", "a date of the committee meeting", "the events list")}
        if "an event's hero" not in menus:
            self.skipTest("no event page still to come in this build")
        for touch in (True, False):
            ctx = touch_phone() if touch else new_context(1280, 800)
            press = (lambda control: control.tap()) if touch else (lambda control: control.click())
            try:
                ctx.add_init_script(AS_WEBKIT)
                stand_ins(ctx)
                for what, (path, sel) in menus.items():
                    with self.subTest(menu=what, path=path, press="a tap" if touch else "the mouse"):
                        page = opened(ctx, path)
                        self.assertGreaterEqual(page.evaluate(MARK_MENU, sel), 2, f"a calendar menu drawn on /{path} ({sel})")
                        summary = page.locator(TEST_MENU + " > summary")
                        summary.scroll_into_view_if_needed()
                        press(summary)
                        page.wait_for_function(MENU_OPEN, arg=TEST_MENU, timeout=5000)
                        # a link of the menu: its new tab (the address as the opened menu has it — committee.js fillMenu)
                        link = page.locator(TEST_MENU + ' .cm-menu-panel a[target="_blank"]').first
                        want = link.get_attribute("href")
                        self.assertRegex(want, r"^https://calendar\.google\.com/")
                        try:
                            with ctx.expect_page(timeout=10_000) as tab:
                                press(link)
                        except NothingHappened:
                            self.fail("the press on \"Google Calendar\" did nothing — no new tab: the menu shut before the press reached its item")
                        self.assertEqual(tab.value.url.split("?")[0], want.split("?")[0], "the new tab is the calendar's")
                        tab.value.close()
                        self.assertEqual(page.evaluate("() => window.__asWebKit"), 1, "the press was acted out the way WebKit presses")
                        self.assertTrue(page.evaluate("() => document.activeElement === document.getElementById('main')"),
                                        "the focus went to <main>, not to the item")
                        # its .ics file (the menu closed after the choice: opened again)
                        page.wait_for_function(MENU_SHUT, arg=TEST_MENU, timeout=5000)
                        press(summary)
                        page.wait_for_function(MENU_OPEN, arg=TEST_MENU, timeout=5000)
                        try:
                            with page.expect_download(timeout=10_000) as dl:
                                press(page.locator(TEST_MENU + " .cm-menu-panel :is(button, a[download])").first)
                        except NothingHappened:
                            self.fail("the press on the .ics item did nothing — no file: the menu shut before the press reached its item")
                        self.assertTrue(dl.value.suggested_filename.lower().endswith(".ics"), dl.value.suggested_filename)
                        self.assertEqual(page.evaluate("() => window.__asWebKit"), 2)
                        page.close()
            finally:
                ctx.close()

    def test_an_item_of_the_heros_menu_shows_its_focus_ring(self):
        """(round 54's second review) The hero's focus ring is white — the hero is dark —, and it was white on the WHITE
        panel of the hero's own "Add to calendar" menu too: 1.0:1, no ring at all for who uses the keyboard, with the
        site's high contrast as well (on the committee meeting's page since round 54, which put the menu in its
        hero). The panel's choices keep the site's own ring, as the dark cards' menus do: 3:1 at least against the
        panel (WCAG 1.4.11) — in the light theme, in the dark one and with high contrast, on an event's hero, a
        series' and the committee meeting's."""
        menus = {what: v for what, v in self.menus().items() if what.endswith("hero")}
        if "an event's hero" not in menus:
            self.skipTest("no event page still to come in this build")
        rgb = lambda c: tuple(float(x) for x in re.findall(r"[\d.]+", c)[:3])  # noqa: E731
        items = 0
        for theme, prefs in (("light", None), ("dark", None), ("light", {"contrast": "high"})):
            ctx = new_context(1280, 800, theme=theme, prefs=prefs)
            try:
                for what, (path, _) in menus.items():
                    page = opened(ctx, path)
                    summary = page.locator(MENU + " > summary")
                    summary.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_function(MENU_OPEN, arg=MENU, timeout=5000)
                    inside = page.evaluate("(m) => [...document.querySelectorAll(m + ' .cm-menu-panel :is(a, button)')].filter((e) => e.getClientRects().length).length", MENU)
                    self.assertGreaterEqual(inside, 2)
                    for _ in range(inside):
                        page.keyboard.press("Tab")
                        r = page.evaluate("""() => { const a = document.activeElement, p = a.closest('.cm-menu-panel'); if (!p) return null; const s = getComputedStyle(a);
                            return { text: a.textContent.trim().slice(0, 24), seen: a.matches(':focus-visible'), style: s.outlineStyle, width: parseFloat(s.outlineWidth),
                                     ring: s.outlineColor, panel: getComputedStyle(p).backgroundColor }; }""")
                        with self.subTest(theme=theme, prefs=prefs, menu=what, item=r and r["text"]):
                            self.assertIsNotNone(r, "Tab stays inside the open menu")
                            self.assertTrue(r["seen"] and r["style"] == "solid" and r["width"] >= 3, f"a ring is drawn: {r}")
                            self.assertGreaterEqual(contrast(rgb(r["ring"]), rgb(r["panel"])), 3, f"…that stands out on the panel: {r}")
                        items += 1
                    page.close()
            finally:
                ctx.close()
        self.assertGreater(items, 0)

    def test_the_calendar_menu_closes_when_the_focus_leaves_it(self):
        """(round 54's review) Tab past the menu's last item: the menu closes. Left open, its panel covered the next
        stops on a phone — "Subscribe to every date", the breadcrumb — and the focus went on behind it (WCAG 2.4.11).
        A Tab inside it keeps it open; Escape still closes it and gives the focus back to its button."""
        found = scan()
        pages = [p for p in (next((x["path"] for x in found if x["series"]), ""), first(found, past=False, series=False)) if p]
        if not pages:
            self.skipTest("no event page still to come in this build")
        for path in pages:
            with self.subTest(path=path):
                ctx = new_context(390, 844)
                try:
                    page = opened(ctx, path)
                    summary = page.locator(MENU + " > summary")
                    summary.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_function(MENU_OPEN, arg=MENU, timeout=5000)
                    inside = page.evaluate("(m) => [...document.querySelectorAll(m + ' .cm-menu-panel :is(a, button)')].filter((e) => e.getClientRects().length).length", MENU)
                    self.assertGreaterEqual(inside, 2)
                    for _ in range(inside):
                        page.keyboard.press("Tab")
                        self.assertTrue(page.evaluate("(m) => document.querySelector(m).open && document.querySelector(m).contains(document.activeElement)", MENU),
                                        "inside the menu it stays open")
                    page.keyboard.press("Tab")
                    page.wait_for_function(MENU_SHUT, arg=MENU, timeout=5000)
                    hidden = page.evaluate("""() => { const a = document.activeElement, r = a.getBoundingClientRect(); const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                        return { where: (a.textContent || '').trim().slice(0, 30), covered: !(hit && (hit === a || a.contains(hit) || hit.contains(a))) }; }""")
                    self.assertFalse(hidden["covered"], f"the next stop is in sight: {hidden}")
                    # Escape: closed, the focus back on its button
                    summary.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_function(MENU_OPEN, arg=MENU, timeout=5000)
                    page.keyboard.press("Tab")
                    page.keyboard.press("Escape")
                    page.wait_for_function(MENU_SHUT, arg=MENU, timeout=5000)
                    self.assertTrue(page.evaluate("(m) => document.activeElement === document.querySelector(m + ' > summary')", MENU))
                finally:
                    ctx.close()


    def test_a_focus_ring_hugs_its_link(self):
        """(round 54's review) The keyboard's ring on a row's title in "Useful links" and on a link of the Details
        (Organized by, Questions, Part of) is drawn round the link's words — never through the line under it: the
        link's 44px target is a box of its own (::after), not padding taken back by a margin (the title's box reached
        7px into its row's description, the "Part of" link's 8px into the series' rule, and the 3px ring struck them
        out). A tap in that room, 9px above or under the words, still opens the link."""
        found = scan()
        date = next((x["path"] for x in found if x["date"] and not x["past"] and x["rows"]), "")
        rows = date or next((x["path"] for x in found if x["rows"]), "")
        if not rows:
            self.skipTest("no event page with useful links in this build")
        # (a row inside the closed fold has its boxes all the same: checkVisibility says it is not drawn)
        look = """(sel) => [...document.querySelectorAll(sel)].filter((a) => a.getClientRects().length && a.checkVisibility()).map((a) => {
          a.scrollIntoView({ block: 'center' });
          const r = a.getBoundingClientRect(), rg = document.createRange(); rg.selectNodeContents(a);
          const words = rg.getBoundingClientRect();
          // the next line of words after the link, in its row (a row's description, the series' rule under "Part of")
          const host = a.closest('.evp-row-main, dd'); let under = null;
          for (const e of host.querySelectorAll('p, .evp-fact-line, .evp-res-links, a.evp-map')) {
            const b = e.getBoundingClientRect(); if (e !== a && !a.contains(e) && b.height && b.top >= words.bottom - 2) { under = b.top; break; } }
          const x = Math.min(r.right - 4, r.left + 12);
          const hit = (y) => { const e = document.elementFromPoint(x, y); return !!e && (e === a || a.contains(e)); };
          const s = getComputedStyle(a, '::after');
          return { text: a.textContent.trim().slice(0, 30), box: [r.top, r.bottom], words: [words.top, words.bottom], under,
                   above9: hit(words.top - 9), below9: hit(words.bottom + 9),
                   target: r.height + (s.content === 'none' ? 0 : -(parseFloat(s.top) || 0) - (parseFloat(s.bottom) || 0)) }; })"""
        seen = {"rows": 0, "facts": 0, "under": 0}
        for width, sel, kind in ((1280, ".evp-rows .evp-res-link", "rows"), (390, ".evp-rows .evp-res-link", "rows"),
                                 (390, ".evp-facts dd > a.tap-link", "facts")):
            ctx = new_context(width, 844)
            try:
                page = opened(ctx, rows)
                for d in page.evaluate(look, sel):
                    seen[kind] += 1
                    with self.subTest(width=width, link=d["text"]):
                        # the link's box is its words' line (the ring is drawn round the box): the line's own leading
                        # beyond the letters, 1–3px — it was 8–11px, the target's padding
                        self.assertLessEqual(d["words"][0] - d["box"][0], 4.5, d)
                        self.assertLessEqual(d["box"][1] - d["words"][1], 4.5, d)
                        if d["under"] is not None:
                            seen["under"] += 1
                            self.assertLessEqual(d["box"][1], d["under"] + 1, f"its box ends above the line under it: {d}")
                        self.assertTrue(d["above9"] and d["below9"], f"a tap 9px above and under its words opens it: {d}")
                        if kind == "facts":
                            self.assertGreaterEqual(d["target"], 43.5, f"a finger's target: {d}")
            finally:
                ctx.close()
        self.assertGreater(seen["rows"], 0, "no row's title looked at")
        self.assertGreater(seen["facts"], 0, "no link of the Details looked at")
        self.assertGreater(seen["under"], 0, "no link with a line under it looked at")


class NoScript(unittest.TestCase):
    def no_script(self, width: int, lang: str = "en", height: int = 800):
        return S["browser"].new_context(viewport={"width": width, "height": height}, reduced_motion="reduce", service_workers="block",
                                        timezone_id="America/Chicago", locale="es-US" if lang == "es" else "en-US", java_script_enabled=False)

    def test_the_calendar_menu_stays_on_the_screen(self):
        """Without JavaScript nothing moves an opened menu's panel: on a phone it opens in the page's flow, under its
        button, as wide as the row — beside "Join on Zoom" it hung 24px past the right edge of a 360–414px phone and
        the page scrolled sideways."""
        found = scan()
        pages = [p for p in (first(found, online=True, past=False, series=False, date=False), first(found, date=True, past=False, online=True),
                             first(found, past=False, series=False, online=False)) if p]
        if not pages:
            self.skipTest("no event page still to come in this build")
        problems = []
        for lang in ("en", "es"):
            for width in (320, 360, 390, 414):
                ctx = self.no_script(width, lang)
                try:
                    for path in pages:
                        page = ctx.new_page()
                        page.goto(S["server"].address(("es/" if lang == "es" else "") + path), wait_until="load", timeout=60_000)
                        where = f"/{'es/' if lang == 'es' else ''}{path} {width}px"
                        page.locator(MENU + " > summary").click()
                        box = page.locator(MENU + " .cm-menu-panel").bounding_box()
                        if not box or box["x"] < -0.5 or box["x"] + box["width"] > width + 0.5:
                            problems.append(f"{where}: the panel reaches from {box and round(box['x'])} to {box and round(box['x'] + box['width'])}px")
                        wide = page.evaluate("document.documentElement.scrollWidth")
                        if wide > width:
                            problems.append(f"{where}: the page is {wide}px wide")
                        links = page.locator(MENU + " .cm-menu-panel a").count()
                        if links < 2:
                            problems.append(f"{where}: {links} calendar links without JavaScript (Google, Outlook)")
                        page.close()
                finally:
                    ctx.close()
        self.assertEqual(problems, [])

    def test_a_flyer_takes_its_own_shape(self):
        """Nothing marks the picture as loaded without JavaScript: its box takes the picture's shape all the same —
        never a tall 3:4 box with a landscape flyer as a strip in its middle."""
        path = first(scan(), flyer=True)
        if not path:
            self.skipTest("no event page with its flyer large in this build")
        for width in (390, 1280):
            for shape, size in (("landscape", (1000, 484)), ("portrait", (750, 1000))):
                with self.subTest(width=width, shape=shape):
                    ctx = self.no_script(width, height=900)
                    try:
                        stand_ins(ctx, picture=png(*size))
                        page = ctx.new_page()
                        page.goto(S["server"].address(path), wait_until="load", timeout=60_000)
                        box = page.locator(".evp-flyer-big-pic")
                        box.scroll_into_view_if_needed()
                        page.wait_for_function("() => { const i = document.querySelector('.evp-flyer-big-pic img'); return i.complete && i.naturalWidth > 0; }", timeout=15_000)
                        b, i = box.bounding_box(), page.locator(".evp-flyer-big-pic img").bounding_box()
                        self.assertAlmostEqual(i["width"] / i["height"], size[0] / size[1], delta=0.03, msg=f"the picture in its own shape: {i}")
                        self.assertLessEqual(b["height"], i["height"] + 4, f"its box no taller than the picture: {b} / {i}")
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                    finally:
                        ctx.close()


# ------------------------------------------------------------------------------------------------- a cancelled event
GONE = "zz-r54-cancelled-workshop"
NEXT = ("zz-r54-next-workshop", "zz-r54-later-workshop")


def made_up(slug: str, days: int, title: str, title_es: str, cancelled: bool = False) -> dict:
    """An events.json item of the check's own, as the sync writes a content/events file: a La Viña writing workshop at
    a street address `days` ahead — cancelled, with the organizers' note, or still on."""
    day = (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=21, minute=0, second=0, microsecond=0)
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    words = {"en": "A test workshop on writing your story for La Viña.", "es": "Un taller de prueba para escribir tu historia para La Viña."}
    gone = {"cancelled": True, "cancelled_note": {"en": "The hall is closed that day.", "es": "El salón estará cerrado ese día."}} if cancelled else {}
    return {"id": f"ev:manual:{slug}", "source": "committee", "kind": "event", "category": "manual", "url": f"/events/#{slug}",
            "title": title, "summary": words["en"], "lang": "en", "date": iso(day), "status": "ok", "tags": ["workshop", "la-vina"],
            "machine": [], "is_new": False,
            "i18n": {"title": {"en": title, "es": title_es}, "summary": words, "body_md": words},
            "extra": {"start": iso(day), "end": iso(day + timedelta(hours=2)), "all_day": False,
                      "location": "ZZ Test Hall, 100 Main St., Dallas, TX 75201", "city": "Dallas", "state": "TX", "online_url": None,
                      "slug": slug, "body_md": words["en"], "file": f"content/events/{slug}.md", **gone,
                      "own_i18n": {"title": {"es": title_es}, "summary": {"es": words["es"]}, "body_md": {"es": words["es"]}}}}


# the notice: what it must not offer, its small cards (how far each one's words start from its date tile's top, whether
# the tile says a day of the week), the way back
NOTICE = """() => { const q = (s) => [...document.querySelectorAll(s)];
  const cards = q('main a.evp-mini').map((c) => { const t = c.querySelector('.cm-date-tile').getBoundingClientRect(), w = c.querySelector('.cm-date-tile + span').getBoundingClientRect();
    return { level: Math.abs(t.top - w.top), beside: w.left >= t.right - 1, weekday: !!c.querySelector('.cm-tile-wd'), href: c.getAttribute('href') }; });
  const back = q('main a.evp-back').map((a) => ({ href: a.getAttribute('href'), height: a.getBoundingClientRect().height }));
  return { notices: q('main [data-ev-cancelled]').length, h1: q('h1').length,
           invites: q('main :is(details.cm-menu, a.evp-join, a[data-ev-ask], a.evp-flyer-big, a[data-cm-preview], .evp-facts-card)').length,
           cards, back, text: document.querySelector('main [data-ev-cancelled]').innerText }; }"""


class Notice(unittest.TestCase):
    _pages: dict = {}

    def pages(self) -> dict:
        """The notice's pages, English and Spanish, built once from site data of the check's own: three workshops, the
        first one cancelled (build_pages `site_data`: the events' pages are planned from the data files)."""
        cls = type(self)
        if not cls._pages:
            data = S["tmp"] / "r54-site-data"
            data.mkdir(exist_ok=True)
            (data / "events.json").write_text(json.dumps({
                "items": [made_up(NEXT[0], 37, "ZZ Writing Workshop — Plano", "Taller de Escritura ZZ — Plano"),
                          made_up(NEXT[1], 44, "ZZ Writing Workshop — Tyler", "Taller de Escritura ZZ — Tyler")],
                "cancelled": [made_up(GONE, 30, "ZZ Writing Workshop — Dallas", "Taller de Escritura ZZ — Dallas", cancelled=True)]}),
                encoding="utf-8")
            cls._pages = build_pages(self, "event-share", [f"/events/{GONE}/", f"/es/events/{GONE}/"], folder="r54-cancelled", site_data=data)
        return cls._pages

    @classmethod
    def tearDownClass(cls):
        cls._pages = {}             # (the files went with the module's temporary folder)

    def test_a_cancelled_events_notice_on_a_phone(self):
        with serving(self.pages()):
            for lang in ("en", "es"):
                path = ("es/" if lang == "es" else "") + f"events/{GONE}/"
                for width, prefs in ((390, None), (320, None), (320, {"text": 150, "spacing": "relaxed"})):
                    with self.subTest(lang=lang, width=width, prefs=prefs):
                        ctx = new_context(width, 800, lang=lang, prefs=prefs)
                        try:
                            errors: list[str] = []
                            page = opened(ctx, path, errors)
                            n = page.evaluate(NOTICE)
                            self.assertEqual((n["notices"], n["h1"]), (1, 1), n)
                            self.assertIn("El salón estará cerrado" if lang == "es" else "The hall is closed", n["text"], "the organizers' own note")
                            self.assertEqual(n["invites"], 0, "nothing invites anyone to come")
                            r = page.evaluate(SIDEWAYS)
                            self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"scrolls sideways: {r}")
                            self.assertEqual(page.evaluate(BUTTONS), [], "every button at least 44 px tall")
                            # (round 54's second review) its own sentence — "This event has been cancelled. It will not
                            # take place." beside its icon — keeps whole words at 150 % with relaxed spacing on a 320px
                            # phone ("cancelle|d.", "realizar|á."): the day's build has a notice only while a cancelled
                            # event's day is ahead, so the round-38 check of it is skipped on an ordinary day — here it
                            # runs on every day
                            if prefs:
                                self.assertEqual(page.evaluate(SPLIT_WORDS, "[data-ev-cancelled] > p"), [], "the notice's sentence in whole words")
                            h = page.evaluate(HERO_FOOT)
                            self.assertTrue(h and h["compact"] and h["under"] <= COMPACT, f"the compact hero: {h}")
                            # "Coming up instead": the two workshops still to come, each a small card to its own page
                            self.assertEqual([c["href"].rstrip("/").rsplit("/", 1)[1] for c in n["cards"]], list(NEXT), n["cards"])
                            self.assertEqual({c["weekday"] for c in n["cards"]}, {lang != "es"}, "a day of the week in an English tile only")
                            if not prefs:
                                # (with room the words stand beside the date tile and start level with it; at larger
                                # text they go under it — main.css's text-column rule)
                                for c in n["cards"]:
                                    self.assertTrue(c["beside"] and c["level"] <= 2, f"the tile and the words start level: {c}")
                            self.assertEqual(len(n["back"]), 1, "one way back under the notice")
                            self.assertGreaterEqual(n["back"][0]["height"], 43.5, n["back"])
                            self.assertRegex(n["back"][0]["href"], r"/events/$")
                            self.assertEqual(errors, [])
                        finally:
                            ctx.close()


# ------------------------------------------------------------------------------------------------- a passcode
PC_HYBRID, PC_ONLINE = "zz-r54-passcode-orientation", "zz-r54-passcode-online"
PC_CODE = "W4m@*_8.-W"          # ten characters — Zoom's longest —, wide ones, every mark Zoom allows
PC_ID = "987 654 3210"
PC_TEXT = {"en": ("ZZ's Central Orientation for new servants. Come in person to the ZZ Test Hall in Dallas or join on Zoom, "
                  "which opens at 12:45 PM for fellowship.\n\n"
                  f"Meeting ID {PC_ID}, passcode {PC_CODE}.\n\n"
                  "Bilingual, with Spanish interpretation. All members are welcome."),
           "es": ("La Orientación Central de ZZ para servidores nuevos. Ven en persona al ZZ Test Hall de Dallas o únete por "
                  "Zoom, que abre a las 12:45 p. m. para el compañerismo.\n\n"
                  f"ID de reunión {PC_ID}, código de acceso {PC_CODE}.\n\n"
                  "Bilingüe, con interpretación al español. Todos los miembros son bienvenidos.")}


def passcode_event(slug: str, days: int, title: str, title_es: str, at_a_place: bool) -> dict:
    """An events.json item of the check's own, as the sync writes a content/events file held on Zoom whose header gives
    the link, the meeting ID and — `passcode: "…"` — the passcode: at a place too (the Area's orientations), or online
    only; its text says how to join in a paragraph of its own, in both languages."""
    day = (datetime.now(timezone.utc) + timedelta(days=days)).replace(hour=19, minute=0, second=0, microsecond=0)
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    teaser = {k: " ".join(v.split()) for k, v in PC_TEXT.items()}
    where = {"location": "ZZ Test Hall, 100 Main St., Dallas, TX 75201", "city": "Dallas", "state": "TX"} if at_a_place \
        else {"location": None, "city": None, "state": None}
    return {"id": f"ev:manual:{slug}", "source": "committee", "kind": "event", "category": "manual", "url": f"/events/#{slug}",
            "title": title, "summary": teaser["en"], "lang": "en", "date": iso(day), "status": "ok",
            "tags": ["neta65", "gsr-dcm-orientation"] if at_a_place else [], "machine": [], "is_new": False,
            "i18n": {"title": {"en": title, "es": title_es}, "summary": teaser, "body_md": PC_TEXT},
            "extra": {"start": iso(day), "end": iso(day + timedelta(hours=4, minutes=30)), "all_day": False, **where,
                      "online_url": "https://us02web.zoom.us/j/9876543210?pwd=zzz", "platform": "Zoom", "meeting_id": PC_ID,
                      "passcode": PC_CODE, "slug": slug, "body_md": PC_TEXT["en"], "file": f"content/events/{slug}.md",
                      "own_i18n": {"title": {"es": title_es}, "summary": {"es": teaser["es"]}, "body_md": {"es": PC_TEXT["es"]}}}}


# the Details' "Join online" row with its lines — the link, the meeting ID, the passcode: where each line's value is,
# on how many lines it stands — and the card it is in; the "About" card's words
JOIN_BLOCK = """() => { const row = document.querySelector('.evp-facts .evp-fact-join'); if (!row) return null;
  const card = row.closest('.evp-facts-card').getBoundingClientRect(), a = row.querySelector('a.evp-join').getBoundingClientRect();
  const codes = [...row.querySelectorAll('.evp-fact-code')].map((c) => { const v = c.querySelector(':scope > span'), r = c.getBoundingClientRect(), b = v.getBoundingClientRect();
    return { label: c.firstChild.textContent.trim(), value: v.textContent, top: r.top, bottom: r.bottom, left: b.left, right: b.right,
             height: b.height, line: parseFloat(getComputedStyle(v).lineHeight) || b.height, seen: v.checkVisibility() && b.width > 0,
             nosnippet: v.hasAttribute('data-nosnippet'), translate: v.getAttribute('translate') }; });
  const about = document.querySelector('.evp-card .evp-text');
  return { card: { left: card.left, right: card.right }, link: { bottom: a.bottom, left: a.left, right: a.right }, codes,
           vw: document.documentElement.clientWidth, about: about ? about.innerText : '', paragraphs: about ? about.querySelectorAll('p').length : 0 }; }"""


class Passcode(unittest.TestCase):
    """(round 54) An event file's `passcode:` line: one more line of the Details' "Join online" row, under the link and
    the meeting ID. On 320px and 360px phones — at 150 % text and with relaxed spacing too —, English and Spanish,
    for an event at a place and on Zoom and for one online only, with a passcode of ten wide characters: the row still
    fits — nothing scrolls sideways, each value stands whole on one line inside its card, the passcode under the meeting
    ID, both kept out of search snippets and of translation —, and "About this event" says how to join no more (the
    paragraph is gone, the others stand). Pages built for it from the real templates and site data of the check's
    own (fixture_pages.py): the day's build has such a page only once the sync has read the files' new line, and only
    while those events are to come."""
    _pages: dict = {}

    def pages(self) -> dict:
        cls = type(self)
        if not cls._pages:
            data = S["tmp"] / "r54-passcode-data"
            data.mkdir(exist_ok=True)
            (data / "events.json").write_text(json.dumps({"cancelled": [], "items": [
                passcode_event(PC_HYBRID, 30, "ZZ GSR/DCM Orientation — Central", "Orientación ZZ para RSG y MCD — Central", True),
                passcode_event(PC_ONLINE, 37, "ZZ Technology Talk", "Charla ZZ sobre tecnología", False)]}), encoding="utf-8")
            want = [f"{pre}/events/{slug}/" for slug in (PC_HYBRID, PC_ONLINE) for pre in ("", "/es")]
            cls._pages = build_pages(self, "event-share", want, folder="r54-passcode", site_data=data)
        return cls._pages

    @classmethod
    def tearDownClass(cls):
        cls._pages = {}             # (the files went with the module's temporary folder)

    def test_the_join_block_fits_a_small_phone_with_the_passcode(self):
        labels = {"en": ("Meeting ID", "Passcode"), "es": ("ID de reunión", "Código de acceso")}
        with serving(self.pages()):
            for lang in ("en", "es"):
                for slug in (PC_HYBRID, PC_ONLINE):
                    path = ("es/" if lang == "es" else "") + f"events/{slug}/"
                    for width, prefs in ((320, None), (360, None), (320, {"text": 130}), (320, {"text": 150}),
                                         (320, {"spacing": "relaxed"}), (320, {"text": 150, "spacing": "relaxed"})):
                        with self.subTest(lang=lang, page=slug, width=width, prefs=prefs):
                            ctx = new_context(width, 800, lang=lang, prefs=prefs)
                            try:
                                errors: list[str] = []
                                page = opened(ctx, path, errors)
                                r = page.evaluate(SIDEWAYS)
                                self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"scrolls sideways: {r}")
                                j = page.evaluate(JOIN_BLOCK)
                                self.assertIsNotNone(j, "the Details' Join row")
                                # the link, then the meeting ID, then the passcode — each under the one before
                                self.assertEqual([(c["label"], c["value"]) for c in j["codes"]], list(zip(labels[lang], (PC_ID, PC_CODE))))
                                self.assertGreaterEqual(j["codes"][0]["top"], j["link"]["bottom"] - 1, j)
                                self.assertGreaterEqual(j["codes"][1]["top"], j["codes"][0]["bottom"] - 1, j)
                                for c in j["codes"]:
                                    self.assertTrue(c["seen"], c)
                                    # whole, on one line, inside its card (and the screen)
                                    self.assertLess(c["height"], c["line"] * 1.6, f"its value on one line: {c}")
                                    self.assertGreaterEqual(c["left"], j["card"]["left"] - 0.5, c)
                                    self.assertLessEqual(c["right"], min(j["card"]["right"], j["vw"]) + 0.5, c)
                                    self.assertTrue(c["nosnippet"] and c["translate"] == "no", c)
                                self.assertTrue(j["link"]["left"] >= j["card"]["left"] - 0.5 and j["link"]["right"] <= j["card"]["right"] + 0.5, j)
                                self.assertEqual(page.evaluate(BUTTONS), [], "every button at least 44 px tall")
                                # "About this event": how to join is the Details' — its paragraph is gone, the others
                                # stand; the sentence without an ID, a code or a link stays
                                self.assertNotIn(PC_CODE, j["about"])
                                self.assertNotIn(PC_ID, j["about"])
                                self.assertEqual(j["paragraphs"], 2)
                                self.assertIn("12:45", j["about"])
                                self.assertIn("Bilingüe" if lang == "es" else "Bilingual", j["about"])
                                # the passcode is on the page once: that line
                                self.assertEqual(page.evaluate("(c) => document.querySelector('main').innerText.split(c).length - 1", PC_CODE), 1)
                                self.assertEqual(errors, [])
                            finally:
                                ctx.close()

    def test_on_a_phone_each_code_stands_under_its_label(self):
        """(round 54's third review) The two codes of the join row were set two ways, one right under the other, on
        the commonest phones: "Meeting ID" and its eleven digits did not fit the value's column (360–393px; in
        Spanish up to 414px) and the number went under its label, while the shorter passcode right below stayed
        beside its own. On a phone (under 30rem) EACH number stands under its label, at the row's left edge, whole
        on one line — with a passcode as short as the real ones ("411") too; from 30rem both are beside their
        labels, as before."""
        look = """() => [...document.querySelectorAll('.evp-facts .evp-fact-join .evp-fact-code')].map((c) => { const v = c.querySelector(':scope > span'), rg = document.createRange();
            rg.selectNode(c.firstChild); const l = [...rg.getClientRects()].filter((r) => r.width > 0.5)[0], b = v.getBoundingClientRect(), box = c.getBoundingClientRect();
            return { label: c.firstChild.textContent.trim(), value: v.textContent, under: b.top >= l.bottom - 1, beside: Math.abs(b.top - l.top) < 4 && b.left >= l.right - 1,
                     indent: b.left - box.left, height: b.height, line: parseFloat(getComputedStyle(v).lineHeight) || b.height }; })"""
        with serving(self.pages()):
            for lang in ("en", "es"):
                for slug in (PC_HYBRID, PC_ONLINE):
                    path = ("es/" if lang == "es" else "") + f"events/{slug}/"
                    for width, prefs, phone in ((320, None, True), (360, None, True), (390, None, True), (414, None, True), (430, None, True),
                                                (390, {"text": 130}, True), (414, {"spacing": "relaxed"}, True), (768, None, False), (1280, None, False)):
                        for short in (False, True):
                            with self.subTest(lang=lang, page=slug, width=width, prefs=prefs, short_passcode=short):
                                ctx = new_context(width, 800, lang=lang, prefs=prefs)
                                try:
                                    page = opened(ctx, path)
                                    if short:       # (the fixture's passcode is ten wide characters: the real ones are three to six)
                                        page.evaluate("() => { const all = document.querySelectorAll('.evp-fact-join .evp-fact-code > span'); all[all.length - 1].textContent = '411'; }")
                                        page.evaluate(FRAMES)
                                    codes = page.evaluate(look)
                                    self.assertEqual(len(codes), 2, codes)
                                    for c in codes:
                                        self.assertLess(c["height"], c["line"] * 1.6, f"its value on one line: {c}")
                                        if phone:
                                            self.assertTrue(c["under"] and abs(c["indent"]) < 1, f"under its label, at the row's left edge: {codes}")
                                    if not phone:
                                        self.assertTrue(all(c["beside"] for c in codes), f"from 30rem each number beside its label: {codes}")
                                    r = page.evaluate(SIDEWAYS)
                                    self.assertFalse(r["moved"] > 0 or r["scrollWidth"] > r["width"], f"scrolls sideways: {r}")
                                finally:
                                    ctx.close()


if __name__ == "__main__":
    unittest.main()
