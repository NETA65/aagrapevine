"""Grapevine meetings (scripts/sync/meetings.py → build_site → data/site/meetings.json).

Fixtures in tests/fixtures/meetings/ are trimmed copies of the offices' public meeting lists (September
2026): a few Grapevine ("GR") meetings and a few others per office. Every personal field (e-mail, phone,
Zoom link, contact name, notes, payment link…) holds a FAKE value there, so the tests can prove none of
them is copied. Two synthetic Grapevine meetings (Houston, TX and Ardmore, OK) test the Area rule. No
real key is used anywhere: the key tests use a made-up one. sgcaptcha_202.html and cloudflare_challenge.html
are bot-check pages in the shape SiteGround and Cloudflare send them (made up).
Run:  python -m unittest tests.test_meetings -v   (CI: python -m unittest discover -s tests)
"""
from __future__ import annotations

import base64
import json
import logging
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import meetings as M  # noqa: E402
from scripts.sync.common import load_config  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
from nodejs import run_js  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "meetings"
DALLAS_FEED = "https://www.aadallas.org/wp-admin/admin-ajax.php?action=meetings"
FW_FEED = "https://www.fortworthaa.org/wp-admin/admin-ajax.php?action=meetings"
D71_FEED = "https://district71.org/wp-admin/admin-ajax.php?action=meetings"
FAKE_KEY = "synthetic0123456789abcdef"          # made up — not a real key
FAKE_KEY_FW = "anotherfake9876543210"
KEY_PAGE = "https://raw.githubusercontent.com/NETA65/RowlettAA/main/meetings.html"
PERSONAL_VALUES = ("someone@example.org", "office@example.org", "feedback@example.org", "pat@example.org",
                   "(555) 010", "+1555", "zoom.us", "Passcode: FAKE", "Pat X.", "PO Box 0", "@fake", "$fake",
                   "Call (555)", "Park in back", "wp-admin/post.php")


def fx(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def js_const(name: str, url: str) -> str:
    """A RowlettAA-style constant: base64 of the reversed address, split into quoted parts."""
    b = base64.b64encode(url[::-1].encode()).decode()
    parts = [b[i:i + 20] for i in range(0, len(b), 20)]
    return ("const " + name + " = (function(){var _r='" + "'+'".join(parts)
            + "';return atob(_r).split('').reverse().join('')})();")


# A fake key page: the Fort Worth constant comes FIRST, so a sloppy match of "FEED_URL" would take it.
KEY_PAGE_HTML = "\n".join([
    "<script>", js_const("FEED_URL_FW", f"{FW_FEED}&key={FAKE_KEY_FW}"),
    js_const("FEED_URL", f"{DALLAS_FEED}&key={FAKE_KEY}"),
    js_const("FEED_URL_OTHER", f"https://evil.example.com/wp-admin/admin-ajax.php?action=meetings&key={FAKE_KEY}"),
    "</script>"])


def feeds_cfg(**over) -> dict:
    feeds = [
        {"id": "aadallas", "name": "Dallas Intergroup", "site": "https://www.aadallas.org", "feed": DALLAS_FEED,
         "key_env": "TSML_KEY_AADALLAS", "key_const": "FEED_URL", "lang": "en", "in_area": True,
         "region_label": {"en": "Dallas area", "es": "Zona de Dallas"}},
        {"id": "fortworthaa", "name": "Fort Worth AA Central Office", "site": "https://fortworthaa.org", "feed": FW_FEED,
         "key_env": "TSML_KEY_FORTWORTHAA", "key_const": "FEED_URL_FW", "lang": "en", "in_area": True,
         "region_label": {"en": "Fort Worth area", "es": "Zona de Fort Worth"}},
        {"id": "tyleraa", "name": "AA Central Service Office, Tyler", "site": "https://www.tyler-aa.org",
         "page": "https://www.tyler-aa.org/meetings/", "methods": ["page"], "in_area": True,
         "region_label": {"en": "East Texas (Tyler)", "es": "Este de Texas (Tyler)"}},
        {"id": "district71", "name": "District 71 AA", "site": "https://district71.org", "feed": D71_FEED,
         "in_area": True, "region_label": {"en": "Abilene", "es": "Abilene"}},
    ]
    cfg = {"spotlight": load_config().get("spotlight"),
           "meetings": {"type": "GR", "area_label": {"en": "Our Area (NETA 65)", "es": "Nuestra Área (NETA 65)"},
                        "key_source": {"url": KEY_PAGE}, "feeds": feeds}}
    cfg["meetings"].update(over)
    return cfg


class FakeWeb:
    """fetch(url, params) for collect(): answers from the fixtures; records every request."""

    def __init__(self, fail=(), keys=None):
        self.fail = set(fail)
        self.keys = keys or {DALLAS_FEED: FAKE_KEY, FW_FEED: FAKE_KEY_FW}
        self.calls: list[tuple[str, dict]] = []
        self.pages = {
            DALLAS_FEED: "aadallas_feed.json", FW_FEED: "fortworthaa_feed.json", D71_FEED: "district71_feed.json",
            "https://www.tyler-aa.org/meetings/": "tyleraa_page.html",
            "https://fortworthaa.org/meetings/": "fortworthaa_page.html",
            "https://fortworthaa.org/wp-content/tsml-cache-0123456789.json?1790026838": "fortworthaa_feed.json",
        }

    def __call__(self, url, params):
        self.calls.append((url, dict(params or {})))
        if url in self.fail:
            raise M.FeedError(f"{M._bare_host(url)} answered HTTP 503")
        if url == KEY_PAGE:
            return KEY_PAGE_HTML, url
        if url in self.keys and (params or {}).get("key") != self.keys[url]:
            raise M.FeedError(f"{M._bare_host(url)} refused the request (HTTP 401)")
        if url not in self.pages:
            raise M.FeedError(f"{M._bare_host(url)} did not answer")
        return fx(self.pages[url]), url


# =========================================================================== keys
class Keys(unittest.TestCase):
    def test_obfuscation_round_trip_like_rowlett(self):
        url = f"{DALLAS_FEED}&key={FAKE_KEY}"
        obf = M.obfuscate(url)
        self.assertNotIn(FAKE_KEY, obf)
        self.assertEqual(base64.b64decode(obf).decode()[::-1], url)       # exactly RowlettAA's scheme
        self.assertEqual(M.deobfuscate(obf), url)
        self.assertIsNone(M.deobfuscate("not base64!"))

    def test_js_constant_is_matched_by_its_exact_name(self):
        self.assertEqual(M.js_const_url(KEY_PAGE_HTML, "FEED_URL"), f"{DALLAS_FEED}&key={FAKE_KEY}")
        self.assertEqual(M.js_const_url(KEY_PAGE_HTML, "FEED_URL_FW"), f"{FW_FEED}&key={FAKE_KEY_FW}")
        self.assertIsNone(M.js_const_url(KEY_PAGE_HTML, "FEED_URL_ES"))

    def test_a_key_is_only_used_for_its_own_site(self):
        self.assertEqual(M.key_in(f"{DALLAS_FEED}&key={FAKE_KEY}", DALLAS_FEED), FAKE_KEY)
        self.assertEqual(M.key_in(f"https://aadallas.org/x?key={FAKE_KEY}", DALLAS_FEED), FAKE_KEY)   # www. or not
        evil = M.js_const_url(KEY_PAGE_HTML, "FEED_URL_OTHER")
        self.assertIsNone(M.key_in(evil, DALLAS_FEED))
        self.assertIsNone(M.key_in(f"{DALLAS_FEED}&key=x", DALLAS_FEED))      # too short to be a key

    def test_order_secret_then_config_then_key_page(self):
        feed = M.settings(feeds_cfg())["feeds"][0]
        pages = []

        def page():
            pages.append(1)
            return KEY_PAGE_HTML
        self.assertEqual(M.resolve_key(feed, {"TSML_KEY_AADALLAS": "fromsecret12345"}, page), ("fromsecret12345", "secret"))
        self.assertEqual(M.resolve_key(feed, {"TSML_KEY_AADALLAS": f"{DALLAS_FEED}&key=pastedwhole123"}, page),
                         ("pastedwhole123", "secret"))
        self.assertEqual(pages, [], "the key page is not read while a secret works")
        with_obf = dict(feed, feed_obf=M.obfuscate(f"{DALLAS_FEED}&key=fromconfig12345"))
        self.assertEqual(M.resolve_key(with_obf, {}, page), ("fromconfig12345", "config"))
        self.assertEqual(pages, [])
        self.assertEqual(M.resolve_key(feed, {}, page), (FAKE_KEY, "key_source"))
        self.assertEqual(M.resolve_key(feed, {}, lambda: None), (None, None))

    def test_config_keys_are_stored_obfuscated_for_their_own_sites(self):
        """config/site.yml: the two keyed offices carry feed_obf, and it decodes to their own list."""
        st = M.settings()
        keyed = {f["id"]: f for f in st["feeds"] if f["feed_obf"]}
        self.assertEqual(set(keyed), {"aadallas", "fortworthaa"})
        text = (ROOT / "config" / "site.yml").read_text(encoding="utf-8")
        for f in keyed.values():
            key = M.key_in(M.deobfuscate(f["feed_obf"]), f["feed"])
            self.assertTrue(key, f["id"])
            self.assertNotIn(key, text, "the key must not appear in plain text")


class Redaction(unittest.TestCase):
    # Each test starts with no known keys (a sync test before it may have resolved some: M._SECRETS lasts the
    # run), so the address pattern alone is judged, in any order (unittest's or pytest's), and the set is put back
    def setUp(self):
        self._saved = set(M._SECRETS)
        M._SECRETS.clear()

    def tearDown(self):
        M._SECRETS.clear()
        M._SECRETS.update(self._saved)

    def test_redact_addresses_and_known_keys(self):
        self.assertEqual(M.redact(f"GET {DALLAS_FEED}&key={FAKE_KEY} failed"),
                         f"GET {DALLAS_FEED}&key=[redacted] failed")
        self.assertEqual(M.redact(f"url=x%26key%3D{FAKE_KEY}"), "url=x%26key%3D[redacted]")
        M._SECRETS.add(FAKE_KEY_FW)
        self.assertEqual(M.redact(f"odd message {FAKE_KEY_FW}"), "odd message [redacted]")

    def test_every_form_of_the_key_parameter(self):
        """After "&" or "?", plain or percent-encoded (either case), at the very start, in a log line — never a
        longer word that ends in "key"."""
        k = FAKE_KEY
        for raw, clean in (
                (f"{DALLAS_FEED}&key={k}", f"{DALLAS_FEED}&key=[redacted]"),
                (f"https://x.example/feed?key={k}&action=meetings", "https://x.example/feed?key=[redacted]&action=meetings"),
                (f"https://x.example/feed?KEY={k}#top", "https://x.example/feed?KEY=[redacted]#top"),
                (f"url=x%26key%3D{k}", "url=x%26key%3D[redacted]"),
                (f"url=x%3Fkey%3D{k}", "url=x%3Fkey%3D[redacted]"),
                (f"url=x%3fkey%3d{k}", "url=x%3fkey%3d[redacted]"),
                (f"key={k}", "key=[redacted]"),
                (f"key%3D{k} was sent", "key%3D[redacted] was sent"),
                (f"retried with key={k}", "retried with key=[redacted]"),
                (f"('{DALLAS_FEED}&key={k}')", f"('{DALLAS_FEED}&key=[redacted]')"),
                # its value ends where the next parameter starts, encoded too
                (f"url=x%3Fkey%3D{k}%26a%3D1", "url=x%3Fkey%3D[redacted]%26a%3D1"),
                (f"url=x%26key%3D{k}%26action%3Dmeetings", "url=x%26key%3D[redacted]%26action%3Dmeetings"),
                # encoded twice (an address inside an encoded address)
                (f"next=x%2526key%253D{k}%2526a%253D1", "next=x%2526key%253D[redacted]%2526a%253D1"),
                (f"next=x%253Fkey%253D{k}", "next=x%253Fkey%253D[redacted]"),
                # JSON-escaped ("&" as &, "=" too)
                ('{"url": "' + DALLAS_FEED + '\\u0026key=' + k + '\\u0026a=1"}',
                 '{"url": "' + DALLAS_FEED + '\\u0026key=[redacted]\\u0026a=1"}'),
                ('{"url": "x?a=1\\u0026key\\u003d' + k + '"}', '{"url": "x?a=1\\u0026key\\u003d[redacted]"}')):
            with self.subTest(raw=raw):
                self.assertEqual(M.redact(raw), clean)
                self.assertNotIn(k, M.redact(raw))
        for kept in ("monkey=banana", "turkey%3Dgravy", "api_key=public-id", "?donkey=1&hockey%3D2", "a key is fine",
                     "x%2526monkey%253D1", "turkey\\u003dgravy"):
            with self.subTest(kept=kept):
                self.assertEqual(M.redact(kept), kept)

    def test_log_records_are_scrubbed(self):
        seen = []

        class Keep(logging.Handler):
            def emit(self, record):
                seen.append(self.format(record))
        lg = M.get_logger("http")                    # PoliteSession's logger carries the filter too
        h = Keep()
        saved, lg.handlers = lg.handlers, [h]         # (quiet: only our handler sees the test lines)
        try:
            lg.warning("%s %s failed: %s", "GET", "x", f"Max retries exceeded with url: /a?action=meetings&key={FAKE_KEY}")
            try:
                raise RuntimeError(f"boom {DALLAS_FEED}&key={FAKE_KEY}")
            except RuntimeError:
                lg.exception("crash")
        finally:
            lg.handlers = saved
        self.assertTrue(seen)
        self.assertFalse(any(FAKE_KEY in s for s in seen), seen)


# =========================================================================== parsing
class Parsing(unittest.TestCase):
    def test_clock(self):
        self.assertEqual([M.clock24(x) for x in ("18:00", "18:00:00", "6:00 pm", "12:15 pm", "Noon", "12:00 am",
                                                 "Midnight", "7 pm", "", "soon")],
                         ["18:00", "18:00", "18:00", "12:15", "12:00", "00:00", "00:00", "19:00", None, None])

    def test_address(self):
        a = M.split_address("1144 N Plano Rd, Richardson, TX 75081, USA")
        self.assertEqual((a["address"], a["street"], a["city"], a["state"], a["zip"]),
                         ("1144 N Plano Rd, Richardson, TX 75081", "1144 N Plano Rd", "Richardson", "TX", "75081"))
        self.assertEqual(M.split_address("Dallas, TX, USA")["city"], "Dallas")

    def test_classic_page(self):
        meetings, cache = M.parse_page(fx("tyleraa_page.html"), "https://www.tyler-aa.org/meetings/")
        self.assertIsNone(cache)
        self.assertEqual(len(meetings), 3)
        by = {(m["day"], m["time"]): m for m in meetings}
        m = by[(0, "17:30")]                   # "5:30 pm" in the list; 24 h from the table
        self.assertEqual((m["name"], m["region"], m["attendance_option"]), ("Any Lengths Group", "Texarkana", "in_person"))
        self.assertEqual(m["formatted_address"], "2013 S Ann St, Texarkana, TX 75501, USA")
        self.assertEqual(m["url"], "https://www.tyler-aa.org/meetings/any-lengths-group-7/")   # our filters dropped
        self.assertEqual(by[(3, "12:00")]["types"], ["C", "GR", "X"])

    def test_tsml_ui_page_names_its_cache_file(self):
        meetings, cache = M.parse_page(fx("fortworthaa_page.html"), "https://fortworthaa.org/meetings/?type=grapevine")
        self.assertIsNone(meetings)
        self.assertEqual(cache, "https://fortworthaa.org/wp-content/tsml-cache-0123456789.json?1790026838")

    def test_not_a_list(self):
        with self.assertRaises(M.FeedError):
            M.parse_feed("<html>error</html>")
        with self.assertRaises(M.FeedError):
            M.parse_page("<html><body>Nothing here</body></html>", "https://x.org/meetings/")

    def test_a_table_without_location_data_is_an_error(self):
        page = fx("tyleraa_page.html").replace("var locations", "var places")
        with self.assertRaises(M.FeedError):
            M.parse_page(page, "https://www.tyler-aa.org/meetings/")
        empty = '<table><tbody id="meetings_tbody"></tbody></table>'
        self.assertEqual(M.parse_page(empty, "https://x.org/meetings/"), ([], None), "no meeting of this type today")

    def test_meeting_page_keeps_its_own_query(self):
        self.assertEqual(M._no_query("https://district71.org/?tsml_meeting=sunshine-4"),
                         "https://district71.org/?tsml_meeting=sunshine-4")
        self.assertEqual(M._no_query("https://x.org/meetings/a/?tsml-day=any&tsml-type=GR"), "https://x.org/meetings/a/")


# =========================================================================== one meeting
class Records(unittest.TestCase):
    def setUp(self):
        self.st = M.settings(feeds_cfg())
        self.feed = {f["id"]: f for f in self.st["feeds"]}

    def rec(self, fid, name):
        rows = json.loads(fx(f"{fid}_feed.json"))
        return M.to_record(next(m for m in rows if m["name"] == name), self.feed[fid], "GR")

    def test_only_public_fields_are_kept(self):
        rec, why = self.rec("aadallas", "Richardson Group")
        self.assertEqual(why, "")
        text = json.dumps(rec)
        for v in PERSONAL_VALUES:
            self.assertNotIn(v, text)
        self.assertEqual(rec["url"], "https://www.aadallas.org/meetings/richardson-group-15/")
        self.assertEqual((rec["day"], rec["time"], rec["city"], rec["county"], rec["in_area"]),
                         (3, "20:00", "Richardson", "Dallas", True))
        self.assertEqual(rec["location"], "Suite 246 (Bus Route Access)")   # the street again is dropped, the suite stays

    def test_location_that_repeats_the_address_or_the_name_is_dropped(self):
        self.assertIsNone(self.rec("aadallas", "Big Book (Rockwall) Group")[0]["location"])
        self.assertIsNone(self.rec("fortworthaa", "Mid-Cities")[0]["location"])

    def test_location_that_starts_with_the_street_keeps_only_the_detail(self):
        loc = M._location_name
        rich = {"address": "1144 N Plano Rd, Richardson, TX 75081", "street": "1144 N Plano Rd", "city": "Richardson"}
        self.assertEqual(loc("1144 N Plano Road, Suite 246 (Bus Route Access)", "Richardson Group", rich),
                         "Suite 246 (Bus Route Access)")
        self.assertEqual(loc("1144 N Plano Road, Suite 246, Richardson, TX", "Richardson Group", rich), "Suite 246")
        gp = {"address": "921 W Pioneer Pkwy, Grand Prairie, TX 75052", "street": "921 W Pioneer Pkwy",
              "city": "Grand Prairie"}
        self.assertEqual(loc("921 W Pioneer Pkwy, Suite O", "Grand Prairie Group", gp), "Suite O")
        wat = {"address": "6101 Watauga Rd e, Watauga, TX 76148", "street": "6101 Watauga Rd e", "city": "Watauga"}
        self.assertEqual(loc("6101 Watauga Rd (Strip Center)", "Serenity", wat), "Strip Center")
        self.assertIsNone(loc("6101 Watauga Road", "Serenity", wat), "nothing left but the street")
        self.assertEqual(loc("Serenity Club", "Any Lengths Group", wat), "Serenity Club")
        self.assertEqual(loc("12 Steps Hall", "X", wat), "12 Steps Hall", "another number: a name, kept")

    def test_phone_or_email_in_a_place_or_a_name_is_not_copied(self):
        parts = {"address": "1 Main St, Tyler, TX 75702", "street": "1 Main St", "city": "Tyler"}
        self.assertIsNone(M._location_name("Private home – call Bob (555) 010-0004", "G", parts))
        self.assertIsNone(M._location_name("Ask pat@example.org for the gate code", "G", parts))
        self.assertIsNone(M._location_name("Home group 903-555-0100", "G", parts))
        self.assertEqual(M._clean_name("Tuesday Grapevine – call (555) 010-0004"), "Tuesday Grapevine")
        self.assertEqual(M._clean_name("Sunday GV pat@example.org"), "Sunday GV")
        self.assertEqual(M._clean_name("Big Book Group 12 & 12"), "Big Book Group 12 & 12")
        rows = json.loads(fx("aadallas_feed.json"))
        m = dict(next(r for r in rows if r["name"] == "Richardson Group"), location="Call (555) 010-0004",
                 name="Richardson Group (555) 010-0004")
        rec, _ = M.to_record(m, self.feed["aadallas"], "GR")
        self.assertEqual(rec["name"], "Richardson Group")
        self.assertIsNone(rec["location"])
        self.assertNotIn("555", json.dumps(rec))

    def test_non_grapevine_and_inactive_meetings_are_left_out(self):
        self.assertEqual(self.rec("aadallas", "ODAAT Group"), (None, "type"))
        rows = json.loads(fx("aadallas_feed.json"))
        gone = dict(rows[0], attendance_option="inactive")
        self.assertEqual(M.to_record(gone, self.feed["aadallas"], "GR"), (None, "inactive"))

    def test_bogus_end_time_is_dropped(self):
        self.assertIsNone(self.rec("fortworthaa", "Grand Prairie")[0]["end_time"])      # "00:00"
        self.assertEqual(self.rec("fortworthaa", "Mid-Cities")[0]["end_time"], "19:00")

    def test_area_rule(self):
        gran = self.rec("fortworthaa", "Granbury Serenity")[0]          # Brazos Bend: found by its region
        self.assertEqual((gran["city"], gran["county"], gran["in_area"]), ("Brazos Bend", "Hood", True))
        hou = self.rec("fortworthaa", "Houston Test Group")[0]
        self.assertEqual((hou["county"], hou["in_area"]), ("Harris", False))
        ok = self.rec("fortworthaa", "Oklahoma Test Group")[0]
        self.assertEqual((ok["state"], ok["county"], ok["in_area"]), ("OK", None, False))
        abi = self.rec("district71", "Sunshine")[0]
        self.assertEqual((abi["county"], abi["in_area"], abi["attendance"]), ("Taylor", True, "hybrid"))
        self.assertEqual(abi["url"], "https://district71.org/?tsml_meeting=sunshine-4")
        unknown = M.area_of("Nowhereville", "TX", dict(self.feed["aadallas"], in_area=True))
        self.assertTrue(unknown[0])
        self.assertFalse(M.area_of("Nowhereville", "TX", dict(self.feed["aadallas"], in_area=False))[0])

    def test_office_types(self):
        feed = dict(self.feed["aadallas"], add_types=["S"], region_types={"richardson": ["W"]})
        rows = json.loads(fx("aadallas_feed.json"))
        rec, _ = M.to_record(next(m for m in rows if m["name"] == "Richardson Group"), feed, "GR")
        self.assertIn("S", rec["types"])
        self.assertIn("W", rec["types"])
        self.assertEqual(rec["lang"], "es")


# =========================================================================== one run
class Collect(unittest.TestCase):
    def test_all_offices_with_keys_from_the_key_page(self):
        web = FakeWeb()
        res = M.collect(web, {}, feeds_cfg(), env={})
        self.assertTrue(res["ok"])
        self.assertEqual([u for u, _ in web.calls].count(KEY_PAGE), 1, "the key page is read once")
        self.assertIn((DALLAS_FEED, {"key": FAKE_KEY}), web.calls)
        self.assertIn((FW_FEED, {"key": FAKE_KEY_FW}), web.calls)
        self.assertIn(("https://www.tyler-aa.org/meetings/", {"tsml-day": "any", "tsml-type": "GR"}), web.calls)
        names = [r["name"] for r in res["items"]]
        # 3 Dallas + 5 Fort Worth (Grand Prairie shared) + 3 Tyler + 1 Abilene
        self.assertEqual(len(res["items"]), 11)
        gp = [r for r in res["items"] if r["city"] == "Grand Prairie"]
        self.assertEqual(len(gp), 1)
        self.assertEqual(gp[0]["sources"], ["aadallas", "fortworthaa"])
        self.assertEqual(gp[0]["name"], "Grand Prairie Group")
        self.assertEqual(res["stats"]["duplicates_merged"], 1)
        self.assertEqual((res["stats"]["in_area"], res["stats"]["nearby"]), (9, 2))
        self.assertEqual([(r["day"], r["time"]) for r in res["items"]],
                         sorted((r["day"], r["time"]) for r in res["items"]))
        self.assertIn("Houston Test Group", names)
        self.assertEqual({f["id"]: f["key_from"] for f in res["feeds"]}["aadallas"], "key_source")
        self.assertEqual(set(res["type_labels"]), {c for r in res["items"] for c in r["types"]})
        self.assertEqual(res["type_labels"]["GR"], {"en": "Grapevine", "es": "Grapevine"})
        dump = json.dumps(res)
        self.assertNotIn(FAKE_KEY, dump)
        self.assertNotIn(FAKE_KEY_FW, dump)
        for v in PERSONAL_VALUES:
            self.assertNotIn(v, dump)

    def test_ids_do_not_depend_on_which_office_answered(self):
        a = {r["id"] for r in M.collect(FakeWeb(), {}, feeds_cfg(), env={})["items"]}
        b = {r["id"] for r in M.collect(FakeWeb(fail={DALLAS_FEED}), {}, feeds_cfg(), env={})["items"]}
        gp = next(r["id"] for r in M.collect(FakeWeb(), {}, feeds_cfg(), env={})["items"] if r["city"] == "Grand Prairie")
        self.assertIn(gp, b)
        self.assertTrue(b <= a)

    def test_without_a_key_the_public_page_is_read(self):
        web = FakeWeb(fail={KEY_PAGE, FW_FEED})
        res = M.collect(web, {}, feeds_cfg(), env={})
        fw = next(f for f in res["feeds"] if f["id"] == "fortworthaa")
        self.assertEqual((fw["ok"], fw["method"]), (True, "page"))
        self.assertIn("fortworthaa.org/wp-content/tsml-cache-0123456789.json?1790026838", " ".join(u for u, _ in web.calls))
        self.assertIn("TSML_KEY_FORTWORTHAA", fw["note"])
        self.assertNotIn((FW_FEED, {}), web.calls, "a keyed list is never asked without its key")

    def test_a_failed_office_keeps_its_previous_meetings(self):
        first = M.collect(FakeWeb(), {}, feeds_cfg(), env={})
        prev = {"items": [M.to_item(r) for r in first["items"]]}
        # Tyler's page is down today: its 3 meetings stay; Dallas and Fort Worth are fresh.
        web = FakeWeb(fail={"https://www.tyler-aa.org/meetings/"})
        res = M.collect(web, prev, feeds_cfg(), env={})
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["items"]), len(first["items"]))
        tyler = next(f for f in res["feeds"] if f["id"] == "tyleraa")
        self.assertEqual((tyler["ok"], tyler["count"]), (False, 3))
        self.assertIn("HTTP 503", tyler["error"])
        self.assertEqual(res["stats"]["kept_from_before"], 3)
        self.assertTrue(res["warnings"])
        # a shared meeting whose other office still lists it is not duplicated
        web = FakeWeb(fail={FW_FEED, "https://fortworthaa.org/meetings/"})
        res = M.collect(web, prev, feeds_cfg(), env={})
        gp = [r for r in res["items"] if r["city"] == "Grand Prairie"]
        self.assertEqual(len(gp), 1)
        self.assertEqual(gp[0]["sources"], ["aadallas", "fortworthaa"])

    def test_an_empty_list_or_a_changed_page_keeps_the_previous_meetings(self):
        first = M.collect(FakeWeb(), {}, feeds_cfg(), env={})
        prev = {"items": [M.to_item(r) for r in first["items"]]}

        class Broken(FakeWeb):
            def __call__(self, url, params):
                if url == D71_FEED:
                    self.calls.append((url, dict(params or {})))
                    return "[]", url
                if url == "https://www.tyler-aa.org/meetings/":
                    self.calls.append((url, dict(params or {})))
                    return fx("tyleraa_page.html").replace("var locations", "var places"), url
                if url == "https://district71.org/meetings/":
                    raise M.FeedError("district71.org did not answer")
                return super().__call__(url, params)
        res = M.collect(Broken(), prev, feeds_cfg(), env={})
        by = {f["id"]: f for f in res["feeds"]}
        self.assertFalse(by["tyleraa"]["ok"])
        self.assertIn("changed format", by["tyleraa"]["error"])
        self.assertFalse(by["district71"]["ok"])
        self.assertIn("empty", by["district71"]["error"])
        self.assertEqual((by["tyleraa"]["count"], by["district71"]["count"]), (3, 1), "their meetings are kept")
        self.assertEqual(len(res["items"]), len(first["items"]))

    def test_a_refused_key_tries_the_next_source(self):
        """A stale secret (HTTP 401) → the key from the key page is tried, and a warning says so."""
        class Strict(FakeWeb):
            def __call__(self, url, params):
                if url in self.keys and (params or {}).get("key") and params["key"] != self.keys[url]:
                    self.calls.append((url, dict(params)))
                    raise M.KeyRejected(f"{M._bare_host(url)} refused the request (HTTP 401) — the key was not accepted")
                return super().__call__(url, params)
        web = Strict()
        res = M.collect(web, {}, feeds_cfg(), env={"TSML_KEY_AADALLAS": "stalesecret12345"})
        dal = next(f for f in res["feeds"] if f["id"] == "aadallas")
        self.assertEqual((dal["ok"], dal["method"], dal["key_from"]), (True, "feed", "key_source"))
        self.assertIn((DALLAS_FEED, {"key": "stalesecret12345"}), web.calls)
        self.assertIn((DALLAS_FEED, {"key": FAKE_KEY}), web.calls)
        self.assertTrue(any("key from secret was not accepted" in w for w in res["warnings"]), res["warnings"])
        dump = json.dumps(res)
        self.assertNotIn("stalesecret12345", dump)
        self.assertNotIn(FAKE_KEY, dump)

    def test_nothing_readable_is_a_failed_run(self):
        web = FakeWeb(fail={DALLAS_FEED, FW_FEED, D71_FEED, KEY_PAGE, "https://www.tyler-aa.org/meetings/",
                            "https://fortworthaa.org/meetings/", "https://www.aadallas.org/meetings/",
                            "https://district71.org/meetings/"})
        res = M.collect(web, {}, feeds_cfg(), env={})
        self.assertFalse(res["ok"])
        self.assertEqual(res["items"], [])
        self.assertEqual(len(res["errors"]), 4)

    def test_disabled(self):
        res = M.collect(FakeWeb(), {}, feeds_cfg(enabled=False), env={})
        self.assertEqual((res["ok"], res["items"]), (True, []))


# /status/ built with a given status.json and meetings.json (ONLY=status.njk)
STATUS_PAGE_JS = r"""
process.env.ONLY = "status.njk";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-status-meetings-"));
try {
  const elev = new Eleventy("src", dir, {
    quietMode: true, configPath: "eleventy.config.js",
    config(cfg) {
      cfg.addGlobalData("eleventyComputed", { db: (data) => ({ ...data.db, status: input.status, meetings: input.meetings }) });
    },
  });
  const pages = (await elev.toJSON()).filter((p) => /\/status\/$/.test(p.url));
  out(Object.fromEntries(pages.map((p) => [p.url.includes("/es/") ? "es" : "en", p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class LastGoodList(unittest.TestCase):
    """Round 39, the owner (2026-11-28): "we keep looking at the feed even if they can't be read and we keep the last
    good list as well". Every run that reads meetings asks every office again — one that failed before too —, and an
    office that cannot be read keeps its last good list, however old it is (no time limit), with the time of its last
    good read (`updated`): /meetings/ and /status/ say since when it could not be updated, in both languages — with no
    good read on record, the same without the date while it still has meetings from an earlier read, else only that
    its list could not be read yet."""

    TYLER = "https://www.tyler-aa.org/meetings/"

    def test_a_failing_office_is_asked_every_run_and_keeps_its_last_good_list(self):
        first = M.collect(FakeWeb(), {}, feeds_cfg(), env={})
        long_ago = "2025-06-01T12:00:00Z"              # a year and a half: still kept
        prev = {"items": [M.to_item(r) for r in first["items"]],
                "feeds": [dict(f, updated=long_ago) if f["id"] == "tyleraa" else f for f in first["feeds"]]}
        for run in range(3):
            web = FakeWeb(fail={self.TYLER})
            res = M.collect(web, prev, feeds_cfg(), env={})
            self.assertIn(self.TYLER, [u for u, _p in web.calls], f"run {run + 1}: asked again")
            tyler = next(f for f in res["feeds"] if f["id"] == "tyleraa")
            self.assertEqual((tyler["ok"], tyler["count"], tyler["updated"]), (False, 3, long_ago), "its last good list")
            self.assertNotEqual(tyler["attempted"], long_ago, "this run's try")
            self.assertEqual(len(res["items"]), len(first["items"]))
            prev = {"items": [M.to_item(r) for r in res["items"]], "feeds": res["feeds"]}
        site = M.build_site({**prev, "updated": "2026-11-27T17:38:30Z"}, feeds_cfg())
        row = next(x for x in site["sources"] if x["id"] == "tyleraa")
        self.assertEqual((row["ok"], row["updated"], row["count"]), (False, long_ago, 3), "what the pages read")
        res = M.collect(FakeWeb(), prev, feeds_cfg(), env={})          # it answers again
        tyler = next(f for f in res["feeds"] if f["id"] == "tyleraa")
        self.assertTrue(tyler["ok"])
        self.assertNotEqual(tyler["updated"], long_ago)

    def test_the_pages_say_since_when_in_both_languages(self):
        data = {"updated": "2026-11-27T17:38:30Z", "items": [], "sources": [
            {"id": "aadallas", "name": "Dallas Intergroup", "url": "https://www.aadallas.org", "in_area": True, "ok": True,
             "updated": "2026-11-27T17:37:37Z", "count": 5},
            {"id": "aaespanoldallas", "name": "Alcohólicos Anónimos Dallas", "url": "https://alcoholicosanonimosdallas.org",
             "in_area": True, "ok": False, "updated": "2026-11-23T19:24:46Z", "count": 0},
            # late in the evening, Central time: its Central day (the UTC day is already the 24th)
            {"id": "late", "name": "Late Office", "url": "https://late.example.org", "in_area": False, "ok": False,
             "updated": "2026-11-24T03:30:00Z", "count": 2},
            # no good read on record: still meetings from an earlier read (an older file kept no day) — or none at all
            {"id": "noday", "name": "Old Office", "url": "https://old.example.org", "in_area": False, "ok": False,
             "updated": None, "count": 4},
            {"id": "never", "name": "New Office", "url": "https://new.example.org", "in_area": False, "ok": False,
             "updated": None, "count": 0}]}
        r = run_js(self, """
            const site = (await imp("src/_data/site.js")).default();
            const R = {};
            for (const lang of ["en", "es"]) {
              const g = filters.cmGvMeetings(input, lang, site);
              R[lang] = { failed: g.failed, lines: g.failedOffices.map((o) => o.line), down: filters.cmOfficesDown(input, lang) };
            }
            R.none = filters.cmOfficesDown({ items: [] }, "en");
            out(R);
        """, data=data)
        self.assertEqual(r["en"]["lines"], [
            "We haven't been able to update Alcohólicos Anónimos Dallas since November 23, 2026 — showing its last good list.",
            "We haven't been able to update Late Office since November 23, 2026 — showing its last good list.",
            "We haven't been able to update Old Office — showing its last good list.",
            "We haven't been able to read New Office's list yet.",
        ])
        self.assertEqual(r["es"]["lines"], [
            "No hemos podido actualizar Alcohólicos Anónimos Dallas desde el 23 de noviembre de 2026; mostramos la última "
            "lista que pudimos leer.",
            "No hemos podido actualizar Late Office desde el 23 de noviembre de 2026; mostramos la última lista que "
            "pudimos leer.",
            "No hemos podido actualizar Old Office; mostramos la última lista que pudimos leer.",
            "Todavía no hemos podido leer la lista de New Office.",
        ])
        self.assertEqual(r["en"]["failed"], ["Alcohólicos Anónimos Dallas", "Late Office", "Old Office", "New Office"])
        for lang in ("en", "es"):
            self.assertEqual([o["line"] for o in r[lang]["down"]], r[lang]["lines"], "/status/ says the same")
            self.assertEqual(r[lang]["down"][0]["updated"], "2026-11-23T19:24:46Z")
        self.assertEqual(r["none"], [])
        # the templates print these lines (and no longer the old "this time")
        for path in ("src/pages/meetings.njk", "src/pages/status.njk"):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("{{ o.line }}", text, path)
            self.assertNotIn("committee.gvm.failed\"", text, path)
        strings = json.loads((ROOT / "src" / "_i18n" / "committee.json").read_text(encoding="utf-8"))
        self.assertNotIn("committee.gvm.failed", strings, "the old 'this time' line is gone")

    def test_status_says_it_when_every_office_is_down(self):
        # no office could be read: meetings.py's envelope is ok = offices_ok > 0, so the meetings row is "failed" —
        # its row in the wide table and its phone row both still say since when each office could not be updated
        if not (ROOT / "node_modules" / "@11ty" / "eleventy").is_dir():
            self.skipTest("the site's npm packages are not installed (npm ci)")
        status = {"updated": "2026-11-27T17:38:30Z", "sources": [
            {"source": "meetings", "ok": False, "updated": "2026-11-23T19:24:46Z", "attempted": "2026-11-27T17:38:30Z",
             "count": 7, "error": "no office could be read"}]}
        meetings = {"updated": "2026-11-27T17:38:30Z", "items": [], "sources": [
            {"id": "aadallas", "name": "Dallas Intergroup", "url": "https://www.aadallas.org", "in_area": True,
             "ok": False, "updated": "2026-11-23T19:24:46Z", "count": 5},
            {"id": "never", "name": "New Office", "url": "https://new.example.org", "in_area": False, "ok": False,
             "updated": None, "count": 0}]}
        pages = run_js(self, STATUS_PAGE_JS, data={"status": status, "meetings": meetings})
        lines = {"en": ("We haven't been able to update Dallas Intergroup since November 23, 2026 — showing its last "
                        "good list.", "We haven't been able to read New Office's list yet."),
                 "es": ("No hemos podido actualizar Dallas Intergroup desde el 23 de noviembre de 2026; mostramos la "
                        "última lista que pudimos leer.", "Todavía no hemos podido leer la lista de New Office.")}
        self.assertEqual(set(pages), {"en", "es"})
        for lang, html in pages.items():
            with self.subTest(lang=lang):
                table = html[html.index("<table"):html.index("</table>")]
                phone = html[html.index("</table>"):]
                phone = phone[:phone.index("</ul>")]
                for part, where in ((table, "the wide table"), (phone, "the phone rows")):
                    text = re.sub(r"\s+", " ", part).replace("&#39;", "'").replace("&mdash;", "—")
                    self.assertIn("data-office-down", part, where)
                    for line in lines[lang]:
                        self.assertIn(line, text, where)


class Dedupe(unittest.TestCase):
    def base(self, **kw):
        r = {"name": "G", "day": 6, "time": "11:00", "end_time": None, "location": None, "address": "a",
             "street": "921 W Pioneer Pkwy", "zip": "75052", "city": "Grand Prairie", "lat": 32.7089486,
             "lng": -97.0177139, "approximate": False, "region": None, "types": ["GR"], "url": "u", "sources": ["x"]}
        r.update(kw)
        return r

    def test_same_street_written_differently_or_a_few_meters_apart(self):
        a = self.base(street="921 West Pioneer Parkway, Suite O", sources=["x"])
        b = self.base(street="921 W Pioneer Pkwy", sources=["y"], end_time="12:00")
        c = self.base(street="920 W Pioneer Pkwy", lat=32.70897, sources=["z"])
        items, merged = M.dedupe([a, b, c], ["x", "y", "z"])
        self.assertEqual((len(items), merged), (1, 2))
        self.assertEqual(items[0]["sources"], ["x", "y", "z"])
        self.assertEqual(items[0]["end_time"], "12:00")

    def test_two_meetings_of_one_office_at_one_address_stay_apart(self):
        a = self.base(url="https://x.org/meetings/a/", sources=["x"], name="Room 1 Group")
        b = self.base(url="https://x.org/meetings/b/", sources=["x"], name="Room 2 Group")
        items, merged = M.dedupe([a, b], ["x"])
        self.assertEqual((len(items), merged), (2, 0))
        self.assertNotEqual(items[0]["id"], items[1]["id"])

    def test_online_meetings_without_a_street_get_their_own_ids(self):
        a = self.base(street=None, zip=None, city=None, lat=None, lng=None, attendance="online", name="Online GV",
                      url="https://x.org/meetings/online-gv/", sources=["x"])
        b = self.base(street=None, zip=None, city=None, lat=None, lng=None, attendance="online", name="Online GV",
                      url="https://y.org/meetings/online-gv/", sources=["y"])
        items, _ = M.dedupe([a, b], ["x", "y"])
        self.assertEqual(len({i["id"] for i in items}), 2)
        self.assertEqual(M.record_id(a), M.record_id(dict(a, name="Renamed")), "stable: the page, not the name")

    def test_other_time_or_place_stays_apart(self):
        items, _ = M.dedupe([self.base(), self.base(time="12:00", sources=["y"]),
                             self.base(street="1 Main St", lat=33.0, lng=-96.0, sources=["z"])], ["x", "y", "z"])
        self.assertEqual(len(items), 3)


# =========================================================================== data/site/meetings.json
class SiteJson(unittest.TestCase):
    def setUp(self):
        res = M.collect(FakeWeb(), {}, feeds_cfg(), env={})
        self.env = {"updated": "2026-09-24T12:00:00Z", "items": [M.to_item(r) for r in res["items"]],
                    "feeds": res["feeds"], "type_labels": res["type_labels"]}
        self.site = M.build_site(self.env, feeds_cfg())

    def test_contract(self):
        s = self.site
        self.assertEqual(set(s), {"updated", "fixture", "type", "sources", "groups", "items", "type_labels"})
        self.assertEqual((s["updated"], s["fixture"], s["type"]), ("2026-09-24T12:00:00Z", False, "GR"))
        it = s["items"][0]
        self.assertEqual(set(it), set(M.SITE_KEYS))
        self.assertTrue(all(i["id"].startswith("mtg:") and i["kind"] == "meeting" for i in s["items"]))
        self.assertEqual([(i["day"], i["time"]) for i in s["items"]], sorted((i["day"], i["time"]) for i in s["items"]))
        self.assertEqual([x["id"] for x in s["sources"]], ["aadallas", "fortworthaa", "tyleraa", "district71"])
        self.assertEqual(set(s["sources"][0]), {"id", "name", "url", "in_area", "area_label", "ok", "updated", "count", "error"})

    def test_groups_and_nearby(self):
        s = self.site
        self.assertEqual(s["groups"][0], {"id": "neta65", "in_area": True,
                                          "label": {"en": "Our Area (NETA 65)", "es": "Nuestra Área (NETA 65)"},
                                          "count": 9})
        self.assertEqual([(g["id"], g["count"]) for g in s["groups"][1:]], [("fortworthaa", 2)])
        hou = next(i for i in s["items"] if i["name"] == "Houston Test Group")
        self.assertEqual(hou["nearby"], {"id": "fortworthaa", "label": {"en": "Fort Worth area", "es": "Zona de Fort Worth"}})
        rich = next(i for i in s["items"] if i["name"] == "Richardson Group")
        self.assertIsNone(rich["nearby"])
        self.assertEqual(rich["directions_url"], "https://www.google.com/maps/dir/?api=1&destination=32.961562,-96.699295")

    def test_no_directions_for_online_or_approximate(self):
        self.assertIsNone(M.directions_url({"attendance": "online", "lat": 1.0, "lng": 1.0}))
        self.assertIsNone(M.directions_url({"attendance": "in_person", "approximate": True, "lat": 1.0, "lng": 1.0}))

    def test_nothing_secret_or_personal(self):
        dump = json.dumps(self.site)
        for v in (FAKE_KEY, FAKE_KEY_FW, "key=", *PERSONAL_VALUES):
            self.assertNotIn(v, dump)

    def test_switched_off_meetings_or_office_leave_the_site_at_once(self):
        self.assertEqual(M.build_site(self.env, feeds_cfg(enabled=False))["items"], [])
        cfg = feeds_cfg()
        for f in cfg["meetings"]["feeds"]:
            if f["id"] == "tyleraa":
                f["enabled"] = False
        s = M.build_site(self.env, cfg)
        self.assertFalse(any("tyleraa" in i["sources"] for i in s["items"]))
        self.assertEqual(len(s["items"]), len(self.site["items"]) - 3)
        self.assertNotIn("tyleraa", [x["id"] for x in s["sources"]])

    def test_empty_and_broken_input(self):
        self.assertEqual(M.build_site({}, feeds_cfg())["items"], [])
        self.assertEqual(M.build_site(None, feeds_cfg())["groups"], [])
        e = M.empty_site()
        self.assertEqual((e["items"], e["groups"], e["sources"]), ([], [], []))


class HttpFetch(unittest.TestCase):
    """http_fetch(): robots.txt is asked about the real address; a keyed request never leaves its site."""

    class Resp:
        def __init__(self, url, status=200, location=None, body=b"[]"):
            self.url, self.status_code, self.content = url, status, body
            self.headers = {"Location": location} if location else {}
            self.is_redirect = bool(location) and status in (301, 302, 303, 307, 308)

    class Http:
        def __init__(self, answers, disallow=(), closed=None):
            self.answers, self.disallow, self.closed = list(answers), disallow, closed
            self.asked, self.gets = [], []

        def allowed(self, url):
            self.asked.append(url)
            return not self.closed and not any(d in url for d in self.disallow)

        def robots_problem(self, url):
            return self.closed

        def get(self, url, **kw):
            self.gets.append((url, kw))
            return self.answers.pop(0)

    def test_robots_is_checked_with_the_query(self):
        http = self.Http([], disallow=("tsml-type=",))
        fetch = M.http_fetch(http)
        with self.assertRaises(M.FeedError) as cm:
            fetch("https://x.org/meetings/", {"tsml-day": "any", "tsml-type": "GR"})
        self.assertIn("tsml-type=GR", http.asked[0])
        self.assertNotIn("tsml-type", str(cm.exception))
        self.assertIn("robots.txt does not allow reading /meetings/", str(cm.exception))
        self.assertNotIsInstance(cm.exception, M.RobotsUnavailable)
        self.assertEqual(http.gets, [])

    def test_a_robots_txt_that_could_not_be_read_is_not_a_refusal(self):
        for problem, said in (("HTTP 503", "(HTTP 503)"), ("unreachable", "(no answer)")):
            with self.subTest(problem=problem):
                http = self.Http([], closed=problem)
                with self.assertRaises(M.RobotsUnavailable) as cm:
                    M.http_fetch(http)("https://x.org/meetings/", {"tsml-day": "any"})
                self.assertEqual(str(cm.exception), f"x.org's robots.txt could not be checked {said} — nothing was read")
                self.assertEqual(http.gets, [])

    def test_a_redirect_to_another_site_is_not_followed_with_the_key(self):
        http = self.Http([self.Resp(DALLAS_FEED + "&key=" + FAKE_KEY, 302,
                                    "https://evil.example.com/wp-admin/admin-ajax.php?action=meetings&key=" + FAKE_KEY)])
        fetch = M.http_fetch(http)
        with self.assertRaises(M.FeedError) as cm:
            fetch(DALLAS_FEED, {"key": FAKE_KEY})
        self.assertIn("another site", str(cm.exception))
        self.assertEqual(len(http.gets), 1, "evil.example.com is never asked")
        self.assertIs(http.gets[0][1]["allow_redirects"], False)

    def test_a_redirect_on_the_same_site_is_followed(self):
        http = self.Http([self.Resp(DALLAS_FEED, 301, "https://aadallas.org/wp-admin/admin-ajax.php?action=meetings&key=" + FAKE_KEY),
                          self.Resp("https://aadallas.org/wp-admin/admin-ajax.php?action=meetings&key=" + FAKE_KEY, 200,
                                    body=b'[{"name": "x"}]')])
        text, final = M.http_fetch(http)(DALLAS_FEED, {"key": FAKE_KEY})
        self.assertEqual(json.loads(text), [{"name": "x"}])
        self.assertNotIn(FAKE_KEY, final)
        self.assertEqual(len(http.gets), 2)

    def test_a_refused_key_is_its_own_error(self):
        http = self.Http([self.Resp(DALLAS_FEED, 401)])
        with self.assertRaises(M.KeyRejected):
            M.http_fetch(http)(DALLAS_FEED, {"key": FAKE_KEY})
        http = self.Http([self.Resp("https://x.org/meetings/", 403)])
        with self.assertRaises(M.FeedError) as cm:
            M.http_fetch(http)("https://x.org/meetings/", None)
        self.assertNotIsInstance(cm.exception, M.KeyRejected)


class StreamedBody:
    """A streamed answer whose body is `size` bytes in 64 KB pieces; `pulled` counts what was read of it."""

    def __init__(self, url, size, status=200, declared=None, piece=b"["):
        self.url, self.status_code, self.is_redirect, self.size, self.pulled = url, status, False, size, 0
        self.headers = {"Content-Length": str(declared)} if declared is not None else {}
        self.piece, self.closed = piece, False

    def iter_content(self, chunk_size=1):
        while self.pulled < self.size:
            n = min(chunk_size, self.size - self.pulled)
            self.pulled += n
            yield self.piece * n

    @property
    def content(self):
        raise AssertionError("the whole body was asked for")

    def close(self):
        self.closed = True


class SizeCap(unittest.TestCase):
    """P2-11: the meeting list is read no further than MAX_BYTES — never downloaded whole before the check."""

    def http(self, answer):
        return HttpFetch.Http([answer])

    def test_a_list_past_the_cap_is_refused_while_reading(self):
        with mock.patch.object(M, "MAX_BYTES", 300_000):
            big = StreamedBody("https://x.org/meetings/", 5_000_000)
            http = self.http(big)
            with self.assertRaises(M.FeedError) as cm:
                M.http_fetch(http)("https://x.org/meetings/", None)
        self.assertIn("sent more than", str(cm.exception))
        self.assertLessEqual(big.pulled, 300_000 + 64 * 1024, "reading stopped just past the cap")
        self.assertTrue(big.closed)
        self.assertIs(http.gets[0][1]["stream"], True)

    def test_a_declared_size_past_the_cap_is_never_read(self):
        with mock.patch.object(M, "MAX_BYTES", 300_000):
            big = StreamedBody("https://x.org/meetings/", 5_000_000, declared=5_000_000)
            with self.assertRaises(M.FeedError):
                M.http_fetch(self.http(big))("https://x.org/meetings/", None)
        self.assertEqual(big.pulled, 0)
        self.assertTrue(big.closed)

    def test_a_list_within_the_cap_and_a_bot_check(self):
        ok = StreamedBody("https://x.org/meetings/", 2, piece=b"[")
        ok.iter_content = lambda chunk_size=1: iter([b"[]"])
        text, _final = M.http_fetch(self.http(ok))("https://x.org/meetings/", None)
        self.assertEqual(text, "[]")
        self.assertTrue(ok.closed)
        # a challenge page is still read (capped) and named
        cf = BotChecks.Resp(DALLAS_FEED, 403, fx("cloudflare_challenge.html"), {"cf-mitigated": "challenge"})
        with self.assertRaises(M.BotCheck):
            M.http_fetch(BotChecks.Http({DALLAS_FEED: cf}))(DALLAS_FEED, {"key": FAKE_KEY})


class Settings(unittest.TestCase):
    def test_defaults(self):
        st = M.settings(feeds_cfg())
        by = {f["id"]: f for f in st["feeds"]}
        self.assertEqual(by["aadallas"]["page"], "https://www.aadallas.org/meetings/")
        self.assertEqual(by["aadallas"]["methods"], ["feed", "page"])
        self.assertEqual(by["tyleraa"]["methods"], ["page"])
        self.assertEqual(by["fortworthaa"]["url"], "https://fortworthaa.org")

    def test_the_real_config(self):
        st = M.settings()
        self.assertEqual(st["type"], "GR")
        by = {f["id"]: f for f in st["feeds"]}
        self.assertEqual(by["tyleraa"]["methods"], ["page"], "tyler-aa.org's robots.txt does not allow /wp-admin/")
        self.assertTrue(all(f["region_label"]["en"] and f["region_label"]["es"] for f in st["feeds"]))


# =========================================================================== past midnight
class PastMidnight(unittest.TestCase):
    """A meeting that runs past midnight keeps its end ("23:00"–"00:30"); an end_time earlier than the start
    that would make it longer than MEETING_OVERNIGHT_HOURS is no real end ("11:00"–"00:00")."""

    def end(self, start: str, end: str):
        st = M.settings(feeds_cfg())
        feed = next(f for f in st["feeds"] if f["id"] == "aadallas")
        row = {"name": "Night Owls", "day": 5, "time": start, "end_time": end, "types": ["GR", "O"],
               "formatted_address": "1144 N Plano Rd, Richardson, TX 75081, USA", "url": "https://www.aadallas.org/meetings/x/"}
        return M.to_record(row, feed, "GR")[0]["end_time"]

    def test_the_real_end_after_midnight(self):
        self.assertEqual(self.end("23:00", "00:30"), "00:30")
        self.assertEqual(self.end("22:30", "00:00"), "00:00")
        self.assertEqual(self.end("23:30", "12:30 am"), "00:30")
        self.assertEqual(self.end("21:00", "Midnight"), "00:00")

    def test_no_real_end(self):
        self.assertIsNone(self.end("11:00", "00:00"), "a noon meeting does not end at midnight")
        self.assertIsNone(self.end("20:00", "19:00"))
        self.assertIsNone(self.end("19:00", "19:00"))
        self.assertIsNone(self.end("23:00", "03:30"), "four and a half hours: not a meeting's length")
        self.assertEqual(self.end("19:00", "20:00"), "20:00")


# =========================================================================== bot checks
class BotChecks(unittest.TestCase):
    """An office's site that answers with a bot check (SiteGround's HTTP 202 page — nwta66.org since 3 October
    2026 —, Cloudflare's "Just a moment…") is named so in plain words, and its last good list is kept.
    sgcaptcha_202.html and cloudflare_challenge.html are pages in the shape those services send (made up)."""

    class Resp:
        def __init__(self, url, status=200, body="", headers=None):
            self.url, self.status_code, self.headers = url, status, headers or {}
            self.content = body.encode() if isinstance(body, str) else body
            self.is_redirect = False

    class Http:
        """PoliteSession for http_fetch: answers by address prefix."""

        def __init__(self, answers):
            self.answers, self.gets = answers, []

        def allowed(self, url):
            return True

        def robots_problem(self, url):
            return None

        def get(self, url, **kw):
            self.gets.append((url, kw.get("params")))
            for prefix, answer in self.answers.items():
                if url.startswith(prefix):
                    return answer(url) if callable(answer) else answer
            return BotChecks.Resp(url, 404)

    def test_http_202_is_a_bot_check(self):
        http = self.Http({"https://nwta66.org/": self.Resp("https://nwta66.org/x", 202, fx("sgcaptcha_202.html"))})
        with self.assertRaises(M.BotCheck) as cm:
            M.http_fetch(http)("https://nwta66.org/wp-admin/admin-ajax.php?action=meetings", None)
        self.assertEqual(str(cm.exception), "nwta66.org answered with a bot check (HTTP 202) instead of its meeting list")

    def test_a_challenge_is_not_a_refused_key(self):
        """Cloudflare's challenge answers 403 too: with a key, that must not read as "the key was not accepted"
        (which would try the next key and ask the chair to update it)."""
        cf = self.Resp(DALLAS_FEED, 403, fx("cloudflare_challenge.html"), {"cf-mitigated": "challenge"})
        with self.assertRaises(M.BotCheck) as cm:
            M.http_fetch(self.Http({DALLAS_FEED: cf}))(DALLAS_FEED, {"key": FAKE_KEY})
        self.assertNotIsInstance(cm.exception, M.KeyRejected)
        page_only = self.Resp(DALLAS_FEED, 403, fx("cloudflare_challenge.html"))       # no header: the page says it
        with self.assertRaises(M.BotCheck):
            M.http_fetch(self.Http({DALLAS_FEED: page_only}))(DALLAS_FEED, {"key": FAKE_KEY})
        with self.assertRaises(M.KeyRejected):                                         # a plain 403 is still the key
            M.http_fetch(self.Http({DALLAS_FEED: self.Resp(DALLAS_FEED, 403, "-1")}))(DALLAS_FEED, {"key": FAKE_KEY})

    def test_a_200_challenge_page_is_named_and_a_normal_page_is_read(self):
        feed = M.settings(feeds_cfg())["feeds"][2]                                     # Tyler: the page only
        page = feed["page"]
        http = self.Http({page: self.Resp(page, 200, fx("sgcaptcha_202.html"))})
        with self.assertRaises(M.BotCheck) as cm:
            M.read_office(feed, M.http_fetch(http), {}, lambda: None, "GR")
        self.assertIn("nothing is wrong on our side; the last good list is kept", str(cm.exception))
        # a meetings page that loads a captcha widget for its contact form is no bot check
        widget = ('<script src="https://www.google.com/recaptcha/api.js"></script>'
                  '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script>')
        http = self.Http({page: self.Resp(page, 200, fx("tyleraa_page.html").replace("</head>", widget + "</head>"))})
        meetings, method, _key, _problems = M.read_office(feed, M.http_fetch(http), {}, lambda: None, "GR")
        self.assertEqual((method, len(meetings) > 0), ("page", True))

    def test_the_office_keeps_its_meetings_and_status_says_why(self):
        nwta = {"id": "nwta66", "name": "Northwest Texas Area 66", "site": "https://nwta66.org",
                "feed": "https://nwta66.org/wp-admin/admin-ajax.php?action=meetings", "in_area": False,
                "region_label": {"en": "Northwest Texas", "es": "Noroeste de Texas"}}
        cfg = feeds_cfg(feeds=[nwta])
        before = {"id": "mtg:x", "kind": "meeting", "title": "Lubbock Grapevine Group", "url": "https://nwta66.org/m/1",
                  "lang": "en", "extra": {"day": 2, "time": "19:00", "end_time": None, "location": None, "address": "1 Main St, Lubbock, TX",
                            "street": "1 Main St", "zip": None, "city": "Lubbock", "county": "Lubbock", "state": "TX",
                            "lat": None, "lng": None, "approximate": False, "region": None, "district": None,
                            "types": ["GR"], "attendance": "in_person", "in_area": False, "lang": "en",
                            "sources": ["nwta66"]}}
        prev = {"items": [before]}
        http = self.Http({"https://nwta66.org/": lambda url: self.Resp(url, 202, fx("sgcaptcha_202.html"))})
        res = M.collect(M.http_fetch(http), prev, cfg, env={})
        plain = "nwta66.org answered with a bot check (HTTP 202) — nothing is wrong on our side; the last good list is kept"
        self.assertEqual(res["feeds"][0]["error"], plain, "said once, not once per way of reading the list")
        self.assertEqual(res["errors"], [f"Northwest Texas Area 66: {plain}"])
        self.assertEqual([r["name"] for r in res["items"]], ["Lubbock Grapevine Group"], "the last good list is kept")
        self.assertEqual(len(http.gets), 2, "the feed and the page: one request each")

    def test_mixed_failures_keep_both_reasons(self):
        feed = dict(M.settings(feeds_cfg())["feeds"][0], key_env="", key_const="", feed_obf="")   # Dallas, no key
        page = feed["page"]
        http = self.Http({DALLAS_FEED: self.Resp(DALLAS_FEED, 503, "down"),
                          page: self.Resp(page, 202, fx("sgcaptcha_202.html"))})
        with self.assertRaises(M.FeedError) as cm:
            M.read_office(feed, M.http_fetch(http), {}, lambda: None, "GR")
        self.assertNotIsInstance(cm.exception, M.BotCheck)
        self.assertIn("feed: aadallas.org answered HTTP 503", str(cm.exception))
        self.assertIn("page: aadallas.org answered with a bot check (HTTP 202)", str(cm.exception))


# =========================================================================== robots.txt down
class RobotsTxtDown(unittest.TestCase):
    """An office whose robots.txt answers 5xx / 429 or nothing (common.PoliteSession closes the site for now) is
    not said to forbid reading: "could not be checked", once, and its last good list is kept."""
    NWTA = {"id": "nwta66", "name": "Northwest Texas Area 66", "site": "https://nwta66.org",
            "feed": "https://nwta66.org/wp-admin/admin-ajax.php?action=meetings", "in_area": False,
            "region_label": {"en": "Northwest Texas", "es": "Noroeste de Texas"}}
    BEFORE = {"id": "mtg:x", "kind": "meeting", "title": "Lubbock Grapevine Group", "url": "https://nwta66.org/m/1",
              "lang": "en", "extra": {"day": 2, "time": "19:00", "end_time": None, "location": None,
                                      "address": "1 Main St, Lubbock, TX", "street": "1 Main St", "zip": None,
                                      "city": "Lubbock", "county": "Lubbock", "state": "TX", "lat": None, "lng": None,
                                      "approximate": False, "region": None, "district": None, "types": ["GR"],
                                      "attendance": "in_person", "in_area": False, "lang": "en",
                                      "sources": ["nwta66"]}}

    def run_with(self, robots):
        """collect() through a real PoliteSession whose requests.Session answers robots.txt with `robots` (a
        status code, or an exception) — and anything else with a 200 (which must never be asked for)."""
        from unittest import mock

        from scripts.sync import common
        calls, clock = [], [1000.0]

        class Answer:
            def __init__(self, status, url):
                self.status_code, self.url, self.text, self.content, self.headers = status, url, "", b"", {}
                self.is_redirect = False

            def close(self):
                pass

        def fake_request(_self, method, url, **kw):
            calls.append(url)
            if url.endswith("/robots.txt"):
                if isinstance(robots, Exception):
                    raise robots
                return Answer(robots, url)
            return Answer(200, url)

        def sleep(s):
            clock[0] += max(0.0, s)

        for p in (mock.patch.object(common.time, "monotonic", lambda: clock[0]),
                  mock.patch.object(common.time, "sleep", sleep),
                  mock.patch("requests.Session.request", fake_request)):
            p.start()
            self.addCleanup(p.stop)
        http = common.PoliteSession(min_delay=2.0, respect_robots=True, retries=1)
        res = M.collect(M.http_fetch(http), {"items": [self.BEFORE]}, feeds_cfg(feeds=[self.NWTA]), env={})
        return res, calls

    def test_the_site_is_left_alone_and_the_message_says_why(self):
        import requests
        for robots, said in ((503, "HTTP 503"), (429, "HTTP 429"), (requests.ConnectTimeout("timed out"), "no answer")):
            with self.subTest(robots=said):
                res, calls = self.run_with(robots)
                plain = f"nwta66.org's robots.txt could not be checked ({said}) — nothing was read; the last good list is kept"
                self.assertEqual(res["feeds"][0]["error"], plain, "said once, not once per way of reading the list")
                self.assertEqual(res["errors"], [f"Northwest Texas Area 66: {plain}"])
                self.assertNotIn("does not allow", json.dumps(res, ensure_ascii=False))
                self.assertEqual([r["name"] for r in res["items"]], ["Lubbock Grapevine Group"], "the last good list is kept")
                self.assertTrue(calls and all(u.endswith("/robots.txt") for u in calls), "only robots.txt was asked for")


if __name__ == "__main__":
    unittest.main()
