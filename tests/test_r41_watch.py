"""Round 41 · Watch's filters (/watch/ and /es/watch/: src/pages/watch.njk, src/assets/js/media.js videoPage,
eleventy/filters/media.js). The owner, 2026-12-01: the weekly open meetings' recordings and the podcast's episodes
"can be filtered out by default, and so user can see them if they want by deselecting those filter … properly
working set of extensive filters". So the page shows the stories and ASL shares (kind "video") and the Shorts by
default; a "Show" row of four toggle chips brings the other two kinds in; Language, Year, Length, Playlist, Sort
and the search narrow the list; every count is of the videos that pass every OTHER filter; the address keeps it all.

Everything here runs in Node.js (tests/nodejs.py): the server's filters on videos of the test's own (FIXTURE: 37
videos of the four kinds, two languages, seven playlists, lengths on each side of 5 and 20 minutes, one put out on
New Year's Eve evening in Central time), media.js on a pretend page (tests/fakedom.py) fed by those filters' own page
JSON and /videos-index.json, and the page itself built in memory from that data (MEDIA_DATA_DIR). Each answer is
checked against a small model of the filters written here in Python (Model) — not against media.js's own sums.
Nothing depends on the day the tests run or on the committee's files; RealData runs the same agreement checks on
the day's videos (data/site/videos.json), whatever they are (a test of the code on that data: it stays gated).

  * ServerFilters — the "Latest video" is the newest of the kind "video" (a Short, a weekly recording or a podcast
                    episode that came out later is not; without one, the newest that is not a Short, else the
                    newest); mediaWatchDefault keeps the videos and Shorts in order; mediaWatchCounts counts the chips
                    over the whole grid and the menus over the default view, its years newest first (a year with
                    only hidden kinds too), lengths known or not, both languages or not; the playlist counts leave
                    out the featured video (they said one too many); the page JSON's plKinds (the Weekly Open and
                    Podcast playlists → their kind), counts, years, dur and byKind (each kind's own counts, and its
                    language, year and length together, j: the room the grid holds while the full list loads), and a
                    page JSON of the old four arguments
                    still made; a video's `y` (its Central year) only where it differs from its date's; the kind
                    playlists never in a video's `p`; the two lists of kinds (WATCH_KINDS / WATCH_DEFAULT_KINDS on the
                    server, KINDS / DEFAULT_KINDS in media.js, the page's chips) the same.
  * ClientState   — media.js videoPage on the page JSON: the default view (no download; "Showing 24 of 30"), the
                    full list in the background (still "of 30": the default view's count, not the index's), Load
                    more; eighteen filter states in English and Spanish — the list (order too), every faceted
                    count, the status, the "hidden" line — against the model; the sorts (oldest, A–Z by the page
                    language's collation with numbers as numbers, longest and shortest with unknown lengths last);
                    the length buckets at 299/300/1200/1201 s; the year from `y`; the search (playlist names, the
                    tilde, a kind's own words in both languages — "weekly", "reunión abierta", "podcast" — from a
                    word's start only: "dios", "eekly" or "anal" are not found inside "episodios", "weekly" or
                    "semanales", only in the titles that hold them —, the official names of the two weekly open
                    meetings and of the podcast in both languages (with a phone's ’ or an accent key's ´, "A.A.",
                    "podcasts", "(en inglés)", a full stop after it or quotes round it too), a recording's whole YouTube
                    title with its date in either language (a whole date: "November 2" is not November 25; "Nov. 25",
                    "8 ago."; a title's "May-Jun '17" by "may 17"; "noviembre de 2026" and "el 25 de noviembre" on either
                    page), a browser tab's " - YouTube" after it or not (with its "(3) " before it too) — and nothing
                    more for "aa", "grapevine", "de" or "the" alone, nor for "set" or "ago" through "setiembre" and
                    "agosto" —, the "Latest video" found,
                    listed and counted by a search like any other, left out without one, and found when the full list
                    is older than the page; alone in its year, playlist, language, kind or length it still has its
                    option (every count adds up, with and without a search), and the empty list that leaves it out says
                    so (onlyLatest); only the titles with a digit and a month's name are read for a date —, and a season or an episode as the cards write it, a whole word: "season 2", "s1" never season 11,
                    "temporada 1 episodio 4", "s1e4", "S11 · E22", "season 11" oldest first; "season", "Temporada"
                    or "episodio" alone: every numbered one); a playlist and the chips as two filters; no "hidden"
                    line while every chip is off; the line in a phone's words (hiddenShort), the same counts; a
                    chosen menu option's words (its label alone); the menus folded on arrival whatever the address
                    chose, a pill in the menus' words for each one that is set (applied; a long one beside others
                    wide: a row of its own), each taken off with the keyboard handed to "More filters" (drop).
  * Address       — every way into the page: ?type= (a comma list, any case, duplicates, unknown words, empty),
                    ?pl= (a playlist: every kind in it — "All playlists" then back to the default kinds, unless a
                    chip was touched; the Weekly Open or Podcast playlist: that kind's chip alone, its id never
                    written back; unknown: dropped), ?lang= (es/en/lv/gv), ?year, ?len, ?sort,
                    ?q (trimmed, at most 120 characters), another site's parameter and the #hash kept; a page JSON
                    without lengths or years. Then the filters write the address step by step — type only when it is
                    not what the rest implies (beside a playlist, kinds the visitor chose are written, every kind
                    too) — and every address written opens the same state again, "All playlists" there too.
  * BeforeTheList — while /videos-index.json is on its way, the server's cards stay only where they already are in
                    the final list (a narrowing filter, newest first: an unbroken run from the first card — none moves
                    up), none for a kind the server left out or another order; the counts are the server's; the status waits ("Loading…"); the grid is held (held) for
                    as many cards as the list can have (holdRange: its most never fewer than it fills; exactly the
                    list where the server's counts give it — one filter, or language, year and length together —;
                    else the server's cards it finds surely: a search beside a kind the server left out or another
                    order holds none surely, not 24 cards' room; a search that finds the "Latest video" counts it, and
                    the cards from its place on do not stay); a list that cannot load
                    leaves the filters working on the server's cards (and a search on the "Latest video").
  * Reset         — "Reset filters" returns to the default (not to everything), the keyboard to the status line;
                    a chip's tap makes a new set each time (Alpine's watchers see it).
  * Listen        — Listen (listBase, shared) as before: "Showing 24 of 40", its show / season address, the oldest
                    first; "A.A. Grapevine´s" finds the podcast's episodes.
  * BuiltPage     — /watch/ and /es/watch/ built from FIXTURE: the featured video and the poster asked for early are
                    the same; the 24 cards, #media-initial, data-total, "Showing 24 of 30" and the hero's numbers are
                    of the default view; the chips (pressed or not, counts; a phone's shorter words beside the weekly
                    and podcast ones'), the hidden line (and its phone words), every Year / Length / Playlist option
                    with its count (and disabled at 0; its label alone once chosen), the Latest video's year too when it is
                    alone in it, Load more; the filter card JavaScript-only
                    with its <noscript> line; "More filters" folding the menus, the line under the heading
                    once, with a sentence that a phone hides, the server's grid that the browser's replaces in one frame, "Loading…" with no lone " · " before it, "Inglés" not marked
                    English, the weekly open meetings' card pointing to its chip in the words it says at every width
                    (“Open meetings”), the search's short hint beside its full label, a card's text block never
                    wider than its card, the empty list's message ready to keep the held room; /videos-index.json
                    keeps every video. A channel of five videos of one
                    kind, one language, no lengths: no Language buttons, no Length menu or length sorts, no hidden
                    line, no Load more.
  * RealData      — the day's videos: the server's counts are what media.js counts in the default view once the full
                    list is in, its first 24 the server's cards; each kind playlist's address shows that kind alone;
                    "dios" finds the podcast episodes whose titles hold it (not all of them), and pieces of the
                    kinds' words and their starts find what the model finds; an official name finds every recording
                    of its kind, a recording's whole YouTube title that recording alone (in English and Spanish, on
                    both pages), "aa" and "grapevine" alone what the titles and the kinds' own words hold.

    python -m unittest tests.test_r41_watch -v
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import unicodedata
import unittest
from dataclasses import dataclass
from datetime import date, timedelta
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakedom import PAGE_JS  # noqa: E402
from nodejs import ROOT, run_js  # noqa: E402


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


KINDS = ("video", "short", "weekly", "podcast")
DEFAULT_KINDS = ("video", "short")
WORDS = json.loads(read("src", "_i18n", "media.json"))


def word(key: str, lang: str, **values) -> str:
    """A string of src/_i18n/media.json with its {placeholders} filled (media.js fmt)."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0), WORDS[key][lang])


# ------------------------------------------------------------------------------------------------- the model
def len_of(du) -> str:
    """media.js lenOf / the server's lenBucket: under 5 min, 5 to 20 min, over 20 min, "" unknown."""
    s = int(du or 0)
    return "" if s <= 0 else "short" if s < 300 else "medium" if s <= 1200 else "long"


def year_of(v: dict) -> str:
    y = str(v["y"]) if v.get("y") else str(v.get("d") or "")[:4]
    return y if re.fullmatch(r"\d{4}", y) else ""


def norm(s) -> str:
    """media.js norm: lower case, accents off, but ñ kept (n and its tilde put together first); a phone's ’ and the
    accent keys ´ ` as '; "A.A." as "aa"."""
    s = unicodedata.normalize("NFD", re.sub("[‘’ʼ´`]", "'", str(s or "").lower())).replace("ñ", "ñ")
    return re.sub(r"(?<![a-z0-9ñ.])a\.(?: ?a\.|a)(?![a-z0-9ñ])", "aa", re.sub("[̀-ͯ]", "", s))


def kind_words(v: dict) -> str:
    """The words the page shows for a video's kind, in both languages: its chip and its badge (a weekly recording's
    badge is its own meeting's) — and the plural "podcasts"."""
    if v.get("k") == "weekly":
        badge = "media.show_short_weekly_lv" if v.get("w") == "lv" else "media.show_short_weekly"
        keys = ["media.kind_weekly", badge]
    elif v.get("k") == "podcast":
        keys = ["media.kind_podcast", "media.kind_podcast_badge"]
    else:
        return ""
    return " ".join([WORDS[k][lang] for k in keys for lang in ("en", "es")] + (["podcasts"] if v["k"] == "podcast" else []))


# The official names (the owner's: YouTube's and the podcast apps', the site's) of the two weekly open meetings and of
# the podcast, in the words a search can hold beside a kind's own (media.js KIND_NAMES has the same words: a test)
NAMES = {
    "weekly_gv": ["The Grapevine Weekly Open AA Meeting", "Grapevine's weekly open meeting recordings",
                  "Weekly open meeting of Alcoholics Anonymous", "Las grabaciones de la reunión abierta semanal de AA de Grapevine",
                  "Reunión abierta semanal de Alcohólicos Anónimos", "Grapevine Weekly Open en inglés", "Weekly open meeting in English",
                  "Reunión del", "Reunión virtual abierta de Grapevine"],
    "weekly_lv": ["Reunión abierta semanal de Alcohólicos Anónimos de La Viña", "The La Viña Weekly Open Meeting of Alcoholics Anonymous",
                  "La Viña's weekly open AA meeting recordings in Spanish", "Las grabaciones de la reunión abierta de AA en español", "Reunión del",
                  "Reunión virtual abierta de La Viña", "el podcast de La Viña", "La Viña podcasts"],
    "podcast": ["The AA Grapevine's Podcast", "AA Grapevines podcast", "episodes of AA Grapevine", "el podcast de AA Grapevine",
                "Los episodios del podcast", "AA Grapevine podcasts", "el podcast de la Grapevine"],
}
MONTHS = [("january", "enero"), ("february", "febrero"), ("march", "marzo"), ("april", "abril"), ("may", "mayo"), ("june", "junio"),
          ("july", "julio"), ("august", "agosto"), ("september", "septiembre", "setiembre"), ("october", "octubre"),
          ("november", "noviembre"), ("december", "diciembre")]
# …and written short ("Nov. 25", "25 dic."): in a date only, and never "set" (an English word)
MONTHS_SHORT = [("jan", "ene"), ("feb",), ("mar",), ("apr", "abr"), ("may",), ("jun",), ("jul",), ("aug", "ago"), ("sep", "sept"),
                ("oct",), ("nov",), ("dec", "dic")]
MONTH_OF = {w: i + 1 for names in (MONTHS, MONTHS_SHORT) for i, ws in enumerate(names) for w in ws}
DATE_WORD = re.compile(r"(d(?:\d{4}-)?\d{1,2}-(\d{1,2}))(?:~([a-z]+))?")
DATE_NAMES = {"the", "of", "in", "on", "el", "la", "de", "del", "en"}      # a date's everyday words, beside a month


def names_of(v: dict) -> list[str]:
    if v.get("k") == "weekly":
        return NAMES["weekly_lv" if v.get("w") == "lv" else "weekly_gv"]
    return NAMES["podcast"] if v.get("k") == "podcast" and v.get("c") != "lv" else []


def plain(s) -> str:
    """norm'd, brackets and commas as spaces, the full stops after a number or a word of two letters or more gone (an
    initial keeps its own: "Mike R."), a space at each end."""
    return re.sub(r"([a-z0-9ñ']{2}|[0-9])\.+(?=\s)", r"\1", " " + re.sub(r"[\[\](){},;:!?¿¡\"“”«»·•|…]", " ", norm(s)) + " ")


def date_words(s: str) -> tuple[str, list[tuple[int, int, int]]]:
    """A plain text with its written-out dates ("november 25 2026", "25 de noviembre de 2026", without a year too) each
    as one word — d2026-11-25, d11-25~november (the month as written) — and those dates (month, day, year or 0)."""
    month, name = MONTH_OF, "(" + "|".join(MONTH_OF) + ")"
    year = r"(?:\s+(?:del?\s+)?(\d{4}))?(?=\s)"
    seen: list[tuple[int, int, int]] = []

    def one(m, mon, day, yr):
        if not 1 <= int(day) <= 31:
            return m.group(0)
        seen.append((month[mon], int(day), int(yr or 0)))
        return m.group(1) + "d" + (f"{int(yr)}-" if yr else "") + f"{month[mon]}-{int(day)}" + ("" if yr else f"~{mon}")
    s = re.sub(r"(\s)" + name + r"\s+(\d{1,2})(?:st|nd|rd|th)?" + year, lambda m: one(m, m[2], m[3], m[4]), s)
    s = re.sub(r"(\s)(\d{1,2})(?:st|nd|rd|th|\.?º)?\s+(?:de\s+|of\s+)?" + name + year, lambda m: one(m, m[3], m[2], m[4]), s)
    return s, seen


def title_dates(title: str) -> tuple[list[tuple[int, int, int]], list[tuple[str, int]]]:
    """A title's written-out dates (a dash is no part of one: "November 25-26"), and in what is left of it the months
    with a number right after them or one word further ("May-Jun '17": a search for "may 17" finds both its words — as
    typed: not "mayo 17")."""
    text, dates = date_words(re.sub("[-\u2010-\u2015]", " ", plain(title)))
    left = [w for w in text.split() if not DATE_WORD.fullmatch(w)]
    near = []
    for i, w in enumerate(left):
        nums = [m for m in (re.fullmatch(r"'?(\d{1,2})", x) for x in (left[i + 2:i + 3] + left[i + 1:i + 2])) if m]
        if w in MONTH_OF and nums:
            near.append((w, int(nums[0][1])))
    return dates, near


def _words(parts) -> str:
    """Words as the search reads them: lower case, accents off, ñ kept — and a copy with n for ñ ("vina")."""
    h = norm(" ".join(str(p) for p in parts if p))
    return h + " " + h.replace("ñ", "n") if "ñ" in h else h


def pl_names(v: dict, names: list[str], alt: list[str] | None = None) -> list[str]:
    """A video's playlists' names — since round 50 in both languages (finders-6): the page's (the index's playlists),
    then the other language's where it differs (its pa; "" where the same)."""
    ps = [i for i in v.get("p") or [] if 0 <= i < len(names)]
    return [names[i] for i in ps] + [alt[i] for i in ps if alt and i < len(alt) and alt[i]]


def search_text(v: dict, names: list[str], alt: list[str] | None = None) -> tuple[str, ...]:
    """A video's words, a space at each end of each part: its own (titles, playlist names in both languages) with its season and
    episode as whole words; the words the page adds — its kind's, and "season temporada" / "episode episodio"
    when it has a season / an episode (each word alone finds every numbered one: the placeholder promises a search
    by season) —; its titles' dates as whole words; its kind's official names' words; its kind's chip's (four letters
    or more, "podcasts", and for La Viña's meeting "La Viña's"); its dates' months in both languages."""
    own = _words([v.get("t"), v.get("o")] + pl_names(v, names, alt))
    se, ep = v.get("se"), v.get("ep")
    has_se, has_ep = se not in (None, ""), ep not in (None, "")
    read_ = [title_dates(t) for t in (v.get("t"), v.get("o")) if t]
    dates, near = [d for ds, _ in read_ for d in ds], [n for _, ns in read_ for n in ns]
    added = _words([kind_words(v), "season temporada" if has_se else "", "episode episodio" if has_ep else ""])
    official = names_of(v)
    chip = [w for w in " ".join(WORDS[f"media.kind_{v['k']}"][lang] for lang in ("en", "es")).split() if len(w) > 3] if official else []
    chip += ["viña's"] if v.get("w") == "lv" else []
    whole = [f"d{m}-{d}" for m, d, _ in dates] + [f"d{y}-{m}-{d}" for m, d, y in dates if y] + [f"~{w}-{d}" for w, d in near]
    return (f" {own}{f' s{int(se)}' if has_se else ''}{f' e{int(ep)}' if has_ep else ''} ", f" {added} ", f" {' '.join(whole)} ",
            f" {_words(official)} ", f" {_words(chip + ['podcasts'] if v['k'] == 'podcast' else chip)} ",
            f" {' '.join(w for m, _, _ in dates for w in MONTHS[m - 1])} ")


def query_terms(q: str) -> list[str]:
    """A search's words: a season and an episode written as the cards write them (SPEC §2.1: "s11", "e22", "season 11" in
    both languages) — "season 2", "temporada 2", "temp 2", "t2", "s02" → s2; "episode 4", "episodio 4", "ep. 4", "e4"
    → e4; "s1e4", "t1e4", "s01e04" → s1 e4; a date written out is one word (date_words); brackets, commas, a card's
    "·", a full stop after a word and quotes round words are no words (a title's "'17" keeps its apostrophe), nor is the
    " - YouTube" a browser tab writes after a title, with the "(3) " before it."""
    if re.search(r"\S\s[-\u2010-\u2015]\s+youtube\s*$", q, re.I):
        q = re.sub(r"^\s*\(\d+\)\s+", "", q)
    s = re.sub(r"'+(?=\s)", "", re.sub(r"(?<=\s)'+(?!\d)", "", plain(q)))
    s = re.sub(r"(?<=\S\s)\s*[-\u2010-\u2015]\s+youtube\s+$", "", s)
    s = re.sub(r"(?<=\s)[st](\d+)[x.\-]?ep?(\d+)(?=\s)", lambda m: f"s{int(m[1])} e{int(m[2])}", s)
    s = re.sub(r"(?<=\s)(?:season|temporada|temp|s|t)\.?\s*(\d+)(?=\s)", lambda m: f"s{int(m[1])}", s)
    s = re.sub(r"(?<=\s)(?:episode|episodio|ep|e)\.?\s*(\d+)(?=\s)", lambda m: f"e{int(m[1])}", s)
    s = date_words(s)[0]
    return [w for w in s.split() if not re.fullmatch(r"[-–—.&+*/\\#'’_~=<>]+", w)]


def found(term: str, text: tuple[str, ...], terms: list[str]) -> bool:
    """A season or an episode (s2, e4) is a whole word of the video's own text, a date (d2026-11-25) of its titles'
    dates; any other word is anywhere in its own text (titles, playlist names) or the start of a word the page adds
    (its kind's, "season" …): "episod" finds "episodios", "dios" — inside it — does not (round 41 review: "dios" found
    every podcast episode) —, or the start of a word of its kind's official names, beside a word of the search (three
    letters or more) that starts one of its chip's: "aa" in "weekly open aa meeting", never "aa" alone. A month of
    its dates is found from its fourth letter, or by its whole name: "agos" and "may", never "set" in "setiembre" —
    and beside one (or a date of its titles) a name's word counts too, and a date's everyday words: "de noviembre"."""
    own, added, dates, names, chip, months = text
    if m := DATE_WORD.fullmatch(term):
        return f" {m[1]} " in dates or bool(m[3] and f" ~{m[3]}-{int(m[2])} " in dates)
    if re.fullmatch(r"[se]\d+", term):
        return f" {term} " in own
    def month(w):
        return f" {w} " in months or (len(w) > 3 and f" {w}" in months)
    if term in own or f" {term}" in added or month(term):
        return True
    kind, day = f" {term}" in names, bool(months.strip()) and term in DATE_NAMES
    return (kind or day) and any(found(w, text, terms) if DATE_WORD.fullmatch(w)
                                 else len(w) > 2 and ((kind and f" {w}" in chip) or month(w)) for w in terms)


def collate_key(title: str):
    """A Title A–Z key that orders the FIXTURE's titles as Intl.Collator(lang, {sensitivity: "base", numeric: true})
    does: case and accents ignored, numbers as numbers ("Step 2" before "Step 10")."""
    s = unicodedata.normalize("NFD", title.casefold())
    s = re.sub("[̀-ͯ]", "", s)
    return [(0, int(x)) if x.isdigit() else (1, x) for x in re.split(r"(\d+)", s) if x]


@dataclass(frozen=True)
class State:
    types: frozenset = frozenset(DEFAULT_KINDS)
    vlang: str = ""
    pl: int | None = None
    year: str = ""
    len: str = ""
    sort: str = "new"
    q: str = ""

    @property
    def default(self) -> bool:
        return self == State()

    @staticmethod
    def of(snap: dict) -> "State":
        """The state a page snapshot (snap() in WATCH_JS) is in."""
        return State(frozenset(snap["types"]), snap["vlang"], int(snap["pl"]) if snap["pl"] != "" else None,
                     snap["year"], snap["len"], snap["sort"], snap["q"].strip())


class Model:
    """What the list shows and every count says, for a state, over a list of compact videos (the index's) — the
    featured one (skip: its id) only while there is a search: without one it is at the top of the page, not in the
    list or a count — written from the spec (SPEC §2.1), not from media.js."""

    def __init__(self, items: list[dict], names: list[str], skip: str = "", alt: list[str] | None = None):
        self.every, self.names, self.alt = items, names, alt or []
        self.items = [v for v in items if v["id"] != skip]

    def fails(self, v: dict, st: State) -> list[str]:
        out = []
        if v["k"] not in st.types:
            out.append("k")
        if st.vlang and v["c"] != st.vlang:
            out.append("c")
        if st.year and year_of(v) != st.year:
            out.append("y")
        if st.len and len_of(v.get("du")) != st.len:
            out.append("len")
        if st.pl is not None and st.pl not in (v.get("p") or []):
            out.append("p")
        h, terms = search_text(v, self.names, self.alt), query_terms(st.q.strip())
        if not all(found(t, h, terms) for t in terms):
            out.append("q")
        return out

    def view(self, st: State) -> tuple[list[dict], dict]:
        shown, f = [], {d: {} for d in ("k", "c", "y", "len", "p")}

        def bump(d, key):
            if key not in ("", None):
                f[d][str(key)] = f[d].get(str(key), 0) + 1
        for v in self.every if st.q.strip() else self.items:
            bad = self.fails(v, st)
            if not bad:
                shown.append(v)
            if len(bad) > 1:
                continue
            for d, key in (("k", v["k"]), ("c", v["c"]), ("y", year_of(v)), ("len", len_of(v.get("du")))):
                if not bad or bad == [d]:
                    bump(d, key)
            if not bad or bad == ["p"]:
                for i in v.get("p") or []:
                    bump("p", i)
        if st.sort == "old":
            shown.reverse()
        elif st.sort == "long":
            shown.sort(key=lambda v: (0, -v["du"]) if v.get("du") else (1, 0))
        elif st.sort == "short":
            shown.sort(key=lambda v: (0, v["du"]) if v.get("du") else (1, 0))
        elif st.sort == "az":
            shown.sort(key=lambda v: collate_key(v["t"]))
        return shown, f

    def hidden(self, st: State, facets: dict, lang: str, short: bool = False) -> str:
        """The line under the chips; short: a phone's words (below 640px), the same counts."""
        if not st.types:
            return ""           # every chip off: the four kinds are hidden, not those two (the empty list says so)
        w = 0 if "weekly" in st.types else facets["k"].get("weekly", 0)
        p = 0 if "podcast" in st.types else facets["k"].get("podcast", 0)
        x = "_short" if short else ""
        if w and p:
            return word("media.hidden_both" + x, lang, w=w, p=p)
        if w:
            return word("media.hidden_weekly" + x, lang, n=w)
        return word("media.hidden_podcast" + x, lang, n=p) if p else ""


# ------------------------------------------------------------------------------------------------- FIXTURE
PL = {"lvwo": "PLweeklyLVaaaa", "pod": "PLpodcastaaaaa", "gvwo": "PLweeklyGVaaaa", "asl": "PLaslaaaaaaaaa",
      "hist": "PLhistoriasaaa", "steps": "PLstepsaaaaaaa", "sober": "PLsoberaaaaaaa"}
LVWO, POD, GVWO = "Reunión Abierta Semanal de La Viña", "AA Grapevine's Podcast", "Grapevine Weekly Open AA Meeting"
ASL, HIST, STEPS, SOBER = "American Sign Language", "Historias de La Viña", "Steps and Traditions", "Sober Women"
PLAYLISTS = [
    {"id": PL["lvwo"], "title": LVWO, "lang": "es",
     "i18n": {"title": {"en": "La Viña Weekly Open Meeting", "es": LVWO}}},
    {"id": PL["pod"], "title": POD, "lang": "en"},
    {"id": PL["gvwo"], "title": GVWO, "lang": "en"},
    {"id": PL["asl"], "title": ASL, "lang": "en", "i18n": {"title": {"en": ASL, "es": "Lengua de señas americana"}}},
    {"id": PL["hist"], "title": HIST, "lang": "es"},
    {"id": PL["steps"], "title": STEPS, "lang": "en"},     # podcast episodes only: 0 in the default view
    {"id": PL["sober"], "title": SOBER, "lang": "en"},
]
KIND_OF: dict[str, str] = {}      # video id → the kind this test means it to be (the server must say the same)


def video(n: int, title: str, when: str, kind: str, lang: str = "en", secs=300, pls=()) -> dict:
    vid = f"r41v{n:07d}"
    KIND_OF[vid] = kind
    return {"id": f"yt:{vid}", "kind": "video", "title": title, "lang": lang, "category": "lv" if lang == "es" else "gv",
            "date": when, "status": "ok",
            "url": f"https://www.youtube.com/{'shorts/' if kind == 'short' else 'watch?v='}{vid}",
            "extra": {"video_id": vid, "playlists": list(pls), "duration_sec": secs, "is_short": kind == "short"}}


FEATURED = "r41v0000008"
NEW_YEAR = "r41v0000009"      # 2026-01-01 03:00 UTC = New Year's Eve, 9 PM in Central time: a 2025 video
ITEMS = [
    # newer than the featured video, all of kinds it may not be: a weekly recording, a podcast episode, a Short
    video(1, "Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, Episodio 4]", "2026-11-30T05:27:06Z",
          "weekly", "es", None, [LVWO]),
    video(2, "God of My Misunderstanding [Season 11, Episode 22]", "2026-11-30T05:26:23Z", "podcast", "en", None, [POD]),
    video(3, "Grapevine Weekly Open AA Meeting, November 25, 2026", "2026-11-27T05:26:26Z", "weekly", "en", 3353, [GVWO]),
    video(4, "Steps One and Two [Season 10, Episode 3]", "2025-06-10T12:00:00Z", "podcast", "en", 1500, [POD, STEPS]),
    video(5, "Sober Insurance [Season 9, Episode 1]", "2024-03-01T12:00:00Z", "podcast", "en", 2000, [POD, STEPS]),
    video(6, "Grapevine Weekly Open AA Meeting, March 4, 2017", "2017-03-08T12:00:00Z", "weekly", "en", 3600, [GVWO]),
    video(7, "Get the app", "2026-11-20T15:00:00Z", "short", "es", 45, [HIST]),
    video(8, "Patience and Tolerance", "2026-11-16T17:00:11Z", "video", "en", 400, [ASL]),
    video(9, "New Year story", "2026-01-01T03:00:00Z", "video", "es", 700, [HIST]),
]
_TITLES = {3: "Step 2", 5: "Step 10", 8: "Ánimo y fe", 11: "amor de grupo", 14: "Zeal for service",
           # (a date in one language only, a month's other name — "setiembre", "agosto" — nowhere on the page; a month and
           # a number that are no date; "A.A." as a title writes it)
           9: "Story 19: Ana R.", 12: "Story 22: Ana M.", 13: "Historia 23, 17 de septiembre", 15: "Story 25, August 8", 18: "Story 28: I grew up in A.A.",
           25: "Historia 35 - May-Jun '17",
           # (a month's name that is no date: no number)
           17: "Story of a march"}
_DURS = [299, 300, 1200, 1201, None, 45, 600, 2500, 120, 900]
for _k in range(28):          # 28 more: videos and Shorts, every 40 days back from 2026-11-10 (to 2023)
    _es, _short = _k % 3 == 1, _k % 7 == 6
    _pls = ([ASL] if _k % 4 == 0 else []) + ([HIST] if _es and _k % 2 == 0 else []) + ([SOBER] if not _es and _k % 5 == 2 else [])
    ITEMS.append(video(10 + _k, _TITLES.get(_k) or (f"Historia {10 + _k}" if _es else f"Story {10 + _k}"),
                       f"{date(2026, 11, 10) - timedelta(days=40 * _k)}T12:00:00Z", "short" if _short else "video",
                       "es" if _es else "en", 50 if _short else _DURS[_k % 10], _pls))
# (a recording's Spanish title as the sync translates it: the show's name kept, the date in Spanish)
ITEMS[2]["i18n"] = {"title": {"en": ITEMS[2]["title"], "es": "Grapevine Weekly Open AA Meeting, 25 de noviembre de 2026"}}
FIXTURE = {"updated": "2026-12-01T12:00:00Z", "playlists": PLAYLISTS, "items": list(reversed(ITEMS))}  # oldest first
NEWEST_FIRST = sorted(ITEMS, key=lambda i: i["date"], reverse=True)
GRID = [i for i in NEWEST_FIRST if i["extra"]["video_id"] != FEATURED]
DEFAULT_VIEW = [i["extra"]["video_id"] for i in GRID if KIND_OF[i["extra"]["video_id"]] in DEFAULT_KINDS]
# (third pass) the "Latest video" alone in its year and in a playlist (the first days of January: newyear); alone in its
# language, its kind and the known lengths (lone)
SOLO = {"id": "PLsoloaaaaaaaa", "title": "Only One", "lang": "en"}
NEWYEAR = {**FIXTURE, "playlists": PLAYLISTS + [SOLO], "items": [
    {**i, "date": "2027-01-02T17:00:11Z", "extra": {**i["extra"], "playlists": i["extra"]["playlists"] + ["Only One"]}}
    if i["extra"]["video_id"] == FEATURED else i for i in FIXTURE["items"]]}
LONE = {"updated": "2027-01-03T12:00:00Z", "playlists": [],
        "items": [video(300, "Patience y paciencia", "2027-01-02T17:00:11Z", "video", "es", 400)]
        + [video(301 + i, f"Short {i}", f"2026-0{i + 1}-10T12:00:00Z", "short", "en", None) for i in range(5)]}
# …and a La Viña video that YouTube put in the podcast's playlist (none yet)
LV_PODCAST = {**ITEMS[1], "id": "yt:r41v0000400", "title": "Un día a la vez [Temporada 1, Episodio 9]", "lang": "es", "category": "lv",
              "url": "https://www.youtube.com/watch?v=r41v0000400", "date": "2026-10-02T05:26:23Z",
              "extra": {**ITEMS[1]["extra"], "video_id": "r41v0000400"}}
I18N_KEYS = json.loads(re.search(r'id="media-i18n">\{\{ (\[[^\]]*\]) \| mediaI18n', read("src", "pages", "watch.njk")).group(1))

# ------------------------------------------------------------------------------------------------- media.js on a page
WATCH_JS = PAGE_JS + r"""
const KEYS = ["q", "types", "vlang", "pl", "year", "len", "sort"];
// what watch.njk works out on the server, the same way (its page JSON, /videos-index.json, its words)
function serverSide(data, lang) {
  const vids = filters.mediaItems(data, "videos");
  const featured = filters.mediaFeaturedVideo(vids);
  const pls = filters.mediaPlaylists(data, vids, lang);
  const grid = filters.mediaWithout(vids, featured);
  const def = filters.mediaWatchDefault(grid);
  const wc = filters.mediaWatchCounts(grid, pls, featured);
  const ssr = def.slice(0, 24);
  return {
    featured: featured ? featured.extra.video_id || String(featured.id).replace(/^yt:/, "") : "",
    initial: JSON.parse(filters.mediaInitialJson(ssr, "videos", lang, pls, wc, featured)),
    initial4: JSON.parse(filters.mediaInitialJson(ssr, "videos", lang, pls)),
    index: JSON.parse(filters.mediaIndexJson({ videos: data }, "videos", lang)),
    T: JSON.parse(filters.mediaI18n(input.i18nKeys, lang)),
    total: def.length, wc, def: def.map((i) => i.extra.video_id),
    pls: pls.map((p) => ({ i: p.i, id: p.id, title: p.title, count: p.count, kind: p.kind })),
  };
}
const PAGE_AT = { en: "https://example.test/aagrapevine/watch/", es: "https://example.test/aagrapevine/es/watch/" };
// the page: the server's JSON, a fetch that answers /videos-index.json (opts.hold: only once released; opts.fail:
// 503), Alpine's part played by hand — every watcher of a key runs when the test sets it (set), as Alpine's do
function watchPage(sv, lang, query, opts) {
  opts = opts || {};
  const json = (id, o) => '<script type="application/json" id="' + id + '">' + JSON.stringify(o) + "</script>";
  const fetched = [];
  let release = null;
  const gate = opts.hold ? new Promise((r) => { release = r; }) : null;
  const answer = () => (opts.fail ? { ok: false, status: 503, json: async () => ({}) }
                                  : { ok: true, json: async () => JSON.parse(JSON.stringify(opts.index || sv.index)) });
  const fetch = (u) => { fetched.push(String(u)); return gate ? gate.then(answer) : Promise.resolve(answer()); };
  const p = page({ url: PAGE_AT[lang] + query, globals: { fetch, GV: { lang }, ...(opts.globals || {}) },
                   html: json("media-initial", opts.initial || sv.initial) + json("media-i18n", sv.T) +
                         '<div id="root" data-index="/videos-index.json" data-total="' + sv.total + '" data-skip="' + sv.featured + '">' +
                         '<p id="status" tabindex="-1">status</p>' +
                         (opts.more ? '<button type="button" class="watch-more-toggle">More filters</button>' : "") + (opts.html || "") + "</div>",
                   scripts: ["src/assets/js/media.js"] });
  const made = {}, stores = {}, watchers = {};
  p.win.Alpine = { data: (n, f) => { made[n] = f; }, store: (n, v) => (v ? (stores[n] = v) : stores[n]) };
  p.doc.dispatchEvent(new p.win.Event("alpine:init"));
  if (stores.audio) stores.audio.init();
  const c = made[opts.component || "videoPage"]();
  Object.assign(c, { $el: p.$("#root"), $refs: { status: p.$("#status") }, $store: { audio: stores.audio },
                     $watch: (k, fn) => { (watchers[k] = watchers[k] || []).push(fn); }, $nextTick: (fn) => fn() });
  c.init();
  const fire = (k) => (watchers[k] || []).forEach((fn) => fn(c[k]));
  const set = (k, v) => { c[k] = v; fire(k); };
  return { p, c, fire, set, fetched, watchers, release: () => { if (release) release(); },
           where: () => p.win.location.search + p.win.location.hash };
}
function snap(m) {
  const c = m.c;
  return { types: c.kindList(), vlang: c.vlang, pl: c.pl, year: c.year, len: c.len, sort: c.sort, q: c.q,
           filtering: c.filtering, at: m.where(), status: c.statusText, hidden: c.hiddenText, hiddenShort: c.hiddenShort,
           held: c.held, slots: c.held ? c.holdRange().n : 0, most: c.held ? c.holdRange().most : 0,
           ids: c.filtered.map((v) => v.id), facets: JSON.parse(JSON.stringify(c.facets)),
           ready: c.ready, loading: c.loading, failed: c.failed, client: c.client, hasMore: c.hasMore, shown: c.shown,
           moreOpen: c.moreOpen, menusSet: c.menusSet, applied: JSON.parse(JSON.stringify(c.applied || [])),
           visible: c.visible.map((v) => v.id), keep: c.initial.map((v) => c.keep(v)), fetched: m.fetched.length,
           total: c.total, defTotal: c.defTotal, onlyLatest: c.onlyLatest };
}
async function apply(m, sv, steps) {
  for (const [op, a] of steps) {
    if (op === "set") {
      for (const [k, v] of Object.entries(a))
        m.set(k, k === "types" ? new Set(v) : k === "pl" && v && typeof v === "object" ? String(sv.initial.plIds.indexOf(v.id)) : v);
    } else if (op === "toggle") { m.c.toggleKind(a); m.fire("types"); }
    else if (op === "reset") { m.c.reset(); KEYS.forEach((k) => m.fire(k)); }
    else if (op === "more") m.c.more();
    else if (op === "fetch") m.c.fetchIndex();
    await m.p.tick();
  }
}
"""

CLIENT_JS = WATCH_JS + r"""
const res = { server: {}, states: {}, addresses: {}, old: {}, steps: [], trips: [], early: {}, flow: {}, misc: {} };
const SV = { en: serverSide(input.data, "en"), es: serverSide(input.data, "es") };
for (const lang of ["en", "es"]) {
  const sv = SV[lang];
  res.server[lang] = { featured: sv.featured, initial: sv.initial, initial4: sv.initial4, index: sv.index, T: sv.T,
                       total: sv.total, wc: sv.wc, def: sv.def, pls: sv.pls };
  res.states[lang] = {};
  for (const [name, steps] of Object.entries(input.states)) {
    const m = watchPage(sv, lang, "");
    await m.p.tick();
    await apply(m, sv, steps);
    res.states[lang][name] = snap(m);
  }
}
const sv = SV.en;
// every way into the page (en): right after it starts, and once the list is in
for (const q of input.addresses) {
  const m = watchPage(sv, "en", q);
  const first = snap(m);
  await m.p.tick();
  res.addresses[q] = { first, after: snap(m) };
}
// …with an older page JSON: no lengths known (dur false), no years list
for (const [q, how] of input.oldAddresses) {
  const initial = { ...sv.initial };
  if (how === "nodur") initial.dur = false;
  if (how === "noyears") { delete initial.years; delete initial.counts; delete initial.dur; }
  if (how === "nofeatured") delete initial.featured;
  const m = watchPage(sv, "en", q, { initial });
  await m.p.tick();
  res.old[q + " " + how] = snap(m);
}
// the filters write the address, step by step; each address opens the same state again
{
  const m = watchPage(sv, "en", "");
  await m.p.tick();
  res.steps.push(snap(m));
  for (const step of input.steps) { await apply(m, sv, [step]); res.steps.push(snap(m)); }
  for (const s of res.steps) {
    const m2 = watchPage(sv, "en", s.at);
    await m2.p.tick();
    res.trips.push(snap(m2));
  }
}
// before the list is in (held), then after; a list that does not load
for (const [name, q] of input.early) {
  const m = watchPage(sv, "en", q, { hold: true });
  await m.p.tick();
  const before = snap(m);
  m.release();
  await m.p.tick();
  res.early[name] = { before, after: snap(m) };
}
for (const q of ["?type=weekly", "?lang=es", "?q=patience", "?q=e", "?q=e&sort=old"]) {
  const m = watchPage(sv, "en", q, { fail: true });
  await m.p.tick();
  res.early["fail " + q] = snap(m);
}
// a full list older than the page (a saved copy): the "Latest video" not in it yet, its playlists in another order
for (const lang of ["en", "es"]) {
  const s = SV[lang], n = s.index.playlists.length;
  const older = { ...s.index, playlists: s.index.playlists.slice().reverse(),
                  items: s.index.items.filter((v) => v.id !== s.featured).map((v) => ({ ...v, ...(v.p ? { p: v.p.map((i) => n - 1 - i) } : {}) })) };
  const got = (res.misc.older = res.misc.older || {})[lang] = { featured: s.featured, playlists: older.playlists, items: older.items.length };
  for (const [name, q] of [["none", ""], ["patience", "?q=patience"], ["list", "?q=america"], ["list_old", "?q=america&sort=old"], ["lv", "?q=patience&lang=es"]]) {
    const m = watchPage(s, lang, q, { index: older });
    await m.p.tick();
    if (!q) await apply(m, s, [["fetch"]]);
    got[name] = snap(m);
  }
  const all = watchPage(s, lang, "?q=patience", { index: older });
  await all.p.tick();
  got.card = all.c.filtered.map((v) => [v.id, all.c.plName(v)]);
}
// the default view: nothing downloaded; the list in the background; Load more; Reset from a busy state
{
  const m = watchPage(sv, "en", "");
  await m.p.tick();
  res.flow.start = snap(m);
  await apply(m, sv, [["fetch"]]);
  res.flow.fetched = snap(m);
  await apply(m, sv, [["more"]]);
  res.flow.more = snap(m);
  const r = watchPage(sv, "en", "?type=weekly,podcast&lang=es&year=2026&sort=old&q=reuni%C3%B3n#videos");
  await r.p.tick();
  res.flow.busy = snap(r);
  await apply(r, sv, [["reset"]]);
  res.flow.reset = snap(r);
  res.flow.resetFocus = r.p.doc.activeElement ? r.p.doc.activeElement.id : "";
  const t = watchPage(sv, "en", "");
  const s0 = t.c.types; t.c.toggleKind("weekly"); const s1 = t.c.types; const k1 = t.c.kindList();
  t.c.toggleKind("weekly"); const s2 = t.c.types;
  res.flow.toggle = { fresh: s0 !== s1 && s1 !== s2, on: k1, back: t.c.kindList(), filtering: t.c.filtering };
}
// (round 41 review) a playlist's link shows every kind; "All playlists" then goes back to the default kinds — not
// when a chip was touched meanwhile, and a playlist chosen in the menu keeps the chips as they were
{
  const pid = input.aslId, at = String(sv.initial.plIds.indexOf(pid));
  const a = watchPage(sv, "en", "?pl=" + pid + "#videos");
  await a.p.tick();
  const first = snap(a);
  a.set("pl", "");
  await a.p.tick();
  const left = snap(a);
  const b = watchPage(sv, "en", "?pl=" + pid);
  await b.p.tick();
  b.c.toggleKind("podcast"); b.fire("types");
  await b.p.tick();
  const toggled = snap(b);
  b.set("pl", "");
  await b.p.tick();
  const toggledLeft = snap(b);
  const c = watchPage(sv, "en", "");
  await c.p.tick();
  c.set("pl", at);
  await c.p.tick();
  const menu = snap(c);
  c.set("pl", "");
  await c.p.tick();
  const menuLeft = snap(c);
  // every kind chosen beside a playlist: written (the address opens the same state again, "All playlists" too)
  const d = watchPage(sv, "en", "");
  await d.p.tick();
  d.set("types", new Set(["video", "short", "weekly", "podcast"])); d.set("pl", at);
  await d.p.tick();
  const chosenAll = snap(d);
  const e = watchPage(sv, "en", chosenAll.at);
  await e.p.tick();
  const reopened = snap(e);
  e.set("pl", "");
  await e.p.tick();
  res.implied = { first, left, toggled, toggledLeft, menu, menuLeft, chosenAll, reopened, reopenedLeft: snap(e) };
}
{
  const m = watchPage(sv, "en", "");
  res.misc.optText = [m.c.optText("2026", 28, false), m.c.optText("2026", 28, true), m.c.optText("Under 5 min", 92, true)];
}
// a phone's pills (the folded menus that are set): taken off one by one, the keyboard to "More filters"
for (const lang of ["en", "es"]) {
  const pid = input.aslId;
  const m = watchPage(SV[lang], lang, "?year=2025&len=short&sort=old&pl=" + pid + "#videos", { more: true });
  await m.p.tick();
  const all = [snap(m)], focus = [];
  for (const k of ["sort", "year", "pl", "len"]) {
    if (m.c.drop) { m.c.drop(k); m.fire(k); }
    await m.p.tick();
    all.push(snap(m));
    focus.push(m.p.doc.activeElement ? m.p.doc.activeElement.className : "");
  }
  (res.misc.pills = res.misc.pills || {})[lang] = { all, focus };
}
// …a long playlist name: alone, beside another menu (its pill a row of its own: wide)
{
  const pid = input.aslId, name = "A playlist with a name that fills more than one line of a phone";
  const initial = { ...SV.en.initial, playlists: SV.en.initial.playlists.map((t, i) => (SV.en.initial.plIds[i] === pid ? name : t)) };
  res.misc.wide = { name };
  for (const [k, q] of [["alone", "?pl=" + pid], ["beside", "?year=2025&pl=" + pid]]) {
    const m = watchPage(SV.en, "en", q, { initial, hold: true });
    await m.p.tick();
    res.misc.wide[k] = snap(m).applied;
  }
}
// the "Latest video" alone in its year, its playlist, its language, its kind and the known lengths (input.alone)
for (const [name, data] of Object.entries(input.alone)) {
  const got = (res.misc.alone = res.misc.alone || {})[name] = {};
  for (const lang of ["en", "es"]) {
    const s = serverSide(data, lang), solo = input.soloId, g = (got[lang] = { wc: s.wc, total: s.total, featured: s.featured, index: s.index, states: {} });
    const at = async (key, q, opts, steps) => {
      const m = watchPage(s, lang, q, opts);
      await m.p.tick();
      await apply(m, s, steps || []);
      g.states[key] = snap(m);
    };
    await at("none", "", {}, [["fetch"]]);
    await at("q", "?q=patience");
    await at("q_year", "?q=patience&year=2027");
    await at("q_lv", "?q=patience&lang=es");
    await at("year", "?year=2027#videos");
    await at("year_then_q", "?year=2027", {}, [["set", { q: "patience" }]]);
    await at("q_then_year", "?year=2027&q=patience", {}, [["set", { q: "" }]]);
    await at("year_weekly", "?year=2027&type=weekly");
    await at("year_fail", "?year=2027", { fail: true });
    await at("pl", "?pl=" + solo);
    await at("lv", "?lang=es");
    await at("video", "?type=video");
    await at("len", "?len=medium");
  }
}
// a La Viña video among the podcast's episodes (none yet): not AA Grapevine's Podcast by name
for (const lang of ["en", "es"]) {
  const s = serverSide({ ...input.data, items: input.data.items.concat(input.lvPodcast) }, lang);
  const v = s.index.items.find((x) => x.id === input.lvPodcast.extra.video_id);
  const m = watchPage(s, lang, "?type=video,short,weekly,podcast"), got = {};
  await m.p.tick();
  for (const q of input.lvPodcastNames) { m.set("q", q); got[q] = snap(m).ids; }
  (res.misc.lvPodcast = res.misc.lvPodcast || {})[lang] = { k: v.k, c: v.c, got };
}
// the titles that media.js reads for a date (its month-and-day expression), as the full list is prepared
{
  const m = watchPage(sv, "en", "", { hold: true });
  const read = vm.runInContext(`(() => { const read = [], was = String.prototype.replace;
    String.prototype.replace = function (a, b) {
      if (a instanceof RegExp && a.source.indexOf("(january") === 4 && a.source.indexOf("st|nd") !== -1 && String(this).trim()) read.push(String(this));
      return was.call(this, a, b); };
    return read; })()`, m.p.win);
  // (and every text it norms)
  const low = vm.runInContext(`(() => { const low = [], was = String.prototype.toLowerCase;
    String.prototype.toLowerCase = function () { low.push(String(this)); return was.call(this); };
    return low; })()`, m.p.win);
  m.c.fetchIndex();
  m.release();
  await m.p.tick();
  res.misc.readForDates = { read, ready: m.c.ready, low };
}
// the server's filters alone
{
  const items = filters.mediaItems(input.data, "videos");
  const id = (i) => (i ? i.extra.video_id : null);
  const kind = (i) => filters.mediaVideoKind(i);
  const pls = filters.mediaPlaylists(input.data, items, "en");
  res.misc.featured = { all: id(filters.mediaFeaturedVideo(items)),
                        noVideo: id(filters.mediaFeaturedVideo(items.filter((i) => kind(i) !== "video"))),
                        shortsOnly: id(filters.mediaFeaturedVideo(items.filter((i) => kind(i) === "short"))),
                        none: filters.mediaFeaturedVideo([]) };
  const noDur = items.map((i) => ({ ...i, extra: { ...i.extra, duration_sec: null } }));
  const english = items.filter((i) => i.category === "gv");
  res.misc.noDur = filters.mediaWatchCounts(noDur, pls).dur;
  res.misc.oneLang = filters.mediaWatchCounts(english, pls).langs;
  const spanish = items.filter((i) => i.category === "lv");
  res.misc.spanish = [spanish.length, filters.mediaWatchCounts(spanish, pls).langs,
                      filters.mediaWatchCounts(spanish, pls, filters.mediaFeaturedVideo(items)).langs];
  const mod = await imp("eleventy/filters/media.js");
  res.misc.exports = { kinds: mod.WATCH_KINDS, def: mod.WATCH_DEFAULT_KINDS };
}
// Listen (listBase is shared): as before
{
  const shows = { gv: { name: "AA Grapevine's Podcast", short: "Podcast", i: null }, wo: { name: "Grapevine Weekly Open", short: "Weekly Open", i: null } };
  const lv = { initial: { shows, latest: {}, items: input.eps.slice(0, 24) }, index: { shows, items: input.eps }, T: SV.en.T, total: input.eps.length, featured: "" };
  const a = watchPage(lv, "en", "", { component: "podcastPage" });
  await a.p.tick();
  const show = (m) => ({ status: m.c.statusText, filtering: m.c.filtering, hasMore: m.c.hasMore, fetched: m.fetched.length,
                         first: m.c.filtered.length ? m.c.filtered[0].id : "", n: m.c.filtered.length });
  res.misc.listen = { start: show(a) };
  a.set("sort", "old");
  await a.p.tick();
  res.misc.listen.old = show(a);
  a.set("sort", "new"); a.set("show", "wo"); a.set("season", "2");
  await a.p.tick();
  res.misc.listen.wo = { ...show(a), at: a.p.win.location.search };
  a.set("season", ""); a.set("show", "");
  res.misc.listen.cleared = a.p.win.location.search;
  a.set("q", "A.A. Grapevine´s");
  res.misc.listen.aa = show(a);
}
out(res);
"""


def listen_ep(i: int) -> dict:
    sh = "wo" if i % 4 == 0 else "gv"
    return {"id": f"pod:{sh}:e{i:02d}", "t": f"Episode {i}", "s": "", "d": f"2026-09-{28 - (i % 28):02d}", "du": 1800,
            "se": 2 if i % 8 == 0 else 1, "ep": i, "a": f"https://episodes.example.test/e{i:02d}.mp3", "sh": sh, "l": "en"}


# the official names, as a person types them: the kind's recordings each finds
OFFICIAL = {
    "weekly_gv": ["Grapevine Weekly Open AA Meeting", "grapevine weekly open meeting", "Grapevine Weekly Open", "The Grapevine Weekly Open AA Meeting recordings",
                  "reunión abierta semanal de AA de Grapevine",
                  # (second pass) with periods, the site's own "(en inglés)", a final period, quotes round it
                  "Grapevine Weekly Open A.A. Meeting", "Grapevine Weekly Open A. A. Meeting", "Grapevine Weekly Open (en inglés)",
                  "Grapevine weekly open meeting in English", "reunión en inglés", "Grapevine Weekly Open AA Meeting.",
                  "'Grapevine Weekly Open AA Meeting'", "‘Grapevine Weekly Open’ AA Meeting…",
                  "Reunión virtual abierta de Grapevine", "Grapevine Weekly Open AA Meeting - YouTube"],
    "weekly_lv": ["Reunión abierta semanal de Alcohólicos Anónimos de La Viña", "La Viña Weekly Open Meeting of Alcoholics Anonymous",
                  "La Vina's weekly open meeting", "La Viña Open Meeting (in Spanish)", "Reunión Abierta de La Viña",
                  "Reunión abierta semanal de A.A. de La Viña", "reunión abierta semanal de a.a de la viña.",
                  # (third pass) what YouTube and the site call its recordings; the site's "reunión virtual abierta"
                  "La Viña podcast", "podcast de La Viña", "el podcast de La Viña", "La Viña’s podcast", "podcasts of La Vina",
                  "Reunión virtual abierta de La Viña", "la reunion virtual abierta de La Vina", "el podcast de La Viña – YouTube"],
    "weekly": ["weekly open meeting", "Weekly Open AA Meeting", "reunión abierta semanal", "Reunión abierta semanal de Alcohólicos Anónimos",
               "Weekly open meeting recordings", "las grabaciones de las reuniones abiertas semanales"],
    "podcast": ["AA Grapevine's Podcast", "AA Grapevine’s Podcast", "aa grapevine podcast", "grapevine podcast", "el podcast de AA Grapevine",
                "los episodios del podcast de AA Grapevine",
                "A.A. Grapevine's Podcast", "AA Grapevine´s Podcast", "AA Grapevine`s Podcast", "AA Grapevine Podcasts", "podcasts",
                "AA Grapevine's Podcast.", "'AA Grapevine's Podcast'", "‘AA Grapevine’s Podcast’", "podcast de la Grapevine", "AA Grapevine’s Podcast — YouTube"],
}
# a date, or a recording's whole YouTube title with one → the recordings it finds
DATES = {
    "Grapevine Weekly Open AA Meeting, November 25, 2026": ["r41v0000003"],
    "Grapevine Weekly Open AA Meeting, 25 de noviembre de 2026": ["r41v0000003"],
    "Grapevine Weekly Open AA Meeting, March 4, 2017": ["r41v0000006"],
    "grapevine weekly open aa meeting 4 de marzo de 2017": ["r41v0000006"],
    "November 25": ["r41v0000003"], "25 november 2026": ["r41v0000003"], "25 de noviembre": ["r41v0000003"], "noviembre 25 de 2026": ["r41v0000003"],
    "November 25th, 2026": ["r41v0000003"], "noviembre": ["r41v0000003"], "november": ["r41v0000003"], "marzo 2017": ["r41v0000006"],
    # a whole date: not a day's first figure, another year, or a day that is only somewhere in the title
    # (second pass) a final period, a month written short, the card's Spanish title on either page
    "Grapevine Weekly Open AA Meeting, November 25, 2026.": ["r41v0000003"], "Grapevine Weekly Open A.A. Meeting, Nov. 25, 2026.": ["r41v0000003"],
    "Nov. 25": ["r41v0000003"], "25 nov. 2026": ["r41v0000003"], "25 de nov.": ["r41v0000003"], "mar 4": ["r41v0000006"],
    "Reunión del 25 de noviembre de 2026": ["r41v0000003"], "Meeting of November 25, 2026": ["r41v0000003"], "Nov. 24": [], "Dec. 25": [],
    "8 de agosto": ["r41v0000025"], "8 ago.": ["r41v0000025"], "September 17": ["r41v0000023"], "sept. 17": ["r41v0000023"],
    # …a title's month and number that are no written-out date ("May-Jun '17")
    "may 17": ["r41v0000035"], "jun 17": ["r41v0000035"], "May-Jun '17": ["r41v0000035"], "may-jun 17": ["r41v0000035"], "May 18": [],
    "mayo 17": [], "June 17": [], "17 de mayo": [], "may 17, 2017": [],
    # (third pass) …the everyday words beside a month or a date, whatever the title's language
    "noviembre de 2026": ["r41v0000003"], "de noviembre": ["r41v0000003"], "el 25 de noviembre": ["r41v0000003"], "en noviembre": ["r41v0000003"],
    "noviembre del 2026": ["r41v0000003"], "in November": ["r41v0000003"], "the 25th of November": ["r41v0000003"], "on November 25": ["r41v0000003"],
    "el 8 de agosto": ["r41v0000025"], "de agosto": ["r41v0000025"], "in August": ["r41v0000025"], "del 17 de septiembre": ["r41v0000023"],
    "the September 17": ["r41v0000023"], "el 24 de noviembre": [], "de octubre": [], "noviembre de 2025": [],
    # (last pass) …"en" and "la" where no name of a kind has them; a kind's own everyday word beside a month
    "en agosto": ["r41v0000025"], "la de agosto": ["r41v0000025"], "la del 17 de septiembre": ["r41v0000023"],
    "aa november": ["r41v0000003"], "the grapevine november": ["r41v0000003"], "aa agosto": [],
    # …and a title as a browser tab writes it
    "Grapevine Weekly Open AA Meeting, November 25, 2026 - YouTube": ["r41v0000003"],
    "God of My Misunderstanding [Season 11, Episode 22] - YouTube": ["r41v0000002"],
    "Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, Episodio 4] – YouTube": ["r41v0000001"],
    "Patience and Tolerance - YouTube": [FEATURED], "- YouTube": [], "Get the app YouTube": [],
    # (last pass) …with YouTube's count of notifications before it: only a tab's (the end says so), only in brackets
    "(3) Patience and Tolerance - YouTube": [FEATURED], " (12) Patience and Tolerance – YouTube ": [FEATURED],
    "(3) God of My Misunderstanding [Season 11, Episode 22] — YouTube": ["r41v0000002"],
    "(3) Grapevine Weekly Open AA Meeting, November 25, 2026 - youtube": ["r41v0000003"],
    "(3) Patience and Tolerance": [], "3 Patience and Tolerance - YouTube": [],
    "Patience (3) and Tolerance - YouTube": [], "(x) Patience and Tolerance - YouTube": [],
    "November 2, 2026": [], "2 de noviembre": [], "Grapevine Weekly Open AA Meeting, November 25, 2025": [], "March 20": [],
}
STATES = {
    "default": [("fetch", None)],
    "weekly": [("set", {"types": ["video", "short", "weekly"]})],
    "all_lv": [("set", {"types": list(KINDS), "vlang": "lv"})],
    "y2025": [("set", {"year": "2025"})],
    "y2017": [("set", {"year": "2017"})],
    "len_short": [("set", {"len": "short"})],
    "len_long_all": [("set", {"types": list(KINDS), "len": "long"})],
    "asl_all": [("set", {"types": list(KINDS), "pl": {"id": PL["asl"]}})],
    "steps_default": [("set", {"pl": {"id": PL["steps"]}})],
    "steps_all": [("set", {"types": list(KINDS), "pl": {"id": PL["steps"]}})],
    "q_season": [("set", {"q": "season 11"})],
    "q_temporada_all": [("set", {"types": list(KINDS), "q": "temporada 1"})],
    "q_e22": [("set", {"types": list(KINDS), "q": "s11 e22"})],
    "q_episodio": [("set", {"types": list(KINDS), "q": "Episodio 3"})],
    # (round 41 review) a season or an episode is a whole word, written any way the cards and titles write it
    "q_s1_all": [("set", {"types": list(KINDS), "q": "s1"})],
    "q_season1_old": [("set", {"types": list(KINDS), "q": "season 1", "sort": "old"})],
    "q_season11_old": [("set", {"types": list(KINDS), "q": "season 11", "sort": "old"})],
    "q_season2_all": [("set", {"types": list(KINDS), "q": "season 2"})],
    "q_episode1_all": [("set", {"types": list(KINDS), "q": "episode 1"})],
    "q_es_both": [("set", {"types": list(KINDS), "q": "temporada 1 episodio 4"})],
    "q_t1e4": [("set", {"types": list(KINDS), "q": "t1e4"})],
    "q_s01e04": [("set", {"types": list(KINDS), "q": "s01e04"})],
    "q_badge": [("set", {"types": list(KINDS), "q": "S11 · E22"})],
    "q_bracket": [("set", {"types": list(KINDS), "q": "[Season 10, Episode 3]"})],
    # …and the word alone: every numbered one (not only the titles that write it)
    "q_season_word": [("set", {"types": list(KINDS), "q": "season"})],
    "q_temporada_word": [("set", {"types": list(KINDS), "q": "Temporada"})],
    "q_episodio_word": [("set", {"types": list(KINDS), "q": "episodio"})],
    # …and a kind by its own words, both languages (its chip's, its badge's)
    "q_weekly_all": [("set", {"types": list(KINDS), "q": "weekly"})],
    "q_reunion_all": [("set", {"types": list(KINDS), "q": "reunión abierta"})],
    "q_podcast": [("set", {"q": "podcast"})],
    "q_podcast_all": [("set", {"types": list(KINDS), "q": "Episodios del podcast"})],
    # (round 41 review) …a word or its beginning, never a piece from inside one: "dios" is in "episodios del podcast"
    # (it found every podcast episode, and the default view's line said they were all hidden for it)
    "q_dios_podcast": [("set", {"types": ["podcast"], "q": "dios"})],
    "q_dios": [("set", {"q": "Dios"})],
    **{f"q_in_{w}": [("set", {"types": list(KINDS), "q": w})] for w in ("dios", "sod", "cast", "odcast", "anal", "bierta", "eekly", "eunion")},
    **{f"q_start_{w}": [("set", {"types": list(KINDS), "q": w})] for w in ("abierta", "semana", "episod", "reunion", "pod", "temp", "del")},
    # (round 41's live check) …and by its official names (the cards' titles leave them out), a recording by its whole
    # YouTube title with its date, in English or Spanish — and no more for a name's everyday words alone
    **{f"q_name_{k}_{i}": [("set", {"types": list(KINDS), "q": q})] for k, qs in OFFICIAL.items() for i, q in enumerate(qs)},
    "q_name_default": [("set", {"q": "Grapevine Weekly Open AA Meeting"})],
    "q_name_podcast_default": [("set", {"q": "AA Grapevine's Podcast"})],
    **{f"q_date_{i}": [("set", {"types": list(KINDS), "q": q})] for i, q in enumerate(DATES)},
    **{f"q_alone_{w}": [("set", {"types": list(KINDS), "q": w})] for w in ("aa", "grapevine", "de", "the", "alcoholics", "el", "recordings",
                                                                                                    "la", "on", "en", "virtual", "podcast", "youtube")},
    "q_meeting_on": [("set", {"types": list(KINDS), "q": "meeting on"})],
    # (an initial's full stop is the name's: "Ana R." is not every Ana; a word's is not)
    "q_initial": [("set", {"types": list(KINDS), "q": "Ana R."})],
    "q_stop": [("set", {"types": list(KINDS), "q": "Story. 28. Grew."})],
    **{f"q_month_{w}": [("set", {"types": list(KINDS), "q": w})] for w in ("set", "ago", "seti", "agos", "setiembre", "agosto", "august", "sept", "septiembre")},
    "q_grew": [("set", {"types": list(KINDS), "q": "I grew up in AA"})],
    "q_grew_dots": [("set", {"types": list(KINDS), "q": "grew up in a.a"})],
    "q_aa_meeting": [("set", {"types": list(KINDS), "q": "aa meeting"})],
    "q_aa_me": [("set", {"types": list(KINDS), "q": "aa me"})],
    "q_podcast_story": [("set", {"types": list(KINDS), "q": "el podcast de AA Grapevine: sober insurance"})],
    # (round 41's live check) the "Latest video" at the top of the page (FEATURED: "Patience and Tolerance"): a search
    # finds, lists and counts it like any other; without one the list leaves it out
    "q_latest": [("set", {"q": "Patience and Tolerance"})],
    "q_latest_lv": [("set", {"q": "patience", "vlang": "lv"})],
    "q_latest_weekly": [("set", {"q": "patience", "types": ["weekly"]})],
    "q_latest_pl": [("set", {"q": "patience", "pl": {"id": PL["asl"]}})],
    "q_latest_none": [("set", {"q": "patience", "year": "2025", "len": "long"})],
    "q_list": [("set", {"q": "america"})],
    "q_list_old": [("set", {"q": "america", "sort": "old"})],
    "q_list_az": [("set", {"q": "america", "sort": "az"})],
    "q_blank": [("fetch", None), ("set", {"q": "   "})],
    "q_dot": [("set", {"q": "·"})],
    "q_latest_then_none": [("set", {"q": "patience"}), ("set", {"q": ""}), ("set", {"pl": {"id": PL["asl"]}})],
    "q_latest_reset": [("set", {"q": "patience", "types": list(KINDS)}), ("reset", None)],
    "q_vina": [("set", {"q": "vina"})],
    "q_viña": [("set", {"q": "VIÑA"})],
    "combo": [("set", {"types": ["weekly", "podcast"], "vlang": "gv", "year": "2026", "sort": "old"})],
    "none": [("set", {"types": []})],
    "sort_long": [("set", {"sort": "long"})],
    "sort_short": [("set", {"sort": "short"})],
    "sort_az": [("set", {"sort": "az"})],
    "sort_az_all": [("set", {"types": list(KINDS), "sort": "az"})],
    "medium_lv_2025": [("set", {"vlang": "lv", "len": "medium", "year": "2025"})],
    "toggled": [("toggle", "weekly"), ("toggle", "podcast"), ("toggle", "video")],
}
ADDRESSES = {
    # query → (kinds, playlist key or "", vlang, year, len, sort, q, the address the page then shows)
    "": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?type=short#videos": (("short",), "", "", "", "", "new", "", "?type=short#videos"),
    "?type=weekly,podcast": (("weekly", "podcast"), "", "", "", "", "new", "", "?type=weekly,podcast"),
    "?type=podcast,weekly": (("weekly", "podcast"), "", "", "", "", "new", "", "?type=weekly,podcast"),
    "?type=WEEKLY": (("weekly",), "", "", "", "", "new", "", "?type=weekly"),
    "?type=weekly,bogus": (("weekly",), "", "", "", "", "new", "", "?type=weekly"),
    "?type=bogus": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?type=": ((), "", "", "", "", "new", "", "?type="),
    "?type=video,short": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?type=short,short,video": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?type=video,short,weekly,podcast": (KINDS, "", "", "", "", "new", "", "?type=video,short,weekly,podcast"),
    f"?pl={PL['asl']}#videos": (KINDS, "asl", "", "", "", "new", "", f"?pl={PL['asl']}#videos"),
    f"?pl={PL['asl']}&type=short": (("short",), "asl", "", "", "", "new", "", f"?pl={PL['asl']}&type=short"),
    f"?type=video,short&pl={PL['asl']}": (DEFAULT_KINDS, "asl", "", "", "", "new", "", f"?type=video,short&pl={PL['asl']}"),
    f"?type=video,short,weekly,podcast&pl={PL['asl']}": (KINDS, "asl", "", "", "", "new", "", f"?type=video,short,weekly,podcast&pl={PL['asl']}"),
    f"?pl={PL['gvwo']}": (("weekly",), "", "", "", "", "new", "", "?type=weekly"),
    f"?pl={PL['pod']}&type=short": (("podcast",), "", "", "", "", "new", "", "?type=podcast"),
    f"?pl={PL['lvwo']}&lang=es#videos": (("weekly",), "", "lv", "", "", "new", "", "?lang=es&type=weekly#videos"),
    "?pl=PLunknownaaaa": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?lang=es": (DEFAULT_KINDS, "", "lv", "", "", "new", "", "?lang=es"),
    "?lang=EN": (DEFAULT_KINDS, "", "gv", "", "", "new", "", "?lang=en"),
    "?lang=gv": (DEFAULT_KINDS, "", "gv", "", "", "new", "", "?lang=en"),
    "?lang=lv": (DEFAULT_KINDS, "", "lv", "", "", "new", "", "?lang=es"),
    "?lang=fr": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?year=2025": (DEFAULT_KINDS, "", "", "2025", "", "new", "", "?year=2025"),
    "?year=2017": (DEFAULT_KINDS, "", "", "2017", "", "new", "", "?year=2017"),
    "?year=1999": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?year=next": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?len=short": (DEFAULT_KINDS, "", "", "", "short", "new", "", "?len=short"),
    "?len=huge": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?sort=old": (DEFAULT_KINDS, "", "", "", "", "old", "", "?sort=old"),
    "?sort=az": (DEFAULT_KINDS, "", "", "", "", "az", "", "?sort=az"),
    "?sort=long": (DEFAULT_KINDS, "", "", "", "", "long", "", "?sort=long"),
    "?sort=short": (DEFAULT_KINDS, "", "", "", "", "short", "", "?sort=short"),
    "?sort=new": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?sort=random": (DEFAULT_KINDS, "", "", "", "", "new", "", ""),
    "?q=%20Step%202%20": (DEFAULT_KINDS, "", "", "", "", "new", "Step 2", "?q=Step+2"),
    "?q=" + "a" * 130: (DEFAULT_KINDS, "", "", "", "", "new", "a" * 120, "?q=" + "a" * 120),
    "?utm_source=qr&type=weekly#videos": (("weekly",), "", "", "", "", "new", "", "?utm_source=qr&type=weekly#videos"),
    "?type=weekly,podcast&lang=es&year=2026&len=long&sort=old&q=reuni%C3%B3n":
        (("weekly", "podcast"), "", "lv", "2026", "long", "old", "reunión",
         "?type=weekly,podcast&lang=es&year=2026&len=long&sort=old&q=reuni%C3%B3n"),
}
OLD_ADDRESSES = [("?len=short&sort=long", "nodur"), ("?sort=az", "nodur"), ("?year=1999", "noyears"), ("?q=patience", "nofeatured")]
WRITE_STEPS = [("set", {"types": ["video", "short", "weekly"]}), ("set", {"vlang": "lv"}), ("set", {"pl": {"id": PL["asl"]}}),
         ("set", {"year": "2025"}), ("set", {"len": "short"}), ("set", {"sort": "old"}), ("set", {"q": "step"}),
         ("set", {"types": list(KINDS)}), ("set", {"pl": ""}), ("reset", None)]
STEP_ADDRESSES = [
    "", "?type=video,short,weekly", "?type=video,short,weekly&lang=es",
    f"?type=video,short,weekly&lang=es&pl={PL['asl']}", f"?type=video,short,weekly&lang=es&pl={PL['asl']}&year=2025",
    f"?type=video,short,weekly&lang=es&pl={PL['asl']}&year=2025&len=short",
    f"?type=video,short,weekly&lang=es&pl={PL['asl']}&year=2025&len=short&sort=old",
    f"?type=video,short,weekly&lang=es&pl={PL['asl']}&year=2025&len=short&sort=old&q=step",
    f"?type=video,short,weekly,podcast&lang=es&pl={PL['asl']}&year=2025&len=short&sort=old&q=step",
    "?type=video,short,weekly,podcast&lang=es&year=2025&len=short&sort=old&q=step",
    "",
]
EARLY = [("lv", "?lang=es"), ("weekly", "?type=weekly"), ("old", "?sort=old"), ("y_medium", "?year=2026&len=medium"),
         ("q", "?q=story"), ("short_only", "?type=short"), ("plus_weekly", "?type=video,short,weekly"),
         ("weekly_2025", "?type=weekly&year=2025"), ("q_none", "?q=zzqqxx"), ("asl", f"?pl={PL['asl']}"),
         ("y2017", "?year=2017"),
         # (round 41 review) a search beside a kind the server left out or another order, two or three of language,
         # year and length together, a playlist beside a language
         ("podcast_q_none", "?type=podcast&q=zzqqxx"), ("old_q_none", "?sort=old&q=zzqqxx"), ("weekly_q", "?type=weekly&q=meeting"),
         ("all_q", "?type=video,short,weekly,podcast&q=story"), ("lv_y2025", "?lang=es&year=2025"),
         ("lv_y2025_medium", "?lang=es&year=2025&len=medium"), ("asl_lv", f"?pl={PL['asl']}&lang=es"),
         # a search that finds the "Latest video": alone, among the server's cards, in another order, beside another kind
         ("q_latest", "?q=patience"), ("q_among", "?q=e"), ("q_among_old", "?q=e&sort=old"), ("q_latest_weekly", "?type=weekly&q=patience"),
         ("q_latest_2025", "?year=2025&q=patience")]
# the addresses above whose list's length the page's counts give before the list is in (EARLY's other ones: a search,
# or a playlist beside a language, year or length — a lower bound, the server's cards it finds, and a most)
EARLY_KNOWN = ("lv", "weekly", "old", "y_medium", "short_only", "plus_weekly", "weekly_2025", "asl", "y2017", "lv_y2025",
               "lv_y2025_medium")


def facet_view(f: dict) -> dict:
    """A page's counts with string keys and no empty group (as JSON writes them)."""
    return {d: {str(k): v for k, v in (f.get(d) or {}).items()} for d in ("k", "c", "y", "len", "p")}


class _Client:
    r: dict | None = None

    @classmethod
    def get(cls, case: unittest.TestCase) -> dict:
        if _Client.r is None:
            _Client.r = run_js(case, CLIENT_JS, data={
                "data": FIXTURE, "i18nKeys": I18N_KEYS, "states": STATES, "addresses": list(ADDRESSES),
                "oldAddresses": OLD_ADDRESSES, "steps": WRITE_STEPS, "early": EARLY, "aslId": PL["asl"],
                "alone": {"newyear": NEWYEAR, "lone": LONE}, "soloId": SOLO["id"], "lvPodcast": LV_PODCAST,
                "lvPodcastNames": ["podcast", "AA Grapevine's Podcast", "el podcast de AA Grapevine", "grapevine podcast", "Un día a la vez"],
                "eps": [listen_ep(i) for i in range(40)]}, timeout=300)
        return _Client.r

    @staticmethod
    def model(r: dict, lang: str) -> Model:
        idx = r["server"][lang]["index"]
        return Model(idx["items"], idx["playlists"], r["server"][lang]["featured"], idx.get("pa"))

    @staticmethod
    def pl_index(r: dict, key: str) -> str:
        return str(r["server"]["en"]["initial"]["plIds"].index(PL[key])) if key else ""


class ServerFilters(unittest.TestCase):
    def setUp(self):
        self.r = _Client.get(self)

    def test_the_latest_video_is_the_newest_of_the_kind_video(self):
        f = self.r["misc"]["featured"]
        self.assertEqual(f["all"], FEATURED, "not the newer weekly recording, podcast episode or Short")
        self.assertEqual(f["noVideo"], "r41v0000001", "no story: the newest that is not a Short")
        self.assertEqual(f["shortsOnly"], "r41v0000007", "only Shorts: the newest")
        self.assertIsNone(f["none"])
        for lang in ("en", "es"):
            self.assertEqual(self.r["server"][lang]["featured"], FEATURED)

    def test_the_kinds_are_the_ones_meant(self):
        for v in self.r["server"]["en"]["index"]["items"]:
            self.assertEqual(v["k"], KIND_OF[v["id"]], v["t"])

    def test_the_default_view_is_videos_and_shorts_in_order(self):
        for lang in ("en", "es"):
            s = self.r["server"][lang]
            self.assertEqual(s["def"], DEFAULT_VIEW, lang)
            self.assertEqual((s["total"], len(DEFAULT_VIEW)), (30, 30))
            self.assertEqual([v["id"] for v in s["initial"]["items"]], DEFAULT_VIEW[:24], "the server's 24 cards")
            self.assertEqual([v["id"] for v in s["initial4"]["items"]], DEFAULT_VIEW[:24])

    def test_the_counts_chips_over_the_grid_menus_over_the_default_view(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                s, m = self.r["server"][lang], _Client.model(self.r, lang)
                _, want = m.view(State())
                wc = s["wc"]
                self.assertEqual(facet_view(wc), want, "the server's counts are the default view's facets")
                self.assertEqual(wc["k"], {"video": 25, "short": 5, "weekly": 3, "podcast": 3})
                self.assertEqual(wc["years"], ["2026", "2025", "2024", "2023", "2017"], "every year of the grid, newest first")
                self.assertNotIn("2017", wc["y"], "a year of hidden kinds only: no count until a chip shows it")
                self.assertEqual(wc["len"], {"short": 12, "medium": 11, "long": 4}, "299 s short, 300 and 1200 medium, 1201 long")
                self.assertEqual((wc["dur"], wc["langs"], wc["total"]), (True, {"gv": True, "lv": True}, 30))
                self.assertEqual((self.r["misc"]["noDur"], self.r["misc"]["oneLang"]), (False, {"gv": True, "lv": False}))
                # (last pass) the featured video the only English one: its button is there (test_the_latest_video_alone_
                # in_its_year has the only Spanish one)
                self.assertEqual(self.r["misc"]["spanish"], [sum(i["category"] == "lv" for i in ITEMS), {"gv": False, "lv": True}, {"gv": True, "lv": True}])
                init = s["initial"]
                self.assertEqual(init["counts"], {k: wc[k] for k in ("k", "c", "y", "len", "p")})
                self.assertEqual((init["years"], init["dur"]), (wc["years"], True))
                # (round 41 review) each kind's own counts (media.js holdRange): the model's, kind by kind; the
                # default kinds' together are the menus' counts
                self.assertEqual(init["byKind"], wc["byKind"])
                self.assertEqual(set(wc["byKind"]), set(KINDS))
                for k in KINDS:
                    _, fk = m.view(State(types=frozenset({k})))
                    self.assertEqual({d: {str(x): n for x, n in wc["byKind"][k][d].items()} for d in ("c", "y", "len", "p")},
                                     {d: fk[d] for d in ("c", "y", "len", "p")}, k)
                    # …and its language, year and length together (j: "lv|2025|medium"), from the videos themselves
                    joint: dict[str, int] = {}
                    for v in m.items:
                        if v["k"] == k:
                            key = f"{v['c']}|{year_of(v)}|{len_of(v.get('du'))}"
                            joint[key] = joint.get(key, 0) + 1
                    self.assertEqual(wc["byKind"][k]["j"], joint, k)

    def test_a_playlist_count_leaves_the_featured_video_out(self):
        pls = {p["id"]: p for p in self.r["server"]["en"]["pls"]}
        asl = pls[PL["asl"]]
        self.assertEqual(asl["count"], 8, "the playlist's own count: the featured video too")
        self.assertEqual(self.r["server"]["en"]["wc"]["p"][str(asl["i"])], 7, "the menu's: the grid's (it said one more)")
        self.assertNotIn(str(pls[PL["steps"]]["i"]), self.r["server"]["en"]["wc"]["p"], "podcast episodes only: 0 by default")

    def test_the_kind_playlists_are_the_chips(self):
        for lang in ("en", "es"):
            s = self.r["server"][lang]
            want = {PL["gvwo"]: "weekly", PL["lvwo"]: "weekly", PL["pod"]: "podcast"}
            self.assertEqual(s["initial"]["plKinds"], want, lang)
            self.assertEqual(s["initial4"]["plKinds"], want, "made with the old four arguments too")
            self.assertFalse({"counts", "years", "dur"} & set(s["initial4"]), "…which carry no counts")
            kind_i = {p["i"] for p in s["pls"] if p["kind"]}
            self.assertEqual(len(kind_i), 3)
            for v in s["index"]["items"]:
                self.assertFalse(kind_i & set(v.get("p") or []), f"{v['t']}: a kind playlist in its p")
            steps = next(p["i"] for p in s["pls"] if p["id"] == PL["steps"])
            self.assertEqual(next(v for v in s["index"]["items"] if v["id"] == "r41v0000004")["p"], [steps])

    def test_a_year_of_its_own_only_where_it_differs(self):
        idx = self.r["server"]["en"]["index"]
        self.assertEqual(len(idx["items"]), 37, "the index keeps every video: hidden kinds and the featured one too")
        ys = {v["id"]: v["y"] for v in idx["items"] if "y" in v}
        self.assertEqual(ys, {NEW_YEAR: 2025}, "New Year's Eve evening in Central time is 2025")
        self.assertTrue(next(v for v in idx["items"] if v["id"] == NEW_YEAR)["d"].startswith("2026-"))
        self.assertEqual(self.r["server"]["en"]["wc"]["y"]["2025"], 10, "nine of 2025, and New Year's Eve evening")

    def test_the_two_lists_of_kinds_agree(self):
        js = read("src", "assets", "js", "media.js")
        kinds = json.loads(re.search(r"var KINDS = (\[[^\]]*\]);", js).group(1))
        default = json.loads(re.search(r"var DEFAULT_KINDS = (\[[^\]]*\]);", js).group(1))
        self.assertEqual((kinds, default), (list(KINDS), list(DEFAULT_KINDS)), "media.js")
        self.assertEqual((self.r["misc"]["exports"]["kinds"], self.r["misc"]["exports"]["def"]), (list(KINDS), list(DEFAULT_KINDS)),
                         "eleventy/filters/media.js WATCH_KINDS / WATCH_DEFAULT_KINDS")
        # a kind's own words in the search (media.js KIND_WORDS): its chip's and its badge's, both languages
        kw = dict(re.findall(r'(\w+): "([^"]*)"', re.search(r"var KIND_WORDS = \{(.*?)\};", js, re.S).group(1)))
        for key, labels in (("weekly", ["media.kind_weekly", "media.kind_weekly_short"]), ("weekly_gv", ["media.show_short_weekly"]),
                            ("weekly_lv", ["media.show_short_weekly_lv"]),
                            ("podcast", ["media.kind_podcast", "media.kind_podcast_badge", "media.kind_podcast_short"])):
            for label in labels:
                for lang in ("en", "es"):
                    self.assertLessEqual(set(norm(WORDS[label][lang]).split()), set(norm(kw[key]).split()), f"{label} {lang} in KIND_WORDS.{key}")
        # …and its official names' words (media.js KIND_NAMES): the same as the model's (NAMES), and every word of the
        # names the cards' titles lose (eleventy/filters/media.js WO_PREFIXES) and of the labels that name a kind
        block = re.search(r"var KIND_NAMES = \{(.*?)\};", js, re.S).group(1)
        official = {k: "".join(re.findall(r'"([^"]*)"', v)) for k, v in re.findall(r'(\w+):((?:\s*"[^"]*"\s*\+?)+),', block)}
        self.assertEqual({k: set(norm(v).split()) for k, v in official.items()}, {k: set(norm(" ".join(v)).split()) for k, v in NAMES.items()})
        prefixes = json.loads(re.search(r"const WO_PREFIXES = (\[[^\]]*\]);", read("eleventy", "filters", "media.js")).group(1))
        self.assertTrue(prefixes)
        for name in prefixes:
            self.assertLessEqual(set(norm(name).split()), set(norm(official["weekly_gv"]).split()), name)
        for lang in ("en", "es"):
            for k in ("weekly_gv", "weekly_lv"):
                self.assertLessEqual(set(norm(WORDS["media.kind_meeting"][lang]).split()), set(norm(official[k]).split()), f"{k} {lang}")
        chips = re.findall(r'\{ k: "(\w+)", on: (true|false)', read("src", "pages", "watch.njk"))
        self.assertEqual(chips, [(k, "true" if k in DEFAULT_KINDS else "false") for k in KINDS], "watch.njk's chips")
        for key in ("media.hidden_both", "media.hidden_weekly", "media.hidden_podcast", "media.hidden_both_short",
                    "media.hidden_weekly_short", "media.hidden_podcast_short", "media.showing"):
            self.assertIn(key, I18N_KEYS, "the words media.js says are on the page")
            self.assertIn("T." + key.split(".")[1], js)


class ClientState(unittest.TestCase):
    def setUp(self):
        self.r = _Client.get(self)

    def test_the_menus_stay_folded_and_the_pills_name_them(self):
        # an address that chose a menu opened "More filters" by itself on a phone: Listen's La Viña playlist links
        # landed with no video on the screen. Folded now; a pill names each menu that is set, a tap takes it off.
        remove = json.loads(read("src", "_i18n", "library.json"))["library.remove_filter"]
        for q, got in self.r["addresses"].items():
            self.assertIs(got["first"]["moreOpen"], False, f"{q}: folded on arrival")
            s = got["first"]
            self.assertEqual([a["k"] for a in s["applied"]],
                             [k for k, on in (("year", s["year"]), ("len", s["len"]), ("sort", s["sort"] != "new"), ("pl", s["pl"] != "")) if on], q)
            self.assertEqual(s["menusSet"], len(s["applied"]), q)
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                r = self.r["misc"]["pills"][lang]
                name = {p["id"]: p["title"] for p in self.r["server"][lang]["pls"]}[PL["asl"]]
                words = {"year": word("media.filter_year", lang) + ": 2025",
                         "len": word("media.filter_length", lang) + ": " + word("media.len_short", lang),
                         "sort": word("media.sort", lang) + ": " + word("media.sort_old", lang),
                         "pl": word("media.filter_playlist", lang) + ": " + name}
                left = ["year", "len", "sort", "pl"]
                for dropped, s in zip([None, "sort", "year", "pl", "len"], r["all"]):
                    left = [k for k in left if k != dropped]
                    # (second pass) wide: a long one beside others — six lines in half the card's width, else
                    self.assertEqual(s["applied"], [{"k": k, "text": words[k], "remove": remove[lang].replace("{label}", words[k]),
                                                     "wide": len(left) > 1 and len(words[k]) > 40} for k in left])
                    self.assertEqual((s["menusSet"], s["moreOpen"]), (len(left), False))
                self.assertEqual(r["focus"], ["watch-more-toggle"] * 4, "the keyboard goes on from More filters")
                last = r["all"][-1]
                self.assertEqual((State.of(last), last["at"]), (State(), "#videos"),
                                 "all of them off: the default view (the playlist's link had turned every kind on)")
        # (second pass) a long name: beside another pill it has a row of its own (media.css .watch-set.is-wide)
        w = self.r["misc"]["wide"]
        self.assertEqual([(a["k"], a.get("wide"), w["name"] in a["text"]) for a in w["alone"] + w["beside"]],
                         [("pl", False, True), ("year", False, False), ("pl", True, True)])
        self.assertRegex(read("src", "assets", "css", "areas", "media.css"), r"\.watch-set\.is-wide \{ flex-basis: 100%; \}")
        for key in ("year", "length", "playlist"):
            self.assertIn(f"media.filter_{key}", I18N_KEYS)
        for key in [f"media.len_{b}" for b in ("short", "medium", "long")] + [f"media.sort_{s}" for s in ("old", "az", "long", "short")] + ["media.sort"]:
            self.assertIn(key, I18N_KEYS, "the pills' words are on the page")

    def test_every_state_against_the_model(self):
        for lang in ("en", "es"):
            m = _Client.model(self.r, lang)
            for name, s in self.r["states"][lang].items():
                with self.subTest(lang=lang, state=name):
                    st = State.of(s)
                    shown, facets = m.view(st)
                    self.assertEqual(s["ids"], [v["id"] for v in shown], "the list, in its order")
                    self.assertEqual(facet_view(s["facets"]), facets, "every count: the videos passing every other filter")
                    self.assertEqual(s["status"], word("media.showing", lang, n=min(24, len(shown)), total=len(shown)))
                    self.assertEqual(s["hidden"], m.hidden(st, facets, lang))
                    self.assertEqual(s["hiddenShort"], m.hidden(st, facets, lang, short=True), "a phone's words, the same counts")
                    self.assertEqual(s["filtering"], not st.default)
                    self.assertEqual(s["visible"], [v["id"] for v in shown][:24])

    def test_the_states_are_the_ones_set(self):
        s = self.r["states"]["en"]
        self.assertEqual((s["combo"]["types"], s["combo"]["vlang"], s["combo"]["year"], s["combo"]["sort"]),
                         (["weekly", "podcast"], "gv", "2026", "old"))
        self.assertEqual(s["asl_all"]["pl"], _Client.pl_index(self.r, "asl"))
        self.assertEqual(s["toggled"]["types"], ["short", "weekly", "podcast"], "three taps: weekly and podcast on, videos off")
        self.assertEqual(s["none"]["ids"], [], "no chip on: nothing")
        self.assertEqual(s["none"]["hidden"], "", "…and no line naming two of the four hidden kinds (the empty list says what to do)")
        self.assertEqual(s["default"]["ids"], DEFAULT_VIEW)

    def test_what_the_chips_reveal(self):
        s = self.r["states"]["en"]
        self.assertEqual(len(s["weekly"]["ids"]), 33)
        self.assertEqual(s["weekly"]["ids"][:2], ["r41v0000001", "r41v0000003"], "the newest recordings come first")
        self.assertEqual(s["weekly"]["hidden"], word("media.hidden_podcast", "en", n=3))
        self.assertEqual(s["default"]["hidden"], word("media.hidden_both", "en", w=3, p=3))
        self.assertEqual(self.r["states"]["es"]["default"]["hidden"], word("media.hidden_both", "es", w=3, p=3))
        self.assertEqual(s["all_lv"]["hidden"], "", "every kind on: nothing hidden")
        # a search that only a hidden kind answers: nothing shown, and the line says where it is
        self.assertEqual((s["q_season"]["ids"], s["q_season"]["hidden"]), ([], word("media.hidden_podcast", "en", n=1)))
        self.assertEqual(s["steps_default"]["ids"], [], "a playlist of podcast episodes, the default kinds")
        self.assertEqual(s["steps_all"]["ids"], ["r41v0000004", "r41v0000005"])

    def test_the_sorts(self):
        for lang in ("en", "es"):
            s = self.r["states"][lang]
            with self.subTest(lang=lang):
                self.assertEqual(s["sort_az"]["ids"][:3], ["r41v0000021", "r41v0000018", "r41v0000007"],
                                 "amor de grupo, Ánimo y fe, Get the app: case and accents ignored")
                titles = {v["id"]: v["t"] for v in self.r["server"][lang]["index"]["items"]}
                az = [titles[i] for i in s["sort_az"]["ids"]]
                self.assertLess(az.index("Step 2"), az.index("Step 10"), "numbers as numbers")
                du = {v["id"]: v.get("du") for v in self.r["server"][lang]["index"]["items"]}
                longest = [du[i] for i in s["sort_long"]["ids"]]
                self.assertEqual(longest[:2], [2500, 2500])
                self.assertEqual(longest[-3:], [None, None, None], "unknown lengths last")
                self.assertEqual([du[i] for i in s["sort_short"]["ids"]][:3], [45, 45, 45])
                self.assertEqual(s["sort_short"]["ids"][-1], s["sort_long"]["ids"][-1], "…last either way, newest first among them")
                self.assertEqual(s["combo"]["ids"], ["r41v0000003", "r41v0000002"], "2026's English recordings and episodes, oldest first")

    def test_length_and_year(self):
        s = self.r["states"]["en"]
        du = {v["id"]: v.get("du") for v in self.r["server"]["en"]["index"]["items"]}
        self.assertTrue(all(du[i] < 300 for i in s["len_short"]["ids"]))
        self.assertIn(299, [du[i] for i in s["len_short"]["ids"]])
        self.assertNotIn(300, [du[i] for i in s["len_short"]["ids"]])
        self.assertEqual({du[i] for i in s["len_long_all"]["ids"]}, {1201, 2500, 1500, 2000, 3353, 3600})
        self.assertIn(NEW_YEAR, s["y2025"]["ids"], "New Year's Eve evening in Central time")
        self.assertIn(NEW_YEAR, s["medium_lv_2025"]["ids"])
        self.assertEqual(s["y2017"]["ids"], [], "2017 has only a weekly recording")
        self.assertEqual(s["y2017"]["facets"]["k"], {"weekly": 1}, "…which its chip would show")

    def test_the_search(self):
        s = self.r["states"]["en"]
        self.assertEqual(s["q_e22"]["ids"], ["r41v0000002"], "s11 e22")
        self.assertEqual(s["q_episodio"]["ids"], ["r41v0000004"], "the Spanish words for an English episode's number")
        # (round 41 review) a season or an episode is a whole word: "temporada 1" is season 1 — not 11, 10 or 9's
        # episode 1, which the old search (each word anywhere) listed first
        self.assertEqual(s["q_temporada_all"]["ids"], ["r41v0000001"], "temporada 1: season 1 only")
        self.assertEqual(s["q_s1_all"]["ids"], ["r41v0000001"], "s1 is not s10 or s11")
        self.assertEqual(s["q_season1_old"]["ids"], ["r41v0000001"])
        self.assertEqual(s["q_season11_old"]["ids"], ["r41v0000002"], "season 11, oldest first: not every season's episode 11")
        self.assertEqual(s["q_season2_all"]["ids"], [], "no season 2 here: not 'season' and a 2 anywhere")
        self.assertEqual(s["q_episode1_all"]["ids"], ["r41v0000005"], "episode 1: not 22 or 3")
        for q in ("q_es_both", "q_t1e4", "q_s01e04"):
            self.assertEqual(s[q]["ids"], ["r41v0000001"], q)
        self.assertEqual(s["q_badge"]["ids"], ["r41v0000002"], "a card's own S11 · E22")
        self.assertEqual(s["q_bracket"]["ids"], ["r41v0000004"], "a title's [Season 10, Episode 3] as it reads")
        # the word alone (typed on its way to "temporada 2", or to see every numbered one): every video with a season
        # or an episode — not only the titles that write it (the English page found no "temporada" at all)
        items = _Client.model(self.r, "en").items
        with_se = {v["id"] for v in items if v.get("se") not in (None, "")}
        with_ep = {v["id"] for v in items if v.get("ep") not in (None, "")}
        self.assertTrue(with_se and with_ep)
        self.assertLessEqual(with_se, set(s["q_season_word"]["ids"]))
        self.assertLessEqual(with_se, set(s["q_temporada_word"]["ids"]))
        self.assertLessEqual(with_ep, set(s["q_episodio_word"]["ids"]))
        self.assertTrue(any("temporada" not in norm(v["t"]) for v in items if v["id"] in with_se),
                        "(a video whose title does not say temporada is among them)")
        # a kind by its own words (its chip's, its badge's), both languages: every one of that kind
        weekly = {i for i, k in KIND_OF.items() if k == "weekly"}
        podcast = {i for i, k in KIND_OF.items() if k == "podcast"}
        self.assertEqual(set(s["q_weekly_all"]["ids"]), weekly, "weekly: La Viña's Spanish-titled recording too")
        self.assertEqual(set(s["q_reunion_all"]["ids"]), weekly, "reunión abierta: Grapevine's English-titled ones too")
        self.assertEqual(set(s["q_podcast_all"]["ids"]), podcast, "the chip's own words")
        self.assertEqual((s["q_podcast"]["ids"], s["q_podcast"]["hidden"]), ([], word("media.hidden_podcast", "en", n=len(podcast))),
                         "the hidden line counts every podcast episode the search finds")
        self.assertEqual(s["q_vina"]["ids"], s["q_viña"]["ids"])
        self.assertIn(NEW_YEAR, s["q_vina"]["ids"], "found by its playlist's name, typed without the tilde")

    def test_the_official_names_find_their_recordings(self):
        # (round 41's live check) the cards' titles leave the show's name out ("Meeting of November 25, 2026") and the
        # two kinds' playlists are the chips: "Grapevine Weekly Open AA Meeting" found one video of 43, the whole title
        # with its date none, "AA Grapevine's Podcast" none of 271 — and the hidden line said as little
        weekly = {i for i, k in KIND_OF.items() if k == "weekly"}
        podcast = {i for i, k in KIND_OF.items() if k == "podcast"}
        want = {"weekly": weekly, "weekly_lv": {"r41v0000001"}, "weekly_gv": weekly - {"r41v0000001"}, "podcast": podcast}
        for lang in ("en", "es"):
            s = self.r["states"][lang]
            with self.subTest(lang=lang):
                for k, names in OFFICIAL.items():
                    for i, q in enumerate(names):
                        self.assertEqual(set(s[f"q_name_{k}_{i}"]["ids"]), want[k], q)
                self.assertEqual((s["q_name_default"]["ids"], s["q_name_default"]["hidden"]), ([], word("media.hidden_weekly", lang, n=2)),
                                 "the hidden line: both of them")
                self.assertEqual((s["q_name_podcast_default"]["ids"], s["q_name_podcast_default"]["hidden"]),
                                 ([], word("media.hidden_podcast", lang, n=len(podcast))))
                for i, (q, ids) in enumerate(DATES.items()):
                    self.assertEqual(s[f"q_date_{i}"]["ids"], ids, q)
                self.assertEqual(s["q_podcast_story"]["ids"], ["r41v0000005"], "a name beside a title's words: that episode")

    def test_a_month_of_the_other_language_from_its_fourth_letter(self):
        # (second pass) a date adds its month in both languages, found from any start: "set" found every September
        # recording through "setiembre", "ago" every August one through "agosto"
        for lang in ("en", "es"):
            s, m = self.r["states"][lang], _Client.model(self.r, lang)

            def holding(w):
                return {v["id"] for v in m.every if w in norm(" ".join([v.get("t") or "", v.get("o") or ""] + pl_names(v, m.names, m.alt)))}
            with self.subTest(lang=lang):
                for w in ("set", "ago"):
                    self.assertEqual(set(s[f"q_month_{w}"]["ids"]), holding(w), w)
                for w, vid in (("seti", 23), ("setiembre", 23), ("sept", 23), ("septiembre", 23), ("agos", 25), ("agosto", 25), ("august", 25)):
                    self.assertEqual(s[f"q_month_{w}"]["ids"], [f"r41v00000{vid}"], w)
                self.assertEqual((s["q_initial"]["ids"], s["q_stop"]["ids"]), (["r41v0000019"], ["r41v0000028"]))
                # "A.A." in a title is found as "AA", and typed either way
                self.assertEqual((s["q_grew"]["ids"], s["q_grew_dots"]["ids"]), (["r41v0000028"], ["r41v0000028"]))

    def test_a_list_older_than_the_page_still_finds_the_latest_video(self):
        # (second pass) a saved /videos-index.json without the "Latest video" yet: its title answered "Showing 0 of 0"
        eight = [i["extra"]["video_id"] for i in NEWEST_FIRST if ASL in i["extra"]["playlists"]]
        for lang in ("en", "es"):
            o = self.r["misc"]["older"][lang]
            with self.subTest(lang=lang):
                self.assertEqual((o["featured"], o["items"]), (FEATURED, 36))
                self.assertEqual((o["patience"]["ids"], o["patience"]["status"], o["patience"]["failed"]),
                                 ([FEATURED], word("media.showing", lang, n=1, total=1), False))
                asl = next(t for i, t in enumerate(o["playlists"]) if norm(t).startswith(("american", "lengua")))
                self.assertEqual(facet_view(o["patience"]["facets"])["p"], {str(o["playlists"].index(asl)): 1}, "its playlist's place in that list")
                self.assertEqual(o["card"], [[FEATURED, asl]])
                self.assertEqual((o["list"]["ids"], o["list_old"]["ids"]), (eight, eight[::-1]), "in its place, newest first")
                self.assertEqual((o["lv"]["ids"], facet_view(o["lv"]["facets"])["c"]), ([], {"gv": 1}))
                self.assertEqual((o["none"]["ids"], o["none"]["status"]), (DEFAULT_VIEW, word("media.showing", lang, n=24, total=30)),
                                 "without a search the list is as ever")

    def test_a_names_everyday_words_alone_find_no_more(self):
        # …without over-matching: a word of the names that is not the kind's own finds what the titles and playlists
        # hold, as before — beside a chip's word ("aa meeting") the kind too
        weekly = {i for i, k in KIND_OF.items() if k == "weekly"}
        for lang in ("en", "es"):
            s, m = self.r["states"][lang], _Client.model(self.r, lang)

            def holding(w):
                return {v["id"] for v in m.every if w in norm(" ".join([v.get("t") or "", v.get("o") or ""] + pl_names(v, m.names, m.alt)))}
            with self.subTest(lang=lang):
                for w in ("aa", "the", "alcoholics", "el", "recordings", "on", "en", "virtual", "youtube"):
                    self.assertEqual(set(s[f"q_alone_{w}"]["ids"]), holding(w), w)
                self.assertEqual(set(s["q_alone_la"]["ids"]), holding("la") | {"r41v0000001"}, "la: La Viña's badge, as before")
                self.assertEqual(set(s["q_alone_podcast"]["ids"]), {i for i, k in KIND_OF.items() if k == "podcast"},
                                 "podcast alone: not La Viña's recordings, which “el podcast de La Viña” finds")
                self.assertEqual(set(s["q_meeting_on"]["ids"]), weekly & holding("on"), "a date's everyday words only beside a month")
                self.assertEqual(set(s["q_alone_grapevine"]["ids"]), holding("grapevine") | {"r41v0000003", "r41v0000006"},
                                 "grapevine: its meeting's recordings by their badge, as before — not every podcast episode")
                self.assertEqual(set(s["q_alone_de"]["ids"]), holding("de") | {"r41v0000001"}
                                 | {i for i, k in KIND_OF.items() if k == "podcast"}, "de: La Viña's badge, “del” — as before")
                self.assertEqual(set(s["q_aa_meeting"]["ids"]), weekly)
                self.assertEqual(set(s["q_aa_me"]["ids"]), holding("aa") & holding("me"), "two letters of a chip's word are not it yet")

    def test_a_search_finds_the_latest_video(self):
        # (round 41's live check) the "Latest video" at the top of the page is left out of the list: a search for its
        # own title answered "Showing 0 of 0 / No videos match" under it
        for lang in ("en", "es"):
            s = self.r["states"][lang]
            with self.subTest(lang=lang):
                self.assertEqual((s["q_latest"]["ids"], s["q_latest"]["status"]), ([FEATURED], word("media.showing", lang, n=1, total=1)))
                f = facet_view(s["q_latest"]["facets"])
                asl = str(self.r["server"][lang]["initial"]["plIds"].index(PL["asl"]))
                self.assertEqual(f, {"k": {"video": 1}, "c": {"gv": 1}, "y": {"2026": 1}, "len": {"medium": 1}, "p": {asl: 1}},
                                 "every count has it: the chips', the languages', the menus'")
                self.assertEqual((s["q_latest_lv"]["ids"], facet_view(s["q_latest_lv"]["facets"])["c"]), ([], {"gv": 1}))
                self.assertEqual((s["q_latest_weekly"]["ids"], facet_view(s["q_latest_weekly"]["facets"])["k"]), ([], {"video": 1}))
                self.assertEqual((s["q_latest_pl"]["ids"], s["q_latest_none"]["ids"]), ([FEATURED], []))
                # among others, in its place: newest first, the oldest first, by title
                eight = [i["extra"]["video_id"] for i in NEWEST_FIRST if ASL in i["extra"]["playlists"]]
                self.assertEqual(len(eight), 8)
                self.assertEqual((s["q_list"]["ids"], s["q_list_old"]["ids"]), (eight, eight[::-1]))
                self.assertEqual(sorted(s["q_list_az"]["ids"]), sorted(eight))
                # no search (blank): left out, as ever — also after one
                for name in ("default", "q_blank", "q_latest_reset"):
                    self.assertEqual(s[name]["ids"], DEFAULT_VIEW, name)
                self.assertEqual(s["q_latest_then_none"]["ids"], [i for i in eight if i != FEATURED])
                self.assertEqual(len(s["q_dot"]["ids"]), len(DEFAULT_VIEW) + 1, "a search of no word: every video, it too")
        for sv in self.r["server"].values():
            self.assertEqual(sv["initial"]["featured"], next(v for v in sv["index"]["items"] if v["id"] == FEATURED),
                             "the page JSON's featured: the same compact form")
            self.assertNotIn("featured", sv["initial4"])

    def test_the_latest_video_alone_in_its_year(self):
        # (third pass) the menus were the grid's, which leaves the featured video out: in the first days of January the
        # Year menu had no option for the year a search counted it in (its playlist's, language's, kind's and length's
        # likewise), and ?year=2027 was dropped. Offered now, at 0 without a search; an empty list then says why
        for name in ("newyear", "lone"):
            for lang in ("en", "es"):
                a = self.r["misc"]["alone"][name][lang]
                idx, wc, states = a["index"], a["wc"], a["states"]
                m = Model(idx["items"], idx["playlists"], a["featured"], idx.get("pa"))
                with self.subTest(list=name, lang=lang):
                    self.assertEqual(wc["years"][0], "2027")
                    self.assertNotIn("2027", wc["y"], "without a search it is in no count")
                    self.assertEqual(sum(wc["y"].values()), a["total"], "the Year menu's counts: the list's")
                    self.assertEqual(facet_view(wc), m.view(State())[1])
                    for key, s in states.items():
                        if s["failed"]:
                            continue
                        shown, f = m.view(State.of(s))
                        self.assertEqual((s["ids"], facet_view(s["facets"])), ([v["id"] for v in shown], f), key)
                        self.assertLessEqual(set(f["y"]), set(wc["years"]), f"{key}: every year with a count has its option")
                        self.assertLessEqual(set(f["k"]), {k for k, on in wc["kinds"].items() if on}, f"{key}: …every kind its chip")
                        self.assertEqual((wc["langs"], wc["dur"]), ({"gv": True, "lv": True}, True), f"{key}: …the languages and the lengths")
                    one = [a["featured"]]
                    self.assertEqual((states["q"]["ids"], states["q"]["facets"]["y"]), (one, {"2027": 1}))
                    self.assertEqual((states["q_year"]["ids"], states["q_year"]["year"], states["q_year"]["at"]), (one, "2027", "?q=patience&year=2027"))
                    self.assertEqual((states["year_then_q"]["ids"], states["year_then_q"]["onlyLatest"]), (one, False))
                    # that year without a search (a link; a search emptied): the list has none of it, and says where it is
                    for key in ("year", "q_then_year"):
                        self.assertEqual((states[key]["ids"], states[key]["year"], states[key]["onlyLatest"]), ([], "2027", True), key)
                    self.assertEqual([k for k in ("none", "q", "q_year", "q_lv", "year_weekly", "year_fail") if states[k]["onlyLatest"]], [],
                                     "not otherwise: something in the list, another kind's chips, a list that did not load")
                    if name == "newyear":
                        self.assertEqual((states["pl"]["ids"], states["pl"]["onlyLatest"]), ([], True), "its playlist's link")
                        self.assertEqual([states[k]["onlyLatest"] for k in ("lv", "video", "len")], [False] * 3)
                    else:
                        self.assertEqual([(states[k]["ids"], states[k]["onlyLatest"]) for k in ("lv", "video", "len")], [([], True)] * 3)

    def test_a_la_vina_video_is_not_aa_grapevines_podcast(self):
        # (third pass) KIND_NAMES.podcast is AA Grapevine's: a La Viña video in that playlist is found by its chip's
        # word and its own title, not by that name
        for lang in ("en", "es"):
            p = self.r["misc"]["lvPodcast"][lang]
            with self.subTest(lang=lang):
                self.assertEqual((p["k"], p["c"]), ("podcast", "lv"))
                self.assertEqual([q for q, ids in p["got"].items() if "r41v0000400" in ids], ["podcast", "Un día a la vez"])
                self.assertEqual(p["got"]["AA Grapevine's Podcast"], [i["extra"]["video_id"] for i in NEWEST_FIRST if KIND_OF[i["extra"]["video_id"]] == "podcast"])

    def test_only_a_title_with_a_digit_and_a_month_is_read_for_a_date(self):
        # (third pass) the date expressions over every title made the list about twice as slow to prepare on a slow phone
        r = self.r["misc"]["readForDates"]
        self.assertTrue(r["ready"])
        titles = [t for v in self.r["server"]["en"]["index"]["items"] for t in (v.get("t"), v.get("o")) if t]
        dated = [t for t in titles if title_dates(t) != ([], [])]
        self.assertTrue(dated)
        self.assertLess(len(r["read"]), len(titles) / 2, "most titles have no date")
        self.assertGreaterEqual(len(r["read"]), len(dated))
        for text in r["read"]:
            self.assertTrue(re.search(r"\d", text) and any(re.search(rf"\b{w}\b", norm(text)) for w in MONTH_OF), text)

    def test_a_kinds_names_are_read_once(self):
        # (last pass) the long text of a kind's official names, and its chip's words, were norm'd again for every
        # recording and every episode of the list: the same few texts each time
        low = [set(norm(t).split()) for t in self.r["misc"]["readForDates"]["low"]]
        weekly = "weekly open meetings reuniones abiertas semanales"
        for text in [" ".join(n) for n in NAMES.values()] + [weekly, weekly + " viña's", "podcast podcasts episodes episodios"]:
            self.assertEqual(low.count(set(norm(text).split())), 1, text)

    def test_a_kind_word_is_found_from_its_start_only(self):
        # (round 41 review) the kind's words were found anywhere: "dios" (God, in many Spanish titles) is inside
        # "episodios del podcast", so /es/watch/?type=podcast&q=dios listed all 271 episodes (15 hold the word) and the
        # default view said 271 were hidden for it. A word the page adds is found from its start only; titles and
        # playlist names anywhere, as before.
        weekly = {i for i, k in KIND_OF.items() if k == "weekly"}
        podcast = {i for i, k in KIND_OF.items() if k == "podcast"}
        for lang in ("en", "es"):
            s, m = self.r["states"][lang], _Client.model(self.r, lang)

            def holding(w, kinds=KINDS):
                """the videos whose titles or playlists' names hold w (written here, not by the model)"""
                return [v["id"] for v in m.every if v["k"] in kinds and w in norm(" ".join(
                    [v.get("t") or "", v.get("o") or ""] + pl_names(v, m.names, m.alt)))]
            with self.subTest(lang=lang):
                self.assertEqual(s["q_dios_podcast"]["ids"], holding("dios", ("podcast",)), "dios: the titles that hold it")
                self.assertEqual(s["q_dios_podcast"]["ids"], [], "(none in the fixture: it found all three)")
                self.assertEqual((s["q_dios"]["ids"], s["q_dios"]["hidden"]), ([], ""), "no podcast episode hidden for it either")
                # a piece from inside a kind's word: only the titles and playlist names that hold it
                for w in ("dios", "sod", "cast", "odcast", "anal", "bierta", "eekly", "eunion"):
                    self.assertEqual(s[f"q_in_{w}"]["ids"], holding(w), w)
                self.assertEqual(s["q_in_bierta"]["ids"], ["r41v0000001"], "the one title that says abierta, not every recording")
                self.assertEqual(s["q_in_anal"]["ids"], ["r41v0000001"], "the title that says semanal, not every recording")
                self.assertEqual((s["q_in_eekly"]["ids"], s["q_in_cast"]["ids"], s["q_in_odcast"]["ids"], s["q_in_sod"]["ids"]),
                                 ([], [], [], []), "not from weekly, podcast, episodes")
                self.assertEqual(set(s["q_weekly_all"]["ids"]), weekly, "(weekly itself: every recording)")
                # …and from its start: every one of that kind (and the titles that hold the word)
                for w, kind in (("abierta", weekly), ("semana", weekly), ("reunion", weekly), ("pod", podcast), ("del", podcast)):
                    self.assertEqual(set(s[f"q_start_{w}"]["ids"]), kind | set(holding(w)), w)
                numbered = {v["id"] for v in m.items if v.get("se") not in (None, "") or v.get("ep") not in (None, "")}
                self.assertEqual(set(s["q_start_episod"]["ids"]), numbered | podcast, "episod: episode, episodio, episodes, episodios")
                self.assertEqual(set(s["q_start_temp"]["ids"]), {v["id"] for v in m.items if v.get("se") not in (None, "")} | set(holding("temp")),
                                 "temp: every one with a season")

    def test_the_default_view_and_load_more(self):
        f = self.r["flow"]
        self.assertEqual((f["start"]["filtering"], f["start"]["fetched"], f["start"]["at"]), (False, 0, ""),
                         "nothing to download for the default view")
        self.assertEqual(f["start"]["status"], "Showing 24 of 30")
        self.assertTrue(f["start"]["hasMore"])
        self.assertEqual(f["start"]["keep"], [True] * 24)
        # the full list in the background (the end of the list near): still the default view's numbers
        self.assertEqual((f["fetched"]["ready"], f["fetched"]["client"], f["fetched"]["total"], f["fetched"]["defTotal"]),
                         (True, False, 36, 30))
        self.assertEqual(f["fetched"]["status"], "Showing 24 of 30", "not the index's 36")
        self.assertTrue(f["fetched"]["hasMore"])
        self.assertEqual(facet_view(f["fetched"]["facets"]), facet_view(self.r["server"]["en"]["wc"]),
                         "media.js counts the default view as the server did")
        self.assertEqual((f["more"]["status"], f["more"]["hasMore"], f["more"]["visible"]), ("Showing 30 of 30", False, DEFAULT_VIEW))


class Address(unittest.TestCase):
    def setUp(self):
        self.r = _Client.get(self)

    def test_every_way_in(self):
        for q, (kinds, pl, vlang, year, ln, sort, text, at) in ADDRESSES.items():
            got = self.r["addresses"][q]
            with self.subTest(address=q):
                f = got["first"]
                self.assertEqual((f["types"], f["pl"], f["vlang"], f["year"], f["len"], f["sort"], f["q"]),
                                 (list(kinds), _Client.pl_index(self.r, pl), vlang, year, ln, sort, text))
                self.assertEqual(f["at"], at, "the address once read (unknown values dropped)")
                self.assertEqual(got["after"]["at"], at)
                default = (tuple(kinds), pl, vlang, year, ln, sort, text) == (DEFAULT_KINDS, "", "", "", "", "new", "")
                self.assertEqual(f["filtering"], not default)
                self.assertEqual(f["fetched"], 0 if default else 1, "the full list only for another view")

    def test_a_playlist_link_shows_every_kind_in_it(self):
        # Listen's La Viña card links /es/watch/?pl=<its playlist>#videos: every video of it, whatever its kind
        got = self.r["addresses"][f"?pl={PL['asl']}#videos"]["after"]
        m = _Client.model(self.r, "en")
        self.assertEqual(got["ids"], [v["id"] for v in m.view(State.of(got))[0]])
        self.assertEqual(len(got["ids"]), 7)
        weekly = self.r["addresses"][f"?pl={PL['gvwo']}"]["after"]
        self.assertEqual(set(weekly["ids"]), {"r41v0000001", "r41v0000003", "r41v0000006"},
                         "the Weekly Open playlist's link: the Weekly chip alone (both meetings' recordings)")

    def test_an_older_page_json(self):
        o = self.r["old"]
        self.assertEqual((o["?len=short&sort=long nodur"]["len"], o["?len=short&sort=long nodur"]["sort"],
                          o["?len=short&sort=long nodur"]["at"]), ("", "new", ""), "no lengths known: no length filter or sort")
        self.assertEqual((o["?sort=az nodur"]["sort"], o["?sort=az nodur"]["at"]), ("az", "?sort=az"))
        self.assertEqual((o["?year=1999 noyears"]["year"], o["?year=1999 noyears"]["at"]), ("1999", "?year=1999"),
                         "no years list: any year is taken")
        self.assertEqual((o["?q=patience nofeatured"]["ids"], o["?q=patience nofeatured"]["status"]), ([FEATURED], "Showing 1 of 1"),
                         "a page JSON from before its featured video: found once the full list is in")

    def test_the_filters_write_the_address_and_it_opens_the_same(self):
        self.assertEqual([s["at"] for s in self.r["steps"]], STEP_ADDRESSES)
        for s, t in zip(self.r["steps"], self.r["trips"]):
            with self.subTest(address=s["at"]):
                self.assertEqual(State.of(t), State.of(s))
                self.assertEqual(t["at"], s["at"], "read and written back unchanged")
                if t["ready"] == s["ready"]:
                    self.assertEqual(t["ids"], s["ids"])

    def test_leaving_a_playlist_the_link_opened(self):
        # (round 41 review) Listen's La Viña card opens a playlist with every kind on (?pl= without type); choosing
        # "All playlists" then gave every weekly recording and podcast episode — kinds the visitor never chose
        i = self.r["implied"]
        pid = PL["asl"]
        self.assertEqual((i["first"]["types"], i["first"]["at"]), (list(KINDS), f"?pl={pid}#videos"))
        self.assertEqual(State.of(i["left"]), State(), "All playlists: the default view")
        self.assertEqual((i["left"]["at"], i["left"]["filtering"]), ("#videos", False))
        self.assertEqual((i["toggled"]["types"], i["toggled"]["at"]), (["video", "short", "weekly"], f"?pl={pid}&type=video,short,weekly"))
        self.assertEqual((i["toggledLeft"]["types"], i["toggledLeft"]["at"]), (["video", "short", "weekly"], "?type=video,short,weekly"),
                         "a chip touched: the visitor's own kinds stay")
        self.assertEqual((i["menu"]["types"], i["menu"]["at"]), (list(DEFAULT_KINDS), f"?type=video,short&pl={pid}"))
        self.assertEqual((State.of(i["menuLeft"]), i["menuLeft"]["at"]), (State(), ""))
        # every kind chosen beside a playlist is written: the address opens that state again, and "All playlists"
        # there keeps the kinds as on the page that wrote it (it was rewritten ?pl= alone, which then went back to
        # the default)
        at = f"?type=video,short,weekly,podcast&pl={pid}"
        self.assertEqual((i["chosenAll"]["types"], i["chosenAll"]["at"]), (list(KINDS), at))
        self.assertEqual((State.of(i["reopened"]), i["reopened"]["at"]), (State.of(i["chosenAll"]), at))
        self.assertEqual((i["reopenedLeft"]["types"], i["reopenedLeft"]["at"]), (list(KINDS), "?type=video,short,weekly,podcast"))

    def test_a_chosen_option_shows_its_label(self):
        # (round 41 review) a closed menu shows its chosen option: its label alone ("Menos de 5 min (92)" was cut at
        # 320px with 150 % text; the status line says how many) — every other option with its count
        self.assertEqual(_Client.get(self)["misc"]["optText"], ["2026 (28)", "2026", "Under 5 min"])

    def test_the_reset_returns_to_the_default(self):
        f = self.r["flow"]
        self.assertEqual(f["busy"]["types"], ["weekly", "podcast"])
        self.assertTrue(f["busy"]["filtering"])
        r = f["reset"]
        self.assertEqual(State.of(r), State(), "the default — not every kind")
        self.assertEqual((r["filtering"], r["at"], r["shown"], r["status"]), (False, "#videos", 24, "Showing 24 of 30"))
        self.assertEqual(f["resetFocus"], "status", "the keyboard goes on from the status line")
        self.assertEqual(f["toggle"], {"fresh": True, "on": ["video", "short", "weekly"], "back": ["video", "short"], "filtering": False})


class BeforeTheList(unittest.TestCase):
    def setUp(self):
        self.r = _Client.get(self)

    def test_the_servers_cards_that_stay(self):
        init = self.r["server"]["en"]["initial"]["items"]
        e = self.r["early"]
        # (round 41 review) a narrowing filter, newest first: the server's cards the filter keeps in an unbroken run
        # from the first — each one where it already is in the final list (a card kept further down moved up into
        # the places of the ones hidden before it: "All Shorts" jumped as it opened)
        def run(flags):
            out, on = [], True
            for f in flags:
                on = on and f
                out.append(on)
            return out
        lv = [v["c"] == "lv" for v in init]
        self.assertEqual(e["lv"]["before"]["keep"], run(lv))
        self.assertEqual(e["y_medium"]["before"]["keep"], run([year_of(v) == "2026" and len_of(v["du"]) == "medium" for v in init]))
        shorts = [v["k"] == "short" for v in init]
        self.assertEqual(e["short_only"]["before"]["keep"], run(shorts))
        story = ["story" in v["t"].lower() for v in init]
        self.assertEqual(e["q"]["before"]["keep"], run(story))
        self.assertNotEqual(run(lv), lv, "(the fixture has La Viña cards after English ones: those no longer stay)")
        self.assertNotEqual(run(shorts), shorts, "(…and Shorts after videos)")
        self.assertEqual(e["weekly"]["before"]["keep"], [False] * len(init), "a kind the server left out: none")
        self.assertEqual(e["plus_weekly"]["before"]["keep"], [False] * len(init),
                         "…also beside the default kinds (its newer recordings come before the server's cards)")
        self.assertEqual(e["old"]["before"]["keep"], [False] * len(init), "another order: none")
        m = _Client.model(self.r, "en")
        # (round 41 review) the server's grid holds the room of as many cards as the list can have — never less (the
        # cards then pushed the page down), and for one filter whose count the server wrote, exactly that many (a
        # held 24 cards' room that a short list gave back pulled the footer up as far); a search by the cards it keeps
        wc = self.r["server"]["en"]["wc"]
        n = len(init)
        for name, got in e.items():
            if name.startswith("fail"):
                continue
            with self.subTest(hold=name):
                b, a = got["before"], got["after"]
                self.assertEqual((b["held"], a["held"]), (True, False), "held while the list loads, not after")
                fills = min(n, len(a["ids"]))
                self.assertGreaterEqual(b["most"], fills, "the most it can have: never less than the list fills")
                if name in EARLY_KNOWN:
                    self.assertEqual((b["slots"], b["most"]), (fills, fills), "known: exactly the list")
                else:       # unknown: the cards it surely has (the server's it finds), the rest up to the screen's foot
                    self.assertLessEqual(b["slots"], fills, "never more room surely held than the list fills")
        # one filter beside the kinds (a kind, a language, a year, a playlist's link, the order): exactly the list
        for name in ("weekly", "short_only", "lv", "old", "plus_weekly", "weekly_2025", "y2017", "asl"):
            self.assertEqual(e[name]["before"]["slots"], min(n, len(e[name]["after"]["ids"])), name)
        # (round 41 review) language, year and length together: exactly the list too (byKind.j) — each alone only
        # bounded it (Spanish and 2019 held 20 cards' room for 1)
        for name in ("y_medium", "lv_y2025", "lv_y2025_medium"):
            self.assertEqual(e[name]["before"]["slots"], len(e[name]["after"]["ids"]), name)
        self.assertLess(len(e["lv_y2025_medium"]["after"]["ids"]), min(wc["c"]["lv"], wc["y"]["2025"], wc["len"]["medium"]),
                        "(fewer than any one of the three counts)")
        # (round 41 review) a search beside a kind the server left out, or in another order: what it surely has is the
        # server's cards it finds — none here —, not 24 cards' room that an empty list then gave back
        self.assertEqual((e["podcast_q_none"]["before"]["slots"], e["podcast_q_none"]["before"]["most"]), (0, 3),
                         "?type=podcast&q=…: nothing surely, the three episodes at most")
        self.assertEqual((e["old_q_none"]["before"]["slots"], e["old_q_none"]["before"]["most"]), (0, n))
        self.assertEqual(e["weekly_q"]["before"]["slots"], 0, "the server has no weekly recording")
        self.assertGreater(len(e["weekly_q"]["after"]["ids"]), 0, "(…that the search then finds)")
        self.assertEqual(e["all_q"]["before"]["slots"], sum(story), "every kind: the server's cards it finds")
        asl = int(_Client.pl_index(self.r, "asl"))
        self.assertEqual(e["asl_lv"]["before"]["slots"], len([v for v in init if v["c"] == "lv" and asl in (v.get("p") or [])]),
                         "a playlist beside a language: the server's cards in both")
        self.assertEqual(e["weekly_2025"]["before"]["slots"], len(e["weekly_2025"]["after"]["ids"]),
                         "the weekly recordings of 2025: their own count (byKind), not 24 cards' room")
        self.assertEqual(e["asl"]["before"]["slots"], 7, "a playlist's link, every kind on: the playlist's videos")
        self.assertEqual(e["y2017"]["before"]["slots"], 0, "a year the default view does not have: nothing held")
        self.assertEqual(e["q"]["before"]["slots"], sum(story), "a search: the server's cards it finds (the list has those at least)")
        self.assertEqual(e["q_none"]["before"]["slots"], 0)
        for name, got in e.items():
            if name.startswith("fail"):
                continue
            with self.subTest(early=name):
                b, a = got["before"], got["after"]
                self.assertEqual((b["loading"], b["status"]), (True, ""), "the status waits (Loading…)")
                self.assertEqual(facet_view(b["facets"]), facet_view(self.r["server"]["en"]["wc"]), "the server's counts")
                # every card kept is exactly where it will be in the final list
                kept = [v["id"] for v, k in zip(init, b["keep"]) if k]
                self.assertEqual(kept, a["ids"][:len(kept)])
                shown, _ = m.view(State.of(a))
                self.assertEqual((a["loading"], a["ids"]), (False, [v["id"] for v in shown]))
                self.assertEqual(a["status"], word("media.showing", "en", n=min(24, len(shown)), total=len(shown)))

    def test_a_search_that_finds_the_latest_video(self):
        # its place in the final list is among the server's cards: those from there on do not stay (they would move
        # down one), and the room held counts it
        init = [v["id"] for v in self.r["server"]["en"]["initial"]["items"]]
        e = self.r["early"]
        at = 1                # (one Short is newer)
        self.assertEqual([i["extra"]["video_id"] for i in NEWEST_FIRST if i["extra"]["video_id"] in [FEATURED, *init]][at], FEATURED)
        self.assertEqual((e["q_latest"]["after"]["ids"], e["q_latest"]["before"]["keep"]), ([FEATURED], [False] * len(init)))
        self.assertEqual((e["q_latest"]["before"]["slots"], e["q_latest"]["before"]["most"]), (1, 24), "it surely has that one")
        among = e["q_among"]
        self.assertEqual((among["before"]["keep"], among["after"]["ids"][:2]), ([True] + [False] * (len(init) - 1), [init[0], FEATURED]))
        self.assertEqual((e["q_latest_weekly"]["before"]["slots"], e["q_latest_weekly"]["before"]["most"]), (0, 3), "not of those kinds")
        self.assertEqual((e["q_latest_2025"]["before"]["slots"], e["q_latest_2025"]["after"]["ids"]), (0, []))
        # the full list could not load: found all the same (the page JSON has it), in its place
        self.assertEqual((e["fail ?q=patience"]["failed"], e["fail ?q=patience"]["ids"], e["fail ?q=patience"]["status"]), (True, [FEATURED], "Showing 1 of 1"))
        has_e = {v["id"] for v in self.r["server"]["en"]["index"]["items"] if "e" in norm(" ".join([v["t"], v.get("o") or ""]
                 + [self.r["server"]["en"]["index"]["playlists"][i] for i in v.get("p") or []]))}
        order = [i for i in [init[0], FEATURED, *init[1:]] if i in has_e]
        self.assertEqual((e["fail ?q=e"]["ids"], e["fail ?q=e&sort=old"]["ids"]), (order, order[::-1]))
        self.assertNotIn(FEATURED, e["fail ?lang=es"]["ids"])

    def test_a_list_that_does_not_load(self):
        e = self.r["early"]
        init = self.r["server"]["en"]["initial"]["items"]
        w = e["fail ?type=weekly"]
        self.assertEqual((w["failed"], w["ids"], w["status"]), (True, [], "Showing 0 of 0"))
        lv = e["fail ?lang=es"]
        self.assertEqual(lv["ids"], [v["id"] for v in init if v["c"] == "lv"], "the filters work on the server's cards")
        self.assertEqual(facet_view(lv["facets"]), facet_view(self.r["server"]["en"]["wc"]))


class Listen(unittest.TestCase):
    def test_listen_as_before(self):
        li = _Client.get(self)["misc"]["listen"]
        self.assertEqual(li["start"], {"status": "Showing 24 of 40", "filtering": False, "hasMore": True, "fetched": 0,
                                       "first": "pod:wo:e00", "n": 24})
        self.assertEqual((li["old"]["filtering"], li["old"]["fetched"], li["old"]["n"], li["old"]["first"]),
                         (True, 1, 40, "pod:gv:e39"), "oldest first: the full list, reversed")
        self.assertEqual((li["wo"]["at"], li["wo"]["n"]), ("?show=wo&season=2", 5))
        self.assertEqual(li["cleared"], "")
        # (second pass) its search reads "A.A." and an accent key's apostrophe as Watch's does (norm): the podcast's 30
        self.assertEqual(li["aa"]["n"], 30)


# ------------------------------------------------------------------------------------------------- the built page
BUILD_JS = r"""
const os = await import("node:os");
process.env.ONLY = "watch.njk,media-index";
const { Eleventy } = await import("@11ty/eleventy");
const want = ["/watch/", "/es/watch/", "/videos-index.json", "/es/videos-index.json"];
const res = {};
for (const [name, dir] of Object.entries(input.dirs)) {
  process.env.MEDIA_DATA_DIR = dir;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r41-watch-"));
  try {
    const pages = await new Eleventy("src", tmp, { quietMode: true, configPath: "eleventy.config.js" }).toJSON();
    res[name] = Object.fromEntries(want.map((u) => [u, (pages.find((p) => p.url === u) || {}).content || ""]));
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}
out(res);
"""
EDGE = {"updated": "2026-12-01T12:00:00Z", "playlists": [],
        "items": [video(100 + i, f"Story of {i}", f"2026-0{i + 1}-10T12:00:00Z", "video", "en", None, []) for i in range(5)]}
PRELOAD = re.compile(r'i\.as = "image"; i\.href = "([^"]*)"; i\.fetchPriority = "high";')
YT_ID = re.compile(r"(?:v=|shorts/)([\w-]{11})")


def media_initial(html: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="media-initial">(.*?)</script>', html, re.S).group(1))


def root_attr(html: str, name: str) -> str:
    return re.search(r'x-data="videoPage"[^>]*\s' + name + r'="([^"]*)"', html).group(1)


def options(html: str, model: str) -> list[tuple[str, str, int, bool]]:
    """A menu's options (value, label, count, disabled on the server), the "All …" one left out."""
    sel = re.search(r'<select[^>]*x-model="' + model + r'"[^>]*>(.*?)</select>', html, re.S)
    out = []
    for o in re.finditer(r'<option value="([^"]+)" data-l="([^"]*)"[^>]*?:disabled="[^"]*"( disabled)?>([^<]*)</option>', sel.group(1)):
        out.append((o.group(1), unescape(o.group(2)), int(re.search(r"\((\d+)\)$", o.group(4)).group(1)), bool(o.group(3))))
    return out


class BuiltPage(unittest.TestCase):
    built: dict | None = None

    def setUp(self):
        if BuiltPage.built is None:
            tmp = Path(tempfile.mkdtemp(prefix="gv-r41-watch-data-"))
            try:
                dirs = {}
                for name, data in (("fixture", FIXTURE), ("edge", EDGE), ("newyear", NEWYEAR), ("lone", LONE)):
                    (tmp / name).mkdir()
                    (tmp / name / "videos.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    dirs[name] = str(tmp / name)
                BuiltPage.built = run_js(self, BUILD_JS, data={"dirs": dirs}, timeout=600)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        self.b = BuiltPage.built

    def test_the_featured_video_and_its_early_poster(self):
        for url in ("/watch/", "/es/watch/"):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                self.assertEqual(root_attr(html, "data-skip"), FEATURED)
                lyt = re.search(r'<lite-youtube videoid="([^"]+)" class="media-lyt"[^>]*style="background-image: url\(\'([^\']+)\'\);"', html)
                self.assertEqual(lyt.group(1), FEATURED)
                self.assertEqual(PRELOAD.search(html).group(1), lyt.group(2), "the poster asked for early is the one shown")

    def test_the_server_writes_the_default_view(self):
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                cards = re.findall(r'<article class="vid-card[^"]*"\s+x-data="\{ v: vidAt\((\d+)\) \}" x-show="keep\(v\)" :hidden="\1 >= limit">(.*?)</article>', html, re.S)
                self.assertEqual([int(i) for i, _ in cards], list(range(24)))
                ids = [YT_ID.search(re.search(r'data-share="([^"]+)"', c).group(1)).group(1) for _, c in cards]
                self.assertEqual(ids, DEFAULT_VIEW[:24], "the newest 24 videos and Shorts, the featured one left out")
                self.assertEqual([v["id"] for v in media_initial(html)["items"]], ids, "#media-initial: the same, in order")
                self.assertEqual(media_initial(html)["featured"]["id"], FEATURED, "…and the featured one, for a search")
                self.assertEqual(root_attr(html, "data-total"), "30")
                # (round 43: the number in a span of its own, test_r43_watch — its words are the same)
                self.assertEqual(unescape(re.sub(r"<[^>]+>", "", re.search(r'<span x-text="statusText">(.*?)</span><span x-show="loading', html).group(1))),
                                 word("media.showing", lang, n=24, total=30))
                stats = re.findall(r'<div class="hero-stat"><dt>(.*?)</dt><dd>(.*?)</dd></div>', html)
                self.assertEqual([v for _, v in stats], ["30", "3", "3"], "videos and Shorts, weekly recordings, podcast episodes")
                more = re.search(r'<button type="button" class="btn-secondary" x-show="hasMore"([^>]*)>', html)
                self.assertIsNotNone(more, "Load more (30 > 24)")
                self.assertNotIn("x-cloak", more.group(1))

    def test_the_chips_and_the_hidden_line(self):
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                chips = re.findall(r'aria-pressed="(true|false)" :aria-pressed="kindOn\(\'(\w+)\'\)\.toString\(\)" @click="toggleKind\(\'\w+\'\)">.*?'
                                   r'<span class="media-chip-n" x-text="n\(\'k\', \'\w+\'\)">(\d+)</span>', html, re.S)
                self.assertEqual(chips, [("true", "video", "25"), ("true", "short", "5"), ("false", "weekly", "3"), ("false", "podcast", "3")])
                self.assertIn('role="group" aria-labelledby="watch-kinds-label"', html)
                line = re.search(r'<p class="watch-hidden" x-show="hiddenText"( x-cloak)?>.*?<span class="watch-hidden-full" x-text="hiddenText">([^<]*)</span>'
                                 r'<span class="watch-hidden-short" x-text="hiddenShort">([^<]*)</span>', html, re.S)
                self.assertEqual((line.group(1), unescape(line.group(2)), unescape(line.group(3))),
                                 (None, word("media.hidden_both", lang, w=3, p=3), word("media.hidden_both_short", lang, w=3, p=3)))
                # (round 41 review) phones: the weekly and podcast chips' shorter words beside their own (media.css
                # shows one of the two), the label "Show" for screen readers only
                for k in ("weekly", "podcast"):
                    both = re.search(r"@click=\"toggleKind\('" + k + r"'\)\">.*?<span class=\"watch-kind-full\">([^<]*)</span>"
                                     r'<span class="watch-kind-short">([^<]*)</span> <span class="media-chip-n"', html, re.S)
                    self.assertEqual((unescape(both.group(1)), unescape(both.group(2))),
                                     (word(f"media.kind_{k}", lang), word(f"media.kind_{k}_short", lang)), k)

    def test_every_option_with_its_count(self):
        idx = json.loads(self.b["fixture"]["/videos-index.json"])
        m = Model([dict(v) for v in idx["items"] if v["id"] != FEATURED], idx["playlists"], alt=idx.get("pa"))
        _, f = m.view(State())
        html = self.b["fixture"]["/watch/"]
        self.assertEqual(options(html, "year"), [(y, y, f["y"].get(y, 0), not f["y"].get(y)) for y in ("2026", "2025", "2024", "2023", "2017")])
        self.assertEqual([(v, n, d) for v, _, n, d in options(html, "len")], [("short", 12, False), ("medium", 11, False), ("long", 4, False)])
        self.assertIn('<option value="long">', html.split('x-model="sort"', 1)[1].split("</select>", 1)[0], "the length sorts")
        pls = {label: (int(v), n, d) for v, label, n, d in options(html, "pl")}
        self.assertEqual(set(pls), {ASL, HIST, STEPS, SOBER}, "the kind playlists are the chips, not options")
        for label, (i, n, d) in pls.items():
            self.assertEqual((n, d), (f["p"].get(str(i), 0), not f["p"].get(str(i))), label)
        self.assertEqual(pls[ASL][1:], (7, False))
        self.assertEqual(pls[STEPS][1:], (0, True))
        # the chosen option says its label alone (media.js optText's third argument)
        self.assertIn('''x-text="optText($el.dataset.l, n('y', '2026'), year === '2026')"''', html)
        self.assertIn('''x-text="optText($el.dataset.l, n('len', 'short'), len === 'short')"''', html)
        self.assertRegex(html, r'''x-text="optText\(\$el\.dataset\.l, n\('p', (\d+)\), pl === '\1'\)"''')

    def test_the_latest_video_alone_in_its_year(self):
        # (third pass) its year, playlist, language, kind and length are offered, at 0 (disabled, the menus) without a search
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            with self.subTest(url=url):
                html = self.b["newyear"][url]
                years = options(html, "year")
                self.assertEqual(years[0], ("2027", "2027", 0, True))
                self.assertEqual([y for y, *_ in years], ["2027", "2026", "2025", "2024", "2023", "2017"])
                self.assertEqual(sum(n for _, _, n, _ in years), int(root_attr(html, "data-total")), "the counts: the list's")
                self.assertIn((0, True), [(n, d) for _, label, n, d in options(html, "pl") if label == "Only One"])
                self.assertEqual(media_initial(html)["years"], [y for y, *_ in years], "an address may name it")
                html = self.b["lone"][url]
                self.assertEqual(re.findall(r"toggleKind\('(\w+)'\)", html), ["video", "short"])
                self.assertEqual(re.findall(r"x-text=\"n\('k', '\w+'\)\">(\d+)<", html), ["0", "5"])
                self.assertEqual(re.findall(r"x-text=\"n\('c', '(\w+)'\)\">(\d+)<", html), [("gv", "5"), ("lv", "0")])
                self.assertEqual([(v, n, d) for v, _, n, d in options(html, "len")], [("short", 0, True), ("medium", 0, True), ("long", 0, True)])
                # the empty list's two messages, one at a time: the second when it leaves only that video out
                box = html.split("data-watch-empty>", 1)[1].split("media.reset_filters", 1)[0]
                self.assertRegex(box, r'<div x-show="!onlyLatest"><div class="empty-state">')
                self.assertRegex(box, r'<div x-show="onlyLatest" x-cloak><div class="empty-state">')
                for key in ("media.no_match_videos", "media.only_latest", "media.only_latest_help"):
                    self.assertEqual(unescape(html).count(word(key, lang)), 1, key)
                self.assertRegex(box, r'<a class="btn-secondary btn-sm mt-4" href="#featured-video-title">' + word("media.latest_video", lang) + "</a>")
                self.assertIn('id="featured-video-title"', html)

    def test_the_filters_need_javascript(self):
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            html = self.b["fixture"][url]
            self.assertRegex(html, r'<div class="card watch-filters[^"]*" data-js-only>')
            ns = re.search(r"<noscript><p[^>]*>(.*?)</p></noscript>", html, re.S)
            self.assertIsNotNone(ns, url)
            self.assertIn(unescape(word("media.noscript_videos", lang)), unescape(ns.group(1)))
            self.assertIn('<a class="link" href="https://www.youtube.com/', ns.group(1))

    def test_the_review_fixes_in_the_markup(self):
        common = json.loads(read("src", "_i18n", "common.json"))
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                # phones: the Year / Length / Sort / Playlist menus fold behind "More filters" (media.css: below 640px)
                self.assertRegex(html, r'<button type="button" class="btn-ghost btn-sm watch-more-toggle" @click="moreOpen = !moreOpen" '
                                       r':aria-expanded="moreOpen\.toString\(\)" aria-expanded="false" aria-controls="watch-fields">')
                self.assertIn(word("media.more_filters", lang), html)
                self.assertIn("<div class=\"watch-fields\" id=\"watch-fields\" :class=\"moreOpen && 'is-open'\">", html)
                # …and while they are folded, a pill for each one that is set (media.js applied), beside the button
                self.assertRegex(html, r'<template x-for="f in moreOpen \? \[\] : applied" :key="f\.k">\s*<button type="button" class="watch-set" '
                                       r':class="f\.wide && \'is-wide\'" @click="drop\(f\.k\)" :aria-label="f\.remove"><span x-text="f\.text"></span><svg')
                # …the line under the heading without its sentence on the filters right below it, on a phone (second
                # pass: one line whose sentence hides — it was written twice, and a reader mode read both)
                self.assertIn(f'{word("media.all_videos_sub", lang)} <span class="watch-sub-filters">{word("media.all_videos_sub_filters", lang)} </span>'
                              f'{word("media.all_videos_sub_play", lang)}</p>', html)
                for k in ("media.all_videos_sub", "media.all_videos_sub_filters", "media.all_videos_sub_play"):
                    self.assertEqual(html.count(word(k, lang)), 1, f"{k}: once on the page")
                # the server's grid and the browser's change places in one frame (not x-show, a frame later)
                self.assertRegex(html, r'<div class="grid-cards watch-cards[^"]*" data-watch-ssr data-watch-fill :hidden="client">')
                self.assertNotIn('x-show="!client"', html)
                self.assertIn('x-ref="cards" x-show="visible.length"', html)
                # "Loading…" alone while the status waits — never a lone " · " before it
                self.assertIn('<span x-show="loading && statusText" x-cloak> · </span><span x-show="loading" x-cloak>'
                              + common["common.loading"][lang] + "</span>", html)
                # "Inglés" on /es/ is a Spanish word: no lang="en" on it ("Español" is Spanish on both pages)
                en_btn = re.search(r"<button[^>]*@click=\"vlang = vlang === 'gv' \? '' : 'gv'\"[^>]*>", html).group(0)
                self.assertNotIn(" lang=", en_btn)
                self.assertRegex(html, r"@click=\"vlang = vlang === 'lv' \? '' : 'lv'\" lang=\"es\">")
                # the weekly open meetings' card: their recordings are here, behind their chip
                self.assertIn(word("media.weekly_text_grid", lang), unescape(html))
                self.assertNotIn(word("media.weekly_text", lang), unescape(html))
                # (round 41 review) …named in words the chip says at every width: a phone's chip reads "Open meetings 47"
                # / "Reuniones abiertas 47", not the “Weekly open meetings” the card quoted
                quoted = re.findall(r"[“«]([^”»]+)[”»]", word("media.weekly_text_grid", lang))
                self.assertEqual(quoted, [word("media.kind_weekly_short", lang)], "the phone chip's words")
                self.assertIn(quoted[0].lower(), word("media.kind_weekly", lang).lower(), "…inside the wider chip's too")
                # (round 41 review) the search's hint fits a 320px phone (the browser check measures it); the label for
                # screen readers says all that can be searched
                box = re.search(r'<label class="relative block flex-1">\s*<span class="sr-only">([^<]*)</span>.*?placeholder="([^"]*)"', html, re.S)
                self.assertEqual((unescape(box.group(1)), unescape(box.group(2))),
                                 (word("media.search_videos", lang), word("media.search_videos_ph", lang)))
                self.assertLessEqual(len(box.group(2)), 20, "a short hint")
                # (round 41 review) a card's text block never wider than its card (a long Spanish date · playlist line
                # cut the Share button at 320px); an empty list's message can keep the room the grid held
                self.assertEqual(len(re.findall(r'<div class="vid-body flex min-w-0 max-w-full ', html)), 25, "24 cards and the template's")
                self.assertIn('<div x-show="client && !filtered.length" x-cloak data-watch-empty>', html)

    def test_the_index_keeps_every_video(self):
        for url in ("/videos-index.json", "/es/videos-index.json"):
            items = json.loads(self.b["fixture"][url])["items"]
            self.assertEqual(len(items), 37, url)
            self.assertEqual({v["k"] for v in items}, set(KINDS))

    def test_a_small_channel_of_one_kind(self):
        html = self.b["edge"]["/watch/"]
        self.assertEqual(root_attr(html, "data-total"), "4")
        self.assertEqual(re.findall(r"toggleKind\('(\w+)'\)", html), ["video"], "only the kinds the channel has")
        self.assertNotIn('x-model="len"', html, "no lengths known: no Length menu")
        self.assertNotIn('<option value="long">', html, "…nor the length sorts")
        self.assertNotIn("vlang === 'gv'", html, "one language: no Language buttons")
        self.assertRegex(html, r'<p class="watch-hidden" x-show="hiddenText" x-cloak>.*?<span class="watch-hidden-full" x-text="hiddenText"></span>'
                               r'<span class="watch-hidden-short" x-text="hiddenShort"></span>')
        self.assertNotIn('@click="more()"', html, "four videos: no Load more")
        self.assertIs(media_initial(html)["dur"], False)


# ------------------------------------------------------------------------------------------------- the day's videos
REAL_JS = WATCH_JS + r"""
let data = null;
try { data = JSON.parse(fs.readFileSync("data/site/videos.json", "utf8")); } catch (e) { data = null; }
if (!data || !Array.isArray(data.items) || !filters.mediaItems(data, "videos").length) { out(null); }
else {
  const res = {};
  for (const lang of ["en", "es"]) {
    const sv = serverSide(data, lang);
    const m = watchPage(sv, lang, "");
    await m.p.tick();
    const start = snap(m);
    await apply(m, sv, [["fetch"]]);
    const fetched = snap(m);
    const kinds = {};
    for (const [id, kind] of Object.entries(sv.initial.plKinds)) {
      const k = watchPage(sv, lang, "?pl=" + encodeURIComponent(id));
      await k.p.tick();
      kinds[id] = { want: kind, ...snap(k) };
    }
    // a kind by its own words (every kind on): how many of each kind the search finds
    const words = {};
    for (const q of ["weekly", "reunión abierta", "podcast"]) {
      const w = watchPage(sv, lang, "?type=video,short,weekly,podcast&q=" + encodeURIComponent(q));
      await w.p.tick();
      words[q] = snap(w).facets.k;
    }
    // (round 41 review) a piece from inside a kind's word, or a word's start: the videos found (every kind on), and
    // "dios" among the podcast episodes and in the default view (its hidden line)
    const pieces = {};
    for (const q of input.pieces) {
      const w = watchPage(sv, lang, "?type=video,short,weekly,podcast&q=" + encodeURIComponent(q));
      await w.p.tick();
      const sn = snap(w);
      pieces[q] = { ids: sn.ids, q: sn.q, types: sn.types };
    }
    // an official name, a recording's whole YouTube title (every kind on): what each finds
    const all = watchPage(sv, lang, "?type=video,short,weekly,podcast");
    await all.p.tick();
    const typed = {};
    const titles = [];
    for (const i of data.items) for (const t of [i.title, ((i.i18n || {}).title || {}).es]) if (t && /^Grapevine Weekly Open AA Meeting, /.test(t)) titles.push([i.extra.video_id, t]);
    for (const q of [...input.names, ...titles.map((x) => x[1])]) {
      all.set("q", q);
      const sn = snap(all);
      typed[q] = { ids: sn.ids, q: sn.q, types: sn.types, facets: sn.facets };
    }
    // the "Latest video" by a word of its title (the longest: in any title, whatever the day's is)
    const lt = watchPage(sv, lang, "?type=video,short,weekly,podcast");
    await lt.p.tick();
    lt.set("q", (((sv.index.items.find((v) => v.id === sv.featured) || {}).t || "").match(/\p{L}{3,}/gu) || [""]).sort((a, b) => b.length - a.length)[0]);
    const latest = snap(lt);
    const dp = watchPage(sv, lang, "?type=podcast&q=dios");
    await dp.p.tick();
    const dd = watchPage(sv, lang, "?q=dios");
    await dd.p.tick();
    const dios = { podcast: snap(dp).ids, hidden: snap(dd).hidden, facets: snap(dd).facets };
    res[lang] = { wc: sv.wc, total: sv.total, featured: sv.featured, initial: sv.initial.items.map((v) => v.id),
                  kinds_in: sv.initial.items.map((v) => v.k), start, fetched, kinds, words, pieces, dios, typed, titles, latest,
                  index: { items: sv.index.items, playlists: sv.index.playlists, pa: sv.index.pa } };
  }
  out(res);
}
"""


# pieces from inside a kind's words (both languages: episodes, episodios, podcast, semanales, abiertas, weekly) and
# words' starts, searched with every kind on (RealData)
REAL_PIECES = ["dios", "sod", "cast", "anal", "bierta", "eekly", "semana", "abierta", "episod", "reunion", "open", "del"]


REAL_ALONE = ["aa", "grapevine", "meeting", "the", "de", "aa meeting", "podcast de dios"]
# a recording's YouTube title whose date the page can read ("…, November 25, 2026 [Season 2, Episode 22]")
DATED_TITLE = re.compile(r"Grapevine Weekly Open AA Meeting, (?:[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,2} de [a-z]+ de \d{4})(?: \[(?:Season|Temporada) \d+, (?:Episode|Episodio) \d+\])?")


class RealData(unittest.TestCase):
    r: dict | None = None

    def setUp(self):
        if RealData.r is None:
            RealData.r = run_js(self, REAL_JS, data={"i18nKeys": I18N_KEYS, "pieces": REAL_PIECES,
                                                     "names": [q for qs in OFFICIAL.values() for q in qs] + REAL_ALONE}, timeout=300) or {}
        if not RealData.r:
            self.skipTest("no videos in the day's data")

    def test_the_server_and_media_js_count_alike(self):
        for lang, r in RealData.r.items():
            with self.subTest(lang=lang):
                self.assertTrue(set(r["kinds_in"]) <= set(DEFAULT_KINDS), "the server's cards: videos and Shorts")
                self.assertNotIn(r["featured"], r["initial"])
                self.assertEqual(r["start"]["status"], word("media.showing", lang, n=min(24, r["total"]), total=r["total"]))
                f = r["fetched"]
                self.assertEqual(facet_view(f["facets"]), facet_view(r["wc"]), "the counts, once the full list is in")
                self.assertEqual(f["ids"][:len(r["initial"])], r["initial"], "the server's cards are the top of the list")
                self.assertEqual(len(f["ids"]), r["total"])
                self.assertEqual(f["status"], r["start"]["status"])

    def test_each_kind_playlist_shows_its_kind_alone(self):
        for lang, r in RealData.r.items():
            for pid, k in r["kinds"].items():
                with self.subTest(lang=lang, playlist=pid):
                    self.assertEqual((k["types"], k["pl"], k["at"]), ([k["want"]], "", f"?type={k['want']}"))
                    self.assertEqual(len(k["ids"]), r["wc"]["k"].get(k["want"], 0))

    def test_a_kind_is_found_by_its_own_words(self):
        # (round 41 review) "weekly" found 4 of 47 weekly recordings (the La Viña ones whose titles say so); the chip's
        # and the badge's words, both languages, are in every one of that kind's search text now
        for lang, r in RealData.r.items():
            with self.subTest(lang=lang):
                for q, kind in (("weekly", "weekly"), ("reunión abierta", "weekly"), ("podcast", "podcast")):
                    self.assertEqual(r["words"][q].get(kind, 0), sum(v["k"] == kind for v in r["index"]["items"]), q)

    def test_the_latest_video_is_found(self):
        # (round 41's live check) the title of the "Latest video" at the top of the page: "Showing 0 of 0"
        for lang, r in RealData.r.items():
            with self.subTest(lang=lang):
                self.assertNotIn(r["featured"], r["fetched"]["ids"], "without a search it is not in the list")
                latest = next((v for v in r["index"]["items"] if v["id"] == r["featured"]), None)
                if latest and year_of(latest):
                    self.assertIn(year_of(latest), r["wc"]["years"], "its year is in the menu, whatever the day")
                s = r["latest"]
                if not s["q"]:
                    continue        # (a title of no word)
                self.assertIn(r["featured"], s["ids"], s["q"])
                m = Model(r["index"]["items"], r["index"]["playlists"], r["featured"], r["index"].get("pa"))
                shown, facets = m.view(State.of(s))
                self.assertEqual((s["ids"], facet_view(s["facets"])), ([v["id"] for v in shown], facets))

    def test_an_official_name_finds_every_recording(self):
        # (round 41's live check) "Grapevine Weekly Open AA Meeting" found 1 of 43, "AA Grapevine's Podcast" 0 of 271, a
        # recording's whole title with its date none; and what every search finds is the model's answer
        for lang, r in RealData.r.items():
            with self.subTest(lang=lang):
                items = r["index"]["items"]
                m = Model(items, r["index"]["playlists"], r["featured"], r["index"].get("pa"))
                for q, got in r["typed"].items():
                    self.assertEqual(got["ids"], [v["id"] for v in m.view(State.of({**got, "vlang": "", "pl": "", "year": "",
                                                                                    "len": "", "sort": "new"}))[0]], q)
                kind = {"weekly": lambda v: v["k"] == "weekly", "weekly_gv": lambda v: v["k"] == "weekly" and v.get("w") != "lv",
                        "weekly_lv": lambda v: v["k"] == "weekly" and v.get("w") == "lv", "podcast": lambda v: v["k"] == "podcast" and v["c"] != "lv"}
                for k, names in OFFICIAL.items():
                    every = {v["id"] for v in items if kind[k](v)}
                    for q in names:
                        self.assertLessEqual(every, set(r["typed"][q]["ids"]), q)
                meetings = {v["id"]: v for v in items if v["k"] == "weekly"}
                for vid, title in r["titles"]:
                    v = meetings.get(vid)
                    # (a title whose date — the card's too, in the page's language — and number the page can read)
                    if v and DATED_TITLE.fullmatch(title) and date_words(plain(v["t"]))[1] == date_words(plain(title))[1] \
                            and (v.get("ep") is not None or "[" not in title):
                        self.assertIn(vid, r["typed"][title]["ids"], title)

    def test_a_kind_word_is_found_from_its_start_only(self):
        # (round 41 review) "dios" is inside "episodios del podcast": /es/watch/?type=podcast&q=dios listed all 271
        # episodes (about 15 hold the word), the English page 271 too (none), and the default view's line said 271
        # were hidden for it. Now: the episodes whose titles or playlists hold it; every other piece of a kind's word
        # (inside one: only the titles that hold it) or a word's start, as the model says
        for lang, r in RealData.r.items():
            with self.subTest(lang=lang):
                idx = r["index"]
                items = idx["items"]        # (a search lists the featured video too)
                names = idx["playlists"]
                holding = [v["id"] for v in items if v["k"] == "podcast" and "dios" in norm(" ".join(
                    [v.get("t") or "", v.get("o") or ""] + pl_names(v, names, idx.get("pa"))))]
                self.assertEqual(r["dios"]["podcast"], holding, "dios among the podcast episodes: the ones that hold it")
                self.assertEqual(r["dios"]["facets"]["k"].get("podcast", 0), len(holding), "…and the default view counts those")
                m = Model(items, names, r["featured"], idx.get("pa"))
                st = State(q="dios")
                self.assertEqual(r["dios"]["hidden"], m.hidden(st, m.view(st)[1], lang), "the default view's hidden line")
                for q, got in r["pieces"].items():
                    self.assertEqual(got["ids"], [v["id"] for v in m.view(State.of({**got, "vlang": "", "pl": "", "year": "",
                                                                                        "len": "", "sort": "new"}))[0]], q)


if __name__ == "__main__":
    unittest.main()
