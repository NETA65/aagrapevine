"""Round 43 · Watch's grid is always full (/watch/ and /es/watch/: src/pages/watch.njk, src/assets/js/media.js videoPage,
src/assets/css/areas/media.css). The owner, 2026-12-03: "on watch page currently we are displaying 24 videos, but what
happens is when a monitor is wide it leaves a empty box, so lets change from 24 videos to be calculated dynamically from
anywhere between 15 to 24, that way whatever grid the page displays is always full". So how many cards show is worked
out from the grid's columns: the most full rows that 24 cards fill (24 in one to four columns, 20 in five), "Load more"
adds as many, and a list that goes on always ends in a full row — after a window is resized or turned, or the text made
larger, too. tests/browser/test_r43_watch.py has what a person sees in a real browser.

Everything here runs in Node.js (tests/nodejs.py) on videos of the test's own: media.js on the pretend page of
tests/test_r41_watch.py (its WATCH_JS: the server's own page JSON and /videos-index.json) with a ruler whose computed
columns the test sets (columns), and the page built in memory from that module's fixture.

  * Pages        — the cards of a page for one to twelve columns (15–24 for one to eight); columns that cannot be
                   counted (a grid that is not drawn, an old browser): 24, as before; counted for the first time later
                   (a tab opened in the background): that page then.
  * FiveColumns  — the default view in five columns: "Showing 20 of 94", four of the server's 24 cards hidden, "Load
                   more" 40, 60, 80, then the 94th alone in a short last row; nothing downloaded before it.
  * Resized      — five columns → four → three → two → one → five: the first page is the columns' own (20, 24, 24, 24, 24,
                   20), in the server's grid, nothing downloaded — however often the window is dragged; after "Load more"
                   full rows, never fewer than were asked for; a card that the keyboard is on, or whose video is playing,
                   never goes: one of the last four of the 24, four columns → five: the 25th card (the full list
                   fetched, the browser's grid; a list that cannot load: the 24 stay, "Try again" fills the row).
  * CannotLoad   — "Load more" while the full list does not load: the grid as it was (full rows, the status, the button), each
                   press one more try; once it loads, the next page. Under a filter: the server's cards, to their end.
  * Filters      — in five columns: a list of more than 24 starts with 20, one of 21 to 24 is shown whole (no "Load more"
                   for one to four videos), a shorter one too; a window made wider; the reset; the room the grid holds while the full list
                   loads (holdRange) is what the list will take: 20 cards' or, for a list of 24 or fewer, its own.
  * WholeList    — a default view of 22 videos: all of them in five columns, no "Load more".
  * Listen       — its rows as before: 24 at a time, whatever the columns.
  * BuiltPage    — the two grids and the ruler have the same classes; the server's 24 cards each hidden past the limit; the
                   status's number (24; 20 on a wide grid) and data-watch-fill only while the list has more than the
                   24; the style rule's numbers are the grid's (--cards-min, the gap, --cards-max) and MEDIA_SSR's.

    python -m unittest tests.test_r43_watch -v
"""
from __future__ import annotations

import re
import sys
import unittest
from datetime import date, timedelta
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_r41_watch as W  # noqa: E402  (the module, not its classes: unittest would run them here again)
from nodejs import run_js  # noqa: E402
from test_r41_watch import I18N_KEYS, WATCH_JS, read, word  # noqa: E402

PAGE = 24


def vid(n: int, when: str, kind: str = "video", lang: str = "en", secs: int = 400) -> dict:
    v = f"r43v{n:07d}"
    return {"id": f"yt:{v}", "kind": "video", "title": f"Story {n}", "lang": lang, "category": "lv" if lang == "es" else "gv",
            "date": f"{when}T12:00:00Z", "status": "ok", "url": f"https://www.youtube.com/{'shorts/' if kind == 'short' else 'watch?v='}{v}",
            "extra": {"video_id": v, "playlists": [], "duration_sec": 45 if kind == "short" else secs, "is_short": kind == "short"}}


def channel(many: int) -> dict:
    """The newest video (the page's "Latest video") and `many` others: 94 are 22 Spanish ones and 2 Shorts among 70
    English videos, one every five days."""
    items = [vid(0, "2026-11-30")]
    for k in range(many):
        kind = "short" if k in (10, 50) else "video"
        items.append(vid(1 + k, str(date(2026, 11, 20) - timedelta(days=5 * k)), kind, "es" if kind == "video" and k % 4 == 1 and k < 88 else "en"))
    return {"updated": "2026-12-01T12:00:00Z", "playlists": [], "items": items}


BIG, SMALL = channel(94), channel(22)

JS = WATCH_JS + r"""
// a page whose grid has `cols` columns (the ruler's computed track list; "none": not drawn), resized by the test (resize:
// the ResizeObserver's callback, then Alpine's "ready" watchers once the list is in)
function grid(data, cols, query, opts) {
  let now = cols;
  const seen = [];
  const sv = serverSide(data, "en");
  const globals = {
    getComputedStyle: (el) => ({ getPropertyValue: () => "",
      gridTemplateColumns: el && el.hasAttribute && el.hasAttribute("data-watch-ruler") ? (typeof now === "number" ? Array(now).fill("301.25px").join(" ") : now) : "" }),
    ResizeObserver: class { constructor(fn) { seen.push(fn); } observe() {} disconnect() {} },
  };
  const m = watchPage(sv, "en", query || "", { ...(opts || {}), globals,
    html: '<div data-watch-ruler><span></span></div><div data-watch-ssr data-watch-fill></div>' });
  m.sv = sv;
  m.settle = async () => { for (let i = 0; i < 3; i++) { await m.p.tick(); m.fire("ready"); } await m.p.tick(); };
  m.resize = async (n) => { now = n; seen.forEach((fn) => fn([])); await m.settle(); };
  return m;
}
function see(m) {
  const c = m.c;
  return { cols: c.cols, page: c.page, shown: c.shown, limit: c.limit, client: c.client, ready: c.ready, failed: c.failed, hasMore: c.hasMore,
           status: c.statusText, cards: c.client ? c.visible.length : c.initial.filter((v, i) => i < c.limit && c.keep(v)).length,
           list: c.filtered.length, fetched: m.fetched.length, fill: m.p.$("[data-watch-ssr]").hasAttribute("data-watch-fill") };
}
const res = { pages: {}, unknown: [] };
for (let n = 1; n <= 12; n++) { const m = grid(input.big, n); res.pages[n] = see(m); }
for (const s of ["none", "", "repeat(auto-fill, minmax(min(100%, 240px), 1fr))"]) {
  const m = grid(input.big, s);
  const before = see(m);
  await m.resize(5);
  res.unknown.push([before, see(m)]);
}
{
  const m = grid(input.big, 5);
  res.five = [see(m)];
  for (let i = 0; i < 4; i++) { m.c.more(); await m.settle(); res.five.push(see(m)); }
}
res.walk = { server: [], more: [] };
{
  const m = grid(input.big, 5);
  for (const n of [5, 4, 3, 2, 1, 5]) { await m.resize(n); res.walk.server.push(see(m)); }
  m.c.more(); await m.settle();
  for (const n of [5, 4, 3, 2, 1, 5]) { await m.resize(n); res.walk.more.push(see(m)); }
}
{
  const m = grid(input.big, 4);
  res.wider = [see(m)];
  for (const n of [5, 4, 3, 5, 4]) { await m.resize(n); res.wider.push(see(m)); }
  m.c.more(); await m.settle(); res.wider.push(see(m));
  // "Load more" in three columns, from five
  const t = grid(input.big, 5);
  await t.resize(3);
  res.threeMore = [see(t)];
  t.c.more(); await t.settle();
  res.threeMore.push(see(t));
  // the keyboard on the 20th card (card 19), five columns: the first page has it; on the 21st: it stays, its row filled
  // up — and once the keyboard is elsewhere, the first page again
  const k = grid(input.big, 3);
  k.c.cardAt = () => 19;
  await k.resize(5);
  res.keyboard = [see(k)];
  await k.resize(3);
  k.c.cardAt = () => 20;
  await k.resize(5); res.keyboard.push(see(k));
  await k.resize(3); res.keyboard.push(see(k));
  k.c.cardAt = () => -1;
  await k.resize(5); res.keyboard.push(see(k));
  // not drawn for a moment (a column of no width): as it was
  await t.resize("0px");
  res.threeMore.push(see(t));
}
{
  const f = grid(input.big, 4, "", { fail: true });                         // a wider window needs nothing of the list
  await f.resize(5);
  res.fails = [see(f)];
  const m = grid(input.big, 4, "", { fail: true });                         // (the keyboard on the 22nd card: a 25th)
  m.c.cardAt = () => 21;
  await m.resize(5);
  res.fails.push(see(m));
  const n = grid(input.big, 4, "", { hold: true });                         // the list on its way, then back to four columns
  n.c.cardAt = () => 21;
  await n.resize(5);
  const waiting = see(n);
  await n.resize(4);
  n.release();
  await n.settle();
  res.back = [waiting, see(n)];
  // "Try again" once the list loads: the row filled
  let ok = false;
  const loads = (r) => { r.p.win.fetch = () => Promise.resolve({ ok: true, json: async () => JSON.parse(JSON.stringify(r.sv.index)) }); };
  const r = grid(input.big, 4, "", { fail: true });
  r.c.cardAt = () => 21;
  await r.resize(5);
  r.c.indexUrl = "/videos-index.json";
  loads(r);
  r.c.retryIndex();
  r.fire("ready");
  await r.settle();
  res.fails.push(see(r));
  // "Load more" while it does not load, twice; then it does. And under a filter.
  res.cannot = {};
  for (const cols of [5, 4]) {
    const l = grid(input.big, cols, "", { fail: true });
    const asked = [];
    const fetchWas = l.p.win.fetch;
    l.p.win.fetch = (...a) => { asked.push(1); return fetchWas(...a); };
    const steps = res.cannot[cols] = [];
    for (let i = 0; i < 2; i++) { l.c.more(); await l.settle(); steps.push({ ...see(l), asked: asked.length }); }
    loads(l);
    l.c.more(); await l.settle(); steps.push(see(l));
  }
  const q = grid(input.big, 5, "?q=story", { fail: true });
  await q.settle();
  res.cannot.filter = [see(q)];
  q.c.more(); await q.settle(); res.cannot.filter.push(see(q));
}
res.filters = {};
for (const [name, query] of Object.entries(input.filters)) {
  const held = grid(input.big, 5, query, { hold: true });
  await held.p.tick();
  const room = held.c.held ? held.c.holdRange() : null;
  held.release();
  await held.settle();
  res.filters[name] = { room: room && { n: room.n, most: room.most }, after: see(held) };
  if (name === "gv") {
    held.c.more(); await held.settle(); res.filters[name].more = see(held);
    await held.resize(4); res.filters[name].four = see(held);
    held.c.reset(); KEYS.forEach((k) => held.fire(k)); await held.settle();
    res.filters[name].reset = see(held);
  }
}
{
  // a filter chosen in four columns, the window then wider, the filter taken off again
  const m = grid(input.big, 4, "?lang=en");
  await m.settle();
  res.filtered = [see(m)];
  await m.resize(5); res.filtered.push(see(m));
  m.set("vlang", ""); await m.settle(); res.filtered.push(see(m));
}
{
  const m = grid(input.small, 5);
  res.small = [see(m)];
  await m.resize(4); res.small.push(see(m));
  const f = grid(input.small, 4);
  await f.resize(5);
  res.small.push(see(f));
}
{
  const eps = Array.from({ length: 60 }, (x, i) => ({ id: "pod:gv:e" + i, t: "Episode " + i, d: "2026-01-01", a: "https://x.test/" + i + ".mp3", sh: "gv", l: "en" }));
  const shows = { gv: { name: "Podcast", short: "Podcast" } };
  const lv = { initial: { shows, latest: {}, items: eps.slice(0, 24) }, index: { shows, items: eps }, T: serverSide(input.big, "en").T, total: 60, featured: "" };
  const a = watchPage(lv, "en", "", { component: "podcastPage" });
  await a.p.tick();
  res.listen = [a.c.statusText];
  a.c.more(); await a.p.tick(); res.listen.push(a.c.statusText, a.c.visible.length);
}
out(res);
"""
FILTERS = {"gv": "?lang=en", "lv": "?lang=es", "shorts": "?type=short", "search": "?q=story", "none": "?q=zzqqxx", "old": "?sort=old"}


class _Run:
    out: dict | None = None

    @classmethod
    def get(cls, test: unittest.TestCase) -> dict:
        if cls.out is None:
            cls.out = run_js(test, JS, data={"i18nKeys": I18N_KEYS, "big": BIG, "small": SMALL, "filters": FILTERS}, timeout=300)
        return cls.out


def showing(n: int, total: int) -> str:
    return word("media.showing", "en", n=n, total=total)


class Base(unittest.TestCase):
    def setUp(self):
        self.r = _Run.get(self)

    def full(self, s: dict, n: int, total: int = 94, what: str = "") -> None:
        """What shows: n cards of `total`, the status saying so, and a full last row while there are more."""
        self.assertEqual((s["cards"], s["status"], s["hasMore"]), (n, showing(n, total), n < total), f"{what}: {s}")
        if s["hasMore"]:
            self.assertEqual(n % s["cols"], 0, f"{what}: a hole in the last row: {s}")


class Pages(Base):
    def test_the_cards_of_a_page(self):
        want = {1: 24, 2: 24, 3: 24, 4: 24, 5: 20, 6: 24, 7: 21, 8: 24, 9: 18, 10: 20, 11: 22, 12: 24}
        for n, cards in want.items():
            s = self.r["pages"][str(n)]
            with self.subTest(columns=n):
                self.assertEqual((s["cols"], s["page"], s["shown"], s["limit"]), (n, cards, cards, cards))
                self.full(s, cards, what=f"{n} columns")
                self.assertTrue(15 <= cards <= PAGE, "the owner's 15 to 24")
                self.assertEqual((s["fill"], s["fetched"]), (False, 0), "the stylesheet's part over, nothing downloaded")

    def test_columns_that_cannot_be_counted(self):
        for before, after in self.r["unknown"]:
            self.assertEqual((before["cols"], before["page"], before["cards"], before["status"]), (0, 24, 24, showing(24, 94)), "as before round 43")
            self.assertTrue(before["fill"], "the stylesheet keeps its part until the columns are known")
            self.assertEqual((after["cols"], after["fill"], after["fetched"]), (5, False, 0))
            self.full(after, 20, what="counted later (a tab opened in the background)")


class FiveColumns(Base):
    def test_load_more_in_full_rows(self):
        for s, n in zip(self.r["five"], (20, 40, 60, 80, 94)):
            self.full(s, n, what="five columns")
        self.assertEqual([s["fetched"] for s in self.r["five"]], [0, 1, 1, 1, 1], "the full list at the first Load more")
        self.assertEqual([s["client"] for s in self.r["five"]], [False, True, True, True, True])


class Resized(Base):
    def test_the_servers_cards(self):
        for s, n in zip(self.r["walk"]["server"], (20, 24, 24, 24, 24, 20)):
            self.full(s, n, what="from five columns")
            self.assertEqual((s["client"], s["fetched"]), (False, 0), "the server's 24 are enough: nothing to download")

    def test_after_load_more(self):
        for s, n in zip(self.r["walk"]["more"], (40, 40, 42, 40, 40, 40)):
            self.full(s, n, what="40 asked for")

    def test_a_wider_window(self):
        # four columns → five: the 20 of a page that opened in five (never the owner's 24 gone over), and 24 in four and
        # three again: the count is the columns', not the widths' passed on the way
        for s, n in zip(self.r["wider"], (24, 20, 24, 24, 20, 24)):
            self.full(s, n, what="from four columns")
            self.assertEqual((s["client"], s["fetched"]), (False, 0), "the server's grid, nothing to download")
        self.full(self.r["wider"][6], 48, what="Load more: a page (24) more")
        self.full(self.r["threeMore"][0], 24, what="three columns")
        self.full(self.r["threeMore"][1], 48, what="Load more there: a page (24) more")
        self.assertEqual((self.r["threeMore"][2]["cols"], self.r["threeMore"][2]["cards"]), (3, 48), "a grid of no width: not counted")

    def test_the_card_with_the_keyboard_stays(self):
        # (the keyboard's card, the 20th and then the 21st: from three columns to five, back, to five once it is elsewhere)
        for s, n, client in zip(self.r["keyboard"], (20, 25, 24, 20), (False, True, True, True)):
            self.full(s, n, what="the card with the keyboard")
            self.assertEqual(s["client"], client, "the browser's grid once it took over")

    def test_while_the_list_is_on_its_way_and_when_it_cannot_load(self):
        waiting, after = self.r["back"]
        self.assertEqual((waiting["cards"], waiting["status"], waiting["hasMore"], waiting["fetched"]), (24, showing(24, 94), True, 1))
        self.full(after, 24, what="back in four columns before it came")
        self.assertFalse(after["client"], "the server's grid still shows them")
        wider, failed, again = self.r["fails"]
        self.full(wider, 20, what="a wider window, no list")
        self.assertEqual((wider["failed"], wider["fetched"]), (False, 0), "nothing asked for: no message about a list nobody wanted")
        self.assertEqual((failed["failed"], failed["client"], failed["cards"], failed["status"], failed["hasMore"]),
                         (True, False, 24, showing(24, 94), True), "the list did not load: the 24 stay")
        self.full(again, 25, what="Try again")


class CannotLoad(Base):
    def test_load_more(self):
        for cols, page in ((5, 20), (4, 24)):
            with self.subTest(columns=cols):
                first, second, loaded = self.r["cannot"][str(cols)]
                for k, s in enumerate((first, second)):
                    self.full(s, page, what="Load more, the list does not load: as it was")
                    self.assertEqual((s["failed"], s["client"], s["asked"]), (True, False, k + 1), "the message; each press one more try")
                self.full(loaded, 2 * page, what="Load more, the list loads")
                self.assertFalse(loaded["failed"])

    def test_under_a_filter_the_servers_cards_to_their_end(self):
        before, after = self.r["cannot"]["filter"]
        self.full(before, 20, 25, "a search of the server's 24 and the Latest video")
        self.full(after, 25, 25, "Load more: the rest of what there is")


class Filters(Base):
    def test_how_many_show(self):
        f = self.r["filters"]
        total = {"gv": 72, "lv": 22, "shorts": 2, "search": 95, "none": 0, "old": 94}
        shown = {"gv": 20, "lv": 22, "shorts": 2, "search": 20, "none": 0, "old": 20}
        for name, n in total.items():
            with self.subTest(filter=FILTERS[name]):
                self.assertEqual(f[name]["after"]["list"], n)
                self.full(f[name]["after"], shown[name], n, "five columns")
        self.full(f["gv"]["more"], 40, 72, "Load more")
        self.full(f["gv"]["four"], 40, 72, "four columns")
        self.assertEqual((f["gv"]["reset"]["shown"], f["gv"]["reset"]["client"]), (24, False), "the reset: a page of the columns there are")
        self.full(f["gv"]["reset"], 24, what="the reset")

    def test_the_room_held_while_the_list_loads(self):
        # a count the server wrote: exactly the cards that will show — 20 of a longer list, all 22 of La Viña's
        for name, n in (("gv", 20), ("lv", 22), ("shorts", 2), ("old", 20)):
            self.assertEqual(self.r["filters"][name]["room"], {"n": n, "most": n}, name)
        # …a search's is not known: what it surely has, at most a page
        self.assertEqual(self.r["filters"]["search"]["room"], {"n": 20, "most": 20}, "every one of the server's cards")
        self.assertEqual(self.r["filters"]["none"]["room"], {"n": 0, "most": 20})

    def test_a_window_made_wider_under_a_filter(self):
        four, five, off = self.r["filtered"]
        self.full(four, 24, 72, "four columns")
        self.full(five, 20, 72, "five columns: their first page")
        self.full(off, 20, 94, "the filter taken off: a page of five columns")
        self.assertFalse(off["client"], "…in the server's grid")


class WholeList(Base):
    def test_a_list_of_24_or_fewer_is_shown_whole(self):
        for s in self.r["small"]:
            self.full(s, 22, 22, "22 videos")
            self.assertEqual((s["client"], s["fetched"]), (False, 0), "nothing to download for it")


class Listen(Base):
    def test_rows_24_at_a_time(self):
        self.assertEqual(self.r["listen"], [showing(24, 60), showing(48, 60), 48])


class BuiltPage(unittest.TestCase):
    def setUp(self):
        W.BuiltPage.setUp(self)     # (the pages test_r41_watch builds, once: self.b)

    def test_the_grids_and_the_ruler(self):
        for url in ("/watch/", "/es/watch/"):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                grids = re.findall(r'<div class="(grid-cards watch-cards[^"]*)"([^>]*)>', html)
                self.assertEqual(len(grids), 3, "the ruler, the server's grid, the browser's")
                self.assertEqual(len({c for c, _ in grids}), 1, "the same columns in all three")
                self.assertEqual([a.strip() for _, a in grids],
                                 ['data-watch-ruler aria-hidden="true"', 'data-watch-ssr data-watch-fill :hidden="client"', 'x-ref="cards" x-show="visible.length"'])
                self.assertIn('data-watch-ruler aria-hidden="true"><span></span></div>', html, "the ruler: one empty cell, no words")
                hides = re.findall(r'x-show="keep\(v\)" :hidden="(\d+) >= limit"', html)
                self.assertEqual([int(i) for i in hides], list(range(PAGE)))
                # the status line and the grids in the list's own box (the style rule asks its width), Load more after it
                box = html.split('<div class="watch-list">', 1)[1]
                self.assertLess(box.index('x-ref="status"'), box.index("data-watch-ruler"))
                self.assertLess(box.index("data-watch-ssr"), box.index("data-watch-empty"))

    def test_the_status_number(self):
        for url, lang in (("/watch/", "en"), ("/es/watch/", "es")):
            with self.subTest(url=url):
                html = self.b["fixture"][url]
                status = re.search(r'<span x-text="statusText">(.*?)</span><span x-show="loading', html).group(1)
                number = '<span class="watch-n" data-n="20"><span>24</span></span>'
                self.assertIn(number, status)
                self.assertEqual(unescape(status.replace(number, "24")), word("media.showing", lang, n=24, total=30))
                self.assertEqual(unescape(status.replace(number, "20")), word("media.showing", lang, n=20, total=30), "what a wide grid says")
        # a list that the server writes whole: shown whole, whatever the columns
        edge = self.b["edge"]["/watch/"]
        self.assertNotIn("data-watch-fill", edge)
        self.assertNotIn("watch-n", re.search(r'<p aria-live="polite" aria-atomic="true" x-ref="status".*?</p>', edge, re.S).group(0))
        self.assertIn(f'<span x-text="statusText">{word("media.showing", "en", n=4, total=4)}</span>', edge)

    def test_the_style_rule_is_the_grids(self):
        # five columns come out exactly where --cards-max is 5 (the screen) and five of --cards-min with their gaps fit
        # (the list): the rule that hides the cards past 20 asks both; the numbers are the grid's own
        page, css, main = read("src", "pages", "watch.njk"), read("src", "assets", "css", "areas", "media.css"), read("src", "assets", "css", "main.css")
        cls = re.search(r'set cardGrid = "([^"]+)"', page).group(1)
        self.assertEqual(page.count("grid-cards watch-cards"), 1, "one list of classes for the three grids")
        cards_min = float(re.search(r"(?<!:)\[--cards-min:([\d.]+)rem\]", cls).group(1))
        steps = [int(n) for n in re.findall(r"\[--cards-max:(\d+)\]", cls)]
        gap = float(re.search(r"@utility grid-cards \{[^}]*gap: var\(--cards-gap, ([\d.]+)rem\)", main).group(1))
        screen = re.search(r"min-\[([\d.]+)rem\]:\[--cards-max:5\]", cls).group(1)
        rule = re.search(r"@media \(width >= ([\d.]+)rem\) \{\s*@container watch-list \(width >= ([\d.]+)rem\) \{\s*"
                         r"\[data-watch-fill\] > :nth-child\(n \+ (\d+)\) \{ display: none; \}", css)
        self.assertIsNotNone(rule)
        self.assertEqual(max(steps), 5, "never six columns: 24 cards fill 1, 2, 3, 4 and 6 columns, so only five need the rule")
        self.assertEqual((rule.group(1), float(rule.group(2)), int(rule.group(3))), (screen, 5 * cards_min + 4 * gap, 21))
        self.assertIn(".watch-list { container: watch-list / inline-size; }", css)
        ssr = int(re.search(r"export const MEDIA_SSR = (\d+);", read("eleventy", "filters", "media.js")).group(1))
        js = read("src", "assets", "js", "media.js")
        self.assertEqual((ssr, int(re.search(r"var PAGE = (\d+);", js).group(1)), int(re.search(r"defVids \| limit\((\d+)\)", page).group(1))), (PAGE, PAGE, PAGE))
        self.assertEqual(ssr - ssr % 5 + 1, int(rule.group(3)), "the first card that a five-column grid does not show")


if __name__ == "__main__":
    unittest.main()
