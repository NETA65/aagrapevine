"""Round 39 · the Tracker (/tracker/) in a real browser (tests/browser/__init__.py says how to run these; the site server,
the browser and the helpers are test_site_in_browser.py's; the screen's logic is tests/test_expenses_app.py, in Node.js):

  * SevenDays — N2-1: Safari on an iPhone (its user agent and touch points, as the page's scripts read them; Chromium
                draws the page) is told about Safari's 7-day rule: the line at the foot of the app (a phone: the hero's
                card is not shown) and the longer one in Settings → Data (back up once a week, or the Home Screen);
                Chrome is not.
  * KeptViews — N8-7 / P5-4: with 600 entries (about 150 of them to ask the district for) and the CPU slowed 4×, each
                view is built on its first visit and kept, so going back to it is at once (well under its first build);
                no id is on the page twice once every view was built; an edit, a delete and a CSV import made with every
                view built show in every view (the hidden ones brought up to date when they are shown again) and the
                request's own lines follow; the printed request has every line.
  * PeriodAcrossViews — the period is one choice for Entries, the Summary and Giveaways (and it sets the request's
                dates): changed in one view, the views kept hidden show it once they are shown again — the request's
                lines are those of its dates (as its header, its copy and its Print button say), and each view's
                text is what a view built afresh would show.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, new_context, open_page, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "src" / "_i18n" / "expenses.json").read_text(encoding="utf-8"))
READY = "() => window.Alpine && document.querySelector('.xp-root') && Alpine.$data(document.querySelector('.xp-root')).ready"
APP = "Alpine.$data(document.querySelector('.xp-root'))"
IPHONE = ("(() => { const ua = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko)"
          " Version/18.6 Mobile/15E148 Safari/604.1';"
          " Object.defineProperty(Navigator.prototype, 'userAgent', { get: () => ua });"
          " Object.defineProperty(Navigator.prototype, 'maxTouchPoints', { get: () => 5 }); })();")
# n entries of this year through the Tracker's own GVX.normalizeEntry, stored as the page stores them
SEED = r"""(n) => {
  const X = window.GVX, cfg = JSON.parse(document.getElementById("xp-config").textContent);
  const st = X.emptyState(cfg), cats = ["books", "lodging", "meals", "other", "printing", "supplies", "postage", "registration"];
  const funders = ["district", "area", "group", "committee"], statuses = ["to_request", "submitted", "paid", "to_request"];
  const year = new Date().getFullYear();
  for (let i = 0; i < n; i++) {
    const d = year + "-" + String(1 + (i % 9)).padStart(2, "0") + "-" + String(1 + (i % 27)).padStart(2, "0");
    const base = { id: "m" + i, date: d, funder: funders[i % 4], claim_status: statuses[i % 4], event: "Event " + (i % 23) };
    const e = i % 3 === 0
      ? Object.assign(base, { type: "mileage", category: "mileage", miles: 20 + (i % 50), rate: "0.14", from: "Home", to: "Meeting " + (i % 17), round_trip: true })
      : Object.assign(base, { type: "expense", category: cats[i % cats.length], description: "Purchase " + i, amount_cents: 500 + (i * 37) % 5000, method: "cash", receipt: "paper" });
    const r = X.normalizeEntry(e, st.settings);
    st.entries.push((r && r.entry) || e);
  }
  localStorage.setItem("gv-expenses:v1", JSON.stringify(st));
  localStorage.setItem("gv-expenses:v1:ui", JSON.stringify({ view: "entries", period: "this_year" }));
  return st.entries.length;
}"""
# a tab clicked → the time until the frame after the view is drawn
CLICK = r"""async (v) => {
  const b = document.getElementById("xp-tab-" + v), t0 = performance.now();
  b.click();
  await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
  return performance.now() - t0;
}"""
VIEWS = ["summary", "giveaways", "requests", "settings", "entries"]


def w(key: str, lang: str = "en") -> str:
    return WORDS[key][lang]


class SevenDays(unittest.TestCase):
    def test_safari_on_an_iphone_is_told_chrome_is_not(self):
        for name, ua in (("iphone", IPHONE), ("chrome", None)):
            with self.subTest(name):
                ctx = new_context(390, 844)
                if ua:
                    ctx.add_init_script(ua)
                errors = []
                try:
                    page = open_page(ctx, "tracker/", errors)
                    page.wait_for_function(READY, timeout=30_000)
                    page.evaluate(f"() => {APP}.addExamples()")
                    foot = page.locator(".xp-device")
                    line = w("expenses.aside.seven_safari")
                    page.evaluate(f"() => {APP}.go('settings')")
                    hint = page.locator("#xp-panel-settings p.xp-hint-warn[x-show='sevenDays']")
                    hint.wait_for(state="attached", timeout=5000)
                    if ua:
                        self.assertEqual(page.evaluate(f"() => {APP}.sevenDays"), "safari")
                        self.assertIn(line, foot.inner_text())
                        hint.wait_for(state="visible", timeout=5000)
                        self.assertEqual(hint.inner_text().strip(), w("expenses.data.seven_safari"))
                    else:
                        self.assertEqual(page.evaluate(f"() => {APP}.sevenDays"), "")
                        self.assertNotIn(line, foot.inner_text())
                        self.assertTrue(hint.is_hidden())
                    self.assertEqual(errors, [])
                finally:
                    ctx.close()


class KeptViews(unittest.TestCase):
    def test_six_hundred_entries_with_the_cpu_slowed(self):
        ctx = new_context(390, 844)
        errors = []
        try:
            page = open_page(ctx, "tracker/", errors)
            page.wait_for_function(READY, timeout=30_000)
            self.assertEqual(page.evaluate(SEED, 600), 600)
            page.reload(wait_until="load")
            page.wait_for_function(READY, timeout=30_000)
            page.wait_for_timeout(1500)
            cdp = ctx.new_cdp_session(page)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            try:
                first = {v: page.evaluate(CLICK, v) for v in VIEWS}
                second = {v: page.evaluate(CLICK, v) for v in VIEWS}
            finally:
                cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            # going back is not a new build: Requests (hundreds of rows) in a fraction of its first build, and every view
            # within about a second on a slow phone (measured here: 0.2–0.6 s, from 2–3 s before round 39 — other work on
            # the same computer moves these numbers, hence the room)
            self.assertLess(second["requests"], max(first["requests"] / 3, 400), f"requests: {first} → {second}")
            for v in VIEWS:
                self.assertLess(second[v], 1500, f"{v}: {first} → {second}")
            # every view built: no id twice on the page
            dup = page.evaluate("() => { const seen = {}, d = []; document.querySelectorAll('[id]').forEach((e) => { if (seen[e.id]) d.push(e.id); seen[e.id] = 1; }); return d; }")
            self.assertEqual(dup, [])
            self.assertEqual(page.evaluate(f"() => {APP}.seen"), {v: True for v in VIEWS})
            # nothing changed between the two rounds: no view was worked out again (no epoch went up)
            self.assertEqual(page.evaluate(f"() => {APP}.epoch"), {v: 0 for v in VIEWS})
            # the request: every line drawn (and printed), the district's 150 to ask for
            page.evaluate(f"() => {{ {APP}.go('requests'); {APP}.rq.funder = 'district'; }}")
            page.wait_for_timeout(300)
            lines = lambda: page.evaluate("() => document.querySelectorAll('#xp-request .xp-doc-table tbody tr').length")  # noqa: E731
            n0 = lines()
            self.assertEqual(n0, 150)
            # an edit with every view built (the newest of the district's: on top of Entries, in the request): Entries,
            # then Requests show it
            page.evaluate(f"() => {APP}.go('entries')")
            page.evaluate(f"""async () => {{ const a = {APP}; a.openEdit('m80'); await new Promise((r) => setTimeout(r, 100));
                a.form.description = 'Edited while kept'; a.saveForm(false); }}""")
            page.wait_for_timeout(300)
            # (textContent: a card off screen is not drawn — content-visibility — but it is there)
            self.assertIn("Edited while kept", page.locator("#xp-panel-entries").text_content())
            page.evaluate(f"() => {APP}.go('requests')")
            page.wait_for_timeout(300)
            self.assertIn("Edited while kept", page.locator("#xp-request").text_content())
            # a delete (from the hidden-Requests side): one line less there once shown
            page.evaluate(f"() => {APP}.go('entries')")
            page.evaluate(f"() => {APP}.remove(['m4'])")
            page.click("dialog[open] .xp-ask-acts .btn-primary")
            page.wait_for_function(f"() => !{APP}.E().some((e) => e.id === 'm4')", timeout=5000)
            page.evaluate(f"() => {APP}.go('requests')")
            page.wait_for_timeout(300)
            self.assertEqual(lines(), n0 - 1)
            # a CSV import (Settings → Data) with every view built: Entries and the Summary have it
            csv = "date,type,category,description,amount,funder,claim_status\n" + "".join(
                f"{page.evaluate('() => new Date().getFullYear()')}-10-0{i + 1},expense,books,Imported book {i},10.00,district,to_request\n" for i in range(3))
            page.evaluate(f"() => {{ {APP}.go('settings'); {APP}.setGo('data'); }}")
            page.wait_for_timeout(300)
            page.set_input_files("#xp-panel-settings input[type=file]", files=[{"name": "more.csv", "mimeType": "text/csv", "buffer": csv.encode("utf-8")}])
            page.wait_for_function(f"() => {APP}.imp && {APP}.imp.step && {APP}.imp.step !== 'pick'", timeout=10_000)
            page.evaluate(f"() => {APP}.impApply()")
            page.wait_for_function(f"() => {APP}.imp && {APP}.imp.step === 'done'", timeout=10_000)
            page.evaluate(f"() => {APP}.go('requests')")
            page.wait_for_timeout(300)
            self.assertEqual(lines(), n0 - 1 + 3)
            page.evaluate(f"() => {APP}.go('entries')")
            page.wait_for_timeout(300)
            self.assertIn("Imported book 2", page.locator("#xp-panel-entries").text_content())
            self.assertEqual(errors, [])
        finally:
            ctx.close()


# the seeded ledger plus the Tracker's own examples (dated from today: giveaways 33 and 74 days ago, so "This month"
# and "All dates" never show the same Giveaways), the period "All dates"
EXAMPLES = r"""() => {
  const X = window.GVX, st = JSON.parse(localStorage.getItem("gv-expenses:v1"));
  st.entries = st.entries.concat(X.exampleEntries(X.todayISO(), st.settings, "en"));
  localStorage.setItem("gv-expenses:v1", JSON.stringify(st));
  localStorage.setItem("gv-expenses:v1:ui", JSON.stringify({ view: "entries", period: "all" }));
  return st.entries.length;
}"""


class PeriodAcrossViews(unittest.TestCase):
    def test_a_period_changed_in_one_view_shows_in_the_kept_ones(self):
        ctx = new_context(390, 844)
        errors = []
        try:
            page = open_page(ctx, "tracker/", errors)
            page.wait_for_function(READY, timeout=30_000)
            page.evaluate(SEED, 120)
            self.assertGreater(page.evaluate(EXAMPLES), 120)
            page.reload(wait_until="load")
            page.wait_for_function(READY, timeout=30_000)

            def show(v: str) -> None:
                page.evaluate(f"() => {APP}.go('{v}')")
                page.wait_for_timeout(300)

            def text(v: str) -> str:
                # (textContent: an off-screen card is not drawn — content-visibility — but it is there)
                return " ".join((page.locator(f"#xp-panel-{v}").text_content() or "").split())

            def afresh(v: str) -> str:
                """The view's text once its lists are worked out again whatever was kept (what it should show)."""
                page.evaluate(f"() => {{ {APP}.epoch['{v}']++; }}")
                page.wait_for_timeout(300)
                return text(v)

            def lines() -> int:
                return page.evaluate("() => document.querySelectorAll('#xp-request .xp-doc-table tbody tr').length")

            for v in VIEWS:
                show(v)
            self.assertEqual(page.evaluate(f"() => {APP}.seen"), {v: True for v in VIEWS})
            # the request to the district over all dates
            show("requests")
            page.evaluate(f"() => {{ {APP}.rq.funder = 'district'; {APP}.rq.period = 'all'; }}")
            page.wait_for_timeout(300)
            n0 = lines()
            self.assertGreater(n0, 0)
            self.assertEqual(n0, page.evaluate(f"() => {APP}.rqEntries().length"))

            # (1) the period changed on the Summary: back on Requests, the lines are those of the request's new dates
            show("summary")
            all_summary = text("summary")
            page.select_option("#xp-s-period", "this_month")
            page.wait_for_timeout(300)
            month_summary = text("summary")
            self.assertNotEqual(month_summary, all_summary)
            show("requests")
            self.assertEqual(page.evaluate(f"() => {APP}.rq.period"), "this_month")
            n1 = lines()
            self.assertEqual(n1, page.evaluate(f"() => {APP}.rqEntries().length"), "the lines are the request's")
            self.assertNotEqual(n1, n0)
            self.assertEqual(page.locator("#xp-request .xp-doc-meta").text_content().count(page.evaluate(f"() => {APP}.rqPeriodText()")), 1)
            printable = page.evaluate(f"() => {APP}.rqLines().length + {APP}.rqMileage().length")
            print_off = page.evaluate("() => [...document.querySelectorAll('#xp-panel-requests button')].find((b) => b.getAttribute('@click') === 'rqPrint()').disabled")
            self.assertEqual(print_off, not printable)
            self.assertEqual(text("requests"), afresh("requests"))

            # (2) …on Entries: the Summary kept hidden shows the new period
            show("entries")
            month_entries = text("entries")
            self.assertEqual(month_entries, afresh("entries"))
            page.select_option("#xp-period", "all")
            page.wait_for_timeout(300)
            show("summary")
            now = text("summary")
            self.assertEqual(now, afresh("summary"))
            self.assertNotEqual(now, month_summary)
            self.assertEqual(page.eval_on_selector("#xp-s-period", "s => s.value"), "all")

            # (3) …on Giveaways: Entries shows it
            show("giveaways")
            all_give = text("giveaways")
            page.select_option("#xp-g-period", "this_month")
            page.wait_for_timeout(300)
            month_give = text("giveaways")
            self.assertNotEqual(month_give, all_give)
            show("entries")
            now = text("entries")
            self.assertEqual(now, afresh("entries"))
            self.assertEqual(now, month_entries)

            # (4) …on the Summary: Giveaways shows it
            show("summary")
            page.select_option("#xp-s-period", "all")
            page.wait_for_timeout(300)
            show("giveaways")
            now = text("giveaways")
            self.assertEqual(now, afresh("giveaways"))
            self.assertEqual(now, all_give)
            self.assertEqual(errors, [])
        finally:
            ctx.close()
