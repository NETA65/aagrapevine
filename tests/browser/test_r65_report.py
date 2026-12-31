"""Round 65 · the Tracker's service report, made by itself: on the screen and on paper, in a real browser
(tests/browser/__init__.py says how to run these; the site server, the browser and the helpers are
test_site_in_browser.py's). The entries are a made-up year of service (YEAR), its totals added up by hand below, and the
clock stands at October 6, 2026 (New Year's Day 2027 for NewYear), whatever the day:

  * OnScreen      — the sheet in English and Spanish: its tiles, sentences, bars, months and "Who covers it" say the
                    numbers added up by hand, a month's in one line for screen readers; on a computer the graphs stand
                    side by side and the months are columns, on a phone everything is one under another and the months
                    are rows, each mark as long as its amount; at 320 to 1920 px, 100 and 150 % text and with relaxed
                    spacing nothing scrolls or sticks out sideways; the marks stand out from the sheet in both themes
                    and in high contrast; the boxes leave out the graphs, the lists, the names and the notes; the page
                    asks nothing of any other place.
  * OnPaper       — Chrome's own PDF with "Background graphics" OFF, read back with pypdfium2: the marks are really
                    there (each bar's and column's length in pixels against its amount; what was received and what was
                    asked back striped, so that they read without colour); the whole summary on the first page, the
                    signatures on the page of the total, then every entry; each page's foot (the report and its period
                    — a quote and a backslash in it too —, "Page 1 of N") and nothing else in the margin; no text under
                    8 pt (nothing was shrunk to fit); the same words on A4; the page as it was afterwards. The
                    reimbursement request prints without that foot. A pasted link breaks inside its column (nothing shrinks,
                    no column is lost); a page that begins inside a category or an activity names it again, and none ends
                    with a heading and one line of several; the short sheet (no graphs, no lists) is one page; and the
                    browser's own Print (Ctrl+P) with the report in sight prints the same sheet.
  * PrintThis     — the Summary's "Print this report", clicked: Requests opens at the report of the Summary's period,
                    with the focus on it, and the print window is asked for once, with the sheet built; grey when the
                    period has nothing, with a line that says so and offers the year that has something.
  * NewYear       — on January 1 the report opens on the year that is over, ready to print.

Offline twins: tests/test_expenses_core.py TheReportsFigures, tests/test_expenses_app.py TheReportsSheet,
tests/test_expenses_page.py ReportSheet.
"""
from __future__ import annotations

import io
import json
import re
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, SIDEWAYS, contrast, new_context, open_page, setUpModule, tearDownModule, url  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "src" / "_i18n" / "expenses.json").read_text(encoding="utf-8"))
APP = "Alpine.$data(document.querySelector('.xp-root'))"
READY = f"() => window.Alpine && document.querySelector('.xp-root') && {APP}.ready"
OCT6 = "2026-10-06T17:00:00Z"
NB = "\u00a0"
HOME = "Home (12 Maple St)"

# A made-up year of service, at $0.30 a mile:
#   10 trips to the district's meeting, January to October, 20 mi each   200 mi   $60.00   district
#    3 assemblies, 100 mi each (January, June, September)               300 mi   $90.00   assembly
#      and a room at each: $150.00, $160.00, $140.00                             $450.00   assembly
#    8 purchases of books, February to September, $25.00 each                    $200.00   table — the district is asked for them
#    2 meals, $15.00 each (March, April), no service activity                     $30.00
#                                                                                $830.00   ($680.00 of expenses, 500 mi $150.00)
#   and $80.00 from the district in August: $120.00 of the $200.00 is still owed; $630.00 was their own
#   by month: Jan 6 + 30 + 150 = 186 · Feb 6 + 25 = 31 · Mar 46 · Apr 46 · May 31 · Jun 6 + 30 + 160 + 25 = 221 · Jul 31 ·
#   Aug 31 (received 80) · Sep 6 + 30 + 140 + 25 = 201 · Oct 6 — in all 830
MONTHS = [186, 31, 46, 46, 31, 221, 31, 31, 201, 6]
YEAR = [
    *({"type": "mileage", "date": f"2026-{m:02d}-04", "activity": "district", "event": "District meeting", "from": HOME, "to": "The church hall",
       "miles": 20, "round_trip": True, "rate": "0.30", "role": "GVR report"} for m in range(1, 11)),
    *({"type": "mileage", "date": f"2026-{m:02d}-16", "end_date": f"2026-{m:02d}-18", "activity": "assembly", "event": f"{name} Assembly", "from": HOME, "to": "The hotel in Tyler",
       "miles": 100, "round_trip": True, "rate": "0.30"} for m, name in ((1, "Winter"), (6, "Summer"), (9, "Fall"))),
    *({"type": "expense", "date": f"2026-{m:02d}-16", "end_date": f"2026-{m:02d}-18", "category": "lodging", "activity": "assembly", "description": f"Room, {name} Assembly",
       "vendor": "A hotel", "place": "Tyler", "method": "card", "amount_cents": cents} for m, name, cents in ((1, "Winter", 15000), (6, "Summer", 16000), (9, "Fall", 14000))),
    *({"type": "expense", "date": f"2026-{m:02d}-20", "category": "books", "activity": "table", "description": "Books for the table", "funder": "district",
       "claim_status": "to_request", "amount_cents": 2500} for m in range(2, 10)),
    *({"type": "expense", "date": f"2026-{m:02d}-22", "category": "meals", "description": "A meal", "notes": "With Rosa T.", "amount_cents": 1500} for m in (3, 4)),
    {"type": "received", "date": "2026-08-05", "category": "reimbursement", "description": "District check", "funder": "district", "amount_cents": 8000},
]
# what the page prints: window.print() writes down what is there at that moment (the browser's own print window would wait
# for a person); afterprint is fired by hand, or by page.pdf(), which prints for real
PRINTS = """(() => { window.__prints = []; window.print = () => { const d = document.documentElement;
  window.__prints.push({ part: d.getAttribute('data-xp-print'), foot: d.style.getPropertyValue('--xp-foot'), title: document.title, view: Alpine.$data(document.querySelector('.xp-root')).view,
    period: document.querySelector('#xp-report-doc .xp-rep-period')?.textContent, total: document.querySelector('#xp-report-doc .xp-tile.is-lead .xp-tile-v')?.textContent,
    lines: document.querySelectorAll('#xp-report-doc .xp-rep-every tbody tr:not(.is-group)').length }); }; })();"""


def w(key: str, lang: str = "en", **values) -> str:
    out = WORDS["expenses." + key][lang]
    for k, v in values.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def plain(s: str) -> str:
    """No-break spaces as spaces, a word joiner gone, runs of spaces one."""
    return re.sub(r"\s+", " ", (s or "").replace("\u2060", "").replace(NB, " ")).strip()


class Tracker(unittest.TestCase):
    maxDiff = None

    def tracker(self, lang: str = "en", entries: list | None = None, width: int = 1366, height: int = 900, now: str = OCT6, view: str = "requests", **more):
        """The Tracker at `now` with these entries in the browser's storage, open at one of its views → (page, errors); its
        profile is closed at the end of the test."""
        ctx = new_context(width, height, lang=lang, **more)
        self.addCleanup(ctx.close)
        ctx.clock.set_fixed_time(now)
        state = {"v": 1, "entries": [{"id": f"r{i}", "funder": "me", **e} for i, e in enumerate(YEAR if entries is None else entries)], "settings": {}, "meta": {}}
        ctx.add_init_script("(s => { try { if (localStorage.getItem('gv-expenses:v1') === null) localStorage.setItem('gv-expenses:v1', s); } catch (e) {} })(%s);" % json.dumps(json.dumps(state)))
        ctx.add_init_script(PRINTS)
        errors: list[str] = []
        page = open_page(ctx, ("es/" if lang == "es" else "") + "tracker/#" + view, errors)
        page.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" and "[expenses]" in m.text else None)
        page.wait_for_function(READY, timeout=30_000)
        if view == "requests":
            page.locator("#xp-report-doc .xp-doc-meta").wait_for(state="visible", timeout=15_000)
            self.steady(page)
        return page, errors

    def steady(self, page) -> None:
        """Alpine's changes drawn, the fonts in, and the sheet as large as three frames before (a state, not a time: on a busy
        computer a frame can take long)."""
        self.assertTrue(page.evaluate("""() => new Promise((done) => {
            const doc = document.getElementById('xp-report-doc'); let last = '', same = 0, frames = 0;
            const look = () => { const r = doc ? doc.getBoundingClientRect() : { width: 0, height: 0 }, now = [innerWidth, r.width, r.height].join();
              same = now === last && document.fonts.status === 'loaded' ? same + 1 : 0; last = now;
              if (same >= 3 || ++frames > 900) done(same >= 3); else requestAnimationFrame(look); };
            requestAnimationFrame(look); })"""), "the sheet keeps its size")

    def names(self, page, lang: str) -> dict:
        """The categories' and activities' names in the page's own settings (config/expenses.yml: the committee's words)."""
        cfg = json.loads(page.locator("#xp-config").text_content())
        return {**{c["id"]: c["label"][lang] for c in cfg["categories"]}, **{"a:" + a["id"]: a["name"][lang] for a in cfg["activities"]}}

    def said(self, page, sel: str) -> list[str]:
        """What each of these elements shows (nothing hidden)."""
        return [plain(t) for t in page.locator(sel).evaluate_all("(els) => els.filter((e) => e.getClientRects().length).map((e) => e.innerText)")]


# ================================================================================================ on the screen
# The graphs' marks as drawn: each bar's length, each month's (a column's height or a row's length), and where things stand
MARKS = r"""() => { const doc = document.getElementById('xp-report-doc'), box = (e) => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
  const bars = (id) => [...doc.querySelectorAll(`[aria-labelledby=${id}] .xp-gb .xp-mk`)].map((e) => box(e).w);
  const mo = [...doc.querySelectorAll('.xp-mo')].map((m) => [...m.querySelectorAll('.xp-mo-bar')].map((b) => b.getClientRects().length ? box(b.querySelector('.xp-mk')) : null));
  return { cats: bars('xp-g-cats'), acts: bars('xp-g-acts'), months: mo, at: [...doc.querySelectorAll('.xp-graphs > .xp-graph')].map(box), monthAt: [...doc.querySelectorAll('.xp-mo')].map(box),
    split: [...doc.querySelectorAll('.xp-split-p')].map((e) => box(e).w) }; }"""
# …and what sticks out of the sheet, or of its own box
STICKS_OUT = r"""() => { const doc = document.getElementById('xp-report-doc'), edge = doc.getBoundingClientRect(), bad = [];
  for (const e of doc.querySelectorAll('*')) {
    if (e.closest('svg') || e.closest('.sr-only') || !e.getClientRects().length || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const range = document.createRange(); range.selectNodeContents(e); const r = range.getBoundingClientRect();
    if (r.width && (r.right > edge.right + 1 || r.left < edge.left - 1)) bad.push(e.className + ' “' + e.textContent.trim().slice(0, 40) + '” ' + Math.round(r.left) + '–' + Math.round(r.right)); }
  doc.querySelectorAll('.xp-table-wrap').forEach((t) => { if (t.scrollWidth > t.clientWidth + 1) bad.push('a table wider than its box: ' + t.scrollWidth + ' > ' + t.clientWidth); });
  return bad.slice(0, 6); }"""
FILLS = r"""() => { const doc = document.getElementById('xp-report-doc'), c = (sel, k) => getComputedStyle(doc.querySelector(sel))[k];
  let paper = doc; while (paper && /^rgba\(0, 0, 0, 0\)$|transparent/.test(getComputedStyle(paper).backgroundColor)) paper = paper.parentElement;
  return { spent: c('.xp-gb .xp-mk rect', 'fill'), received: c('.xp-mo .xp-mk.is-received path', 'stroke'), own: c('.xp-split .xp-mk rect', 'fill'), asked: c('.xp-split .xp-mk.is-asked path', 'stroke'),
    paper: getComputedStyle(paper).backgroundColor }; }"""


def rgb(css: str) -> tuple:
    m = re.fullmatch(r"rgba?\((\d+), (\d+), (\d+)(?:, 1)?\)", css)
    if not m:
        raise AssertionError(f"not a solid colour: {css}")
    return tuple(int(x) for x in m.groups())


class OnScreen(Tracker):
    def of(self, got: list, want: list, msg: str, off: float = 1.0) -> None:
        """These lengths are as their amounts: each against the largest, to about a pixel."""
        self.assertEqual(len(got), len(want), msg)
        unit = max(got) / max(want)
        for g, a in zip(got, want):
            self.assertAlmostEqual(g, a * unit, delta=off, msg=f"{msg}: {got} for {want}")

    def test_the_sheet_says_the_years_numbers(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                page, errors = self.tracker(lang)
                n = self.names(page, lang)
                pct = (lambda p: f"{p}%") if lang == "en" else (lambda p: f"{p} %")
                doc = "#xp-report-doc "
                self.assertEqual(self.said(page, doc + ".xp-rep-title"), [w("rep.doc_title", lang) + " 2026"])
                self.assertEqual(self.said(page, doc + ".xp-tile"), [
                    f"{w('rep.total', lang)} $830.00 " + w("rep.made_of", lang, trips=w("sum.trips", lang, n=13), expenses=w("rep.expenses", lang, n=13)),
                    f"{w('sum.miles', lang)} 500 mi " + w("rep.worth", lang, trips=w("sum.trips", lang, n=13), amount="$150.00"),
                    f"{w('req.lines', lang)} $680.00 {w('rep.expenses', lang, n=13)}",
                    f"{w('rep.owed', lang)} $120.00 " + w("rep.asked_note", lang, amount="$200.00")])
                self.assertEqual(self.said(page, doc + ".xp-glance li"), [
                    w("rep.say_service_miles", lang, what=w("sum.trips", lang, n=13), miles=w("rep.miles", lang, n=500), n=10),
                    w("rep.say_cost", lang, what=n["lodging"], amount="$450.00", share=pct(54)),                  # 450 / 830 = 54.2 %
                    w("rep.say_activity", lang, what=n["a:assembly"], amount="$540.00"),
                    w("rep.say_month", lang, month={"en": "June", "es": "junio"}[lang], amount="$221.00")])
                self.assertEqual(self.said(page, doc + "[aria-labelledby=xp-g-cats] li"),
                                 [f"{n['lodging']} $450.00", f"{n['books']} $200.00", f"{w('rep.mileage', lang)} $150.00", f"{n['meals']} $30.00"])
                self.assertEqual(self.said(page, doc + "[aria-labelledby=xp-g-acts] li"),
                                 [f"{n['a:assembly']} $540.00", f"{n['a:table']} $200.00", f"{n['a:district']} $60.00", f"{w('sum.no_activity', lang)} $30.00"])
                # each month in one line for a screen reader (in the page's own month names), its picture hidden from it
                lines = page.locator(doc + ".xp-mo > .sr-only").all_text_contents()
                months = page.evaluate("(l) => [...Array(10).keys()].map((m) => new Intl.DateTimeFormat(l, { month: 'short', year: 'numeric', timeZone: 'UTC' }).format(Date.UTC(2026, m, 15)))", f"{lang}-US")
                self.assertEqual([plain(x) for x in lines], [w("rep.g_two", lang, when=plain(m), spent=f"${a}.00", received="$80.00" if i == 7 else "$0.00") for i, (m, a) in enumerate(zip(months, MONTHS))])
                # its two amounts under each month
                self.assertEqual(self.said(page, doc + ".xp-mo-two"), [f"${a} $80" if i == 7 else f"${a}" for i, a in enumerate(MONTHS)])
                self.assertEqual(self.said(page, doc + ".xp-cover-n > div"), [
                    f"{w('rep.self', lang)} $630.00 {pct(76)}", f"{w('rep.asked', lang)} $200.00 {pct(24)}", f"{w('sum.received', lang)} $80.00", f"{w('rep.owed', lang)} $120.00"])
                # the log: 13 trips, 13 expenses; where they start said once
                self.assertEqual((page.locator(doc + ".xp-rep-miles tbody tr:not(.is-group)").count(), page.locator(doc + ".xp-rep-money tbody tr:not(.is-group)").count()), (13, 13))
                # (textContent: a part of the sheet far below the window is not drawn yet — content-visibility — but it is there)
                self.assertEqual(plain(page.locator(doc + ".xp-rep-start").text_content()), w("rep.starts", lang, place=HOME))
                log = "".join(page.locator(doc + ".xp-rep-miles tbody").all_text_contents())
                self.assertEqual((log.count(HOME), log.count("→ The hotel in Tyler"), log.count("→ The church hall")), (0, 3, 10))
                self.assertNotIn("Rosa", page.locator("#xp-report-doc").text_content())
                # each graph is named by its own heading; no id is on the page twice
                self.assertEqual(page.evaluate("() => { const all = [...document.querySelectorAll('[id]')].map((e) => e.id); return all.filter((x, i) => all.indexOf(x) !== i); }"), [])
                for g in ("cats", "acts", "months", "cover"):
                    self.assertEqual(page.locator(f"#xp-g-{g}").count(), 1, g)
                self.assertEqual(errors, [])

    def test_side_by_side_on_a_computer_one_under_another_on_a_phone(self):
        page, errors = self.tracker()
        m = page.evaluate(MARKS)
        cats, acts, months = m["at"]
        self.assertAlmostEqual(cats["y"], acts["y"], delta=1)
        self.assertGreater(acts["x"], cats["x"] + cats["w"], "side by side")
        self.assertGreater(months["w"], cats["w"] * 1.9, "the months across the sheet")
        self.assertEqual(len({round(b["y"]) for b in m["monthAt"]}), 1, "the months are columns, in one row")
        self.of(m["cats"], [450, 200, 150, 30], "money by category")
        self.of(m["acts"], [540, 200, 60, 30], "by activity")
        self.of([b[0]["h"] for b in m["months"]], MONTHS, "the months' columns", off=2)           # (never lower than 2px)
        self.assertEqual([i for i, b in enumerate(m["months"]) if b[1]], [7], "what was received: August alone")
        self.assertAlmostEqual(m["months"][7][1]["h"] / m["months"][5][0]["h"], 80 / 221, delta=0.02)
        self.assertAlmostEqual(m["split"][0] / sum(m["split"]), 630 / 830, delta=0.01)
        for bars in (m["cats"], m["acts"]):
            self.assertGreater(max(bars), 100, "bars one can see")

        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_function("() => { const g = [...document.querySelectorAll('.xp-graphs > .xp-graph')].map((e) => e.getBoundingClientRect()); return innerWidth === 390 && g[1].top >= g[0].bottom; }", timeout=10_000)
        self.steady(page)
        m = page.evaluate(MARKS)
        self.assertEqual(len({round(b["x"]) for b in m["at"]}), 1, "one under another")
        ys = [b["y"] for b in m["monthAt"]]
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(len({round(y) for y in ys}), 10, "the months are rows")
        self.of(m["cats"], [450, 200, 150, 30], "money by category, on a phone")
        self.of([b[0]["w"] for b in m["months"]], MONTHS, "the months' rows", off=2)
        # …each with its amount beside it
        self.assertEqual(self.said(page, "#xp-report-doc .xp-mo-plot"), [f"${a} $80" if i == 7 else f"${a}" for i, a in enumerate(MONTHS)])
        self.assertEqual(errors, [])

    def test_a_months_two_columns_stand_together(self):
        # what was spent and what was received every month: the space to the next month is at least twice the one inside a month
        entries = [e for m in range(1, 13) for e in ({"type": "expense", "date": f"2026-{m:02d}-10", "category": "books", "description": "Books", "funder": "district", "claim_status": "submitted", "amount_cents": 3000 + m * 400},
                                                     {"type": "received", "date": f"2026-{m:02d}-20", "category": "reimbursement", "description": "Check", "funder": "district", "amount_cents": 3000 + m * 300})]
        page, errors = self.tracker(entries=entries, now="2026-12-31T18:00:00Z")
        for where in ("screen", "print"):
            if where == "print":
                page.evaluate(f"() => {APP}.rpPrint()")
                page.wait_for_function("() => window.__prints.length", timeout=15_000)
                page.emulate_media(media="print")
                page.set_viewport_size({"width": 696, "height": 900})                          # (the paper's own width between its margins)
                page.wait_for_function("() => innerWidth === 696", timeout=10_000)
            self.steady(page)
            months = page.evaluate("() => [...document.querySelectorAll('#xp-report-doc .xp-mo')].map((m) => [...m.querySelectorAll('.xp-mo-bar .xp-mk')].map((b) => { const r = b.getBoundingClientRect(); return [r.left, r.right]; }))")
            self.assertEqual([len(m) for m in months], [2] * 12, where)
            inside = [m[1][0] - m[0][1] for m in months]
            between = [b[0][0] - a[1][1] for a, b in zip(months, months[1:])]
            self.assertGreaterEqual(min(inside), 0, where)
            self.assertGreaterEqual(min(between), 2 * max(inside), f"{where}: {between} and {inside}")
            self.assertGreater(min(r - left for m in months for left, r in m), 14, f"{where}: columns one can see")
        self.assertEqual(errors, [])

    def test_nothing_sideways_at_any_width(self):
        problems = []
        for lang, prefs, theme in (("en", None, None), ("es", {"text": 150}, "dark"), ("es", {"text": 130, "spacing": "relaxed", "contrast": "high"}, None)):
            page, errors = self.tracker(lang, prefs=prefs, theme=theme)
            for width in (320, 360, 390, 540, 768, 1024, 1280, 1366, 1920):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_function("(w) => innerWidth === w", arg=width, timeout=10_000)
                self.steady(page)
                # (a fault still there some frames later: right after a resize the old layout can stand for one or two)
                for left in range(20, -1, -1):
                    side, out = page.evaluate(SIDEWAYS), page.evaluate(STICKS_OUT)
                    wide = side["moved"] > 0 or side["scrollWidth"] > side["width"]
                    if not (wide or out):
                        break
                    if left:
                        page.evaluate("() => new Promise((r) => requestAnimationFrame(r))")
                    else:
                        problems.append(f"{lang} {prefs} {width}px: {side if wide else ''} {out}")
            self.assertEqual(errors, [])
        self.assertEqual(problems, [])

    def test_the_marks_stand_out_in_every_theme(self):
        # (3:1: what a graph's mark needs to be told from the sheet behind it)
        page, _ = self.tracker()
        for theme in ("light", "dark"):
            for level in ("", "high"):
                with self.subTest(theme=theme, contrast=level or "normal"):
                    page.evaluate("([t, c]) => { const d = document.documentElement; d.classList.add('gv-prefs'); d.setAttribute('data-theme', t); c ? d.setAttribute('data-contrast', c) : d.removeAttribute('data-contrast'); }", [theme, level])
                    page.wait_for_function("() => !document.getAnimations().length", timeout=10_000)
                    got = page.evaluate(FILLS)
                    paper = rgb(got["paper"])
                    self.assertEqual(sum(paper) > 600, theme == "light", got)
                    for k in ("spent", "received", "own", "asked"):
                        self.assertGreaterEqual(contrast(rgb(got[k]), paper), 3, f"{k}: {got}")
                    self.assertEqual(got["spent"], got["own"], "the same thing, the same colour")
                    self.assertEqual(len({got[k] for k in ("spent", "received", "asked")}), 3)

    def test_the_boxes_and_a_period_with_nothing(self):
        page, errors = self.tracker()
        doc = page.locator("#xp-report-doc")

        def box(key: str) -> None:
            page.locator("#xp-report .xp-check-line", has_text=w(key)).click()
        seen = lambda sel: page.locator(f"#xp-report-doc {sel}").evaluate_all("(els) => els.filter((e) => e.getClientRects().length).length")  # noqa: E731
        self.assertGreater(seen("svg.xp-mk"), 20)
        box("rep.graphs")
        page.wait_for_function("() => !document.querySelector('#xp-report-doc .xp-graphs, #xp-report-doc .xp-glance, #xp-report-doc .xp-split')", timeout=5000)
        self.steady(page)
        self.assertEqual(seen("svg.xp-mk"), 0, "no mark left, not a key's either")
        # the tiles, who covers it, the figures, the signatures and the lists stay
        self.assertEqual([seen(".xp-tile"), seen(".xp-cover-n > div"), seen(".xp-rep-sum"), seen(".xp-doc-sign p"), seen(".xp-rep-every")], [4, 4, 1, 4, 2])
        box("rep.detail")
        page.wait_for_function("() => !document.querySelector('#xp-report-doc .xp-rep-every')", timeout=5000)
        self.assertEqual(seen(".xp-rep-sum"), 1)
        box("rep.graphs"), box("rep.detail"), box("rep.notes")
        page.wait_for_function("() => (document.querySelector('#xp-report-doc .xp-rep-money')?.textContent || '').split('With Rosa T.').length === 3", timeout=5000)
        self.assertGreater(seen("svg.xp-mk"), 20)
        # a year with nothing: no tile, no graph, no total of nothing — one sentence, and nothing to print
        page.select_option("#xp-rp-period", "custom")
        page.locator("#xp-rp-from").wait_for(state="visible", timeout=5000)
        page.fill("#xp-rp-from", "2024-01-01"), page.fill("#xp-rp-to", "2024-12-31")
        page.wait_for_function("() => !document.querySelector('#xp-report-doc .xp-tiles')", timeout=5000)
        self.steady(page)
        self.assertIn(w("rep.empty"), doc.inner_text())
        self.assertEqual([seen("svg.xp-mk"), seen("table"), seen(".xp-doc-sign")], [0, 0, 0])
        self.assertNotIn("—", plain(doc.inner_text()).split("NETA 65")[1])
        self.assertTrue(page.locator("#xp-report button", has_text=w("rep.print")).is_disabled())
        self.assertEqual(errors, [])

    def test_nothing_is_asked_of_any_other_place(self):
        # the page's promise: what is typed here stays on this device
        page, _ = self.tracker(view="summary")
        asked: list[str] = []
        page.on("request", lambda r: asked.append(f"{r.method} {r.url}"))
        page.locator("#xp-s-print").click()
        page.wait_for_function("() => window.__prints.length", timeout=15_000)
        page.pdf(prefer_css_page_size=True)
        page.select_option("#xp-rp-period", "all")
        page.wait_for_function("() => document.querySelector('#xp-report-doc .xp-rep-period').textContent !== '2026'", timeout=5000)
        # (the site's own font in a weight first needed here, and its icon — a new tab address asks for it again — come from
        # the site itself: a file by its name, nothing sent along)
        own = re.compile(re.escape("GET " + url("")) + r"(assets/[\w/.-]+\.(woff2|png|svg)|favicon\.(svg|ico))")
        self.assertEqual([a for a in asked if not own.fullmatch(a)], [])


# ==================================================================================================== on paper
BLUE, GREEN, ORANGE = (10, 95, 168), (47, 110, 44), (184, 67, 11)                 # areas/expenses.css: the report's marks on paper
SCALE = 3                                                                          # pixels a point


class Sheet:
    """One page of a PDF: its words, where they stand (points from the bottom left), and its picture."""

    def __init__(self, page):
        self.page, self.text_page = page, page.get_textpage()
        self.width, self.height = page.get_size()
        self.text = plain(self.text_page.get_text_range())
        self.image = None
        self.letters = None

    def stands(self, words: str) -> list[tuple]:
        """The same as places(), the letters read one by one and no blank counted: for words that may go on in a second line, and
        for the pages of which the PDF reader makes a line of each letter."""
        if self.letters is None:
            read = [(self.text_page.get_text_range(i, 1), i) for i in range(self.text_page.count_chars())]
            self.letters = [(c, self.text_page.get_charbox(i)) for c, i in read if c.strip()]
        text, want, out, at = "".join(c for c, _ in self.letters), re.sub(r"\s", "", words), [], -1
        while (at := text.find(want, at + 1)) >= 0:
            boxes = [b for _, b in self.letters[at:at + len(want)]]
            out.append((min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)))
        return out

    def places(self, words: str) -> list[tuple]:
        """Each place these words stand: (left, bottom, right, top)."""
        out, search = [], self.text_page.search(words, match_case=True)
        while (hit := search.get_next()):
            boxes = [b for b in (self.text_page.get_charbox(i) for i in range(hit[0], hit[0] + hit[1])) if b[2] > b[0]]
            out.append((min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)))
        return out

    def strip(self, left: float, bottom: float, right: float, top: float, colour: tuple) -> list[list[bool]]:
        """That part of the page's picture, row by row: is each pixel this colour?"""
        if self.image is None:
            self.image = self.page.render(scale=SCALE).to_pil().convert("RGB")
        box = (round(left * SCALE), round((self.height - top) * SCALE), round(right * SCALE), round((self.height - bottom) * SCALE))
        part = self.image.crop(box)
        px, (red, green, blue) = part.tobytes(), colour
        near = [abs(px[i] - red) <= 14 and abs(px[i + 1] - green) <= 14 and abs(px[i + 2] - blue) <= 14 for i in range(0, len(px), 3)]
        return [near[i:i + part.width] for i in range(0, len(near), part.width)]

    def foot(self) -> str:
        return plain(self.text_page.get_text_bounded(0, 0, self.width, 1.5 / 2.54 * 72))


def runs(row) -> list[int]:
    """The lengths of the runs of this colour in a row of pixels."""
    out, n = [], 0
    for on in [*row, False]:
        if on:
            n += 1
        elif n:
            out.append(n)
            n = 0
    return out


class OnPaper(Tracker):
    def print_report(self, page, **options) -> list[Sheet]:
        """The report as "Print" makes it, on paper: the app's own way (rpPrint, up to window.print()), then Chrome's PDF of
        it — without "Background graphics", as the print window has it."""
        import pypdfium2 as pdfium
        page.evaluate(f"() => {{ window.__prints = []; {APP}.rpPrint(); }}")
        page.wait_for_function("() => window.__prints.length", timeout=15_000)
        self.steady(page)
        self.assertEqual(page.evaluate("() => document.documentElement.getAttribute('data-xp-print')"), "report")
        data = page.pdf(**{"print_background": False, "prefer_css_page_size": True, **options})
        doc = pdfium.PdfDocument(io.BytesIO(data))
        self.addCleanup(doc.close)
        return self.sheets(doc)

    def sheets(self, doc) -> list[Sheet]:
        out = [Sheet(doc[i]) for i in range(len(doc))]
        # (closed before the document, whatever fails)
        for s in out:
            self.addCleanup(s.page.close)
            self.addCleanup(s.text_page.close)
        return out

    def after(self, page) -> dict:
        page.wait_for_function("() => !document.documentElement.hasAttribute('data-xp-print')", timeout=5000)
        return page.evaluate("() => ({ style: [...document.documentElement.style].filter((k) => k.startsWith('--xp-')), title: document.title })")

    def bar(self, sheet: Sheet, label: str, amount: str) -> int:
        """The solid blue run between a bar's label and its amount, in pixels (the label and the amount stand on one line)."""
        best = 0
        for (_, b, right, t) in sheet.places(label):
            for (left, b2, _, t2) in sheet.places(amount):
                if left > right and b2 < (b + t) / 2 < t2:
                    row = sheet.strip(right, (b2 + t2) / 2 - 0.5, left, (b2 + t2) / 2 + 0.5, BLUE)[1]
                    got = runs(row)
                    self.assertLessEqual(len(got), 1, f"{label}: a solid bar")
                    best = max([best, *got])
        return best

    def test_the_marks_are_really_there_without_background_graphics(self):
        page, errors = self.tracker()
        n = self.names(page, "en")
        first = self.print_report(page)[0]
        # the bars: as long as their amounts (450 : 200 : 150 : 30; two of the activities, whose names stay on one line,
        # 60 : 30), to 2.5 pixels of a third of a point
        for title, bars in (("cats", {n["lodging"]: 450, n["books"]: 200, w("rep.mileage"): 150, n["meals"]: 30}), ("acts", {n["a:district"]: 60, w("sum.no_activity"): 30})):
            got = {k: self.bar(first, k, f"${v}.00") for k, v in bars.items()}
            unit = max(got.values()) / max(bars.values())
            self.assertGreater(max(got.values()) / SCALE, 72 if title == "cats" else 8, f"{title}: {got}")
            for k, v in bars.items():
                self.assertAlmostEqual(got[k], v * unit, delta=2.5, msg=f"{title} {k}: {got}")
        # the months: over each month's name a blue column as high as its amount, August's with a green one beside it
        names = page.evaluate("() => [...document.querySelectorAll('#xp-report-doc .xp-mo-l > span:first-child')].map((e) => e.textContent)")
        self.assertEqual(len(names), 10)
        # (the row of the months' names: where "Feb" stands, a word that is nowhere else on the page)
        (_, row, _, _), = first.places(names[1])
        labels = [next(p for p in first.places(name) if abs(p[1] - row) < 4) for name in names]
        floor = max(p[3] for p in labels) + 1
        columns, green, feet, stripes = [], [], set(), []
        for left, _, right, _ in labels:
            mid = (left + right) / 2
            spent = first.strip(mid - 24, floor, mid + 24, floor + 90, BLUE)
            received = first.strip(mid - 24, floor, mid + 24, floor + 90, GREEN)
            columns.append(sum(any(line) for line in spent))
            green.append(sum(any(line) for line in received))
            feet.add([i for i, line in enumerate(spent) if any(line)][-1])
            if green[-1]:
                stripes = received
        unit = max(columns) / 221
        self.assertGreater(max(columns) / SCALE, 60, "columns about an inch high")
        for name, got, want in zip(names, columns, MONTHS):
            self.assertAlmostEqual(got, want * unit, delta=5, msg=f"{name}: {columns}")            # (2px of the screen at least: October's $6)
        self.assertLessEqual(max(feet) - min(feet), 1, "one baseline")                              # (a pixel: a third of a point)
        self.assertEqual([i for i, g in enumerate(green) if g], [7])
        self.assertAlmostEqual(green[7], 80 * unit, delta=6)
        # striped: the green column's own height is broken by white over and over, the blue one's never
        up = [column for column in zip(*stripes) if any(column)]
        self.assertGreater(max(len(runs(c)) for c in up), 3, "stripes: it reads in black and white")
        # who covers it: 76 % solid blue, 24 % striped orange
        # (the share on the bar stands over the one below it; the line of pixels just clear of its white plate)
        _, bottom, _, top = max(first.places("76%"), key=lambda p: p[3])
        ours, theirs = (first.strip(40, bottom - 6, first.width - 40, top + 6, colour) for colour in (BLUE, ORANGE))
        line = max(range(len(ours)), key=lambda i: sum(ours[i]))
        blue, orange = ours[line], theirs[line]
        self.assertEqual(len(runs(blue)), 1, "solid")
        self.assertGreater(len(runs(orange)), 8, "stripes")
        whole = [i for i, on in enumerate(orange) if on][-1] - blue.index(True)
        self.assertAlmostEqual(sum(blue) / whole, 630 / 830, delta=0.02)
        self.assertEqual(errors, [])

    def test_the_pages_their_order_and_their_foot(self):
        for lang in ("en", "es"):
            with self.subTest(lang=lang):
                page, errors = self.tracker(lang)
                title = page.title()
                sheets = self.print_report(page)
                total = len(sheets)
                self.assertIn(total, (2, 3), "26 entries: the summary, the figures, the lists")
                doc = w("rep.doc_title", lang)
                for i, s in enumerate(sheets):
                    self.assertEqual((round(s.width), round(s.height)), (612, 792), "US Letter")
                    # the foot: the report and its period at the left, the page at the right — and nothing else down there
                    self.assertEqual(s.foot(), f"{doc} — 2026 {w('rep.page', lang, n=i + 1, total=total)}")
                    (left, _, _, top), = s.places(f"{doc} — 2026")[-1:]
                    self.assertAlmostEqual(left, 1.6 / 2.54 * 72, delta=1)
                    self.assertAlmostEqual(s.places(w("rep.page", lang, n=i + 1, total=total))[-1][2], 612 - 1.6 / 2.54 * 72, delta=1.5)

                def stands(words: str) -> tuple[int, float]:
                    """Where these words stand last: the page (from 0), and how far down it."""
                    return [(i, s.height - p[3]) for i, s in enumerate(sheets) for p in sorted(s.places(words), key=lambda p: -p[3])][-1]
                # (by place: a PDF's text comes in the order it was painted)
                order = [stands(x) for x in (w("rep.glance", lang), w("rep.g_category", lang), w("rep.g_month", lang), w("rep.who_covers", lang), w("rep.owed", lang),
                                             w("rep.figures", lang), w("rep.total", lang), w("rep.sign_received", lang), w("rep.every", lang), w("rep.starts", lang, place=HOME))]
                self.assertEqual(order, sorted(order))
                self.assertEqual(order[4][0], 0, "the first page has the whole summary")
                self.assertEqual({p for p, _ in order[5:8]}, {order[5][0]}, "the figures, their total and the signatures on one page")
                # the record behind it: every expense, every trip, each once
                whole = " ".join(s.text for s in sheets)
                self.assertEqual((whole.count("Books for the table"), whole.count("→ The church hall"), whole.count("GVR report"), whole.count("→ The hotel in Tyler")), (8, 10, 10, 3))
                self.assertNotIn("Rosa", whole)
                # none of the page around it: its menus, its buttons, the request
                for key in ("rep.print", "rep.graphs", "sum.print", "claim.title"):
                    self.assertNotIn(w(key, lang), whole, key)
                # printed: the page as it was
                self.assertEqual(self.after(page), {"style": [], "title": title})
                self.assertEqual(errors, [])

    def too_small_or_outside(self, sheets: list[Sheet], least: float) -> tuple[list, list]:
        """The letters under `least` points, and those outside the margins (the first of them)."""
        import pypdfium2.raw as raw
        small, outside = [], []
        for i, s in enumerate(sheets):
            matrix = raw.FS_MATRIX()
            for c in range(s.text_page.count_chars()):
                ch = s.text_page.get_text_range(c, 1)
                if not ch.strip():
                    continue
                raw.FPDFText_GetMatrix(s.text_page, c, matrix)
                size = raw.FPDFText_GetFontSize(s.text_page, c) * (matrix.b ** 2 + matrix.d ** 2) ** 0.5
                if size < least:
                    small.append((i + 1, ch, round(size, 2)))
                left, bottom, right, top = s.text_page.get_charbox(c)
                if left < 30 or right > s.width - 30 or bottom < 12 or top > s.height - 20:
                    outside.append((i + 1, ch, round(left), round(bottom)))
        return small[:8], outside[:8]

    def test_a_pasted_link_breaks_inside_its_column(self):
        # one word of 200 letters made the lists wider than the paper: everything was shrunk to 5 pt, and the columns at the
        # right were cut off
        link = "https://www.example.org/maps/dir/" + "+".join(f"{n}00+Long+Street+Name+Blvd" for n in range(1, 8)) + "/@32.9891,-96.7236,12z"
        entries = [{**YEAR[0], "to": link, "event": "Assembly"}, {**YEAR[1], "event": "W" * 70}, {**YEAR[13], "vendor": link, "place": "", "ref": "R" * 60}, {**YEAR[16], "description": "D" * 90}]
        for lang in ("en", "es"):
            page, errors = self.tracker(lang, entries)
            sheets = self.print_report(page)
            self.assertEqual(self.too_small_or_outside(sheets, 7.9), ([], []))
            whole = " ".join(s.text for s in sheets)
            for key, n in (("rep.col_where", 1), ("rep.col_paid", 1), ("rep.col_trips", 2), ("field.miles", 2)):
                self.assertGreaterEqual(whole.count(w(key, lang)), n, key)
            for amount in ("$150.00", "$25.00", "$6.00"):
                self.assertIn(amount, whole)
            # the visitor's words whole, only broken over lines (a PDF marks a break in a word its own way)
            letters = re.sub(r"[^\w+@./:,-]|\ufffe", "", "".join(s.text_page.get_text_range() for s in sheets))
            self.assertEqual((letters.count(link), letters.count("W" * 70), letters.count("R" * 60), letters.count("D" * 90)), (2, 1, 1, 1))
            self.assertEqual(errors, [])

    def ledger(self, page, entries: list) -> None:
        """Other entries in the open page (as when another tab of the Tracker saved them), its report ready."""
        state = {"v": 1, "entries": [{"id": f"r{i}", "funder": "me", **e} for i, e in enumerate(entries)], "settings": {}, "meta": {}}
        page.evaluate("(s) => { localStorage.setItem('gv-expenses:v1', s); window.dispatchEvent(new StorageEvent('storage', { key: 'gv-expenses:v1' })); }", json.dumps(state))
        page.wait_for_function("(n) => document.querySelectorAll('#xp-report-doc .xp-rep-every tbody tr:not(.is-group)').length === n", arg=len(entries), timeout=10_000)
        self.steady(page)

    def test_where_a_page_ends(self):
        # The page ends falling at every place: 2 to 15 categories of one purchase, then trips, few and many of a kind, with their
        # route in a second line. No line is cut in two; no page ends with a title, the line of the usual start, the columns'
        # names or a group's name; a group's first two lines stay with its name; and no page between the first and the last is
        # more than a quarter blank — one-line groups were tied into one block that went to the next page, and Chrome, with too
        # many "do not break here" in a row, broke where it must not (in 13 of 300 made-up years)
        home = "Home (Pine Hill Estates, 1200 Any Street Name, Springfield, TX 75000) and the storage room of the group"          # (two lines of the sheet)
        for lang in ("en", "es"):
            page, errors = self.tracker(lang, [])
            title = {k: w(k, lang) for k in ("rep.every", "req.mileage")}
            start = w("rep.starts", lang, place=home)
            for n in range(2, 16) if lang == "en" else (4, 9, 13):
                trips = {"act-a": 1, "act-b": 2, "act-c": 1, "act-d": 3, "act-e": 4 + n % 3}
                entries = [{"type": "expense", "date": f"2026-0{1 + i % 9}-11", "category": f"cat-{i:02d}", "description": f"Buy{i:02d}.0", "event": f"Fair{i:02d}.0", "method": "card", "amount_cents": 500 + i} for i in range(n)]
                entries += [{**YEAR[0], "role": "", "date": f"2026-0{1 + i % 9}-12", "activity": a, "event": f"Drive{a[-1]}.{i}", "from": home, "to": f"Hall{a[-1]}.{i}"} for a, m in trips.items() for i in range(m)]
                groups = {**{f"cat-{i:02d}": [(f"Buy{i:02d}.0", f"Fair{i:02d}.0")] for i in range(n)}, **{a: [(f"Drive{a[-1]}.{i}", f"Hall{a[-1]}.{i}") for i in range(m)] for a, m in trips.items()}}
                self.ledger(page, entries)
                sheets = self.print_report(page)
                self.after(page)
                on = lambda words: [i for i, s in enumerate(sheets) if s.stands(words)]
                with self.subTest(lang=lang, categories=n):
                    rows = {a: on(a) + on(b) for lines in groups.values() for a, b in lines}
                    self.assertEqual({a: p for a, p in rows.items() if len(p) != 2 or p[0] != p[1]}, {}, "each line on one page, whole")
                    self.assertEqual((on(title["rep.every"]), on(title["req.mileage"])), (rows["Buy00.0"][:1], rows["Drivea.0"][:1]), "a title on the page of its first line")
                    self.assertEqual((on(start[:14]), on(start[-14:])), (rows["Drivea.0"][:1],) * 2, "the line of the usual start, whole, there too")
                    for g, lines in groups.items():
                        first = [rows[a][0] for a, _ in lines]
                        self.assertGreaterEqual(first.count(first[0]), min(2, len(lines)), f"{g}: two lines with its name")
                    # (the lowest words of a page over its foot, the middle pages: none of a heading, none far from the end)
                    for i, s in enumerate(sheets):
                        lines = [p[1] for x in rows for p in s.stands(x)]
                        if lines and i:
                            heads = [p[1] for x in [*title.values(), *groups, w("field.description", lang), w("rep.col_one_way", lang).split(" (")[0]] for p in s.stands(x)]
                            self.assertLess(min(lines), min(heads), f"page {i + 1} ends with a line")
                        if 0 < i < len(sheets) - 1:
                            low = min(b[1] for _, b in s.letters if b[1] > 45)                          # (45: over the page's foot)
                            self.assertLess((low - 1.5 / 2.54 * 72) / (s.height - 3 / 2.54 * 72), 0.26, f"page {i + 1} of {len(sheets)}: how much of its foot is blank")
            self.assertEqual(errors, [])

    def test_a_long_group_leaves_no_last_line_alone(self):
        # a group of four lines or more never has just its last one on the next page (with its name again over it): 5 lines after
        # 36 to 46 others, so that a page ends at each place among them
        page, errors = self.tracker(entries=[])
        split = set()
        for n in range(36, 47):
            entries = [{"type": "expense", "date": f"2026-03-{1 + i % 28:02d}", "category": c, "description": f"{name}.{i:02d}", "amount_cents": 100} for c, name, m in (("meals", "Meal", n), ("printing", "Print", 5)) for i in range(m)]
            self.ledger(page, entries)
            on = [i for i, s in enumerate(self.print_report(page)) for k in range(5) if s.stands(f"Print.{k:02d}")]
            self.after(page)
            with self.subTest(before=n):
                self.assertEqual(len(on), 5)
                self.assertNotEqual(on.count(on[-1]), 1, f"its lines on the pages {on}")
            split.add(on.count(on[-1]))
        self.assertTrue(split & {2, 3}, f"the page ends really fell among the five: {split}")
        self.assertEqual(errors, [])

    def test_the_scale_has_its_dollar_sign(self):
        # over 12 columns the amounts stand at the left of the graph: from $10,000 up the "$" was outside the sheet, and cut off
        entries = [{"type": "expense", "date": d, "category": "books", "description": "Books", "amount_cents": c} for d, c in (("2025-02-03", 10000), ("2026-03-03", 1312345))]
        page, errors = self.tracker(entries=entries)
        page.evaluate(f"() => {{ {APP}.rp.period = 'panel:75'; }}")
        page.wait_for_function("() => document.querySelectorAll('#xp-report-doc .xp-mo').length > 12", timeout=10_000)
        self.steady(page)
        over = """() => { const doc = document.getElementById('xp-report-doc'), left = doc.querySelector('.xp-mos').getBoundingClientRect().left, plot = doc.querySelector('.xp-mos-list').getBoundingClientRect().left;
          return [...doc.querySelectorAll('.xp-mo-tick')].map((t) => { const r = t.firstElementChild.getBoundingClientRect(); return [t.textContent, r.left >= left - 0.5, r.right <= plot, Math.abs(t.getBoundingClientRect().left - plot) < 0.6]; }); }"""
        want = [[x, True, True, True] for x in ("$5,000", "$10,000", "$15,000")]
        self.assertEqual(page.evaluate(over), want)
        first = self.print_report(page)[0]
        self.after(page)
        for x, *_ in want:
            left = [p[0] for p in first.places(x)]
            self.assertTrue(left, x)
            self.assertGreaterEqual(min(left), 1.6 / 2.54 * 72 - 0.5, f"{x}: inside the sheet")
        # …with relaxed letter spacing too, on the screen and on paper
        page.evaluate("() => { document.documentElement.classList.add('gv-prefs'); document.documentElement.dataset.spacing = 'relaxed'; }")
        self.steady(page)
        self.assertEqual(page.evaluate(over), want)
        page.evaluate(f"() => {APP}.rpPrint()")
        page.emulate_media(media="print")
        page.set_viewport_size({"width": 696, "height": 900})
        page.wait_for_function("() => innerWidth === 696", timeout=10_000)
        self.steady(page)
        self.assertEqual(page.evaluate(over), want)
        self.assertEqual(errors, [])

    def test_the_highest_amount_is_whole_in_the_first_and_the_last_month(self):
        # over 12 columns only the highest one says its amount, wider than the column: over the last month (this one, in a panel
        # still running) the sheet's edge cut it, over the first it hid the end of the scale's own amount
        # ($1,233.60 and $449.60: the graph alone rounds them, so its words are found on paper)
        def ledger(top: str, two: bool) -> list[dict]:
            months = [f"{y}-{m:02d}-05" for y in (2025, 2026) for m in range(1, 13)]
            spent = [{"type": "expense", "date": d, "category": "books", "description": "Books", "amount_cents": 123360 if d == top and not two else 20000} for d in months]
            return spent + ([{"type": "received", "date": top, "category": "reimbursement", "description": "A check", "funder": "district", "amount_cents": 44960}] if two else [])
        at = """() => { const doc = document.getElementById('xp-report-doc'), list = doc.querySelector('.xp-mos-list').getBoundingClientRect();
          return [...doc.querySelectorAll('.is-top .xp-mo-v')].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [e.textContent, r.left >= list.left - 0.5, r.right <= list.right + 0.5]; }); }"""
        edge = 1.6 / 2.54 * 72
        for top, two, says in (("2026-12-05", False, "$1,234"), ("2026-12-05", True, "$450"), ("2025-01-05", False, "$1,234"), ("2025-01-05", True, "$450")):
            with self.subTest(month=top[:7], series=1 + two):
                page, errors = self.tracker(entries=ledger(top, two), now="2026-12-31T18:00:00Z")
                page.evaluate(f"() => {{ {APP}.rp.period = 'panel:75'; }}")
                page.wait_for_function("() => document.querySelectorAll('#xp-report-doc .xp-mo').length === 24", timeout=10_000)
                self.steady(page)
                self.assertEqual(page.evaluate(at), [[says, True, True]], "on the screen")
                first = self.print_report(page)[0]
                self.after(page)
                plot = max(p[2] for x in ("$200", "$500") for p in first.places(x) if p[0] < 100)      # where the scale's amounts end
                where = first.places(says)
                self.assertEqual(len(where), 1, says)
                self.assertLessEqual(where[0][2], first.page.get_width() - edge + 0.3, "whole on paper: nothing past the sheet's right edge")
                self.assertGreaterEqual(where[0][0], plot, "clear of the scale")
                # …and on a phone the months are rows: every amount beside its bar, on the same line
                page.set_viewport_size({"width": 390, "height": 900})
                self.steady(page)
                self.assertLess(page.evaluate("""() => { const b = document.querySelector('#xp-report-doc .xp-mo-bar.is-top'), m = (e) => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; };
                  return Math.abs(m(b.querySelector('.xp-mk')) - m(b.querySelector('.xp-mo-v'))); }"""), 1.5)
                self.assertEqual(errors, [])

    def test_the_sheet_without_graphs(self):
        # the page's own examples (most categories have one line) without graphs: three pages, the list right under the signatures
        for lang, options in (("en", {}), ("es", {"format": "A4", "prefer_css_page_size": False})):
            with self.subTest(lang=lang):
                page, _ = self.tracker(lang, [], now="2026-12-31T18:00:00Z")
                page.evaluate(f"() => {{ const a = {APP}; a.addExamples(); a.go('requests'); a.rp.period = 'y:2026'; a.rp.graphs = false; }}")
                page.wait_for_function("() => document.querySelectorAll('#xp-report-doc .xp-rep-sum tbody tr').length > 12 && !document.querySelector('#xp-report-doc .xp-graphs')", timeout=10_000)
                sheets = self.print_report(page, **options)
                self.assertEqual(len(sheets), 3)
                self.assertIn(w("rep.sign_received", lang), sheets[1].text)
                self.assertIn(w("rep.every", lang), sheets[1].text)

    def test_a_page_says_which_group_it_is_in(self):
        # lists over several pages, the page ends falling at every place (one purchase more each time): the first line of a
        # page has its category or activity over it, and no page ends with a heading and one line of several. Its total stands
        # over its first line only: a page that goes on with a group has the name alone — else whoever adds up the lines
        # under a heading, or the headings page by page, gets a wrong sum
        page = None
        for more in range(6):
            entries = [{"type": "expense", "date": f"2026-0{1 + i % 9}-11", "category": c, "description": f"Purchase {c}{i:02d}", "method": "card", "amount_cents": 500 + i}
                       for c, n in (("books", 14 + more), ("lodging", 12), ("meals", 9), ("printing", 5)) for i in range(n)]
            entries += [{**YEAR[0], "date": f"2026-0{1 + i % 9}-12", "activity": a, "event": f"Drive {a}{i:02d}"} for a, n in (("assembly", 11), ("district", 13), ("table", 6)) for i in range(n)]
            if page:
                page.context.close()
            page, _ = self.tracker(entries=entries)
            n, where, seen = self.names(page, "en"), 0, set()
            groups = {**{c: n[c] for c in ("books", "lodging", "meals", "printing")}, **{a: n["a:" + a] for a in ("assembly", "district", "table")}}
            # (a trip is 20 miles, $6.00; what the screen's headings say, which stay as they are)
            totals = {g: f"${sum(e['amount_cents'] for e in entries if e.get('category') == g) / 100:.2f}" if g in ("books", "lodging", "meals", "printing") else f"{20 * k} mi · {k} trips · ${6 * k}.00"
                      for g in groups for k in [sum(e.get("activity") == g for e in entries)]}
            heads = page.locator("#xp-report-doc .is-group").evaluate_all("(rows) => rows.map((r) => [...r.querySelectorAll('.xp-grp-n')].reduce((t, n) => t.replace(n.textContent, ' ' + n.textContent), r.textContent))")
            self.assertEqual(sorted(plain(h) for h in heads), sorted(f"{groups[g]} {totals[g]}" for g in groups))
            for i, s in enumerate(self.print_report(page)):
                lines = sorted(((p[3], g) for g in groups for word in ("Purchase", "Drive") for p in s.places(f"{word} {g}")), reverse=True)
                if not lines:
                    continue
                with self.subTest(more=more, page=i + 1):
                    where += 1
                    for g in dict.fromkeys(g for _, g in lines):
                        tops = [t for t, x in lines if x == g]
                        over = [p for p in s.places(groups[g]) if 0 < p[1] - tops[0] < 14 or p[1] > tops[0] and p[1] - tops[0] < 20]
                        self.assertTrue(over, f"{groups[g]}: its name over its first line here")
                        self.assertGreaterEqual(len(tops), 2 if g == lines[-1][1] else 1, f"{groups[g]}: more than one line at the page's end")
                        _, low, _, high = max(over, key=lambda p: -abs(p[1] - tops[0]))
                        said = plain(s.text_page.get_text_bounded(0, low - 2, s.width, high + 2))
                        self.assertEqual(said.replace(" ", ""), (groups[g] + ("" if g in seen else totals[g])).replace(" ", ""), "its total, the first time only")
                    seen |= {g for _, g in lines}
            self.assertGreaterEqual(where, 3, "the lists run over several pages")

    def test_the_columns_line_up(self):
        # on paper each group of the two lists is a table of its own: its columns stand under the same heads all the same
        # (one year, two years — every date has its own year —, amounts of $10,000.00 and more)
        big = [{**YEAR[13], "amount_cents": 123456789}, *({**e, "date": e["date"].replace("2026", "2025"), "end_date": ""} for e in YEAR[:3])]
        for lang, entries, period in (("en", YEAR, "y:2026"), ("es", YEAR, "y:2026"), ("es", [*YEAR, *big], "panel:75")):
            with self.subTest(lang=lang, period=period):
                page, _ = self.tracker(lang, entries)
                page.evaluate(f"(p) => {{ {APP}.rp.period = p; }}", period)
                page.wait_for_function("(n) => document.querySelectorAll('#xp-report-doc .xp-rep-every tbody tr:not(.is-group)').length === n", arg=26 if period == "y:2026" else 30, timeout=10_000)
                page.evaluate(f"() => {APP}.rpPrint()")
                page.wait_for_function("() => window.__prints.length", timeout=15_000)
                page.emulate_media(media="print")
                page.set_viewport_size({"width": 696, "height": 900})                          # (the paper's own width between its margins)
                page.wait_for_function("() => innerWidth === 696", timeout=10_000)
                self.steady(page)
                tables = page.evaluate("""() => [...document.querySelectorAll('#xp-report-doc .xp-rep-every table')].map((t) => {
                    const cells = (r) => [...r.children].filter((c) => c.getClientRects().length).map((c) => { const b = c.getBoundingClientRect(); return [b.left, b.right]; });
                    return { out: t.getBoundingClientRect().right - t.parentElement.getBoundingClientRect().right, head: cells(t.tHead.rows[0]), groups: [...t.tBodies].map((b) => cells(b.querySelector('tr:not(.is-group)'))) }; })""")
                self.assertEqual(len(tables), 2)
                for t in tables:
                    self.assertLessEqual(t["out"], 0.5, "no wider than the sheet")
                    self.assertGreaterEqual(len(t["groups"]), 2)
                    for g in t["groups"]:
                        self.assertEqual(len(g), len(t["head"]))
                        for (a, b), (c, d) in zip(g, t["head"]):
                            self.assertAlmostEqual(a, c, delta=0.6, msg=f"{g} under {t['head']}")
                            self.assertAlmostEqual(b, d, delta=0.6, msg=f"{g} under {t['head']}")

    def test_the_short_sheet_is_one_page(self):
        # no graphs, no lists: the summary, the figures and the signatures, with the page's own examples (9 categories, 4 activities)
        for lang, options in (("en", {}), ("es", {}), ("es", {"format": "A4", "prefer_css_page_size": False})):
            with self.subTest(lang=lang, options=options):
                page, _ = self.tracker(lang, [], now="2026-12-31T18:00:00Z")
                page.evaluate(f"() => {{ const a = {APP}; a.addExamples(); a.go('requests'); a.rp.period = 'y:2026'; a.rp.graphs = a.rp.detail = false; }}")
                page.wait_for_function("() => document.querySelectorAll('#xp-report-doc .xp-rep-sum tbody tr').length > 12 && !document.querySelector('#xp-report-doc .xp-rep-every')", timeout=10_000)
                sheets = self.print_report(page, **options)
                self.assertEqual(len(sheets), 1)
                self.assertIn(w("rep.sign_received", lang), sheets[0].text)
                self.assertEqual(self.too_small_or_outside(sheets, 7.9 if not options else 7.7)[0], [])
        # the page around it no higher than the sheet: at least as high as a window, Firefox added an empty second page
        page.evaluate(f"() => {{ window.__prints = []; {APP}.rpPrint(); }}")
        page.wait_for_function("() => window.__prints.length", timeout=15_000)
        page.emulate_media(media="print")
        page.set_viewport_size({"width": 696, "height": 2400})
        page.wait_for_function("() => innerHeight === 2400", timeout=10_000)
        self.steady(page)
        page_, sheet = page.evaluate("() => [document.body, document.getElementById('xp-report-doc')].map((e) => e.getBoundingClientRect().height)")
        self.assertGreater(sheet, 500)
        self.assertAlmostEqual(page_, sheet, delta=1)

    def test_the_browsers_own_print(self):
        # Ctrl+P, a phone's menu: the report's sheet while the window shows the report; anywhere else the page, as before
        import pypdfium2 as pdfium
        page, errors = self.tracker()
        title = page.title()

        def pdf() -> list[Sheet]:
            doc = pdfium.PdfDocument(io.BytesIO(page.pdf(prefer_css_page_size=True, print_background=False)))
            self.addCleanup(doc.close)
            return self.sheets(doc)
        page.evaluate("() => document.getElementById('xp-report-doc').scrollIntoView({ behavior: 'instant' })")
        self.steady(page)
        own = pdf()
        self.assertEqual(self.after(page), {"style": [], "title": title})
        button = self.print_report(page)
        self.assertEqual([s.text for s in own], [s.text for s in button], "the same sheets as its button's")
        self.after(page)
        page.locator("#xp-tab-summary").click()
        page.locator("#xp-s-print").wait_for(state="visible", timeout=5000)
        first = pdf()[0]
        self.assertEqual((first.foot(), w("rep.covers") in first.text and w("rep.glance") in first.text), ("", False))
        self.assertEqual(errors, [])

    def test_no_text_is_too_small_and_none_is_lost_on_a4(self):
        page, _ = self.tracker("es")
        words = {}
        for paper, options, least in (("Letter", {}, 7.9), ("A4", {"format": "A4", "prefer_css_page_size": False}, 7.7)):
            sheets = self.print_report(page, **options)
            self.assertEqual(self.too_small_or_outside(sheets, least), ([], []), f"{paper}: 8 pt at least (a sheet too wide would be shrunk), all of it inside the margins")
            body = " ".join(s.text.replace(s.foot(), "") for s in sheets)
            words[paper] = sorted(re.sub(r"Página \d+ de \d+", "", body).split())
        self.assertGreater(len(words["Letter"]), 300)
        # (a table's head repeats on each page it runs over to: the two papers may break it at another line)
        self.assertEqual(set(words["A4"]), set(words["Letter"]))
        self.assertEqual(sum(x.startswith("$") for x in words["A4"]), sum(x.startswith("$") for x in words["Letter"]))

    def test_the_foot_takes_any_words_and_the_request_has_none(self):
        page, errors = self.tracker()
        page.evaluate(f"""() => {{ {APP}.rp.period = 'panel:7"7\\\\'; {APP}.rp.detail = false; }}""")
        page.wait_for_function("() => !document.querySelector('#xp-report-doc .xp-rep-every')", timeout=5000)
        sheets = self.print_report(page)
        self.assertEqual([s.foot() for s in sheets], [f'Service expense report — Panel 7"7\\ Page {i + 1} of {len(sheets)}' for i in range(len(sheets))])
        self.after(page)
        # the reimbursement request to the district: its own sheet, with no foot
        import pypdfium2 as pdfium
        page.evaluate(f"() => {{ const a = {APP}; a.rq.funder = 'district'; a.rq.period = 'all'; window.__prints = []; }}")
        page.wait_for_function(f"() => {APP}.rqN() === 8 && document.querySelectorAll('#xp-request .xp-doc-table tbody tr').length === 8", timeout=5000)
        page.evaluate(f"() => {APP}.rqPrint()")
        page.wait_for_function("() => window.__prints.length", timeout=15_000)
        self.assertEqual(page.evaluate("() => [window.__prints[0].part, window.__prints[0].foot]"), ["request", ""])
        doc = pdfium.PdfDocument(io.BytesIO(page.pdf(prefer_css_page_size=True, print_background=False)))
        self.addCleanup(doc.close)
        sheets = self.sheets(doc)
        text = " ".join(s.text for s in sheets)
        self.assertIn(w("claim.title").lower(), text.lower())
        self.assertIn("$200.00", text)
        self.assertNotIn(w("rep.doc_title"), text)
        self.assertEqual([s.foot() for s in sheets], [""] * len(sheets), "nothing in its bottom margin, not a bare number either")
        self.assertEqual(errors, [])


# ==================================================================================== the Summary's button, January 1
class PrintThis(Tracker):
    def test_the_button_prints_the_summarys_period(self):
        entries = [*YEAR, {"type": "expense", "date": "2025-11-03", "category": "books", "description": "Last year's books", "amount_cents": 1200}]
        for lang, width, cases in (("en", 1366, (("this_year", "2026", "$830.00", 26), ("last_year", "2025", "$12.00", 1), ("panel:75", "Panel 75", "$842.00", 27))),
                                   ("es", 390, (("last_month", "septiembre de 2026", "$201.00", 4), ("all", "Todas las fechas", "$842.00", 27)))):
            page, errors = self.tracker(lang, entries, width=width, view="summary")
            button = page.locator("#xp-s-print")
            button.wait_for(state="visible", timeout=15_000)
            for period, name, total, lines in cases:
                with self.subTest(lang=lang, period=period):
                    page.locator("#xp-tab-summary").click()
                    page.select_option("#xp-s-period", period)
                    # (its whole name, for a screen reader: the sheet it prints and of what period)
                    page.wait_for_function("(x) => document.getElementById('xp-s-print').textContent.includes(x)", arg=name, timeout=5000)
                    self.assertEqual(plain(button.text_content()), w("sum.print", lang) + w("sum.print_what", lang, period=name))
                    page.evaluate("() => { window.__prints = []; }")
                    button.click()
                    page.wait_for_function("() => window.__prints.length", timeout=15_000)
                    doc = w("rep.doc_title", lang)
                    self.assertEqual(page.evaluate("() => window.__prints"), [{"part": "report", "foot": f'"{doc} — {name}"', "title": f"{doc} — {name}", "view": "requests",
                                                                               "period": name, "total": total, "lines": lines}])
                    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                    # left at the report: the keyboard's focus on it, its top in sight, and it stays there
                    page.wait_for_function("""() => { const el = document.getElementById('xp-report'), y = el.getBoundingClientRect().top; return document.activeElement === el && y >= -1 && y < innerHeight / 3; }""", timeout=10_000)
                    self.steady(page)
                    self.assertTrue(page.evaluate("() => { const y = document.getElementById('xp-report').getBoundingClientRect().top; return y >= -1 && y < innerHeight / 3; }"))
                    self.assertEqual(page.evaluate("() => [document.documentElement.hasAttribute('data-xp-print'), document.documentElement.style.getPropertyValue('--xp-foot'), location.hash]"), [False, "", "#requests"])
            # nothing of the visitor's own in the period (this month has the drive of October 4, the week after has nothing)
            page.locator("#xp-tab-summary").click()
            page.select_option("#xp-s-period", "custom")
            fields = page.locator("#xp-panel-summary .xp-custom-dates input[type=date]")
            fields.first.wait_for(state="visible", timeout=5000)
            fields.nth(0).fill("2026-08-05"), fields.nth(1).fill("2026-08-05")            # the district's check alone: received, not spent
            page.wait_for_function("() => document.getElementById('xp-s-print').disabled", timeout=5000)
            fields.nth(1).fill("2026-08-20")                                              # …and the books of August 20
            page.wait_for_function("() => !document.getElementById('xp-s-print').disabled", timeout=5000)
            self.assertEqual(errors, [])


class NewYear(Tracker):
    def test_the_grey_button_on_january_1(self):
        # the Summary opens on "This year", which has nothing yet: a line says so, and the year that is over is one press away
        for lang, width in (("en", 1366), ("es", 390)):
            with self.subTest(lang=lang):
                page, errors = self.tracker(lang, now="2027-01-01T18:00:00Z", width=width, view="summary")
                button, why = page.locator("#xp-s-print"), page.locator("#xp-s-print-why")
                why.wait_for(state="visible", timeout=15_000)
                self.assertTrue(button.is_disabled())
                self.assertEqual(button.get_attribute("aria-describedby"), "xp-s-print-why")
                self.assertEqual(plain(why.inner_text()), w("sum.print_none", lang) + " " + w("sum.print_other", lang, year=2026))
                why.locator("button").click()
                page.wait_for_function("() => window.__prints.length", timeout=15_000)
                self.assertEqual(page.evaluate("() => window.__prints.map((p) => [p.part, p.period, p.total, p.view])"), [["report", "2026", "$830.00", "requests"]])
                page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
                page.locator("#xp-tab-summary").click()
                page.select_option("#xp-s-period", "last_year")
                why.wait_for(state="hidden", timeout=5000)
                self.assertFalse(button.is_disabled())
                self.assertEqual(errors, [])

    def test_january_1_opens_on_the_year_that_is_over(self):
        page, errors = self.tracker(now="2027-01-01T18:00:00Z")
        self.assertEqual(page.eval_on_selector("#xp-rp-period", "(s) => s.value"), "y:2026")
        self.assertEqual(self.said(page, "#xp-report-doc .xp-rep-period"), ["2026"])
        self.assertFalse(page.locator("#xp-report button", has_text=w("rep.print")).is_disabled())
        # all twelve months of it now, November and December empty; the total is the year's
        self.assertEqual(page.locator("#xp-report-doc .xp-mo").count(), 12)
        self.assertEqual(self.said(page, "#xp-report-doc .xp-tile.is-lead .xp-tile-v"), ["$830.00"])
        # the new year is there to choose, and a choice stays
        page.select_option("#xp-rp-period", "y:2027")
        page.wait_for_function("() => !document.querySelector('#xp-report-doc .xp-tiles')", timeout=5000)
        page.locator("#xp-tab-entries").click()
        page.locator("#xp-tab-requests").click()
        page.locator("#xp-report-doc .xp-none").wait_for(state="visible", timeout=5000)
        self.assertEqual(page.eval_on_selector("#xp-rp-period", "(s) => s.value"), "y:2027")
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
