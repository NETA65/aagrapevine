"""Round 41 · Watch's filters in a real browser (tests/browser/__init__.py says how to run these; the site server, the
browser and the helpers are test_site_in_browser.py's; tests/test_r41_watch.py has the offline checks and the small
model of the filters (Model) that every expectation here comes from — the build's own /videos-index.json, whatever
the day's videos are). Each step waits for what a person sees — the status line ("Showing 24 of 237"), the cards on
the screen (which videos, in which order), the "Show" chips (pressed or not, their counts) and the line saying what is
hidden — never for a fixed time; the search box waits 200 ms after the last key (x-model.debounce), so its steps wait
for the answer the model gives, not for any "Showing … of …".

  * DefaultAndChips — /watch/ opens on the videos and the Shorts: no weekly recording or podcast episode on the screen,
                      their chips off with their counts, the line naming both; a tap on Weekly open meetings brings
                      its recordings in (the status, the cards, the address ?type=video,short,weekly, the line now
                      naming the podcast only), Podcast episodes too; "Reset filters" returns to the default view and
                      the address to /watch/.
  * ResetKeepsTheKeyboard — with every animation frame late (test_r40_late_frames.LATE: Alpine's x-show hides a
                      frame after $nextTick), "Reset filters" by keyboard — the status row's and the empty list's —
                      hands the focus to the status line, never to the page (the status row's lost it, frames on time
                      too: media.js reset now waits for the button to leave the screen).
  * Combinations    — /es/watch/: Español, a year, a length, the oldest first, a search, the playlist menu with every
                      chip on: each step's list, order and counts (the chips, and the year options: the chosen one's
                      label alone, another's count) as the model says; the address written then opens the same view
                      in a new tab (menus, chips, cards); the playlist beside every kind chosen writes ?type= too;
                      then a season and an episode searched as the cards write them ("temporada 1 episodio 4", "s1":
                      that season only, never season 11).
  * SearchByName    — the official names typed in the search box, English and Spanish: "Grapevine Weekly Open AA
                      Meeting", "AA Grapevine’s Podcast" (a phone's apostrophe), La Viña's meeting's own name, a
                      recording's whole YouTube title with its date in each language, "A.A. Grapevine´s Podcast." (an
                      accent key, full stops) and "Grapevine Weekly Open (en inglés)", "podcast de La Viña", "Reunión
                      virtual abierta de La Viña", a title with a browser tab's " - YouTube", "el 25 de noviembre" —
                      the hidden line's and the chips' numbers, then the list once every chip is on, as the model says;
                      "aa" alone does not count every recording.
  * SearchTheLatest — the title of the "Latest video" at the top of the page, typed in the search box: its card in
                      the list ("Showing 1 of 1"), its chip and menus counting it, no "No videos match"; without its
                      kind's chip, the chip's count; the search emptied: the default list without it again. A link with
                      a search that finds it, the full list held back: no card in its place, no jump as it comes in.
                      A full list older than the page, without it: the search finds it all the same. Alone in its
                      year, without a search: the empty list says that only it matches, its button goes up to it.
  * OldLinks        — every way in that exists: the hero card's ?type=short, ?type=weekly, the Weekly Open and
                      Podcast playlists' ?pl= (that chip alone, the address rewritten ?type=…), Listen's La Viña
                      card (/es/watch/?pl=<its playlist>#videos: every kind in it — then "All playlists": the default
                      view, not every weekly recording and podcast episode), ?lang=es, every kind, unknown values
                      (dropped: the default, the address cleaned).
  * LoadMoreAndEmpty — Load more shows the next 24 of the default view; every chip off: nothing, the empty state (no
                      "hidden" line then) and its "Reset filters" (by mouse) back to the default, the keyboard on the
                      status line.
  * LoadMoreKeepsThePlace — the first Load more, the button at the foot of the screen (1280px and a 390px phone): the
                      view stays where it was (it jumped back to the first cards) and the keyboard goes on from the
                      first new card, on the screen.
  * WhileTheListLoads — /videos-index.json held back on a link to a kind the server left out (?type=podcast, Listen's
                      La Viña playlist) and on the hero card's ?type=short: "Loading…" alone (no lone " · "), the
                      server's grid keeping its height, "Load more" unseen in its place; once the list is in, its
                      cards in place without the page jumping (layout shift under 0.05). A search beside a kind the
                      server left out (?type=podcast&q=…, one that finds nothing and one that finds a few, at 1440 and
                      1920px): at most a screen held, not 24 cards' room, and no jump (under 0.1). A window resized
                      while it loads: the held height measured again for the new width (the cards' rows there).
  * Phones          — a 390px phone: the filter card fits, a chip works, nothing scrolls sideways, the menus folded
                      behind "More filters", the label "Show" for screen readers only, the weekly and podcast chips'
                      and the hidden line's shorter words (the first video under 0.9 of a screen below the list's
                      title); 320px at 150 % text, English and Spanish, light
                      and dark: the card under 1.1 screens, the menus unfolded never sideways, before and after a
                      chip, every menu's value whole — each length chosen too; from 640px the full words.
  * PhoneArrival    — a link that chose a menu, on a phone (390 × 844 and 360 × 740, English and Spanish: Listen's La
                      Viña playlist, a year, a length, an order, several, the longest playlist's name alone and among
                      three): the menus stay folded and the first video is on the screen (the open menus pushed it a screen down), each menu that is set is named
                      by a pill beside "More filters" (its count), the language by its pressed button — and one tap
                      takes each off (the list, the address; the keyboard on "More filters"); unfolded, the menus say
                      it themselves; 320px at 150 % text, light and dark: every pill whole, inside the card, nothing
                      sideways; from 640px the menus and no pill.
  * PlayerCloses    — (41b) the video dialog's "close" event comes with the next frame (Chrome): the search box focused
                      in the frame it closes in keeps the keyboard, another video opened in it keeps its player; with
                      no place of the keyboard's, the focus goes back to the video's card.
  * KindsLabel      — /es/watch/ from 768px at 115–150 % text and relaxed spacing: "MOSTRAR" on one line, the chips and
                      the hidden line starting at the same place.
  * PhoneCards      — 320, 360, 390, 430, 600 and 639px, both languages, 115 % text too: every card its picture (two
                      fifths of the card) over its text, as it always was; at 130 % and 150 % text and from 640px the
                      picture is as wide as the card.
  * NarrowScreens   — 320 and 360px, Spanish and English, 150 % text too: every card's text, its date · playlist line
                      and its Share button inside the card (the server's cards and Load more's); at 320, 390, 768 and
                      1280px, both languages, light and dark: the search box's hint whole (its label for screen
                      readers the long one) and the weekly open meetings' card quoting words its chip shows.
  * WithoutJavaScript — the filter card hidden, the <noscript> line and the channel's link shown, the 24 cards of the
                      default view, no Load more.

The module takes about 30–50 s on a Windows PC (one browser, one site server: test_site_in_browser.py's).
"""
from __future__ import annotations

import json
import re
import unittest
from urllib.parse import urlencode, urlsplit

from browser.test_r40_late_frames import LATE
from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, open_page,  # noqa: F401
                                          setUpModule, tearDownModule, url)
from test_r41_watch import KINDS, ROOT, Model, State, word, year_of

ROOT_I18N = ROOT / "src" / "_i18n"

STATUS = "#videos [x-ref=status] > span"
# what a person sees of the list: the status, the cards on the screen (their YouTube ids, in order), the chips
# (kind, pressed, count), the "hidden" line (when on the screen) and the address
SEEN = r"""() => {
  const s = document.querySelector('#videos [x-ref=status] > span');
  const cards = [...document.querySelectorAll('#videos article.vid-card')].filter((a) => a.offsetParent !== null)
    .map((a) => { const m = /(?:v=|shorts\/)([\w-]{11})/.exec((a.querySelector('h3 a') || {}).href || ''); return m ? m[1] : '?'; });
  const chips = [...document.querySelectorAll('.watch-kinds .chip')].map((b) => [
    (/'(\w+)'/.exec(b.getAttribute('@click') || '') || [])[1] || '?', b.getAttribute('aria-pressed'),
    (b.querySelector('.media-chip-n') || {}).textContent.trim()]);
  const hid = document.querySelector('.watch-hidden'), full = hid && hid.querySelector('.watch-hidden-full');
  return { status: s ? s.textContent.trim() : null, cards, chips,
           hidden: hid && hid.offsetParent !== null ? (full || hid).textContent.trim() : '', at: location.search + location.hash };
}"""
SAME = "(want) => { const s = (" + SEEN + ")(); return s.status === want.status && JSON.stringify(s.cards) === JSON.stringify(want.cards)" \
       " && JSON.stringify(s.chips) === JSON.stringify(want.chips) && s.hidden === want.hidden && (want.at === null || s.at === want.at); }"
FOCUS_ON_STATUS = "() => { const a = document.activeElement; return !!a && a.getAttribute('x-ref') === 'status'; }"
WHERE_FOCUS = "() => { const a = document.activeElement; return a === document.body ? 'BODY' : (a.getAttribute('x-ref') || a.tagName + '.' + a.className); }"


def pre(lang: str) -> str:
    return "es/" if lang == "es" else ""


def pw_timeout():
    """Playwright's TimeoutError, imported when a check runs (the offline suite, which has no Playwright, imports this
    module too: it must load there, and its checks skip — test_site_in_browser.setUpModule)."""
    from playwright.sync_api import TimeoutError as timeout_error
    return timeout_error


class Site:
    """The build's videos (as the page downloads them) and its Watch page's own numbers, per language."""
    _cache: dict = {}

    @classmethod
    def of(cls, lang: str) -> dict:
        if lang not in cls._cache:
            root = S["site"] / pre(lang).rstrip("/") if lang == "es" else S["site"]
            html = (root / "watch" / "index.html").read_text(encoding="utf-8")
            m = re.search(r'x-data="videoPage"[^>]*data-skip="([^"]*)"', html)
            if not m:
                raise unittest.SkipTest("the build has no videos (no list on /watch/)")
            idx = json.loads((root / "videos-index.json").read_text(encoding="utf-8"))
            init = json.loads(re.search(r'<script type="application/json" id="media-initial">(.*?)</script>', html, re.S).group(1))
            model = Model(idx["items"], idx["playlists"], m.group(1), idx.get("pa"))   # (pa: the other language's playlist names, round 50)
            chips = [k for k in KINDS if re.search(r"toggleKind\('" + k + r"'\)", html)]
            cls._cache[lang] = {"model": model, "init": init, "chips": chips, "plIds": init["plIds"], "skip": m.group(1)}
        return cls._cache[lang]


def expected(lang: str, st: State, n: int = 24, at: str | None = None) -> dict:
    d = Site.of(lang)
    shown, f = d["model"].view(st)
    return {"status": word("media.showing", lang, n=min(n, len(shown)), total=len(shown)),
            "cards": [v["id"] for v in shown[:n]],
            "chips": [[k, "true" if k in st.types else "false", str(f["k"].get(k, 0))] for k in d["chips"]],
            "hidden": d["model"].hidden(st, f, lang), "at": at}


def wait_seen(page, want: dict, what: str, timeout: int = 20_000) -> None:
    """Until the page shows `want` (expected()); on a timeout, what it shows instead."""
    try:
        page.wait_for_function(SAME, arg=want, timeout=timeout)
    except pw_timeout():
        seen = page.evaluate(SEEN)
        if want["at"] is None:
            seen["at"] = None
        raise AssertionError(f"{what}:\n  seen {json.dumps(seen, ensure_ascii=False)[:1500]}\n  want "
                             f"{json.dumps(want, ensure_ascii=False)[:1500]}") from None


def opened(ctx, path: str, errors: list):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"/{path}: {str(e).splitlines()[0][:200]}"))
    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
    page.wait_for_function("() => !!(window.Alpine && document.querySelector('[x-data=videoPage]') && document.querySelector('[x-data=videoPage]')._x_dataStack)",
                           timeout=20_000)
    return page


def chip(page, kind: str):
    return page.locator(f".watch-kinds .chip[\\@click=\"toggleKind('{kind}')\"]")


def reset_in_row(page):
    return page.locator("#videos [x-ref=status]").locator("xpath=..").get_by_role("button")


class DefaultAndChips(unittest.TestCase):
    def test_weekly_and_podcast_are_a_chip_away(self):
        d = Site.of("en")
        for k in ("weekly", "podcast"):
            if k not in d["chips"]:
                self.skipTest(f"the build's videos have no {k} kind")
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = opened(ctx, "watch/", errors)
            st = State()
            wait_seen(page, expected("en", st, at=""), "the default view")
            badges = page.evaluate("() => [...document.querySelectorAll('#videos article.vid-card')].filter((a) => a.offsetParent !== null)"
                                   ".flatMap((a) => [...a.querySelectorAll('.badge-grape')].filter((b) => b.offsetParent !== null)).length")
            self.assertEqual(badges, 0, "no weekly or podcast badge on the screen by default")
            chip(page, "weekly").click()
            st = State(types=frozenset({"video", "short", "weekly"}))
            wait_seen(page, expected("en", st, at="?type=video,short,weekly"), "Weekly open meetings on")
            chip(page, "podcast").click()
            st = State(types=frozenset(KINDS))
            wait_seen(page, expected("en", st, at="?type=video,short,weekly,podcast"), "Podcast episodes on: every kind")
            reset_in_row(page).click()
            wait_seen(page, expected("en", State(), at=""), "Reset filters: the default, not everything")
            self.assertFalse(reset_in_row(page).is_visible(), "no Reset in the default view")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class ResetKeepsTheKeyboard(unittest.TestCase):
    def test_reset_by_keyboard_hands_the_focus_to_the_status_line(self):
        ctx = new_context(1280, 900)
        ctx.add_init_script(LATE)
        errors: list[str] = []
        try:
            for start, st, which in (("watch/?type=weekly", State(types=frozenset({"weekly"})), "the status row's"),
                                     ("watch/?type=", State(types=frozenset()), "the empty list's")):
                with self.subTest(reset=which):
                    page = opened(ctx, start, errors)
                    wait_seen(page, expected("en", st), start)
                    btn = reset_in_row(page) if st.types else page.locator("#videos .btn-secondary", has_text=word("media.reset_filters", "en"))
                    btn.wait_for(state="visible", timeout=10_000)
                    btn.focus()
                    page.keyboard.press("Enter")
                    wait_seen(page, expected("en", State(), at=""), f"{which} Reset by keyboard")
                    try:
                        page.wait_for_function(FOCUS_ON_STATUS, timeout=5_000)
                    except pw_timeout():
                        self.fail(f"{which} Reset: the focus went to {page.evaluate(WHERE_FOCUS)}, not to the status line")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class Combinations(unittest.TestCase):
    def test_the_filters_combine_count_and_open_again(self):
        lang = "es"
        d = Site.of(lang)
        m = d["model"]
        ctx = new_context(1280, 900, lang=lang)
        errors: list[str] = []
        try:
            page = opened(ctx, "es/watch/", errors)
            wait_seen(page, expected(lang, State(), at=""), "/es/watch/")
            st = State()
            if page.locator(".watch-filters button[lang=es]").count():
                page.locator(".watch-filters button[lang=es]").click()
                st = State(vlang="lv")
                wait_seen(page, expected(lang, st, at="?lang=es"), "Español")
                self.assertEqual(page.locator(".watch-filters button[lang=es]").get_attribute("aria-pressed"), "true")
            # the year with the most videos now, then its option says so
            _, f = m.view(st)
            year = max(sorted(f["y"]), key=lambda y: f["y"][y])
            page.select_option("select[x-model=year]", year)
            st = State(st.types, st.vlang, None, year)
            wait_seen(page, expected(lang, st), f"the year {year}")
            _, f = m.view(st)
            opt = page.locator(f"select[x-model=year] option[value='{year}']").text_content().strip()
            self.assertEqual(opt, year, "the chosen year: its label alone (the status line says how many)")
            other = next((y for y in sorted(f["y"]) if y != year), None)
            if other:
                self.assertEqual(page.locator(f"select[x-model=year] option[value='{other}']").text_content().strip(),
                                 f"{other} ({f['y'][other]})", "another year: its count")
            if page.locator("select[x-model=len]").count() and f["len"]:
                ln = max(sorted(f["len"]), key=lambda b: f["len"][b])
                page.select_option("select[x-model=len]", ln)
                st = State(st.types, st.vlang, None, st.year, ln)
                wait_seen(page, expected(lang, st), f"length {ln}")
            page.select_option("select[x-model=sort]", "old")
            st = State(st.types, st.vlang, None, st.year, st.len, "old")
            wait_seen(page, expected(lang, st), "the oldest first")
            # a word of the first card's title that leaves fewer videos
            shown, _ = m.view(st)
            term = next((w for v in shown for w in re.findall(r"[^\W\d_]{4,}", v["t"])
                         if 0 < len(m.view(State(st.types, st.vlang, None, st.year, st.len, st.sort, w))[0]) < len(shown)), "")
            if term:
                page.fill(".watch-filters input[type=search]", term)
                st = State(st.types, st.vlang, None, st.year, st.len, st.sort, term)
                wait_seen(page, expected(lang, st), f"the search {term!r}")
            at = page.evaluate("() => location.search")
            self.assertTrue(at.startswith("?"), at)
            # …the address opens the same view in another tab
            again = opened(ctx, "es/watch/" + at, errors)
            wait_seen(again, expected(lang, st, at=at), f"the address {at}")
            for sel, value in (("year", st.year), ("len", st.len), ("sort", st.sort)):
                if again.locator(f"select[x-model={sel}]").count():
                    self.assertEqual(again.locator(f"select[x-model={sel}]").input_value(), value or "", sel)
            self.assertEqual(again.locator(".watch-filters input[type=search]").input_value(), st.q)
            again.close()
            # the playlist menu, every chip on: the playlist with the most videos of every kind
            page.locator("#videos button", has_text=word("media.reset_filters", lang)).first.click()
            wait_seen(page, expected(lang, State(), at=""), "reset")
            for k in d["chips"]:
                if k not in State().types:
                    chip(page, k).click()
            st = State(types=frozenset(d["chips"]))
            wait_seen(page, expected(lang, st), "every chip on")
            _, f = m.view(st)
            if f["p"]:
                pl = max(sorted(f["p"]), key=lambda i: f["p"][i])
                page.select_option("select[x-model=pl]", pl)
                st = State(st.types, pl=int(pl))
                # (round 41 review) kinds the visitor chose beside a playlist stay in the address (every kind too)
                at = "?type=" + ",".join(k for k in KINDS if k in d["chips"]) + f"&pl={d['plIds'][int(pl)]}"
                wait_seen(page, expected(lang, st, at=at), f"the playlist {pl}")
            # (round 41 review) a season and an episode as the cards write them, every chip on: that one only — "s1" is
            # never season 11 (the old search found each word anywhere: season 11's episodes came first)
            se = next((v for v in m.items if v.get("se") is not None and v.get("ep") is not None and v["k"] in d["chips"]), None)
            if se:
                page.locator("#videos button", has_text=word("media.reset_filters", lang)).first.click()
                wait_seen(page, expected(lang, State(), at=""), "reset")
                for k in d["chips"]:
                    if k not in State().types:
                        chip(page, k).click()
                for q in (f"temporada {se['se']} episodio {se['ep']}", f"s{se['se']}"):
                    page.fill(".watch-filters input[type=search]", q)
                    st = State(types=frozenset(d["chips"]), q=q)
                    want = expected(lang, st)
                    wait_seen(page, want, f"the search {q!r}")
                    shown, _ = m.view(st)
                    self.assertTrue(shown and all(v.get("se") in (None, se["se"]) for v in shown), f"{q}: season {se['se']} only")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class SearchByName(unittest.TestCase):
    def test_the_official_names_find_their_recordings(self):
        # (round 41's live check) the cards' titles leave the show's name out and its playlist is a chip: "Grapevine
        # Weekly Open AA Meeting" found 1 of 43 recordings, its whole title with the date none, the podcast's name 0 of 271
        items = Site.of("en")["model"].items
        kinds = {k: {v["id"] for v in items if v["k"] == k} for k in ("weekly", "podcast")}
        if not kinds["weekly"] or not kinds["podcast"]:
            self.skipTest("the build's videos have no weekly or no podcast kind")
        gv = {v["id"] for v in items if v["k"] == "weekly" and v.get("w") != "lv"}
        meeting = next((v for v in items if v["id"] in gv and re.fullmatch(r"Meeting of [A-Z][a-z]+ \d{1,2}, \d{4}", v["t"])), None)
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = opened(ctx, pre(lang) + "watch/", errors)
                wait_seen(page, expected(lang, State(), at=""), f"/{pre(lang)}watch/")
                searches = [("Grapevine Weekly Open AA Meeting", gv), ("AA Grapevine’s Podcast", kinds["podcast"]), ("el podcast de AA Grapevine", kinds["podcast"]),
                            ("weekly open meeting", kinds["weekly"]), ("reunión abierta semanal", kinds["weekly"]),
                            ("Reunión abierta semanal de Alcohólicos Anónimos de La Viña", kinds["weekly"] - gv),
                            # (second pass) full stops and an accent key's apostrophe, the site's own Spanish label
                            ("A.A. Grapevine´s Podcast.", kinds["podcast"]), ("Grapevine Weekly Open (en inglés)", gv),
                            # (third pass) what YouTube and the site call La Viña's; a browser tab's title
                            ("podcast de La Viña", kinds["weekly"] - gv), ("La Viña podcast", kinds["weekly"] - gv),
                            ("Reunión virtual abierta de La Viña", kinds["weekly"] - gv), ("AA Grapevine's Podcast - YouTube", kinds["podcast"])]
                if meeting:
                    es = next(v for v in Site.of("es")["model"].items if v["id"] == meeting["id"])["t"]
                    searches += [("Grapevine Weekly Open AA Meeting, " + meeting["t"].removeprefix("Meeting of "), {meeting["id"]}),
                                 ("Grapevine Weekly Open AA Meeting, " + es.removeprefix("Reunión del "), {meeting["id"]}), (es, {meeting["id"]}),
                                 ("el " + es.removeprefix("Reunión del "), {meeting["id"]})]
                searches.append(("aa", set()))
                asked = "(q) => new URLSearchParams(location.search).get('q') === q"   # (a list like the last one's: its own)
                for q, some in searches:
                    page.fill(".watch-filters input[type=search]", q)
                    page.wait_for_function(asked, arg=q, timeout=20_000)
                    want = expected(lang, State(q=q))
                    wait_seen(page, want, f"/{pre(lang)}watch/ the search {q!r}")
                    counted = sum(int(n) for k, _, n in want["chips"] if k in ("weekly", "podcast"))
                    if some:
                        self.assertGreaterEqual(counted, len(some), f"{q}: the chips count every one")
                        self.assertTrue(want["hidden"], q)
                    else:
                        self.assertLess(counted, len(kinds["weekly"]) + len(kinds["podcast"]), f"{q} alone: not every recording")
                # …and on the screen, every chip on
                for k in ("weekly", "podcast"):
                    chip(page, k).click()
                for q, some in searches[:-1]:
                    page.fill(".watch-filters input[type=search]", q)
                    page.wait_for_function(asked, arg=q, timeout=20_000)
                    st = State(types=frozenset(KINDS), q=q)
                    wait_seen(page, expected(lang, st), f"/{pre(lang)}watch/ every kind, the search {q!r}")
                    self.assertLessEqual(some, {v["id"] for v in Site.of(lang)["model"].view(st)[0]}, q)
                    if len(some) == 1:
                        self.assertEqual({v["id"] for v in Site.of(lang)["model"].view(st)[0]}, some, f"{q}: that recording alone")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class SearchTheLatest(unittest.TestCase):
    def test_a_search_finds_the_latest_video(self):
        # (round 41's live check) the list leaves the featured video out: a search for its own title answered "Showing
        # 0 of 0 / No videos match" right under it
        errors: list[str] = []
        for lang in ("en", "es"):
            d = Site.of(lang)
            latest = next((v for v in d["model"].every if v["id"] == d["skip"]), None)
            if not latest:
                self.skipTest("no featured video in the build")
            # its whole title — or, were it one the search reads otherwise ("Episode 2" without a number), its longest word
            q = latest["t"]
            if latest["id"] not in [v["id"] for v in d["model"].view(State(q=q))[0]]:
                q = max(re.findall(r"[^\W\d_]+", q), key=len, default=q)
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = opened(ctx, pre(lang) + "watch/", errors)
                wait_seen(page, expected(lang, State(), at=""), f"/{pre(lang)}watch/")
                page.fill(".watch-filters input[type=search]", q)
                st = State(q=q)
                want = expected(lang, st)
                self.assertIn(latest["id"], [v["id"] for v in d["model"].view(st)[0]])
                wait_seen(page, want, "the Latest video's title")
                self.assertFalse(page.get_by_text(word("media.no_match_videos", lang)).is_visible())
                _, f = d["model"].view(st)
                year = year_of(latest)
                self.assertEqual(page.locator(f"select[x-model=year] option[value='{year}']").text_content().strip(), f"{year} ({f['y'][year]})")
                chip(page, latest["k"]).click()
                wait_seen(page, expected(lang, State(types=st.types - {latest["k"]}, q=q)), f"without the {latest['k']} chip")
                chip(page, latest["k"]).click()
                wait_seen(page, want, "its chip on again")
                page.fill(".watch-filters input[type=search]", "")
                wait_seen(page, expected(lang, State(), at=""), "no search: the list without it")
                page.close()
                # a link with that search: the server's cards are not in its place while the list loads, and nothing jumps
                held: list = []
                ctx.add_init_script(CLS_JS)
                ctx.route("**/videos-index.json", lambda route: held.append(route))
                page = opened(ctx, pre(lang) + "watch/?" + urlencode({"q": q}) + "#videos", errors)
                page.wait_for_function("() => { const d = document.querySelector('[x-data=videoPage]')._x_dataStack[0]; return d.loading && !d.ready; }", timeout=10_000)
                for _ in range(100):
                    if held:
                        break
                    page.wait_for_function(FRAMES)
                page.wait_for_function("() => document.fonts.status === 'loaded'", timeout=10_000)
                page.wait_for_function(FRAMES)
                before = page.evaluate(SEEN)["cards"]
                self.assertEqual(before, want["cards"][:len(before)], "only cards that are where they stay")
                held[0].continue_()
                wait_seen(page, expected(lang, st), "the list in")
                page.wait_for_function(FRAMES)
                self.assertLess(page.evaluate("() => window.__cls"), 0.1, "the page jumped as the list came in")
                page.close()
                # (second pass) a full list older than the page (a saved copy) does not have it: found all the same
                ctx.unroute("**/videos-index.json")
                older = json.loads((S["site"] / pre(lang) / "videos-index.json").read_text(encoding="utf-8"))
                older["items"] = [v for v in older["items"] if v["id"] != latest["id"]]
                ctx.route("**/videos-index.json", lambda route: route.fulfill(json=older))
                page = opened(ctx, pre(lang) + "watch/?" + urlencode({"q": q}) + "#videos", errors)
                wait_seen(page, expected(lang, st), "an older full list")
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_alone_in_its_year(self):
        # (third pass) the first days of January: the featured video is its year's only one. Here every other video of
        # the full list is put in another year; ?year= without a search then has nothing to list — it says why
        errors: list[str] = []
        for lang, w, h, theme in (("en", 1280, 900, "light"), ("es", 390, 844, "dark")):
            d = Site.of(lang)
            latest = next((v for v in d["model"].every if v["id"] == d["skip"]), None)
            if not latest or not year_of(latest):
                self.skipTest("no featured video in the build")
            year = year_of(latest)
            q = max(re.findall(r"[^\W\d_]+", latest["t"]), key=len, default=latest["t"])
            index = json.loads((S["site"] / pre(lang) / "videos-index.json").read_text(encoding="utf-8"))
            for v in index["items"]:
                if v["id"] != latest["id"]:
                    v["y"] = 1999
            found = len(Model(index["items"], index["playlists"], d["skip"], index.get("pa")).view(State(q=q, year=year))[0])
            self.assertEqual(found, 1)
            ctx = new_context(w, h, lang=lang, theme=theme)
            try:
                ctx.add_init_script(CLS_JS)
                ctx.route("**/videos-index.json", lambda route: route.fulfill(json=index))
                page = opened(ctx, f"{pre(lang)}watch/?year={year}#videos", errors)
                only, none = page.get_by_text(word("media.only_latest", lang)), page.get_by_text(word("media.no_match_videos", lang))
                only.wait_for(state="visible", timeout=20_000)
                self.assertFalse(none.is_visible())
                self.assertTrue(page.get_by_text(word("media.only_latest_help", lang)).is_visible())
                self.assertEqual(page.evaluate(SEEN)["status"], word("media.showing", lang, n=0, total=0))
                s = page.evaluate(SIDEWAYS)
                self.assertLessEqual((s["moved"], s["scrollWidth"] - s["width"]), (0, 0), s["wide"])
                page.wait_for_function(FRAMES)
                self.assertLess(page.evaluate("() => window.__cls"), 0.1, "the page jumped")
                # a search finds it there; emptied, the message again; a filter that leaves it out too: the other one
                page.fill(".watch-filters input[type=search]", q)
                page.wait_for_function("(t) => document.querySelector('#videos [x-ref=status] > span').textContent.trim() === t",
                                       arg=word("media.showing", lang, n=1, total=1), timeout=10_000)
                self.assertFalse(only.is_visible())
                page.fill(".watch-filters input[type=search]", "")
                only.wait_for(state="visible", timeout=10_000)
                chip(page, latest["k"]).click()
                none.wait_for(state="visible", timeout=10_000)
                self.assertFalse(only.is_visible())
                chip(page, latest["k"]).click()
                only.wait_for(state="visible", timeout=10_000)
                # its button goes up to the Latest video
                page.locator("[data-watch-empty] a", has_text=word("media.latest_video", lang)).click()
                page.wait_for_function("() => { const r = document.getElementById('featured-video-title').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }",
                                       timeout=10_000)
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class OldLinks(unittest.TestCase):
    def test_every_way_in_lands_filtered(self):
        d = Site.of("en")
        links = [("watch/?type=short#videos", "en", State(types=frozenset({"short"})), "?type=short#videos"),
                 ("watch/?type=weekly#videos", "en", State(types=frozenset({"weekly"})), "?type=weekly#videos"),
                 ("watch/?type=video,short,weekly,podcast", "en", State(types=frozenset(KINDS)), "?type=video,short,weekly,podcast"),
                 ("es/watch/?lang=es#videos", "es", State(vlang="lv"), "?lang=es#videos"),
                 ("watch/?type=bogus&len=xx&sort=zz&year=1999", "en", State(), "")]
        for pid, kind in sorted(d["init"].get("plKinds", {}).items()):
            # a Weekly Open or the Podcast playlist's own link: its chip alone, the address saying so
            links.append((f"watch/?pl={pid}", "en", State(types=frozenset({kind})), f"?type={kind}"))
        listen = (S["site"] / "es" / "listen" / "index.html").read_text(encoding="utf-8")
        story = re.search(r'href="[^"]*/es/watch/\?pl=([\w-]+)#videos"', listen)
        if story:            # Listen's La Viña card: every video of that playlist, whatever its kind
            i = Site.of("es")["plIds"].index(story.group(1))
            links.append((f"es/watch/?pl={story.group(1)}#videos", "es", State(types=frozenset(KINDS), pl=i), f"?pl={story.group(1)}#videos"))
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            for path, lang, st, at in links:
                with self.subTest(link="/" + path):
                    page = opened(ctx, path, errors)
                    if st.types - set(Site.of(lang)["chips"]):
                        page.close()
                        continue        # (a kind the day's videos do not have)
                    wait_seen(page, expected(lang, st, at=at), path)
                    if st.pl is not None:
                        self.assertEqual(page.locator("select[x-model=pl]").input_value(), str(st.pl))
                        if st.types == frozenset(KINDS):
                            # (round 41 review) the link turned every kind on, the visitor did not: "All playlists"
                            # goes back to the default view — not every weekly recording and podcast episode
                            page.select_option("select[x-model=pl]", "")
                            wait_seen(page, expected(lang, State(), at="#videos"), f"{path}, then All playlists")
                    page.close()
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class LoadMoreAndEmpty(unittest.TestCase):
    def test_load_more_then_nothing_then_reset(self):
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = opened(ctx, "watch/", errors)
            wait_seen(page, expected("en", State(), at=""), "the default view")
            shown, _ = Site.of("en")["model"].view(State())
            if len(shown) > 24:
                page.locator("#videos button", has_text=word("media.load_more", "en")).click()
                wait_seen(page, expected("en", State(), n=48, at=""), "Load more")
            for k in Site.of("en")["chips"]:
                if k in State().types:
                    chip(page, k).click()
            wait_seen(page, expected("en", State(types=frozenset())), "every chip off")
            self.assertEqual(page.evaluate(SEEN)["hidden"], "", "no line naming two of the four hidden kinds")
            empty = page.locator("#videos .btn-secondary", has_text=word("media.reset_filters", "en"))
            empty.wait_for(state="visible", timeout=10_000)
            self.assertTrue(page.get_by_text(word("media.no_match_videos", "en")).is_visible())
            empty.click()
            wait_seen(page, expected("en", State(), at=""), "the empty list's Reset")
            try:
                page.wait_for_function(FOCUS_ON_STATUS, timeout=5_000)
            except pw_timeout():
                self.fail(f"the focus went to {page.evaluate(WHERE_FOCUS)}, not to the status line")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# the cards on the screen (1-based, in the list's order: the first and the last), the window's scroll and where the
# keyboard is (which card, and whether that link is on the screen)
PLACE = r"""() => {
  const vis = [...document.querySelectorAll('#videos article.vid-card')].filter((a) => a.offsetParent !== null);
  const on = vis.map((a, i) => [i + 1, a.getBoundingClientRect()]).filter(([, r]) => r.bottom > 80 && r.top < innerHeight).map(([i]) => i);
  const a = document.activeElement, card = a && a.closest ? a.closest('article.vid-card') : null, r = a ? a.getBoundingClientRect() : null;
  return { n: vis.length, first: on[0] || 0, last: on[on.length - 1] || 0, y: Math.round(scrollY),
           focus: card ? vis.indexOf(card) + 1 : 0, focusSeen: !!r && r.top >= 0 && r.bottom <= innerHeight };
}"""
FRAMES = "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))"


class LoadMoreKeepsThePlace(unittest.TestCase):
    def test_the_first_load_more_keeps_the_view_and_hands_on_the_keyboard(self):
        # (round 41 review) the browser's grid took the server's place a frame apart, and the browser's scroll
        # anchoring threw the view about 2,000px up (6,000 on a phone), to the first cards, the keyboard left on the
        # button far below; now they change places in one frame with the anchoring off, and the first new card has
        # the keyboard
        if len(Site.of("en")["model"].view(State())[0]) <= 24:
            self.skipTest("the default view has 24 videos or fewer: no Load more")
        errors: list[str] = []
        for w, h in ((1280, 900), (390, 844)):
            ctx = new_context(w, h)
            try:
                with self.subTest(width=w):
                    page = opened(ctx, "watch/", errors)
                    wait_seen(page, expected("en", State(), at=""), "the default view")
                    btn = page.locator("#videos button", has_text=word("media.load_more", "en"))
                    y = page.evaluate("() => { const b = [...document.querySelectorAll('#videos button')].find((x) => x.offsetParent && /"
                                      + word("media.load_more", "en") + "/.test(x.textContent)); return Math.round(b.getBoundingClientRect().bottom + scrollY - innerHeight + 40); }")
                    page.evaluate("(y) => window.scrollTo({ top: y, behavior: 'instant' })", y)
                    page.wait_for_function("(y) => Math.abs(scrollY - y) < 2", arg=y, timeout=5_000)
                    before = page.evaluate(PLACE)
                    btn.focus()
                    page.keyboard.press("Enter")
                    wait_seen(page, expected("en", State(), n=48, at=""), f"{w}px: Load more")
                    try:
                        page.wait_for_function("() => (" + PLACE + ")().focus === 25 && (" + PLACE + ")().focusSeen", timeout=10_000)
                    except pw_timeout():
                        self.fail(f"{w}px: the keyboard is not on the first new card, on the screen: {page.evaluate(PLACE)}")
                    page.wait_for_function(FRAMES)
                    after = page.evaluate(PLACE)
                    self.assertGreaterEqual(after["y"], before["y"] - 2, f"{w}px: the view went up: {before} → {after}")
                    self.assertGreaterEqual(after["first"], before["first"], f"{w}px: back to earlier cards: {before} → {after}")
                    self.assertGreaterEqual(after["last"], 25, f"{w}px: the first new card is not on the screen: {after}")
            finally:
                ctx.close()
        self.assertEqual(errors, [])


CLS_JS = """(() => { window.__cls = 0; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
  .observe({ type: 'layout-shift', buffered: true }); } catch (e) {} })();"""


# "Load more": "none" (not on the screen), else its visibility ("hidden" while the grid is held)
LOAD_MORE = """() => { const b = [...document.querySelectorAll('#videos [x-ref=more] button')].find((x) => x.offsetParent !== null);
  return b ? getComputedStyle(b).visibility : 'none'; }"""
# the server's grid while held: its min-height, and its first N cards' rows measured here (every card put back for
# the measure, N = the most the list can have: 24 here — a kind the server left out, with more than 24 videos)
SLOTS = """() => { const g = document.querySelector('[data-watch-ssr]'), cards = [...g.children], off = cards.filter((a) => a.style.display === 'none');
  off.forEach((a) => { a.style.display = ''; });
  const want = Math.ceil(cards[Math.min(24, cards.length) - 1].getBoundingClientRect().bottom - g.getBoundingClientRect().top);
  off.forEach((a) => { a.style.display = 'none'; });
  return { min: parseFloat(g.style.minHeight) || 0, want, width: innerWidth }; }"""


class WhileTheListLoads(unittest.TestCase):
    def test_the_grid_keeps_its_place_until_the_list_is_in(self):
        # (round 41 review) on a link to a kind the server left out, the grid emptied while /videos-index.json loaded
        # ("· Loading…" with a lone dot), then the cards pushed the page down (layout shift 0.1–0.2 at 1280px)
        d = Site.of("en")
        links = []
        if "podcast" in d["chips"]:
            links.append(("watch/?type=podcast#videos", "en", State(types=frozenset({"podcast"})), "?type=podcast#videos"))
        listen = (S["site"] / "es" / "listen" / "index.html").read_text(encoding="utf-8")
        story = re.search(r'href="[^"]*/es/watch/\?pl=([\w-]+)#videos"', listen)
        if story:
            i = Site.of("es")["plIds"].index(story.group(1))
            links.append((f"es/watch/?pl={story.group(1)}#videos", "es", State(types=frozenset(KINDS), pl=i), f"?pl={story.group(1)}#videos"))
        # (round 41 review) the hero card's "All Shorts": a few of the server's cards stay, the room of the Shorts
        # alone is held (not 24 cards' that the list then gave back)
        if len(d["model"].view(State(types=frozenset({"short"})))[0]) >= 8:
            links.append(("watch/?type=short#videos", "en", State(types=frozenset({"short"})), "?type=short#videos"))
        if not links:
            self.skipTest("no podcast episodes and no La Viña playlist in the build")
        errors: list[str] = []
        for path, lang, st, at in links:
            ctx = new_context(1280, 900, lang=lang)
            ctx.add_init_script(CLS_JS)
            held: list = []
            ctx.route("**/videos-index.json", lambda route: held.append(route))
            try:
                with self.subTest(link="/" + path):
                    page = opened(ctx, path, errors)
                    page.wait_for_function("() => document.querySelector('[x-data=videoPage]')._x_dataStack[0].loading", timeout=10_000)
                    for _ in range(100):            # (the request reaches the route between two of the page's frames)
                        if held:
                            break
                        page.wait_for_function(FRAMES)
                    self.assertTrue(held, "the full list was asked for")
                    loading = json.loads((ROOT_I18N / "common.json").read_text(encoding="utf-8"))["common.loading"][lang]
                    page.wait_for_function("(w) => document.querySelector('#videos [x-ref=status]').innerText.trim() === w", arg=loading, timeout=5_000)
                    grid = page.evaluate("() => { const g = document.querySelector('[data-watch-ssr]'); return { h: g.offsetHeight, min: g.style.minHeight }; }")
                    self.assertTrue(grid["min"] and grid["h"] > 600, f"the server's grid keeps its height while the list loads: {grid}")
                    # (round 41 review) "Load more" keeps its place unseen under the held grid (24 more of a list not
                    # yet known: it jumped to 48 cards)
                    more = page.evaluate(LOAD_MORE)
                    self.assertIn(more, ("none", "hidden"), "Load more under the held grid")
                    held[0].continue_()
                    wait_seen(page, expected(lang, st, at=at), f"/{path}: the list in")
                    page.wait_for_function(FRAMES)
                    cls = page.evaluate("() => window.__cls")
                    self.assertLess(cls, 0.05, f"/{path}: the page jumped as the list came in (layout shift {cls:.3f})")
                    self.assertNotEqual(page.evaluate(LOAD_MORE), "hidden", "Load more seen again once the list is in")
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_a_search_beside_a_hidden_kind_keeps_its_place(self):
        # (round 41 review) a search beside a kind the server left out held 24 cards' room while the list loaded (a
        # count it cannot know): the list found few or none and the grid gave the room back after the jump to #videos
        # — layout shift 0.2–0.27 at 1440–1920px. Now it holds the rows it surely needs down to the foot of the screen
        # at most, and an empty list's message keeps that room.
        d = Site.of("en")
        if "podcast" not in d["chips"]:
            self.skipTest("the build's videos have no podcast kind")
        m = d["model"]
        podcast = frozenset({"podcast"})
        # …one that finds nothing, and one that finds a few (a word of an episode's title that a handful hold)
        cases = [("zzqqxx", State(types=podcast, q="zzqqxx"))]
        shown, _ = m.view(State(types=podcast))
        few = next((w for v in shown for w in re.findall(r"[^\W\d_]{5,}", v["t"].lower())
                    if 2 <= len(m.view(State(types=podcast, q=w))[0]) <= 8), "")
        if few:
            cases.append((few, State(types=podcast, q=few)))
        errors: list[str] = []
        for w, h in ((1440, 900), (1920, 1080)):
            for q, st in cases:
                path, at = f"watch/?type=podcast&q={q}#videos", f"?type=podcast&q={q}#videos"
                ctx = new_context(w, h)
                ctx.add_init_script(CLS_JS)
                held: list = []
                ctx.route("**/videos-index.json", lambda route: held.append(route))
                try:
                    with self.subTest(width=w, search=q):
                        page = opened(ctx, path, errors)
                        loading = json.loads((ROOT_I18N / "common.json").read_text(encoding="utf-8"))["common.loading"]["en"]
                        page.wait_for_function("(w) => document.querySelector('#videos [x-ref=status]').innerText.trim() === w", arg=loading, timeout=10_000)
                        for _ in range(100):
                            if held:
                                break
                            page.wait_for_function(FRAMES)
                        self.assertTrue(held, "the full list was asked for")
                        page.wait_for_function("() => document.fonts.status === 'loaded'", timeout=10_000)
                        page.wait_for_function(FRAMES)
                        self.assertIn(page.evaluate(LOAD_MORE), ("none", "hidden"), "Load more under the held grid")
                        room = page.evaluate("() => parseFloat(document.querySelector('[data-watch-ssr]').style.minHeight) || 0")
                        held[0].continue_()
                        wait_seen(page, expected("en", st, at=at), f"/{path}: the list in")
                        page.wait_for_function(FRAMES)
                        cls = page.evaluate("() => window.__cls")
                        self.assertLess(cls, 0.1, f"{w}px /{path}: the page jumped as the list came in (layout shift {cls:.3f})")
                        self.assertLessEqual(room, h, f"{w}px: at most a screen held for a count not known ({room}px), not 24 cards' room")
                finally:
                    ctx.close()
        self.assertEqual(errors, [])

    def test_a_resize_while_the_list_loads(self):
        # (round 41 review) the held height was measured once, at the width the page opened at: a window resized
        # meanwhile kept the other width's height (a 1280px grid's 2,035px at 1920px, where its cards took 1,797px)
        # — measured again once the grid has its new width now
        if "podcast" not in Site.of("en")["chips"]:
            self.skipTest("the build's videos have no podcast kind")
        errors: list[str] = []
        ctx = new_context(1280, 900)
        held: list = []
        ctx.route("**/videos-index.json", lambda route: held.append(route))
        try:
            page = opened(ctx, "watch/?type=podcast#videos", errors)
            page.wait_for_function("() => document.querySelector('[data-watch-ssr]').style.minHeight !== '' && document.fonts.status === 'loaded'", timeout=10_000)
            page.wait_for_function(FRAMES)
            before = page.evaluate(SLOTS)
            self.assertEqual(before["min"], before["want"], f"held for the cards' rows at 1280px: {before}")
            page.set_viewport_size({"width": 900, "height": 900})       # (two cards a row, not four: more rows)
            try:
                page.wait_for_function("() => { const s = (" + SLOTS + ")(); return s.width === 900 && s.min === s.want; }", timeout=5_000)
            except pw_timeout():
                self.fail(f"the held height is not the cards' rows at 900px: {page.evaluate(SLOTS)} (at 1280px: {before})")
            after = page.evaluate(SLOTS)
            self.assertGreater(after["min"], before["min"] + 200, f"measured again for the narrower window: {before} → {after}")
            for _ in range(100):
                if held:
                    break
                page.wait_for_function(FRAMES)
            held[0].continue_()
            wait_seen(page, expected("en", State(types=frozenset({"podcast"})), at="?type=podcast#videos"), "the list in")
            self.assertEqual(page.evaluate("() => document.querySelector('[data-watch-ssr]').style.minHeight"), "", "the hold is over")
            self.assertEqual(errors, [])
        finally:
            ctx.close()


class PlayerCloses(unittest.TestCase):
    def test_what_is_done_in_the_frame_it_closes_in(self):
        close = r"""async ([then, from]) => { const d = document.querySelector('.media-dialog'), box = document.querySelector('#videos input[type=search]');
          const cards = [...document.querySelectorAll('main #videos h3 a.line-clamp-3')].filter((a) => a.offsetParent !== null);
          const at = () => { const a = document.activeElement; return a === box ? 'search' : cards.includes(a) ? 'card ' + cards.indexOf(a) : a === document.body ? 'body' : a.id || a.className; };
          const id = (a) => /(?:v=|shorts\/)([\w-]{11})/.exec(a.href)[1];
          // (a click that moves no focus; Safari's own puts it on <main tabindex="-1">, by the press, before the click)
          if (from) (from === 'main' ? document.getElementById('main') : box).focus({ preventScroll: true });
          const y = scrollY;
          cards[0].click();
          const closed = new Promise((r) => d.addEventListener('close', r, { once: true }));
          d.close();
          if (then === 'search') box.focus();
          if (then === 'next') cards[1].click();
          await closed;
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          return { at: at(), open: d.open, moved: scrollY - y, players: [...d.querySelectorAll('iframe')].map((f) => /embed\/([\w-]{11})/.exec(f.src)[1]),
                   title: document.getElementById('video-dialog-title').textContent.trim(), next: id(cards[1]), nextTitle: cards[1].textContent.trim() }; }"""
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                Site.of(lang)
                ctx = new_context(1280, 900, lang=lang)
                ctx.route("**/*youtube-nocookie.com/**", lambda r: r.abort())
                errors: list[str] = []
                try:
                    page = opened(ctx, pre(lang) + "watch/", errors)
                    for start in ("", "main", "search"):
                        r = page.evaluate(close, ["", start])
                        self.assertEqual((r["at"], r["open"], r["players"], r["moved"]), ("card 0", False, [], 0),
                                         f"closed: the focus on its card (opened from {start or 'the top of the page'})")
                    r = page.evaluate(close, ["search", "search"])
                    self.assertEqual((r["at"], r["open"], r["players"]), ("search", False, []), "back where it was, by hand: it stays")
                    r = page.evaluate(close, ["search", ""])
                    self.assertEqual((r["at"], r["open"], r["players"]), ("search", False, []), "the place moved on stays")
                    r = page.evaluate(close, ["next", ""])
                    self.assertEqual((r["open"], r["players"], r["title"]), (True, [r["next"]], r["nextTitle"]), "the next video keeps its player")
                    page.keyboard.press("Escape")
                    page.wait_for_function("() => !document.querySelector('.media-dialog iframe')", timeout=5000)
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class KindsLabel(unittest.TestCase):
    def test_mostrar_stays_one_word(self):
        # (round 41 review) the label's 4rem box was 1px short of "MOSTRAR": at 115–150 % text (and with relaxed
        # spacing) it broke "MOSTRA" / "R"
        problems: list[str] = []
        errors: list[str] = []
        for w, prefs in ((768, {"text": 150}), (1280, {"text": 115}), (1280, {"text": 130}), (1280, {"text": 150}),
                         (1280, {"text": 100, "spacing": "relaxed"}), (1280, {"text": 150, "spacing": "relaxed"})):
            ctx = new_context(w, 900, lang="es", prefs=prefs)
            try:
                page = opened(ctx, "es/watch/", errors)
                r = page.evaluate("""() => { const l = document.getElementById('watch-kinds-label'), g = document.createRange(); g.selectNodeContents(l);
                    const chip = document.querySelector('.watch-kinds .chip'), line = document.querySelector('.watch-hidden svg');
                    return { lines: g.getClientRects().length, chip: chip ? Math.round(chip.getBoundingClientRect().left) : 0,
                             line: line && line.getBoundingClientRect().width ? Math.round(line.getBoundingClientRect().left) : null }; }""")
                if r["lines"] != 1:
                    problems.append(f"{w}px {prefs}: the label on {r['lines']} lines")
                if r["line"] is not None and abs(r["line"] - r["chip"]) > 1:
                    problems.append(f"{w}px {prefs}: the hidden line starts at {r['line']}px, the chips at {r['chip']}px")
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


# a closed menu's value: whole beside its arrow (the text's width, measured in the menu's own font, and the room)
MENU_VALUES = r"""() => [...document.querySelectorAll('.watch-field > select')].filter((s) => s.offsetParent !== null).map((s) => {
  const cs = getComputedStyle(s), span = document.createElement('span');
  span.style.cssText = 'position:absolute;white-space:pre;visibility:hidden'; span.style.font = cs.font; span.style.letterSpacing = cs.letterSpacing;
  span.textContent = s.options[s.selectedIndex].text; document.body.appendChild(span);
  const w = span.getBoundingClientRect().width; span.remove();
  return { text: span.textContent, w: Math.round(w), room: Math.round(s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 20) }; })"""


# a phone's words on the screen: the label "Show"'s width and the group's name, each weekly / podcast chip's full and
# short words (as seen: "" when hidden), the hidden line's short and full words (as seen)
PHONE_WORDS = r"""() => {
  const seen = (e) => (e && e.offsetParent !== null ? e.textContent.trim() : '');
  const label = document.getElementById('watch-kinds-label'), group = document.querySelector('.watch-kinds');
  const chips = ['weekly', 'podcast'].map((k) => [k, document.querySelector(`.watch-kinds .chip[\\@click="toggleKind('${k}')"]`)])
    .filter(([, b]) => b).map(([k, b]) => [k, seen(b.querySelector('.watch-kind-full')), seen(b.querySelector('.watch-kind-short'))]);
  return { label: Math.round(label.getBoundingClientRect().width), group: (document.getElementById(group.getAttribute('aria-labelledby')) || {}).textContent.trim(),
           chips, hidden: seen(document.querySelector('.watch-hidden-short')), hiddenFull: seen(document.querySelector('.watch-hidden-full')) };
}"""


class Phones(unittest.TestCase):
    def test_a_phone_and_large_text(self):
        problems: list[str] = []
        errors: list[str] = []
        cases = [(390, 844, "en", None, None)] + [(320, 800, lang, {"text": 150}, theme) for lang in ("en", "es") for theme in ("light", "dark")]
        for w, h, lang, prefs, theme in cases:
            ctx = new_context(w, h, lang=lang, prefs=prefs, theme=theme)
            where = f"/{pre(lang)}watch/ {w}px {prefs or ''} {theme or ''}"
            try:
                page = opened(ctx, pre(lang) + "watch/", errors)
                wait_seen(page, expected(lang, State(), at=""), where)
                box = page.locator(".watch-filters").bounding_box()
                if not box or box["x"] < 0 or box["x"] + box["width"] > w + 0.5:
                    problems.append(f"{where}: the filter card {box} is not inside the {w}px window")
                # (round 41 review) the Year / Length / Sort / Playlist menus folded behind "More filters": the first
                # video was more than a screen of menus below the list's title (two and a half at 150 % text)
                toggle = page.locator(".watch-more-toggle")
                if not toggle.is_visible() or toggle.get_attribute("aria-expanded") != "false" or page.locator(".watch-fields").is_visible():
                    problems.append(f"{where}: the menus are not folded behind More filters")
                # (round 41 review) …and the rest of the card in fewer words: the label "Show" for screen readers only,
                # the weekly and podcast chips' shorter words (two chips a row), the hidden line's — the card was still
                # twice the old one's height at 150 % text (1,017px at 320px)
                phone = page.evaluate(PHONE_WORDS)
                if phone["label"] > 1 or phone["group"] != word("media.filter_kinds", lang):
                    problems.append(f"{where}: the label Show is on the screen ({phone['label']}px) or not the chips' name ({phone['group']!r})")
                for k, full, short in phone["chips"]:
                    if (full, short) != ("", word(f"media.kind_{k}_short", lang)):
                        problems.append(f"{where}: the {k} chip says {full!r} / {short!r}, not its phone words")
                d = Site.of(lang)
                want = d["model"].hidden(State(), d["model"].view(State())[1], lang, short=True)
                if (phone["hidden"], phone["hiddenFull"]) != (want, ""):
                    problems.append(f"{where}: the hidden line says {phone['hidden']!r} (full words {phone['hiddenFull']!r}), not {want!r}")
                card_h = page.locator(".watch-filters").bounding_box()["height"]
                if not prefs:
                    gap = page.evaluate("() => { const v = document.getElementById('videos').getBoundingClientRect().top; const c = [...document.querySelectorAll('#videos article.vid-card')].find((a) => a.offsetParent); return c.getBoundingClientRect().top - v; }")
                    if gap > 0.9 * h:
                        problems.append(f"{where}: the first video is {gap:.0f}px below the list's title (nearly a screen or more)")
                elif card_h > 1.1 * h:
                    problems.append(f"{where}: the filter card is {card_h:.0f}px tall, more than a screen ({h}px)")
                toggle.click()
                page.wait_for_function("() => document.querySelector('.watch-more-toggle').getAttribute('aria-expanded') === 'true' && document.querySelector('.watch-fields').offsetParent !== null", timeout=5_000)
                for m in page.evaluate(MENU_VALUES):
                    if m["w"] > m["room"]:
                        problems.append(f"{where}: the menu's value {m['text']!r} is cut ({m['w']}px in {m['room']}px)")
                # (round 41 review) a chosen value too ("Menos de 5 min (92)" was cut at 320px with 150 % text): its
                # label alone, whole
                if prefs and page.locator("select[x-model=len]").count():
                    for b in [o for o in page.evaluate("() => [...document.querySelectorAll('select[x-model=len] option')].filter((o) => !o.disabled).map((o) => o.value)") if o]:
                        page.select_option("select[x-model=len]", b)
                        label = word(f"media.len_{b}", lang)
                        page.wait_for_function("(t) => { const s = document.querySelector('select[x-model=len]'); return s.options[s.selectedIndex].text === t; }", arg=label, timeout=10_000)
                        for m in page.evaluate(MENU_VALUES):
                            if m["w"] > m["room"]:
                                problems.append(f"{where}: length {b}: the menu's value {m['text']!r} is cut ({m['w']}px in {m['room']}px)")
                    page.select_option("select[x-model=len]", "")
                    wait_seen(page, expected(lang, State(), at=""), f"{where}: any length again")
                for when in ("default", "weekly on"):
                    if when == "weekly on":
                        if "weekly" not in Site.of(lang)["chips"]:
                            break
                        chip(page, "weekly").scroll_into_view_if_needed()
                        chip(page, "weekly").click()
                        wait_seen(page, expected(lang, State(types=frozenset({"video", "short", "weekly"}))), f"{where}: weekly on")
                    r = page.evaluate(SIDEWAYS)
                    if r["moved"] > 0 or r["scrollWidth"] > r["width"]:
                        problems.append(f"{where} ({when}): scrolls {r['moved']}px sideways: {r['wide']}")
                    wide = page.evaluate("(w) => [...document.querySelectorAll('.watch-filters .chip, .watch-filters select, .watch-hidden')]"
                                         ".filter((e) => e.offsetParent !== null && e.getBoundingClientRect().right > w + 0.5)"
                                         ".map((e) => e.textContent.trim().slice(0, 40))", w)
                    if wide:
                        problems.append(f"{where} ({when}): past the edge: {wide}")
            finally:
                ctx.close()
        # (an address that chose a menu: PhoneArrival) from 640px no "More filters" (the menus always shown)
        ctx = new_context(640, 900)
        try:
            page = opened(ctx, "watch/", errors)
            self.assertFalse(page.locator(".watch-more-toggle").is_visible())
            self.assertTrue(page.locator(".watch-fields").is_visible())
            # …and the chips' and the line's own words, the label "Show" on the screen
            wide = page.evaluate(PHONE_WORDS)
            self.assertGreater(wide["label"], 1)
            for k, full, short in wide["chips"]:
                self.assertEqual((full, short), (word(f"media.kind_{k}", "en"), ""), k)
            self.assertEqual(wide["hidden"], "")
            self.assertTrue(wide["hiddenFull"])
        finally:
            ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


# a phone's applied filters as seen: the "More filters" count and whether it is open, the menus on the screen or not,
# each pill's words, name, box and whether its words are whole; the list's first card (its top below #videos' and in
# the window), sideways scroll
APPLIED = r"""() => {
  const seen = (e) => !!e && e.offsetParent !== null, box = (e) => { const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom, h: r.height }; };
  const btn = document.querySelector('.watch-more-toggle'), n = btn.querySelector('.media-chip-n'), card = document.querySelector('.watch-filters').getBoundingClientRect();
  const first = [...document.querySelectorAll('#videos article.vid-card')].find(seen), top = first ? first.getBoundingClientRect().top : null;
  return { open: btn.getAttribute('aria-expanded'), btn: seen(btn), n: seen(n) ? n.textContent.trim() : '', menus: seen(document.querySelector('.watch-fields')),
    pills: [...document.querySelectorAll('.watch-set')].filter(seen).map((b) => ({ text: b.textContent.trim(), name: b.getAttribute('aria-label') || '', h: box(b).h,
      inside: box(b).l >= card.left - 0.5 && box(b).r <= card.right + 0.5, whole: b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1 })),
    gap: top === null ? null : Math.round(top - document.getElementById('videos').getBoundingClientRect().top), top: top === null ? null : Math.round(top),
    sideways: document.documentElement.scrollWidth - innerWidth };
}"""


def story_playlist(lang: str) -> str:
    """The playlist of Listen's La Viña card with the most videos (its link: /watch/?pl=<id>#videos), "" without one."""
    root = S["site"] / "es" if lang == "es" else S["site"]
    html = (root / "listen" / "index.html").read_text(encoding="utf-8")
    ids = [i for i in re.findall(r'href="[^"]*/watch/\?pl=([\w-]+)#videos"', html) if i in Site.of(lang)["plIds"]]
    m = Site.of(lang)["model"]
    return max(ids, default="", key=lambda i: len(m.view(State(types=frozenset(KINDS), pl=Site.of(lang)["plIds"].index(i)))[0]))


def pill_words(lang: str, year="", ln="", sort="", pl="") -> list[str]:
    """What the pills say, in the menus' order and words."""
    out = []
    if year:
        out.append(word("media.filter_year", lang) + ": " + year)
    if ln:
        out.append(word("media.filter_length", lang) + ": " + word(f"media.len_{ln}", lang))
    if sort:
        out.append(word("media.sort", lang) + ": " + word(f"media.sort_{sort}", lang))
    if pl:
        out.append(word("media.filter_playlist", lang) + ": " + Site.of(lang)["init"]["playlists"][Site.of(lang)["plIds"].index(pl)])
    return out


class PhoneArrival(unittest.TestCase):
    REMOVE = json.loads((ROOT_I18N / "library.json").read_text(encoding="utf-8"))["library.remove_filter"]

    def addresses(self, lang: str) -> list[tuple[str, list[str]]]:
        """(the address's query, the pills it must show) — the busiest year and length, so a video is there to see"""
        _, f = Site.of(lang)["model"].view(State())
        year = max(sorted(f["y"]), key=lambda y: f["y"][y])
        out = [(f"?year={year}", pill_words(lang, year)), ("?sort=old", pill_words(lang, sort="old"))]
        if f["len"]:
            ln = max(sorted(f["len"]), key=lambda b: f["len"][b])
            out += [(f"?len={ln}", pill_words(lang, ln=ln)), (f"?year={year}&len={ln}&sort=long", pill_words(lang, year, ln, "long"))]
        pl = story_playlist(lang)
        if pl:
            out.insert(0, (f"?pl={pl}", pill_words(lang, pl=pl)))
        # (second pass) three menus, one of them the playlist with the longest name (up to 80 characters: YouTube's own
        # limit is 150) in its busiest year: its pill took six lines in half the card's width, and at 360px in Spanish
        # the first video was 688px below the list's title
        names, m = Site.of(lang)["init"]["playlists"], Site.of(lang)["model"]
        for p in sorted((p for p in Site.of(lang)["plIds"] if p), key=lambda p: -len(names[Site.of(lang)["plIds"].index(p)])):
            i = Site.of(lang)["plIds"].index(p)
            f = m.view(State(types=frozenset(KINDS), pl=i))[1]
            if len(names[i]) > 80 or p in Site.of(lang)["init"].get("plKinds", {}) or not f["y"]:
                continue
            year = max(sorted(f["y"]), key=lambda y: f["y"][y])
            out += [(f"?pl={p}", pill_words(lang, pl=p)), (f"?pl={p}&year={year}&sort=az", pill_words(lang, year, sort="az", pl=p))]
            break
        return out

    def test_a_link_with_a_menu_shows_its_first_video_and_names_the_filter(self):
        # an address that chose a menu opened "More filters" by itself: the first video of Listen's La Viña playlist
        # links was 928px (es: 1,032px) down an 844px phone — nothing of the list on the screen
        errors: list[str] = []
        problems: list[str] = []
        for w, h in ((390, 844), (360, 740)):
            for lang in ("en", "es"):
                for query, pills in self.addresses(lang):
                    where = f"/{pre(lang)}watch/{query} {w}px"
                    ctx = new_context(w, h, lang=lang)
                    try:
                        page = opened(ctx, pre(lang) + "watch/" + query + "#videos", errors)
                        page.wait_for_function("() => { const d = document.querySelector('[x-data=videoPage]')._x_dataStack[0]; return d.ready && d.client; }", timeout=20_000)
                        page.wait_for_function(FRAMES)
                        page.wait_for_function("() => Math.abs(document.getElementById('videos').getBoundingClientRect().top - parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)) < 3", timeout=10_000)
                        r = page.evaluate(APPLIED)
                        if r["menus"] or r["open"] != "false":
                            problems.append(f"{where}: the menus are open on arrival")
                        if [p["text"] for p in r["pills"]] != pills or r["n"] != str(len(pills)):
                            problems.append(f"{where}: the pills say {[p['text'] for p in r['pills']]} ({r['n']}), not {pills}")
                        if [p["name"] for p in r["pills"]] != [self.REMOVE[lang].replace("{label}", t) for t in pills]:
                            problems.append(f"{where}: the pills are named {[p['name'] for p in r['pills']]}")
                        if not all(p["inside"] and p["whole"] and p["h"] >= 44 for p in r["pills"]):
                            problems.append(f"{where}: a pill is cut, past the card or under 44px: {r['pills']}")
                        if r["gap"] is None or r["gap"] > 0.9 * h:
                            problems.append(f"{where}: the first video is {r['gap']}px below the list's top (0.9 of {h}px at most)")
                        if len(pills) == 1 and (r["top"] is None or r["top"] > h - 24):     # (one filter: also in the window)
                            problems.append(f"{where}: the first video starts {r['top']}px down a {h}px screen")
                        if r["sideways"] > 0:
                            problems.append(f"{where}: scrolls {r['sideways']}px sideways")
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])

    def test_one_tap_takes_a_filter_off(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            pl = story_playlist(lang)
            if not pl:
                self.skipTest("no La Viña playlist in the build")
            ctx = new_context(390, 844, lang=lang)
            try:
                page = opened(ctx, f"{pre(lang)}watch/?pl={pl}#videos", errors)
                i = Site.of(lang)["plIds"].index(pl)
                every = State(types=frozenset(KINDS), pl=i)
                wait_list = lambda st, what: page.wait_for_function(
                    "(w) => { const s = (" + SEEN + ")(); return s.status === w.status && JSON.stringify(s.cards) === JSON.stringify(w.cards); }",
                    arg=expected(lang, st), timeout=20_000)
                wait_list(every, "the playlist")
                # unfolded, the menus say it themselves (no pill); folded again, the pill
                page.locator(".watch-more-toggle").click()
                page.wait_for_function("() => (" + APPLIED + ")().menus && !(" + APPLIED + ")().pills.length", timeout=5_000)
                self.assertEqual(page.locator("select[x-model=pl]").input_value(), str(i))
                page.select_option("select[x-model=sort]", "old")
                page.locator(".watch-more-toggle").click()
                page.wait_for_function("() => !(" + APPLIED + ")().menus && (" + APPLIED + ")().pills.length === 2", timeout=5_000)
                self.assertEqual([p["text"] for p in page.evaluate(APPLIED)["pills"]], pill_words(lang, sort="old", pl=pl))
                # by touch or mouse: the order off, then (by keyboard) the playlist — its link's kinds go with it
                page.get_by_role("button", name=self.REMOVE[lang].replace("{label}", pill_words(lang, sort="old")[0]), exact=True).click()
                wait_list(every, "the order off")
                self.assertEqual(page.evaluate(APPLIED)["n"], "1")
                page.get_by_role("button", name=self.REMOVE[lang].replace("{label}", pill_words(lang, pl=pl)[0]), exact=True).focus()
                page.keyboard.press("Enter")
                wait_list(State(), "the playlist off")
                self.assertEqual(page.evaluate("() => location.search + location.hash"), "#videos")
                seen = page.evaluate(APPLIED)
                self.assertEqual((seen["pills"], seen["n"], seen["menus"]), ([], "", False))
                self.assertTrue(page.evaluate("() => document.activeElement.classList.contains('watch-more-toggle')"),
                                f"the keyboard is on More filters, not {page.evaluate(WHERE_FOCUS)}")
                page.close()
                # a language: its button on the screen, pressed; one tap takes it off
                if page_langs(lang):
                    page = opened(ctx, f"{pre(lang)}watch/?lang=es#videos", errors)
                    wait_seen(page, expected(lang, State(vlang="lv"), at="?lang=es#videos"), "the language")
                    btn = page.locator(".watch-filters button[lang=es]")
                    self.assertEqual((btn.is_visible(), btn.get_attribute("aria-pressed")), (True, "true"))
                    self.assertLess(btn.bounding_box()["y"], 844, "on the screen")
                    btn.click()
                    wait_list(State(), "the language off")
                    self.assertEqual(page.evaluate("() => location.search + location.hash"), "#videos")
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_large_text_dark_and_wider_windows(self):
        errors: list[str] = []
        problems: list[str] = []
        for lang in ("en", "es"):
            # every menu set, the playlist the one with the longest name
            names = Site.of(lang)["init"]["playlists"]
            kind_ids = set(Site.of(lang)["init"].get("plKinds", {}))
            ids = [p for p in Site.of(lang)["plIds"] if p and p not in kind_ids]
            pl = max(ids, key=lambda p: len(names[Site.of(lang)["plIds"].index(p)]), default="")
            _, f = Site.of(lang)["model"].view(State())
            year = max(sorted(f["y"]), key=lambda y: f["y"][y])
            query = f"?year={year}&sort=old" + (f"&pl={pl}" if pl else "")
            want = pill_words(lang, year, sort="old", pl=pl)
            for theme in ("light", "dark"):
                ctx = new_context(320, 800, lang=lang, prefs={"text": 150}, theme=theme)
                where = f"/{pre(lang)}watch/{query} 320px 150 % {theme}"
                try:
                    page = opened(ctx, pre(lang) + "watch/" + query, errors)
                    page.wait_for_function("(n) => (" + APPLIED + ")().pills.length === n", arg=len(want), timeout=20_000)
                    r = page.evaluate(APPLIED)
                    if [p["text"] for p in r["pills"]] != want or r["menus"]:
                        problems.append(f"{where}: {r}")
                    if not all(p["inside"] and p["whole"] and p["h"] >= 44 for p in r["pills"]):
                        problems.append(f"{where}: a pill is cut, past the card or under 44px: {r['pills']}")
                    s = page.evaluate(SIDEWAYS)
                    if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                        problems.append(f"{where}: scrolls {s['moved']}px sideways: {s['wide']}")
                finally:
                    ctx.close()
            ctx = new_context(640, 900, lang=lang)
            try:
                page = opened(ctx, pre(lang) + "watch/" + query, errors)
                page.wait_for_function("() => document.querySelector('[x-data=videoPage]')._x_dataStack[0].ready", timeout=20_000)
                r = page.evaluate(APPLIED)
                if r["btn"] or r["pills"] or not r["menus"]:
                    problems.append(f"/{pre(lang)}watch/{query} 640px: More filters or a pill on the screen, or no menus: {r}")
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


def page_langs(lang: str) -> bool:
    """Whether the page has Language buttons (videos in both languages in its grid)."""
    return len({v["c"] for v in Site.of(lang)["model"].items}) == 2


# (second pass) each card on the screen: its thumbnail's and its text's boxes inside it
ROWS = r"""() => [...document.querySelectorAll('#videos article.vid-card')].filter((a) => a.offsetParent !== null).map((a) => {
  const c = a.getBoundingClientRect(), cs = getComputedStyle(a), box = (q) => { const r = a.querySelector(q).getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height }; };
  const inner = c.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth);
  const h3 = a.querySelector('h3');
  return { inner, r: c.right, b: c.bottom, thumb: box('.vid-thumb'), body: box('.vid-body'), long: h3.scrollWidth > h3.clientWidth + 1 }; })"""


class PhoneCards(unittest.TestCase):
    def test_a_phones_card_is_a_small_picture_over_its_text(self):
        # (third pass) the phone cards as they were before round 41b: a row (the picture beside the text, its title cut
        # at three narrow lines) was not asked for, and cut many more titles
        problems: list[str] = []
        errors: list[str] = []
        cases = [(w, lang, None, 0.4) for w in (320, 360, 390, 430, 600) for lang in ("en", "es")]
        cases += [(639, "es", None, 0.4), (360, "es", {"text": 115}, 0.4)]
        cases += [(390, "en", {"text": 130}, 1), (320, "es", {"text": 150}, 1), (640, "en", None, 1)]
        for w, lang, prefs, part in cases:
            ctx = new_context(w, 800, lang=lang, prefs=prefs)
            where = f"/{pre(lang)}watch/ {w}px {prefs or ''}"
            try:
                page = opened(ctx, pre(lang) + "watch/", errors)
                wait_seen(page, expected(lang, State(), at=""), where)
                page.wait_for_function("() => document.fonts.status === 'loaded'", timeout=10_000)
                cards = page.evaluate(ROWS)
                for i, c in enumerate(cards):
                    t, b = c["thumb"], c["body"]
                    if b["t"] < t["b"] - 1 or b["l"] > t["l"] + 1 or abs(t["w"] - part * c["inner"]) > 2:
                        problems.append(f"{where}: card {i + 1}: {c}")
                    if b["r"] > c["r"] + 0.5 or b["b"] > c["b"] + 0.5 or t["b"] > c["b"] + 0.5 or c["long"] or abs(t["h"] * 16 - t["w"] * 9) > 32:
                        problems.append(f"{where}: card {i + 1}: something past its card: {c}")
                s = page.evaluate(SIDEWAYS)
                if s["moved"] > 0 or s["scrollWidth"] > s["width"]:
                    problems.append(f"{where}: scrolls {s['moved']}px sideways: {s['wide']}")
            finally:
                ctx.close()
        self.assertEqual(problems[:6], [])
        self.assertEqual(errors, [])


# (round 41 review) the cards whose text block is wider than the card (clipped by its overflow: hidden) — the Spanish
# "2 nov 2026 · Lengua de señas americana (ASL)" made it 24px wider at 320px and cut half the Share button —, a Share
# button not whole inside its card, a date · playlist line that ends past its block
CARDS_FIT = r"""() => [...document.querySelectorAll('#videos article.vid-card')].filter((a) => a.offsetParent !== null).flatMap((a, i) => {
  const r = a.getBoundingClientRect(), body = a.querySelector('.vid-body').getBoundingClientRect(), out = [];
  const share = a.querySelector('button[data-share]'), meta = a.querySelector('.vid-body .truncate');
  if (body.right > r.right + 0.5) out.push(`card ${i + 1}: its text ${Math.round(body.right - r.right)}px past the card`);
  if (share && share.offsetParent !== null) { const s = share.getBoundingClientRect();
    if (s.right > r.right + 0.5 || s.left < r.left - 0.5) out.push(`card ${i + 1}: the Share button not whole`); }
  if (meta && meta.getBoundingClientRect().right > body.right + 0.5) out.push(`card ${i + 1}: the date line past its block`);
  return out; })"""
# the search box's hint: its width in the box's own font, and the room for it (the box less its padding, its borders and
# the clear button Chrome keeps a place for — 24px, more than it takes)
HINT = r"""() => { const i = document.querySelector('.watch-filters input[type=search]'), cs = getComputedStyle(i), s = document.createElement('span');
  s.style.cssText = 'position:absolute;white-space:pre;visibility:hidden'; s.style.font = cs.font; s.style.letterSpacing = cs.letterSpacing; s.textContent = i.placeholder;
  document.body.appendChild(s); const w = s.getBoundingClientRect().width; s.remove();
  const room = i.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth) - 24;
  const label = i.closest('label').querySelector('.sr-only');
  return { text: i.placeholder, w: Math.round(w), room: Math.round(room), label: label ? label.textContent.trim() : '' }; }"""


class NarrowScreens(unittest.TestCase):
    def test_a_cards_text_stays_inside_it(self):
        # (round 41 review) on /es/watch/ at 320px 13 of the 24 cards cut their date · playlist line and half their
        # Share button: the text block took the width of that one-line line, wider than the card
        problems: list[str] = []
        errors: list[str] = []
        for w, lang, prefs in ((320, "es", None), (360, "es", None), (320, "en", None), (320, "es", {"text": 150}), (360, "en", {"text": 150})):
            ctx = new_context(w, 800, lang=lang, prefs=prefs)
            where = f"/{pre(lang)}watch/ {w}px {prefs or ''}"
            try:
                page = opened(ctx, pre(lang) + "watch/", errors)
                wait_seen(page, expected(lang, State(), at=""), where)
                page.wait_for_function("() => document.fonts.status === 'loaded'", timeout=10_000)
                problems += [f"{where}: {p}" for p in page.evaluate(CARDS_FIT)]
                # …the browser's own cards too (Load more: the next 24, drawn from the template)
                if len(Site.of(lang)["model"].view(State())[0]) > 24:
                    more = page.locator("#videos button", has_text=word("media.load_more", lang))
                    more.scroll_into_view_if_needed()
                    more.click()
                    wait_seen(page, expected(lang, State(), n=48, at=""), f"{where}: Load more")
                    problems += [f"{where} (Load more): {p}" for p in page.evaluate(CARDS_FIT)]
            finally:
                ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])

    def test_the_words_seen_at_every_width(self):
        # (round 41 review) the search box's hint was cut on phones ("Search by title, playlist or season…" in about
        # 180px at 320px); and the weekly open meetings' card said turn on “Weekly open meetings” where a phone's chip
        # reads "Open meetings 47" — the card now quotes words the chip shows at every width
        problems: list[str] = []
        errors: list[str] = []
        for w in (320, 390, 768, 1280):
            for lang in ("en", "es"):
                for theme in ("light", "dark"):
                    ctx = new_context(w, 900, lang=lang, theme=theme)
                    where = f"/{pre(lang)}watch/ {w}px {theme}"
                    try:
                        page = opened(ctx, pre(lang) + "watch/", errors)
                        page.wait_for_function("() => document.fonts.status === 'loaded'", timeout=10_000)
                        hint = page.evaluate(HINT)
                        if hint["text"] != word("media.search_videos_ph", lang) or hint["w"] > hint["room"]:
                            problems.append(f"{where}: the hint {hint['text']!r} ({hint['w']}px) is cut in {hint['room']}px")
                        if hint["label"] != word("media.search_videos", lang):
                            problems.append(f"{where}: the search's label for screen readers is {hint['label']!r}")
                        if "weekly" in Site.of(lang)["chips"]:
                            card = page.locator(".watch-paths a").first.inner_text()
                            quoted = re.findall(r"[“«]([^”»]+)[”»]", card)
                            seen = chip(page, "weekly").inner_text()
                            if len(quoted) != 1 or quoted[0].lower() not in seen.lower():
                                problems.append(f"{where}: the card says {quoted}, the chip {seen!r}")
                    finally:
                        ctx.close()
        self.assertEqual(problems, [])
        self.assertEqual(errors, [])


class WithoutJavaScript(unittest.TestCase):
    def test_the_default_view_and_the_noscript_line(self):
        ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                       reduced_motion="reduce", service_workers="block")
        try:
            page = ctx.new_page()
            answered(page.goto(url("watch/"), wait_until="load", timeout=60_000), "watch/")
            self.assertFalse(page.locator(".watch-filters").is_visible(), "filters that would do nothing: hidden")
            line = page.locator("#videos noscript p")
            self.assertTrue(line.is_visible(), "the <noscript> line")
            self.assertIn(word("media.noscript_videos", "en").split(":")[0], line.inner_text())
            self.assertEqual(urlsplit(line.locator("a").get_attribute("href")).hostname, "www.youtube.com")
            seen = page.evaluate(SEEN)
            self.assertEqual(seen["cards"], expected("en", State())["cards"], "the newest 24 videos and Shorts")
            self.assertEqual(seen["status"], expected("en", State())["status"])
            self.assertFalse(page.locator("#videos button", has_text=word("media.load_more", "en")).is_visible())
            self.assertTrue(page.locator("main lite-youtube.media-lyt").is_visible(), "the latest video")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
