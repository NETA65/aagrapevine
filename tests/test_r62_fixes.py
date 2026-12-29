"""Round 62 · the whole-site review's fixes, checked without a browser (tests/browser/test_r62_fixes.py looks at the
pages):

  * Teasers      — a department page's first heading no longer runs into its text ("Hermandad espiritualHouston, Texas").
  * Captions     — the "broken character" sign (U+FFFD) never reaches a post's title or summary, the stored ones included.
  * FileLanguage — "Calendario …" and A.A.W.S.'s Spanish item numbers ("SP-52 …") are Spanish files.
  * PriceForms   — the official subscription forms and catalogs from before a price change carry `extra.old_prices_on`,
                   and /shop/'s note beside them shows from that change's moment for as long as one is listed.
  * WhatsNew     — a full What's New list never says "in the last 30 days" for fewer days than that.
  * YouTubeOnly  — a video its owner lets play on YouTube only carries `x`, and media.js then follows the link.
  * OwnAddress   — the address in the settings is the committee's own, grapevine.neta65.org, never the github.io one (the
                   owner, December 29, 2026); the pages and posters of a build: test_r43_seo.py Built.
  * Translations — round 62's fixes of data/translations/overrides.yml are what the site gives for those texts.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodejs import run_js  # noqa: E402
from sync import articles as A  # noqa: E402
from sync import build_data as B  # noqa: E402
from sync import drive as D  # noqa: E402
from sync import instagram as I  # noqa: E402
from sync import pdf_curate as P  # noqa: E402
from sync import translate as T  # noqa: E402
from sync.common import load_config  # noqa: E402
from sync.drive_listing import Entry  # noqa: E402

CHANGES = [{"key": "2027-01", "effective": "2027-01-01", "announced": "2026-10-01"}]


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class Teasers(unittest.TestCase):
    def test_a_heading_run_into_its_text_gets_its_stop_back(self):
        for raw, want in (("Hermandad espiritualHouston, Texas", "Hermandad espiritual. Houston, Texas"),
                          ("Drink specialA grasshopper walks into a bar.", "Drink special. A grasshopper walks into a bar."),
                          ("Some wing man!A drunk walks into a bar", "Some wing man! A drunk walks into a bar"),
                          ("¿Quién soy?Dallas, Texas", "¿Quién soy? Dallas, Texas"),
                          ("Sin miedo¿Qué hago ahora?", "Sin miedo. ¿Qué hago ahora?"),
                          ("Fake it till you make it", "Fake it till you make it"), ("", ""), (None, "")):
            self.assertEqual(A.unglue_heading(raw), want)
            self.assertEqual(A.unglue_heading(want), want, "a second run changes nothing")

    def test_a_name_with_a_capital_inside_stays_whole(self):
        for text in ("Letters from McKinney, Texas", "DeSoto, Texas", "Watch us on YouTube", "The iPhone app", "LaRue writes"):
            self.assertEqual(A.unglue_heading(text), text)

    def test_only_a_department_page_is_changed(self):
        rec = {"id": "lv:2027-01:x", "publication": "lv", "issue_key": "2027-01", "url": "https://www.aalavina.org/revista/x",
               "title": "Cartas del lector", "teaser": "Hermandad espiritualHouston, Texas"}
        story = A.build_item(dict(rec), "2026-12-15T06:00:00Z", {})
        letters = A.build_item({**rec, "department": True}, "2026-12-15T06:00:00Z", {})
        self.assertEqual(story["summary"], "Hermandad espiritualHouston, Texas")
        self.assertEqual((letters["summary"], letters["extra"]["teaser"]), ("Hermandad espiritual. Houston, Texas",) * 2)


class Captions(unittest.TestCase):
    RAW = "Stay updated with AA La Viña and the General Service Office.\n\ufffdwww.aagrapevine.org/important-updates"

    def test_the_broken_character_is_dropped(self):
        clean = I.clean_caption(self.RAW)
        self.assertNotIn("\ufffd", clean)
        self.assertEqual(I.summary_from_caption(clean),
                         "Stay updated with AA La Viña and the General Service Office. www.aagrapevine.org/important-updates")

    def test_a_stored_post_is_put_right(self):
        post = {"id": "ig:x", "lang": "en", "title": "Stay updated \ufffd", "summary": "Office. \ufffdwww.aagrapevine.org",
                "extra": {"caption_known": True, "account": "gv"}}
        I.rejudge_langs([post])
        self.assertEqual((post["title"], post["summary"]), ("Stay updated", "Office. www.aagrapevine.org"))


class FileLanguage(unittest.TestCase):
    def test_a_spanish_calendar(self):
        self.assertEqual(D.lang_prior(["notes"], "Calendario 2028_merged.pdf"), "es")
        self.assertEqual(D.lang_prior(["notes"], "Calendar 2028.pdf"), "en")

    def test_a_spanish_pamphlets_number(self):
        for name in ("SP-52_AA_Grapevine_Meeting_in_Print_ONLINE.pdf", "sp-52.pdf".upper(), "SP 52 folleto.pdf"):
            self.assertTrue(D._SPANISH_ITEM_RE.match(name), name)
        for name in ("P-52 AA Grapevine.pdf", "SPRING-52.pdf", "SP-5200.pdf", "Notes SP-52.pdf"):
            self.assertFalse(D._SPANISH_ITEM_RE.match(name), name)

    def test_the_documents_themselves(self):
        """Both files as the Drive listing gives them: Spanish on the Documents page, whatever their names say."""
        for name, want in (("SP-52_AA_Grapevine_Meeting_in_Print_ONLINE.pdf", "es"), ("Calendario 2028_merged.pdf", "es"),
                           ("P-52_AA_Grapevine_Meeting_in_Print_ONLINE.pdf", "en"), ("Calendar 2028_merged.pdf", "en")):
            entry = Entry(id="x", name=name, mime="application/pdf", modified="2026-12-20")
            item = D.build_item(D.Found(entry, D.Panel(77, "Panel 77 (2027–2028)", "p77", "x"), ["notes"], ["root", "p77", "n"]), {})
            self.assertEqual(item["extra"].get("doc_lang") or item["lang"], want, name)
            if "Meeting" in name:                                              # (the title is English: translated as before)
                self.assertEqual(item["lang"], "en", name)


class PriceForms(unittest.TestCase):
    def docs(self):
        rows = [("a", "Multiple Subscription Form", "2024-05-24"), ("b", "Quiero suscribirme a La Viña", "2026-08-21"),
                ("c", "Regala una suscripción", "2026-08-21"), ("d", "Catalog 2026", "2026-02-02"),
                ("e", "Catalog 2027", "2026-09-02"), ("f", "Single Subscription Form", "2026-12-02"),
                ("g", "Back Issue 30 Packs Form", "2026-08-21"), ("h", "GV Annual Subscription Prices", "2024-05-02")]
        return [{"id": i, "title": t, "date": d, "extra": {}} for i, t, d in rows]

    def test_which_documents_are_marked(self):
        items = self.docs()
        items[5]["extra"]["old_prices_on"] = "2025-01-01"                       # a mark from an older run: cleared
        self.assertEqual(P.mark_old_prices(items, CHANGES, "2026-12-29"), 1, "price sheets alone are counted")
        self.assertEqual({i["id"] for i in items if i["extra"].get("old_prices_on") == "2027-01-01"}, {"a", "b", "c", "d"},
                         "not the 2027 catalog, a form made after the announcement, nor one without subscription prices")
        self.assertEqual([i["id"] for i in items if i["extra"].get("old_prices")], ["h"])
        # a later change announced: a form of before the first one stays old from the first one's day (the price sheet's
        # mark names the newest change), a form of between the two is old from the second one's
        more = [{"key": "2028-01", "effective": "2028-01-01", "announced": "2027-10-01"}, *CHANGES]
        P.mark_old_prices(items, more, "2027-10-02")
        self.assertEqual({i["id"]: i["extra"].get("old_prices_on") or i["extra"].get("old_prices") for i in items if i["extra"]},
                         {"a": "2027-01-01", "b": "2027-01-01", "c": "2027-01-01", "d": "2027-01-01", "e": "2028-01-01",
                          "f": "2028-01-01", "h": "2028-01-01"})
        P.mark_old_prices(items, CHANGES, "2026-09-01")
        self.assertFalse(any(i["extra"] for i in items), "nothing before the announcement")

    def test_when_the_note_shows(self):
        got = run_js(self, """
const { shopOldForms } = await import("./eleventy/filters/shop.js");
const shop = { price_changes: [{ key: "2027-01", effective: "2027-01-01", announced: "2026-10-01",
  at: { announced: "2026-10-01T05:00:00Z", effective: "2027-01-01T06:00:00Z", notice_end: "2027-02-01T06:00:00Z" } }] };
const old = [{ extra: {} }, { extra: { old_prices_on: "2027-01-01" } }];
const at = (iso, items = old, lang = "en") => shopOldForms(items, shop, lang, new Date(iso));
out({ before: at("2026-12-29T15:00:00Z"), on: at("2027-01-01T06:00:00Z", old, "es"), late: at("2027-06-01T12:00:00Z"),
  two: ["2026-12-01T12:00:00Z", "2027-11-01T12:00:00Z", "2028-01-02T12:00:00Z"].map((iso) => {
    const more = { key: "2028-01", effective: "2028-01-01", announced: "2027-10-01", at: { effective: "2028-01-01T06:00:00Z" } };
    const n = shopOldForms([...old, { extra: { old_prices_on: "2028-01-01" } }], { price_changes: [...shop.price_changes, more] }, "en", new Date(iso));
    return [n.date, n.win.hidden]; }),
  fresh: at("2027-01-02T12:00:00Z", [{ extra: {} }]), none: shopOldForms(old, {}, "en"), empty: shopOldForms(null, null, "en") });
""")
        self.assertEqual(got["before"], {"win": {"from": "2027-01-01T06:00:00Z", "until": "", "hidden": True}, "date": "January 1, 2027"})
        self.assertEqual(got["on"], {"win": {"from": "", "until": "", "hidden": False}, "date": "1 de enero de 2027"})
        self.assertFalse(got["late"]["win"]["hidden"], "still there after the notice of the new prices: the forms are")
        self.assertEqual(got["two"], [["January 1, 2027", True], ["January 1, 2027", False], ["January 1, 2028", False]],
                         "a later change announced: the note stays with the one in effect until the next one is")
        self.assertEqual((got["fresh"], got["none"], got["empty"]), (None, None, None))

    def test_each_form_says_it_itself(self):
        """The magazines replace their forms and catalogs one at a time: the mark is on the old one alone, and the note
        speaks of the marked ones."""
        page = read("src", "pages", "shop.njk")
        self.assertIn('{%- set old = [p] | shopOldForms(db.shop or {}, lang) -%}', page)
        for macro in ("pdfCover(p, lang, aspect", "pdfRow(p, lang)", "pdfCoverRow(p, lang)"):
            body = page[page.index("{% macro " + macro):]
            self.assertIn("{{ oldPricesMark(p, lang", body[:body.index("{% endmacro %}")], macro)
        words = json.loads(read("src", "_i18n", "shop.json"))
        for key in ("shop.old_forms", "shop.old_catalogs"):
            for lang in ("en", "es"):
                self.assertIn("{mark}", words[key][lang])
                self.assertIn("{date}", words[key][lang])

    def test_the_settings_stay_while_an_old_form_is_listed(self):
        """The reminder to delete the price_changes block waits for the last old form: the marks need the block."""
        ctx = SimpleNamespace(cfg={"price_changes": [{**CHANGES[0], "notice_until": "2027-01-31", "yearly": {"gv": {"print": 39.0}}}]})
        with tempfile.TemporaryDirectory() as d:
            site = Path(d) / "data" / "site"
            site.mkdir(parents=True)
            due = lambda: [r["id"] for r in B._price_change_reminders(ctx, Path(d), date(2027, 3, 1))]
            self.assertEqual(due(), ["price-change:2027-01"], "no list of documents yet")
            for extra, want in (({"old_prices_on": "2027-01-01"}, []), ({"old_prices_on": "2026-01-01"}, ["price-change:2027-01"]),
                                ({}, ["price-change:2027-01"])):
                (site / "pdfs.json").write_text(json.dumps({"items": [{"id": "a", "extra": extra}]}), encoding="utf-8")
                self.assertEqual(due(), want, extra)


class WhatsNew(unittest.TestCase):
    def test_the_list_s_first_day(self):
        got = run_js(self, """
const { WN_MAX, whatsNewStart } = await import("./eleventy/filters/community.js");
const list = (n) => Array.from({ length: n }, (_, i) => ({ id: "x" + i, wn_date: i === 7 ? "2026-12-12T02:30:00Z" : "2026-12-20T18:00:00Z" }));
out({ max: WN_MAX, full: whatsNewStart(list(WN_MAX), "2026-11-29"), same: whatsNewStart(list(WN_MAX), "2026-12-11"),
  room: whatsNewStart(list(WN_MAX - 1), "2026-11-29"), none: whatsNewStart(null, "2026-11-29") });
""")
        self.assertEqual(got, {"max": B.WHATSNEW_MAX, "full": "2026-12-11", "same": "", "room": "", "none": ""})

    def test_every_count_of_it_has_the_words_for_a_full_list(self):
        self.assertIn("community.wn.stat_since", read("src", "pages", "whats-new.njk"))
        self.assertIn("search.browse_wn_since", read("src", "pages", "search.njk"))
        self.assertIn("community.digest.since_more", read("src", "pages", "digest.njk"))


class YouTubeOnly(unittest.TestCase):
    def test_the_flag_and_what_the_player_does_with_it(self):
        got = run_js(self, """
const video = (id, extra) => ({ id: "yt:" + id, kind: "video", title: id, lang: "en", date: "2026-01-02T12:00:00Z", extra: { video_id: id, ...extra } });
const db = { videos: { items: [video("aaaaaaaaaaa", {}), video("bbbbbbbbbbb", { no_embed: true })] } };
out(JSON.parse(filters.mediaIndexJson(db, "videos", "en", [])).items.map((v) => [v.id, v.x || 0]));
""")
        self.assertEqual(sorted(got), [["aaaaaaaaaaa", 0], ["bbbbbbbbbbb", 1]])
        js = read("src", "assets", "js", "media.js")
        self.assertLess(js.index("|| v.x ||"), js.index("ev.preventDefault();\n          this.opener"), "the link is followed, no player opens")

    def test_the_page_s_own_players_take_another(self):
        """Watch's newest video and Home's play in the page itself: never one that plays on YouTube only."""
        got = run_js(self, """
const now = Date.now(), day = (n) => new Date(now - n * 864e5).toISOString();
const video = (id, n, extra) => ({ id: "yt:" + id, kind: "video", status: "ok", title: id, lang: "en", date: day(n), extra: { video_id: id, ...extra } });
const vids = [video("bbbbbbbbbbb", 1, { no_embed: true }), video("aaaaaaaaaaa", 2, {})];
out([filters.mediaFeaturedVideo(vids).id, filters.mediaFeaturedVideo(vids.slice(0, 1)).id, ...filters.homeVideos(vids, 1).map((v) => v.id)]);
""")
        self.assertEqual(got, ["yt:aaaaaaaaaaa", "yt:bbbbbbbbbbb", "yt:aaaaaaaaaaa"])
        self.assertIn("!(it.extra && it.extra.no_embed)", read("eleventy", "filters", "booth.js"))

    def test_the_setting_names_videos(self):
        import yaml
        ids = yaml.safe_load(read("config", "site.yml"))["sources"]["youtube"]["no_embed"]
        self.assertTrue(ids and all(re.fullmatch(r"[\w-]{11}", i) for i in ids), ids)


class OwnAddress(unittest.TestCase):
    def test_the_setting(self):
        self.assertEqual(load_config()["site"]["url"], "https://grapevine.neta65.org")


class Translations(unittest.TestCase):
    def test_the_fixes_win(self):
        ov = T.Overrides.load(ROOT / "data" / "translations" / "overrides.yml")
        for text, lang, want in (("Soltando", "en", "Letting Go"), ("Fake it till you make it", "es", "Fíngelo hasta que lo logres"),
                                 ("Young & Sober", "es", "Jóvenes y sobrios"), ("Waking Up Free", "es", "Despertar libre"),
                                 ("Una reparación de Noveno Paso que cambió mi vida", "en", "A Ninth Step Amends That Changed My Life")):
            self.assertEqual(ov.get(text, lang), want)
        self.assertIn("nuestras reuniones impresas", ov.get("SP-52 AA Grapevine Meeting in Print ONLINE", "es"))

    def test_the_theme_questions_are_in_hand_written_spanish(self):
        """Grapevine's questions for six of its 2027 themes (their first words): read by hand, none left to the machine."""
        import yaml
        whole = yaml.safe_load(read("data", "translations", "overrides.yml"))
        for start in ("Have thoughtful ideas about meetings", "What are some challenges you have getting older", "Did you come into AA at an early age",
                      "Did you ever serve in the military sober", "Do you live far from AA meetings", "December is a great time of year"):
            self.assertTrue([k for k, v in whole.items() if k.startswith(start) and v.get("es")], start)

    def test_both_apostrophes_of_a_column(self):
        ov = T.Overrides.load(ROOT / "data" / "translations" / "overrides.yml")
        self.assertEqual({ov.get(t, "es") for t in ("What’s on Your Mind?", "What's On Your Mind?")}, {"¿En qué estás pensando?"})

    def test_writers_places_are_names(self):
        import yaml
        keep = yaml.safe_load(read("data", "translations", "glossary.yml"))["keep"]
        self.assertTrue({"Hermosillo", "Fresno", "Del Valle, TX"} <= set(keep))


if __name__ == "__main__":
    unittest.main()
