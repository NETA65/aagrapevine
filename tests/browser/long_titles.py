"""The longest event titles, put on the page before a layout is measured (round 55).

A check that measures the titles a page shows on the day it runs is green until the week a long one comes: /events/'
"Next up" cut "Reunión de servicio de coordinadores de Grapevine de Área (en inglés)", and pushed the Spanish page
sideways at 150 % text on a small phone, but only while that meeting was one of the next three events — a few days in
January, May, August and November 2027 —, and the publishing checks would have turned red by themselves on those days.
So the checks of the strip, of the list's cards and of the small event cards measure these titles on any day:

  * the build's own: the three longest event titles of /events/ in the page's language (to come and past) and the one
    that holds the longest word;
  * SAMPLES: the titles that broke the layout, kept here after their events are over, and one made-up title whose words
    are longer than any title's had been by December 2026 (the committee can name an event anything).

The cards of the list are narrow only beside a flyer, and which events have one changes with the day: give_flyers puts
one on every card with a date tile (DATED_CARDS), so that each title is measured where a word can break (WIDEST too, for
these cards alone: 15-letter words, which the small cards have no room for at some sizes — areas/access.css).

Each kind of card holds words up to a length at every width and text size, and no more (SMALL_HOLDS, LIST_HOLDS: the
notes in areas/access.css); a longer word of a title breaks at some of them. That is a known limit of the page, not a
fault of the day a committee names an event with one: `broken` leaves those words out, so such a title never turns the
publishing checks red.

    from browser.long_titles import DATED_CARDS, LIST_CARDS, NEXT_UP, SMALL_CARDS, broken, give_flyers, put_titles
"""
from __future__ import annotations

import html
import re

from .test_site_in_browser import S

SAMPLES = {
    "en": ("XLII North Texas Zone A.A. Gathering (in Spanish) — Longview",
           "Intergroup Representatives' Correspondence Workshop (in Spanish) — Duncanville"),
    "es": ("Reunión de servicio de coordinadores de Grapevine de Área (en inglés)",
           "XLII Reunión de A.A. Zona Norte de Texas — A.A. un camino a la vida",
           "Conmemoración y taller de representantes y administradores — Duncanville"),
}
WIDEST = {"en": ("Recommendations and Responsibilities Workshop (in Spanish) — Duncanville",),
          "es": ("Conmemoraciones y recomendaciones: taller de coordinadores (en inglés)",)}

# the longest word, in letters, that each kind of card keeps whole at every size
SMALL_HOLDS, LIST_HOLDS = 13, 15

# where the titles go: the lines of "Next up" and the cards of the list on /events/ (DATED_CARDS: the ones with a date
# tile, not the series' cards), the title of each small event card
# (an event page's other events, a cancelled event's notice, Share your story's workshops — a card that is only a date
# keeps its date)
NEXT_UP = "#ev-nextup .ev-nextup-t"
LIST_CARDS = "li[data-group] .cm-event h3 a"
DATED_CARDS = "li[data-group] .cm-event:has(> .cm-date-tile):not(.ev-cancelled) h3 a"
SMALL_CARDS = "a.cm-mini-card > .min-w-0 > .font-display"

PUT = """([sel, titles, from]) => {
  const at = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length);
  at.forEach((e, i) => { e.textContent = titles[(from + i) % titles.length]; });
  return at.length; }"""

# (the tile of ui.njk flyerThumb with no picture: committee.css gives it its size and its place)
FLYERS = """(sel) => { for (const e of document.querySelectorAll(sel)) { const card = e.closest('.cm-event');
    if (card.querySelector(':scope > .cm-flyer-thumb')) continue;
    const a = document.createElement('a'); a.className = 'cm-flyer-thumb'; a.href = '#'; card.append(a); } }"""


def broken(words, holds: int) -> list[str]:
    """Of the words a check found broken in two, the ones this kind of card is built to keep whole."""
    return sorted({w for w in words if sum(map(str.isalpha, w)) <= holds})


def give_flyers(page):
    """A flyer beside the words of every dated card of the list (the ones that have one keep it)."""
    page.evaluate(FLYERS, DATED_CARDS)


def long_titles(lang: str) -> list[str]:
    """The titles to measure in this language: the one with the longest word, the longest ones, the samples — each once."""
    page = (S["site"] / ("es" if lang == "es" else "") / "events" / "index.html").read_text(encoding="utf-8")
    built = {" ".join(html.unescape(t).split()) for t in
             re.findall(r'<a [^>]*href="[^"]*/events/[^"#]+/"[^>]*>([^<]+)</a>', page) + re.findall(r'class="ev-nextup-t">([^<]+)<', page)}
    if not built and "data-group=" in page:
        raise AssertionError("long_titles reads the events' titles by a markup /events/ no longer writes: bring its pattern up to date")
    by_word = sorted(built, key=lambda t: max(map(len, re.findall(r"[^\s–—-]+", t)), default=0), reverse=True)
    return list(dict.fromkeys([*by_word[:1], *sorted(built, key=len, reverse=True)[:3], *SAMPLES[lang]]))


def put_titles(page, where: str, lang: str, more: tuple[str, ...] = ()):
    """Writes the long titles (and `more`) into the page's shown titles (`where`: one of the four above), as many at a
    time as it shows, until each one has been there: yields the titles just written. Nothing shown there: yields nothing."""
    titles, done = [*long_titles(lang), *more], 0
    while done < len(titles):
        n = page.evaluate(PUT, [where, titles, done])
        if not n:
            return
        yield titles[done:done + n]
        done += n
