"""Round 43 · the Crossword's sheets in a real browser: the Meetings & contact strip, the typed instructions, the paper
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's; the core's plans: tests/test_r43_xword.py; the strip's own words at every width and the
shared pieces: test_r43_games.py).

  * Sheets       — on paper, both languages, Letter and A4, portrait and landscape, every difficulty, Custom with a bank
                   and 30 words, Large print, 1 and several sheets: one strip a puzzle and none on a key (one, in its puzzle's
                   place, while the owner requires it on every printed page: round 44), where the plan
                   puts it and as big as GVGames.infoBox said; no square, clue, bank or small print under it, nothing
                   sticking out of it or of the sheet, its QR code 0.6 in or more, the meeting place said, its lines at
                   their own line height wherever it is, no word under 7 pt (the strip's 9, the clues 11 in Large print), the margins 0.4 in; the planned sizes kept; the
                   preview the same; one page a sheet in the PDF, no blank one after them.
  * Again        — a sheet whose squares must get smaller on some device is made again without the strip in their corner;
                   a full page says that switching the strip off gives room (where a visitor may).
  * Switch       — off: no strip, its room given back; in the link and the saved settings; a link from before this round
                   opens with it; "Show the answers" has none. The checks that turn it off run on the pages built with
                   games.contactOptional true (fixture_pages.optional_games); the site's own: tests/browser/test_r44_games.py.
  * Instructions — two lines on the sheet, whatever is typed: whole, smaller (8 pt; Large print 11), then cut after a whole
                   word with "…", the line under the box saying which; the box never changed; the same on paper; the
                   game's own words in the box's place, longer with a word bank; the note also right while the answers
                   show; a key keeps its own line.
  * Sample       — the no-JavaScript sample's strip fits its box (its words its padding too) and its page.

    GV_BROWSER_SITE=_site python -m unittest browser.test_r43_xword -v     (from the tests folder)
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from browser.fixture_pages import optional_games, serving
from browser.test_site_in_browser import (S, SIDEWAYS, answered, new_context, setUpModule, tearDownModule, url)  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = {k: v for f in ("crossword.json", "games.json") for k, v in
         json.loads((ROOT / "src" / "_i18n" / f).read_text(encoding="utf-8")).items()}
PAPER = {"letter": (8.5, 11.0), "a4": (8.27, 11.69)}


def w(key: str, lang: str = "en") -> str:
    return WORDS[key][lang]


def path_of(lang: str) -> str:
    return ("es/" if lang == "es" else "") + "games/crossword/"


def frames(page) -> None:
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))))")


def open_xw(ctx, lang: str = "en", hash_: str = "", errors: list | None = None):
    page = ctx.new_page()
    if errors is not None:
        page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
    answered(page.goto(url(path_of(lang) + hash_), wait_until="load", timeout=60_000), path_of(lang))
    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
    page.wait_for_selector(".gm-stage .xw-sheet", timeout=15_000)
    frames(page)
    return page


def go(page, hash_: str) -> None:
    page.evaluate("(h) => { location.hash = h; }", hash_)
    frames(page)


# every printed sheet, against its plan: the strip (its place, size, words), what it covers, what sticks out, the smallest
# words, the margins, the instructions
PRINTED = r"""() => {
  const comp = window.Alpine.$data(document.querySelector('.xw-app')), R = (e) => e.getBoundingClientRect();
  const pt = (e) => Math.round(parseFloat(getComputedStyle(e).fontSize) * 75) / 100;
  let n = -1, k = -1;
  return [...document.querySelectorAll('#xw-print > .xw-sheet')].map((a) => {
    const key = a.dataset.kind === 'key';
    if (key) k++; else n++;
    // (a key: its own puzzle's plan — its strip is where that one has it while the owner requires it on every page)
    const p = comp.sheetAt(key ? k : n).plan, body = a.querySelector('.xw-body'), sb = R(a), bad = [];
    const strips = [...a.querySelectorAll('.gm-sheet-info')], foot = R(a.querySelector('.gm-sheet-foot'));
    let least = 99, leastClue = 99, leastInfo = 99;
    for (const e of a.querySelectorAll('*')) {
      if (![...e.childNodes].some((x) => x.nodeType === 3 && x.textContent.trim())) continue;
      least = Math.min(least, pt(e));
      if (e.closest('.xw-clue')) leastClue = Math.min(leastClue, pt(e));
      if (e.closest('.gm-sheet-info')) leastInfo = Math.min(leastInfo, pt(e));
    }
    for (const s of strips) {
      const r = R(s), b = p.strip.box;
      const hit = (e, what) => { const q = R(e); if (q.width && q.left < r.right - 0.5 && q.right > r.left + 0.5 && q.top < r.bottom - 0.5 && q.bottom > r.top + 0.5) bad.push('under the strip: ' + what); };
      a.querySelectorAll('.xw-c').forEach((e) => hit(e, 'a square'));
      a.querySelectorAll('.xw-clue, .xw-h, .xw-bank, .gm-sheet-foot, .gm-sheet-name, .gm-sheet-head').forEach((e) => hit(e, e.textContent.slice(0, 20)));
      if (Math.abs(r.width / 96 - b.w) > 0.02 || Math.abs(r.height / 96 - b.h) > 0.02) bad.push('box ' + r.width / 96 + ' x ' + r.height / 96 + ' for ' + b.w + ' x ' + b.h);
      for (const e of s.querySelectorAll('*')) { const q = R(e); if (q.width && (q.right > r.right + 0.6 || q.bottom > r.bottom + 0.6 || q.top < r.top - 0.6 || q.left < r.left - 0.6)) bad.push('sticks out of the strip: ' + (e.className || e.tagName)); }
      const svg = s.querySelector('.gm-sheet-info-qr svg'), q = R(svg), bb = svg.querySelector('use').getBBox();
      if (Math.min(q.width, q.height) < 57.1 || !(bb.width > 0)) bad.push('QR code ' + q.width / 96);
      for (const e of s.querySelectorAll('.gm-sheet-info-li, .gm-sheet-info-h')) { const t = R(e); if (t.right > q.left - 1 && t.left < q.right && t.bottom > q.top - 1 && t.top < q.bottom) bad.push('words at the code'); }
      for (const [sel, lh] of [['.gm-sheet-info-h', 1.15], ['.gm-sheet-info-li', 1.24]]) for (const e of s.querySelectorAll(sel)) { const cs = getComputedStyle(e), k = parseFloat(cs.lineHeight) / parseFloat(cs.fontSize); if (Math.abs(k - lh) > 0.01) bad.push(sel + ' at line height ' + k); }
      for (const e of s.querySelectorAll('.gm-sheet-info-nb')) if (e.getClientRects().length > 1) bad.push('broken: ' + e.textContent);
      if (r.bottom > foot.top + 1) bad.push('under the small print');
    }
    // nothing over the margins (0.4 in)
    for (const e of a.querySelectorAll('.gm-sheet-info, .xw-c, .xw-clue > span, .xw-bank, .gm-sheet-foot, .gm-sheet-head')) {
      const q = R(e);
      if (q.left < sb.left + 37.4 || q.right > sb.right - 37.4 || q.bottom > sb.bottom - 37.4 || q.top < sb.top + 37.4) { bad.push('in the margin: ' + e.className); break; }
    }
    const sub = a.querySelector('.xw-sub'), cs = getComputedStyle(sub);
    return { key, lang: a.lang, place: a.dataset.strip || '', plan: p.strip ? p.strip.place : '', strips: strips.length, bad, least, leastClue, leastInfo, large: a.dataset.large,
      over: Math.max(body.scrollHeight - body.clientHeight, body.scrollWidth - body.clientWidth, a.scrollHeight - a.clientHeight, a.scrollWidth - a.clientWidth),
      form: strips.map((s) => s.dataset.form), ipt: strips.map((s) => s.style.getPropertyValue('--ipt')), said: strips.map((s) => s.querySelector('.gm-sheet-info-txt').textContent),
      shrunk: [p.cluePt - parseFloat(a.style.getPropertyValue('--clue')), p.cell - parseFloat(a.style.getPropertyValue('--cell'))], w: sb.width / 96, h: sb.height / 96,
      copy: a.querySelector('.gm-sheet-copy').textContent, sub: sub.textContent, subPt: pt(sub), subLines: Math.round(sub.clientHeight / parseFloat(cs.lineHeight)) };
  });
}"""
# the sheet in the preview
SHOWN = r"""() => {
  const a = document.querySelector('.gm-stage .xw-sheet'), s = [...a.querySelectorAll('.gm-sheet-info')], sub = a.querySelector('.xw-sub'), cs = getComputedStyle(sub);
  const note = document.querySelector('#xw-intro-note');
  return { kind: a.dataset.kind, place: a.dataset.strip || '', form: s.map((x) => x.dataset.form), ipt: s.map((x) => x.style.getPropertyValue('--ipt')), said: s.map((x) => x.querySelector('.gm-sheet-info-txt').textContent),
    cell: parseFloat(a.style.getPropertyValue('--cell')), pt: parseFloat(a.style.getPropertyValue('--clue')),
    sub: sub.textContent, subPt: Math.round(parseFloat(cs.fontSize) * 75) / 100, lines: Math.round(sub.clientHeight / parseFloat(cs.lineHeight)), fits: sub.scrollWidth <= sub.clientWidth + 1,
    note: note.textContent, err: note.classList.contains('is-err'), box: document.querySelector('#xw-intro').value };
}"""
NOTES = "[...document.querySelectorAll('.xw-notes p')].map((p) => p.textContent)"


def printed(page, pdf: bool = False):
    """The sheets the browser's own Print makes (beforeprint), as they print (and how many pages their PDF has: no PDF
    library, its /Type /Page objects); the container emptied again."""
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.emulate_media(media="print")
    try:
        got = page.evaluate(PRINTED)
        pages = len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", page.pdf(prefer_css_page_size=True))) if pdf else None
    finally:
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    return (got, pages) if pdf else got


class Sheets(unittest.TestCase):
    maxDiff = None

    def test_every_kind_of_sheet(self):
        cases = [(lang, f"level={lv}&paper={paper}&orient={orient}&large={large}&sheets=3&key=end&code={code}")
                 for lv in ("easy", "medium", "hard") for large in (0, 1) for orient in ("portrait", "landscape")
                 for lang, paper, code in (("en", "letter", "GV65"), ("es", "a4", "K7Q2"), ("es", "letter", "T3T3"))]
        cases += [(lang, f"level=custom&count={n}&levels=1,2,3&bank={bank}&paper={paper}&orient={orient}&large={large}&code=MNP3")
                  for n, bank in ((5, 1), (30, 0)) for large in (0, 1) for orient in ("portrait", "landscape") for lang, paper in (("en", "a4"), ("es", "letter"))]
        places, problems, whole, short = set(), [], [], []
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, errors=errors)
            # (a key: none in round 43; while the owner requires it on every printed page — round 44 — in its puzzle's place)
            always = page.evaluate("GVGamesUI.infoAlways()")
            for lang, q in cases:
                go(page, f"#lang={lang}&{q}")
                shown = page.evaluate(SHOWN)
                notes = page.evaluate(NOTES)
                paper = "a4" if "paper=a4" in q else "letter"
                size = PAPER[paper][::-1] if "landscape" in q else PAPER[paper]
                got = printed(page)
                puzzles = [s for s in got if not s["key"]]
                for i, s in enumerate(got):
                    where = f"{lang} {q} sheet {i + 1}{' (key)' if s['key'] else ''}"
                    want = 1 if always or not s["key"] else 0
                    if s["strips"] != want or (s["place"] != (s["plan"] if want else "")):
                        problems.append(f"{where}: {s['strips']} strips at {s['place']!r}, planned {s['plan']!r}")
                    if s["bad"] or s["over"] > 1:
                        problems.append(f"{where}: {s['bad']}, over {s['over']}")
                    if abs(s["w"] - size[0]) > 0.02 or abs(s["h"] - size[1]) > 0.02:
                        problems.append(f"{where}: {s['w']} x {s['h']}")
                    if s["least"] < 7 - 0.01 or (s["large"] == "1" and not s["key"] and (s["leastClue"] < 11 or s["leastInfo"] < 9 - 0.01)):
                        problems.append(f"{where}: words at {s['least']}, clues {s['leastClue']}, strip {s['leastInfo']} pt")
                    if not s["copy"].startswith("©") or s["subLines"] > 2 or s["lang"] != lang:
                        problems.append(f"{where}: {s['copy']}, {s['subLines']} lines, {s['lang']}")
                    if s["key"]:
                        continue
                    places.add(s["place"])
                    # (the owner's whole lines on an ordinary sheet, but now and then one the committee's words fill)
                    if s["form"][0] not in ("long", "mid"):
                        problems.append(f"{where}: {s['form']}")
                    if "large=0" in q and "level=custom" not in q:
                        (short if s["form"][0] == "mid" else whole).append(where)
                    if s["shrunk"][0] > 0.5 or s["shrunk"][1] > 0.011:
                        problems.append(f"{where}: smaller than planned by {s['shrunk']}")
                first = puzzles[0]
                if (shown["place"], shown["form"], shown["ipt"], shown["said"]) != (first["place"], first["form"], first["ipt"], first["said"]):
                    problems.append(f"{lang} {q}: the preview has {shown}, the paper {first}")
                if "level=custom" not in q and notes:
                    problems.append(f"{lang} {q}: {notes}")
            self.assertEqual(errors, [])
        finally:
            ctx.close()
        self.assertEqual(problems[:20], [])
        self.assertEqual(places, {"full", "corner", "left", "right", "flow"})
        self.assertLessEqual(len(short), (len(whole) + len(short)) // 20, short)

    def test_one_page_a_sheet_in_the_pdf(self):
        ctx = new_context(1280, 900)
        try:
            page = open_xw(ctx)
            for q, want in (("lang=en&level=easy&code=GV65&sheets=1&key=none", 1), ("lang=es&level=hard&code=K7Q2&sheets=1&key=end&paper=a4&orient=landscape", 2),
                            ("lang=en&level=hard&code=T3T3&sheets=12&key=end&large=1", 24), ("lang=es&level=medium&code=GV65&sheets=5&same=1&key=end&orient=landscape&large=1", 6)):
                with self.subTest(q=q):
                    go(page, "#" + q)
                    got, pages = printed(page, pdf=True)
                    self.assertEqual((len(got), pages), (want, want))
                    self.assertEqual([s["bad"] for s in got if s["bad"]], [])
                    self.assertEqual({s["strips"] for s in got if not s["key"]}, {1})
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------ made again, a full page
# the sheet shown drawn with its body made shorter (its top margin): how it ends up
SHORTER = r"""(less) => {
  const comp = window.Alpine.$data(document.querySelector('.xw-app')), stage = document.querySelector('.gm-stage'), seen = [];
  const art = comp.fitted(comp.idx, (sh) => {
    const a = comp.build(sh, 'puzzle');
    while (stage.firstChild) stage.removeChild(stage.firstChild);
    stage.appendChild(a);
    a.querySelector('.xw-body').style.marginTop = (0.12 + less) + 'in';
    seen.push(a.dataset.strip);
    return a;
  });
  const r = art.querySelector('.gm-sheet-info').getBoundingClientRect(), body = art.querySelector('.xw-body');
  const hits = [...art.querySelectorAll('.xw-c')].filter((c) => { const q = c.getBoundingClientRect(); return q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top; }).length;
  return { seen, hits, over: body.scrollHeight > body.clientHeight + 1 || body.scrollWidth > body.clientWidth + 1, strips: art.querySelectorAll('.gm-sheet-info').length };
}"""


class Again(unittest.TestCase):
    def test_smaller_squares_never_come_under_the_strip(self):
        ctx = new_context(1400, 1000)
        errors: list[str] = []
        tried = 0
        try:
            page = open_xw(ctx, errors=errors)
            for code in ("GV65", "K7Q2", "MNP3", "ABCD", "T3T3", "WXYZ"):
                for q in ("level=medium", "level=hard", "level=medium&orient=landscape"):
                    go(page, f"#lang=en&code={code}&{q}")
                    if page.evaluate(SHOWN)["place"] != "corner":
                        continue
                    tried += 1
                    for less in (0.1, 0.3):
                        with self.subTest(code=code, q=q, less=less):
                            got = page.evaluate(SHORTER, less)
                            self.assertEqual((got["hits"], got["strips"]), (0, 1), got)
                            self.assertEqual(set(got["seen"][1:]) & {"corner"}, set(), "made again: not in a corner")
                            go(page, f"#lang=en&code={code}&{q}&sheets=2")
                            go(page, f"#lang=en&code={code}&{q}")
            self.assertGreaterEqual(tried, 4)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_a_full_page_offers_to_switch_it_off(self):
        # (where a visitor may: the pages built with games.contactOptional true — never offered while it is required:
        # tests/browser/test_r44_games.py)
        with serving(optional_games(self)):
            self.offers_to_switch_it_off()

    def offers_to_switch_it_off(self):
        ctx = new_context(1280, 900)
        try:
            page = open_xw(ctx, "en", "#lang=en&level=custom&count=30&levels=1,2,3&bank=1&large=1&code=GV65")
            notes = " ".join(page.evaluate(NOTES))
            self.assertIn(w("crossword.ui.room_info"), notes)
            self.assertIn(w("crossword.ui.room_large"), notes)
            self.assertNotIn(w("crossword.ui.note_info").split("{")[0], notes, "the sheet has the strip")
            page.locator(".gm-info-switch").uncheck()
            frames(page)
            self.assertNotIn(w("crossword.ui.room_info"), " ".join(page.evaluate(NOTES)), "off: nothing to switch off")
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------------------ the switch
class Switch(unittest.TestCase):
    """Where a visitor may turn the strip off (the pages built with games.contactOptional true)."""

    def setUp(self):
        self.serving = serving(optional_games(self))
        self.serving.__enter__()

    def tearDown(self):
        self.serving.__exit__(None, None, None)

    def test_the_switch_the_link_and_the_memory(self):
        strips = "document.querySelectorAll('.gm-stage .gm-sheet-info').length"
        ctx = new_context(1280, 900)
        try:
            page = open_xw(ctx, "en", "#lang=en&level=easy&code=Z97V&sheets=2")
            self.assertEqual(page.evaluate(strips), 1)
            before = page.evaluate(SHOWN)
            page.locator(".gm-info-switch").uncheck()
            frames(page)
            off = page.evaluate(SHOWN)
            self.assertEqual(page.evaluate(strips), 0)
            self.assertGreaterEqual((off["cell"], off["pt"]), (before["cell"], before["pt"]), "its room given back")
            self.assertEqual([(s["strips"], s["bad"], s["over"] <= 1) for s in printed(page)], [(0, [], True)] * 4)
            self.assertIn("info=0", page.evaluate("location.hash"))
            page.wait_for_timeout(700)
            page.reload(wait_until="load")
            page.wait_for_selector(".gm-stage .xw-sheet")
            self.assertFalse(page.locator(".gm-info-switch").is_checked(), "in the link")
            page.evaluate("() => { history.replaceState(null, '', location.pathname); }")
            page.reload(wait_until="load")
            page.wait_for_selector(".gm-stage .xw-sheet")
            self.assertFalse(page.locator(".gm-info-switch").is_checked(), "kept in this browser")
            # a link from before this round
            go(page, "#lang=es&level=medium&code=K7Q2&name=0")
            self.assertTrue(page.locator(".gm-info-switch").is_checked())
            self.assertEqual(page.evaluate(strips), 1)
            # settings saved before this round: the strip, the game's own instructions (the link's change above is kept first,
            # SAVE_WAIT after it: it would write over them)
            page.wait_for_timeout(500)
            page.evaluate("""() => localStorage.setItem('gv-games:crossword', JSON.stringify({ v: 1, page: 'en', s: { lang: 'en', level: 'hard', off: [], count: 12, levels: [1, 2],
              bank: false, lengths: true, first: false, reveal: 0, mine: '', only: false, title: 'Ours', name: true, sheets: 3, same: false, code: 'GV65', key: 'end', paper: 'letter', orient: 'portrait', large: false } }))""")
            page.evaluate("() => { history.replaceState(null, '', location.pathname); }")
            page.reload(wait_until="load")
            page.wait_for_selector(".gm-stage .xw-sheet")
            frames(page)
            self.assertEqual((page.input_value("#xw-title"), page.input_value("#xw-code"), page.input_value("#xw-intro")), ("Ours", "GV65", ""))
            self.assertTrue(page.locator(".gm-info-switch").is_checked())
            self.assertEqual(page.evaluate(strips), 1)
            # the answers: a key has none
            page.click(".xw-key-btn")
            frames(page)
            self.assertEqual((page.evaluate(SHOWN)["kind"], page.evaluate(strips)), ("key", 0))
        finally:
            ctx.close()


# ------------------------------------------------------------------------------------------------------ the instructions
LONG = ("Write the answer to each clue in the squares, one letter a square, and help the person next to you. When your sheet is full, "
        "show it to the GVR or RLV who gave it to you and ask what they like to read. Then pass the pencil on, and tell the table one "
        "thing that Grapevine or La Viña has done for you this year, if you like, and where you read it or heard it first.")


class Instructions(unittest.TestCase):
    maxDiff = None

    def typed(self, page, text: str) -> dict:
        page.fill("#xw-intro", text)
        page.wait_for_timeout(500)          # (drawn a moment after the last key: crossword.js TYPE_WAIT)
        frames(page)
        return page.evaluate(SHOWN)

    def test_two_lines_whatever_is_typed(self):
        fits = w("games.ui.intro_fits")
        ctx = new_context(1280, 900)
        errors: list[str] = []
        try:
            page = open_xw(ctx, "en", "#lang=en&level=easy&code=GV65&sheets=2", errors=errors)
            own, bank = w("crossword.sheet.intro"), w("crossword.sheet.intro_bank")
            h = page.evaluate(SHOWN)
            self.assertEqual((h["sub"], h["note"], h["subPt"]), (bank, "", 10), "the game's own words: nothing to say")
            self.assertEqual(page.get_attribute("#xw-intro", "placeholder"), bank)
            page.locator(".gm-seg > button", has_text=w("games.ui.level_medium")).click()
            frames(page)
            self.assertEqual((page.get_attribute("#xw-intro", "placeholder"), page.evaluate(SHOWN)["sub"]), (own, own))
            h = self.typed(page, "Fill it in.")
            self.assertEqual((h["sub"], h["subPt"], h["lines"], h["note"], h["err"]), ("Fill it in.", 10, 1, fits, False))
            h = self.typed(page, "Fill it in.\nThen pass it on\nplease.")
            self.assertEqual((h["sub"], h["lines"], h["note"], h["box"]), ("Fill it in.\nThen pass it on please.", 2, fits, "Fill it in.\nThen pass it on\nplease."))
            whole = LONG[:LONG.index(" and ask")] + "."
            h = self.typed(page, whole)
            self.assertEqual((h["sub"], h["lines"], h["note"]), (whole, 2, fits))
            self.assertTrue(8 <= h["subPt"] <= 10)
            h = self.typed(page, LONG)
            self.assertEqual((h["subPt"], h["lines"], h["fits"], h["err"], h["box"]), (8, 2, True, True, LONG))
            kept = h["sub"][:-1]
            self.assertTrue(h["sub"].endswith("…") and LONG.startswith(kept) and LONG[len(kept)] in " ,.", "cut after a whole word")
            left = re.search("“(.*?)…?”", h["note"]).group(1)
            self.assertIn(left, LONG[len(kept):], "the words left out")
            # on paper the very same; a key keeps its own line
            for s in printed(page):
                self.assertEqual((s["sub"], s["subPt"], s["subLines"]) if not s["key"] else s["sub"][:7], (h["sub"], 8, 2) if not s["key"] else w("games.sheet.answers_for")[:7])
                self.assertEqual((s["bad"], s["over"] <= 1), ([], True))
            # "Show the answers": the note still says what the puzzle leaves out, and follows the typing
            page.click(".xw-key-btn")
            frames(page)
            k = page.evaluate(SHOWN)
            self.assertEqual((k["kind"], k["note"]), ("key", h["note"]))
            self.assertEqual(self.typed(page, "Fill it in.")["note"], fits)
            page.click(".xw-key-btn")
            frames(page)
            for wild in ("x" * 500, "🍇" * 300, "a\n" * 300, "https://example.org/" + "long-path/" * 40, "  \n  \n", "<b>bold</b> & “quotes”"):
                h = self.typed(page, wild)
                self.assertTrue(h["lines"] <= 2 and h["fits"], (wild[:20], h))
                self.assertEqual(h["box"], wild)
            # 3,000 characters: the box keeps them, the settings 1,000; another setting changed
            many = (LONG + " ") * 8
            self.typed(page, many)
            page.locator(r'input.cm-switch[\:checked="s.name"]').uncheck()
            frames(page)
            self.assertEqual(page.evaluate(SHOWN)["box"], many, "never changed under the visitor")
            self.assertIn("intro=", page.evaluate("location.hash"))
            self.assertLess(page.evaluate("location.hash.length"), 4000)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_measured_again_with_the_paper_the_language_and_large_print(self):
        ctx = new_context(1280, 900, lang="es")
        try:
            page = open_xw(ctx, "es", "#lang=es&level=easy&code=K7Q2")
            mid = LONG[:LONG.index(", and tell")] + "."
            small = self.typed(page, mid)
            self.assertLess(small["subPt"], 10)
            enc = page.evaluate("(t) => encodeURIComponent(t)", mid)
            at = lambda h: (go(page, h), page.evaluate(SHOWN))[1]  # noqa: E731
            wide = at(f"#lang=es&level=easy&code=K7Q2&orient=landscape&intro={enc}")
            self.assertEqual((wide["sub"], wide["subPt"], wide["lines"]), (mid, 10, 2), "a landscape line is longer")
            large = at(f"#lang=es&level=easy&code=K7Q2&large=1&intro={enc}")
            self.assertEqual((large["lines"], large["subPt"]), (2, 11), "Large print never under 11 pt")
            self.assertTrue(large["sub"].endswith("…") and large["err"])
            self.assertTrue(large["note"].startswith(w("games.ui.intro_cut", "es").split("{")[0]))
            own = at("#lang=es&level=easy&code=K7Q2&large=1")
            self.assertEqual((own["sub"], own["lines"], own["note"]), (w("crossword.sheet.intro_bank", "es"), 2, ""), "the game's own, whole")
        finally:
            ctx.close()

    def test_a_phone_at_150_percent(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = new_context(320, 800, lang=lang, prefs={"text": 150, "spacing": "relaxed"})
                try:
                    page = open_xw(ctx, lang)
                    self.typed(page, LONG)
                    self.assertTrue(page.locator("#xw-intro-note").is_visible())
                    s = page.evaluate(SIDEWAYS)
                    self.assertFalse(s["moved"] > 0 or s["scrollWidth"] > s["width"], s)
                    shown = page.evaluate(SHOWN)
                    first = printed(page)[0]
                    self.assertEqual((shown["sub"], shown["subPt"], shown["place"], shown["form"]), (first["sub"], first["subPt"], first["place"], first["form"]))
                    self.assertEqual((first["bad"], first["over"] <= 1), ([], True), "the \"Aa\" panel changes nothing on paper")
                finally:
                    ctx.close()


# ------------------------------------------------------------------------------------------------------------- no script
class Sample(unittest.TestCase):
    def test_the_samples_strip_fits(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                ctx = S["browser"].new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False, service_workers="block")
                try:
                    page = ctx.new_page()
                    answered(page.goto(url(path_of(lang)), wait_until="load", timeout=60_000), path_of(lang))
                    page.emulate_media(media="print")
                    self.assertEqual(page.locator(".gm-sample .gm-sheet-info").count(), 1)
                    got = page.evaluate(r"""() => {
                      const a = document.querySelector('.gm-sample .xw-sheet'), s = a.querySelector('.gm-sheet-info'), R = (e) => e.getBoundingClientRect(), r = R(s), body = a.querySelector('.xw-body');
                      const out = [...s.querySelectorAll('*')].filter((e) => { const q = R(e); return q.width && (q.right > r.right + 0.6 || q.bottom > r.bottom + 0.6 || q.top < r.top - 0.6); }).map((e) => e.className);
                      const hit = [...a.querySelectorAll('.xw-c, .xw-clue, .xw-bank, .gm-sheet-foot')].filter((e) => { const q = R(e); return q.left < r.right - 0.5 && q.right > r.left + 0.5 && q.top < r.bottom - 0.5 && q.bottom > r.top + 0.5; }).length;
                      const txt = s.querySelector('.gm-sheet-info-txt');
                      return { out, hit, words: txt.scrollHeight - txt.clientHeight, over: body.scrollHeight > body.clientHeight + 1 || a.scrollHeight > a.clientHeight + 1, qr: R(s.querySelector('svg')).width / 96,
                               least: Math.min(...[...s.querySelectorAll('p, b, figcaption')].map((e) => parseFloat(getComputedStyle(e).fontSize) * 0.75)) };
                    }""")
                    self.assertEqual((got["out"], got["hit"], got["over"]), ([], 0, False))
                    self.assertLessEqual(got["words"], 1, "its words inside its padding (Spanish ran into its border)")
                    self.assertGreaterEqual(got["qr"], 0.595)
                    self.assertGreaterEqual(got["least"], 6.99)
                    self.assertEqual(len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", page.pdf(prefer_css_page_size=True))), 1)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
