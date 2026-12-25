"""/shop/ "What it would cost" (#group-cost) in a real browser (tests/browser/__init__.py says how to run these; the
site server, Playwright and the browser are test_site_in_browser's).

  * ShopCostCalculator — English and Spanish: the card shows the sum once the page has started (the choices a
                         visitor makes are worked out in the page: the total is the copies times the price per copy it
                         names), a term the magazine does not sell is never left chosen, and on a 360-pixel phone at
                         150 % text nothing in the card reaches past the screen. The sum (a live region) is redrawn —
                         said again by a screen reader — only when it changes, never every minute of a page left
                         open; in High Contrast (forced colours) each choice shows which option is chosen.
  * ShopCostSheet      — "Print an information sheet": while it prints, only the sheet is on paper (the page's own
                         sections are not), in the languages chosen — both side by side — with the group's decision
                         under them; afterwards the page is as it was.
  * OfferBannerGone    — a store's banner that can't load leaves its card (assets/js/shop.js GV.shopArtGone):
                         arriving by a link to a section below it (the bulletin post's /shop/#offers-holiday-gifts-
                         2026, #subscriptions), with the banners failing while the page still scrolls there smoothly,
                         the section ends where the link puts it, never under the header — on a computer and a
                         phone, English and Spanish; a reader who has scrolled away by then is not pulled back.
                         When the built Shop shows no banner (no offer with one running: the real ones end on
                         December 31, 2026) or its offers end within three hours (round 55), the Shop is built from
                         the real templates with two offers of the test's own and their banners and served in its
                         place (tests/browser/fixture_pages.py; since round 39 — it skipped itself before;
                         GV_BROWSER_FIXTURES=1 uses them on any day).

The browser's clock is stopped (Playwright's clock) so the page reads the same on any day; what the sums are on a
given day is tests/test_r12_u7_shop.py's (GV.shopQuote in Node).
"""
from __future__ import annotations

import html as H
import re
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from browser.fixture_pages import build_pages, forced, serving
from browser.test_site_in_browser import (S, SIDEWAYS, new_context, open_page, setUpModule, tearDownModule)  # noqa: F401

FIXED = "2026-12-31T23:59:00-06:00"   # 11:59 PM Central on December 31, 2026


def money(text: str) -> float:
    """"$1,234.50" → 1234.5 (the first amount in the text)."""
    m = re.search(r"\$\s?([\d,]+\.\d{2})", text)
    if not m:
        raise AssertionError(f"no amount in {text!r}")
    return float(m.group(1).replace(",", ""))


def open_shop(ctx, lang: str, errors: list):
    page = ctx.new_page()
    page.clock.set_fixed_time(FIXED)
    page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
    path = ("es/" if lang == "es" else "") + "shop/"
    from browser.test_site_in_browser import answered, url
    answered(page.goto(url(path), wait_until="load", timeout=60_000), path)
    page.wait_for_selector("#group-cost .shop-cost-grid:not([x-cloak])", state="visible", timeout=10_000)
    page.locator("#group-cost").scroll_into_view_if_needed()
    return page


class ShopCostCalculator(unittest.TestCase):
    def test_the_sum_is_said_again_only_when_it_changes(self):
        # the sum is aria-live: redrawing it with the same words makes a screen reader say it again. A page left open
        # (its clock running: Playwright's) and a tab brought back must leave it alone; a new choice redraws it.
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            from browser.test_site_in_browser import answered, url
            page = ctx.new_page()
            page.clock.install(time="2026-12-30T12:00:00-06:00")      # noon Central, far from any price change
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            answered(page.goto(url("shop/"), wait_until="load", timeout=60_000), "shop/")
            page.wait_for_selector("#group-cost .shop-cost-grid:not([x-cloak])", state="visible", timeout=10_000)
            page.evaluate("""() => { window.__said = 0;
              new MutationObserver((m) => { window.__said += m.length; })
                .observe(document.querySelector('#group-cost .shop-cost-sum'), { childList: true, characterData: true, subtree: true }); }""")
            before = page.inner_text("#group-cost .shop-cost-sum")
            page.clock.run_for(6 * 60_000)                              # six idle minutes
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")   # the tab brought back
            self.assertEqual(page.evaluate("window.__said"), 0, "an idle page leaves the sum alone (else it is said again)")
            self.assertEqual(page.inner_text("#group-cost .shop-cost-sum"), before)
            page.locator("#group-cost input[type=number]").fill("12")
            page.wait_for_function("window.__said > 0", timeout=5000)   # a real change is said
            self.assertNotEqual(page.inner_text("#group-cost .shop-cost-sum"), before)
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_the_choice_shows_in_high_contrast(self):
        # forced colours (Windows High Contrast) drop the chosen pill's background, its only mark: an outline must
        # show it — in every choice of the card (magazine, format, term, the sheet's language) and the price switch
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            page = open_shop(ctx, "en", errors)
            page.emulate_media(forced_colors="active")
            groups = page.evaluate("""() => [...document.querySelectorAll('.shop-seg')].filter((g) => g.getClientRects().length).map((g) => {
              const opts = [...g.querySelectorAll('.shop-seg-opt')].filter((o) => o.getClientRects().length);
              const ring = (o) => { const s = getComputedStyle(o.querySelector('input + span'));
                                    return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2; };
              return { name: g.closest('fieldset').querySelector('legend').textContent.trim(),
                       chosen: opts.filter((o) => o.querySelector('input').checked).map(ring),
                       others: opts.filter((o) => !o.querySelector('input').checked).map(ring) };
            })""")
            self.assertGreaterEqual(len([g for g in groups if g["chosen"]]), 4, groups)
            for g in groups:
                with self.subTest(choice=g["name"]):
                    self.assertEqual(g["chosen"], [True], "the chosen option has an outline")
                    self.assertNotIn(True, g["others"], "the others have none")
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])

    def test_the_sum_in_both_languages(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(1280, 900, lang=lang)
            try:
                page = open_shop(ctx, lang, errors)
                card = page.locator("#group-cost")
                self.assertFalse(card.locator("[data-nojs-only]").is_visible(), "the no-JavaScript links stay hidden")
                first = card.locator(".shop-cost-total").inner_text()
                self.assertRegex(first, r"\$\d", f"/{lang}/: a total at once")
                field = card.locator("input[type=number]")
                field.fill("25")
                page.wait_for_timeout(100)
                total = money(card.locator(".shop-cost-total").inner_text())
                unit_line = card.locator(".shop-cost-lines li", has_text=re.compile(r"(a copy|por ejemplar)")).inner_text()
                self.assertAlmostEqual(total, round(25 * money(unit_line), 2), places=2, msg=f"/{lang}/: {unit_line}")
                self.assertIn("25", card.locator(".shop-cost-for").inner_text())
                # the store link is the chosen plan's page on the official store
                href = card.locator("a.shop-cost-buy").get_attribute("href") or ""
                self.assertRegex(href, r"^https://www\.(aagrapevine|aalavina)\.org/")
                # a term the other magazine does not sell is never left chosen: every chosen radio is shown
                for pub in ("gv", "lv"):
                    card.locator(f"input[name=shop-cost-pub][value={pub}]").check(force=True)
                    for typ in ("print", "digital", "complete"):
                        opt = card.locator(f"input[name=shop-cost-type][value={typ}]")
                        if opt.count() and opt.locator("xpath=..").is_visible():
                            opt.check(force=True)
                            page.wait_for_timeout(50)
                            chosen = card.locator("input[name=shop-cost-term]:checked")
                            self.assertEqual(chosen.count(), 1, f"/{lang}/ {pub} {typ}: a term is chosen")
                            self.assertTrue(chosen.locator("xpath=..").is_visible(), f"/{lang}/ {pub} {typ}: the chosen term is offered")
                            self.assertRegex(card.locator(".shop-cost-total").inner_text(), r"\$\d")
                field.fill("")
                field.blur()
                self.assertEqual(field.input_value(), "1", "an emptied field goes back to 1 copy")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])

    def test_no_sideways_scroll_at_150_percent_on_a_phone(self):
        errors: list[str] = []
        for lang in ("en", "es"):
            ctx = new_context(360, 780, lang=lang, prefs={"text": 150})
            try:
                page = open_shop(ctx, lang, errors)
                page.locator("#group-cost input[type=number]").fill("999")
                card = page.locator("#group-cost input[name=shop-cost-term][value='36']")
                if card.count() and card.locator("xpath=..").is_visible():
                    card.check(force=True)
                page.wait_for_timeout(200)
                wide = page.evaluate("""() => {
                  const w = document.documentElement.clientWidth, out = [];
                  for (const el of document.querySelectorAll('#group-cost *')) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.right > w + 1 && !el.closest('#shop-sheet')) out.push(el.tagName + '.' + el.className + ' → ' + Math.round(r.right));
                  }
                  return out.slice(0, 5);
                }""")
                self.assertEqual(wide, [], f"/{lang}/shop/ at 150 % on a 360px phone")
                page.close()
            finally:
                ctx.close()
        self.assertEqual(errors, [])


class ShopCostSheet(unittest.TestCase):
    def test_the_sheet_prints_alone(self):
        errors: list[str] = []
        ctx = new_context(1280, 900, lang="en")
        try:
            page = open_shop(ctx, "en", errors)
            # window.print is stopped where it would open the dialog: what is on paper then is checked instead
            page.evaluate("""() => { window.__printed = [];
              window.print = () => { window.__printed.push(document.documentElement.getAttribute('data-shop-print')); }; }""")
            card = page.locator("#group-cost")
            card.locator("input[type=number]").fill("12")
            card.locator("input[name=shop-cost-sheet][value=both]").check(force=True)
            # the attribute the button sets, kept while the paper is checked (the stub returns at once; the
            # browser's "afterprint" is held back until then)
            page.evaluate("""() => { const add = window.addEventListener.bind(window);
              window.addEventListener = (t, fn, o) => (t === 'afterprint' ? (window.__after = fn) : add(t, fn, o)); }""")
            card.get_by_role("button", name=re.compile("Print an information sheet")).click()
            page.wait_for_function("() => window.__printed.length === 1", timeout=5000)
            self.assertEqual(page.evaluate("() => window.__printed"), ["both"])
            page.emulate_media(media="print")
            shown = page.evaluate("""() => {
              const vis = (el) => !!el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0;
              return { sheet: vis(document.getElementById('shop-sheet')),
                       parts: [...document.querySelectorAll('.shop-sheet-part')].map((p) => [p.lang, vis(p)]),
                       side: (() => { const [a, b] = document.querySelectorAll('.shop-sheet-part');
                                      return Math.abs(a.getBoundingClientRect().top - b.getBoundingClientRect().top) < 2; })(),
                       decision: vis(document.querySelector('.shop-sheet-decision')),
                       hero: vis(document.querySelector('h1')), group: vis(document.getElementById('group-title')),
                       calc: vis(document.querySelector('.shop-cost-grid')), header: vis(document.querySelector('.site-header')),
                       copies: [...document.querySelectorAll('.shop-sheet-facts dd')].map((d) => d.textContent.trim())[2],
                       total: document.querySelector('.shop-sheet-part[lang=es] .is-total dd').textContent };
            }""")
            self.assertTrue(shown["sheet"])
            self.assertEqual(shown["parts"], [["en", True], ["es", True]])
            self.assertTrue(shown["side"], "both languages side by side")
            self.assertTrue(shown["decision"])
            self.assertEqual((shown["hero"], shown["group"], shown["calc"], shown["header"]), (False, False, False, False),
                             "only the sheet on paper")
            self.assertEqual(shown["copies"], "12")
            self.assertIn("por 1 año", shown["total"])
            # afterwards (the browser's "afterprint"): the page as it was
            page.evaluate("() => window.__after && window.__after()")
            self.assertIsNone(page.evaluate("() => document.documentElement.getAttribute('data-shop-print')"))
            self.assertFalse(page.evaluate("() => getComputedStyle(document.getElementById('shop-sheet')).display !== 'none'"),
                             "Ctrl+P prints the page, not the sheet")
            page.close()
        finally:
            ctx.close()
        self.assertEqual(errors, [])


def own_offers() -> tuple[list[dict], list[dict]]:
    """Two store offers of the test's own, running from yesterday to two months from now (Central), each with a banner
    per store in Drive `flyers` (four Google pictures that are never fetched: the check holds and fails them) →
    (config/site.yml store_offers blocks, Drive files) — the Shop built with them when the day's build shows no banner
    (round 39, N1-10: the real offers end on December 31, 2026)."""
    today = datetime.now(ZoneInfo("America/Chicago")).date()
    starts, ends = (today - timedelta(days=1)).isoformat(), (today + timedelta(days=60)).isoformat()
    offers, drive = [], []
    for key, title, title_es, icon in (("test-shipping", "Test offer: free shipping", "Oferta de prueba: envío gratis", ""),
                                       ("test-gifts", "Test offer: a gift", "Oferta de prueba: un regalo", "gift")):
        block = {"key": key, "title": title, "title_es": title_es, "starts": starts, "ends": ends,
                 **({"icon": icon} if icon else {})}
        for pub, store, store_es in (("gv", "the Grapevine store", "la tienda de Grapevine"),
                                     ("lv", "La Viña's store", "la tienda de La Viña")):
            name = f"test offer banner {pub} {key}"
            block[pub] = {"text": f"A test offer of {store}.", "text_es": f"Una oferta de prueba de {store_es}.",
                          "banner_match": "^" + name + "$", "banner_alt": f"Banner of {store}",
                          "banner_alt_es": f"Banner de {store_es}"}
            fid = f"test-banner-{pub}-{key}"
            drive.append({"id": f"drive:{fid}", "source": "drive", "kind": "photo", "title": name, "lang": "en",
                          "url": f"https://drive.google.com/file/d/{fid}/view", "date": today.isoformat(),
                          "first_seen": f"{today.isoformat()}T12:00:00Z", "category": "flyers", "status": "ok",
                          "tags": ["png"], "extra": {"file_id": fid, "name": name + ".png", "is_image": True,
                                                      "view_url": f"https://drive.google.com/file/d/{fid}/view"}})
        offers.append(block)
    return offers, drive


class OfferBannerGone(unittest.TestCase):
    """A banner that can't load leaves its card; a link's section below it still ends where the link puts it."""

    @classmethod
    def setUpClass(cls):
        cls.pages, cls.serving = {}, None
        built = {lang: (S["site"] / ("es" if lang == "es" else "") / "shop" / "index.html").read_text(encoding="utf-8")
                 for lang in ("en", "es")}
        # (round 55) the page takes an offer away when it ends (data-gv-expire, midnight Central), between two builds too:
        # a run that began on the evening of December 31, 2026, would have looked for banners that are gone by the time
        # it opens the Shop — an offer with less than three hours left counts as over
        soon = datetime.now(ZoneInfo("UTC")) + timedelta(hours=3)
        ending = any(datetime.fromisoformat(e.replace("Z", "+00:00")) <= soon for h in built.values()
                     for e in re.findall(r'<section id="offers[^"]*"[^>]*\bdata-gv-expire="([^"]+)"', h))
        if forced() or ending or any('class="shop-offer-art"' not in h for h in built.values()):
            # no store banner in the day's build (no offer with one is running): the Shop built from the real templates
            # with two offers of the test's own (own_offers), served in place of the built one while this class runs
            offers, drive = own_offers()
            files = build_pages(unittest.TestCase(), "shop", ["/shop/", "/es/shop/"], site={"store_offers": offers},
                                drive=drive)
            cls.serving = serving(files)
            cls.serving.__enter__()
            prefix = S["server"].prefix.rstrip("/")
            built = {"en": files[prefix + "/shop/"].read_text(encoding="utf-8"),
                     "es": files[prefix + "/es/shop/"].read_text(encoding="utf-8")}
        for lang, html in built.items():
            at = html.find('class="shop-offer-art"')
            if at < 0:
                raise AssertionError(f"the Shop ({lang}) shows no store banner, not even with the test's own offers")
            srcs = {H.unescape(u) for u in re.findall(r'class="shop-offer-art"[^>]*>\s*<img src="([^"]+)"', html)}
            # the sections a link opens below the banners: another offer (the gift offers) and the subscriptions
            below = [i for i in re.findall(r'<section id="([^"]+)"', html[at:]) if i.startswith("offers-") or i == "subscriptions"]
            if not below:
                raise AssertionError(f"the Shop ({lang}) has no section below its banners to link to")
            cls.pages[lang] = (srcs, below)

    @classmethod
    def tearDownClass(cls):
        if cls.serving is not None:
            cls.serving.__exit__(None, None, None)

    # the section (its id the argument) is where the link puts it: its top at the header's scroll-padding, ±2 px
    AT_PLACE = """(id) => Math.abs(document.getElementById(id).getBoundingClientRect().top
                                   - parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)) <= 2"""

    def arrive(self, size, lang: str, anchor: str, reader_scrolls: bool = False) -> dict:
        """/bulletin/ → /shop/#anchor with smooth scrolling (no reduced motion) and the banners held; they fail as
        soon as the page has started to move (or, with reader_scrolls, once the reader's wheel has scrolled the page
        up and it has come to rest)."""
        srcs, _ = self.pages[lang]
        w, h = size
        ctx = S["browser"].new_context(viewport={"width": w, "height": h}, reduced_motion="no-preference",
                                       service_workers="block", timezone_id="America/Chicago",
                                       locale="es-US" if lang == "es" else "en-US")
        held, errors = [], []
        ctx.route(lambda u: u in srcs, lambda r: held.append(r))
        try:
            from browser.test_site_in_browser import url
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.goto(url("bulletin/"), wait_until="load", timeout=60_000)
            path = ("es/" if lang == "es" else "") + "shop/"
            page.goto(url(path) + "#" + anchor, wait_until="domcontentloaded", timeout=60_000)
            page.wait_for_function("scrollY > 0", timeout=10_000)
            for _ in range(250):
                if len(held) >= len(srcs):
                    break
                page.wait_for_timeout(20)
            # (round 50) a link from another page lands at once (no smooth scroll down from the top) and only the first
            # banner loads straight away (the page's largest picture): a lazy banner far above the landing place — the
            # Spanish page on a phone, wrapped longer by the runner's fonts — is never asked for. It cannot fail and
            # move the page, so only the banners the browser asked for are failed and waited for; the first always is.
            self.assertGreaterEqual(len(held), 1, "the first banner was asked for")
            asked = [r.request.url for r in held]
            before = None
            if reader_scrolls:
                # The reader turns the wheel only once the link's smooth scroll has really ended where it puts the
                # section (the banners' room still held), and the banners fail only once that wheel has really
                # scrolled the page up. settle (300 ms without a move) alone was not enough: on a busy PC — the
                # module's first page, in a browser just started — the link's scroll can pause for longer than that
                # on its way (seen in November 2026: still at 3,756 px of 6,945 after 0.7 s), so the wheel turned
                # mid-way and the rest of the link's scroll took the page to the section anyway ("87.65 not greater
                # than 388", before = 6,945: the reader had not moved away).
                page.wait_for_function(self.AT_PLACE, arg=anchor, timeout=20_000)
                self.settle(page)
                # a listener of the test's own sees the reader's wheel (the same event shop.js's listener notes:
                # both capture it, so once this one has run, shop.js knows the reader moved)
                y0 = page.evaluate("""() => { window.__gvWheel = false;
                  addEventListener("wheel", () => { window.__gvWheel = true; },
                                   { passive: true, capture: true, once: true });
                  return scrollY; }""")
                page.mouse.move(w // 2, h // 2)
                page.mouse.wheel(0, -900)
                page.wait_for_function("(y0) => window.__gvWheel && scrollY <= Math.max(0, y0 - 300)", arg=y0,
                                       timeout=10_000)
                self.settle(page)
                before = page.evaluate("scrollY")
            for r in held:
                r.abort()
            page.wait_for_function("""(urls) => ![...document.querySelectorAll('.shop-offer-art img')]
                                     .some((i) => urls.includes(i.currentSrc || i.src))""", arg=asked, timeout=10_000)
            if not reader_scrolls:
                # the section should end where the link puts it: give the page up to 10 s to get there — settle alone
                # measured it on its way on a busy PC (November 2026: 614, −131 and 347 px from the top, at 88 px
                # five seconds later); one that never gets there is measured all the same, and the caller's
                # assertion says where it ended
                from playwright.sync_api import TimeoutError as Timeout
                try:
                    page.wait_for_function(self.AT_PLACE, arg=anchor, timeout=10_000)
                except Timeout:
                    pass
            self.settle(page)
            out = page.evaluate("""(id) => ({ top: document.getElementById(id).getBoundingClientRect().top, y: scrollY,
                                     pad: parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) })""", anchor)
            out["before"], out["errors"] = before, errors
            return out
        finally:
            ctx.close()

    @staticmethod
    def settle(page):
        """Until the page has stopped scrolling (300 ms without a move)."""
        page.evaluate("""() => new Promise((done) => { let y = scrollY, still = 0;
          const t = setInterval(() => { if (scrollY === y) { still += 50; if (still >= 300) { clearInterval(t); done(); } }
                                         else { y = scrollY; still = 0; } }, 50);
          setTimeout(() => { clearInterval(t); done(); }, 8000); })""")

    def test_the_section_ends_where_the_link_puts_it(self):
        for size in ((1280, 900), (390, 844)):
            for lang in ("en", "es"):
                for anchor in self.pages[lang][1]:
                    with self.subTest(size=size, lang=lang, anchor=anchor):
                        r = self.arrive(size, lang, anchor)
                        self.assertAlmostEqual(r["top"], r["pad"], delta=2,
                                               msg=f"#{anchor} ends {r['top']:.0f} px from the top, not under the header at {r['pad']:.0f}")
                        self.assertEqual(r["errors"], [])

    def test_a_reader_who_scrolled_stays(self):
        anchor = self.pages["en"][1][-1]
        r = self.arrive((390, 844), "en", anchor, reader_scrolls=True)
        # the banners above left (the page may keep what the reader sees still), but it never went back to the section
        self.assertLessEqual(r["y"], r["before"] + 1, r)
        self.assertGreater(r["top"], r["pad"] + 300, r)
        self.assertEqual(r["errors"], [])


if __name__ == "__main__":
    unittest.main()
