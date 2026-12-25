"""The outside calendars (scripts/sync/events_external.py): which events are in Texas, all-day dates, long
events, and whole runs on saved pages — no network (every request is answered from tests/fixtures/
events_external/).

Fixtures: lv-event-longview.html is a trimmed copy of a real La Viña event page (the contacts' e-mail
addresses replaced with example.org ones); the other event pages are made up in the same markup (Drupal
fields + JSON-LD), as are the sitemap and calendar pages.
Run:  python -m unittest tests.test_events_external -v   (CI: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.sync import common  # noqa: E402
from scripts.sync import events_external as E  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "events_external"
GV = "https://www.aagrapevine.org/get-involved/events/"
LV = "https://www.aalavina.org/get-involved/events/"
LONGVIEW = LV + "2027-01-29/xlii-reunion-de-aa-zona-norte-de-texas-aa-un-camino-la-vida"
GAINESVILLE = GV + "2026-11-13/florida-state-convention"
DALLAS = GV + "2026-11-07/north-texas-fall-roundup"
ZOOM = LV + "2026-10-22/taller-mensual-lv"
PAGES = {LONGVIEW: "lv-event-longview.html", GAINESVILLE: "gv-event-gainesville.html",
         DALLAS: "gv-event-dallas-dates.html", ZOOM: "lv-event-zoom.html"}


def fx(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def texas(location: str, title: str = "Roundup") -> bool:
    return bool(E.decide({"title": title, "location_raw": location}).get("texas"))


# --------------------------------------------------------------------------- P2-7: Texas or not
class InTexas(unittest.TestCase):
    def test_the_reviews_example_is_florida(self):
        """"Hilton University of Florida Conference Center, Gainesville" + "Florida State Convention": the old
        city list knew a Gainesville in Texas and ignored "Florida" as an everyday word."""
        self.assertFalse(texas("Hilton University of Florida Conference Center, Gainesville",
                               "Florida State Convention"))
        self.assertFalse(texas("1714 SW 34th St, Gainesville, FL 32607", "Florida State Convention"))
        self.assertTrue(texas("Civic Center, Gainesville, TX 76240"), "the Texas Gainesville, when it says so")

    def test_florida_georgia_chile_name_other_places(self):
        self.assertFalse(texas("Lodge, Dallas", "Georgia Mountain Roundup"), "Dallas, Georgia")
        self.assertFalse(texas("Hotel Central, San Antonio", "Convención de Chile"))
        self.assertFalse(texas("Centro de Convenciones", "Convención Hispana de Florida"))
        self.assertFalse(texas("Salón Principal", "Convención de Área en Georgia"))

    def test_a_written_state_or_country_wins(self):
        for loc in ("Bossier City, Louisiana", "6362 South 13th Street, Oak Creek, WI 53154",
                    "Embassy Suites by Hilton Huntsville 800 Monroe St SW, Huntsville, AL 35801",
                    "Powell River, British Columbia, Canada", "Monterrey, N.L.", "Ciudad Juárez, Chihuahua",
                    "Chiang Mai, Thailand", "Santiago, Chile", "Texarkana, AR", "Hotel, Houston, Mexico"):
            self.assertFalse(texas(loc, "Texas Avenue Group Roundup" if "Bossier" in loc else "Roundup"), loc)
        for loc in ("Maude Cobb . Convenció center LONGVIEW TX 75604", "Austin, Texas", "El Paso, TX 79901",
                    "Hotel, 2010 Main St, Dallas, TX 75201", "Texarkana, TX", "Dallas TX", "Tyler, Tejas",
                    "Hyatt Regency DFW, 2334 N International Pkwy, DFW Airport, TX 75261",
                    "Convention Center, Midland, Texas", "Hotel Emma, San Antonio, Texas, USA"):
            self.assertTrue(texas(loc), loc)

    def test_texas_in_the_title(self):
        self.assertTrue(texas("Maude Cobb Convention Center", "XLII Reunión de A.A. Zona Norte de Texas"))
        self.assertTrue(texas("Lake Murray Lodge", "Texas-Oklahoma Roundup"))

    def test_a_city_alone_counts_only_on_geos_short_list(self):
        for loc in ("Iglesia San Juan Diego, Houston", "Hotel Adolphus, 1321 Commerce St, Dallas",
                    "Centro Comunitario - Fort Worth", "Iglesia San Juan Diego, Houston, USA", "Plano"):
            self.assertTrue(texas(loc, "Taller"), loc)
        # names that exist elsewhere too (the old list said Texas for several of them)
        for loc in ("Hotel X, Paris", "Centro, Lancaster", "Hyatt Regency, San Antonio", "Convention Center, Midland",
                    "Civic Center, Odessa", "Hotel, Greenville", "Huntsville", "Hotel Hilton Garden Inn"):
            self.assertFalse(texas(loc, "Taller"), loc)

    def test_street_names_and_everyday_words_are_no_proof(self):
        self.assertTrue(texas("Hotel, 100 Florida Ave, Houston"))
        self.assertTrue(texas("Iglesia, Calle Chile 12, Houston"))
        self.assertTrue(texas("Club, Dallas", "Sierra Nevada Night"))
        self.assertEqual(E.names_elsewhere("Florida State Convention"), "florida")
        self.assertIsNone(E.names_elsewhere("Hotel on Georgia Street"))
        self.assertIsNone(E.names_elsewhere("Georgetown Indian Springs"))

    def test_a_state_that_is_also_a_word_counts_where_it_can_only_be_the_state(self):
        """(round 39, P2-7) Montana, Nevada, Colorado, Virginia, Washington — and Mexico's Hidalgo, Durango, Sonora … —
        are no proof alone (Sierra Nevada, Colorado City, Washington Ave), so a Frisco or a Plano with no state after it
        (geo.py's short list) made another state's convention a Texas event. Where the name can only be the state
        ("… State Convention", "Area NN", "Convención … de …", "estado de …") it is that state."""
        for loc, title in (("Summit County Community Center, Frisco", "Colorado Area 10 Fall Assembly"),
                           ("Frisco", "Colorado State Convention"), ("Plano", "Montana State Roundup"),
                           ("Garland", "Virginia Area 71 Assembly"), ("Sherman", "Nevada State Convention"),
                           ("Rowlett", "Western Washington Area 72 Assembly"), ("Dallas", "Area 10 Colorado Round-Up"),
                           ("Frisco", "Convención Hispana de Colorado"), ("Plano", "Convención Estatal de Hidalgo")):
            with self.subTest(loc=loc, title=title):
                self.assertFalse(texas(loc, title))
        # …and stays no proof as a word, a Texas city, county or street, or with no "State"/"Area" after it
        for loc, title in (("Club, Dallas", "Sierra Nevada Night"), ("Hotel, 100 Washington Ave, Houston", "Taller"),
                           ("Civic Center, Colorado City, TX", "Area 66 Colorado City District Workshop"),
                           ("Iglesia, Houston", "Grupo Victoria Aniversario"), ("Hidalgo, TX", "Taller"),
                           ("Salón, McAllen", "Hidalgo County Roundup"), ("Dallas", "Colorado River Retreat"),
                           ("Maude Cobb Convention Center", "XLII Reunión de A.A. Zona Norte de Texas"),
                           ("Iglesia San Juan Diego, Houston", "Taller")):
            with self.subTest(loc=loc, title=title):
                self.assertTrue(texas(loc, title))
        self.assertEqual(E.names_elsewhere("Colorado Area 10 Fall Assembly"), "colorado")
        self.assertEqual(E.names_elsewhere("Area 72 Western Washington"), "washington")
        self.assertIsNone(E.names_elsewhere("Colorado State University"))
        self.assertIsNone(E.names_elsewhere("Colorado County Roundup"))
        self.assertIsNone(E.names_elsewhere("Convención de Colorado City"))

    def test_texas_as_a_streets_or_a_groups_name_says_nothing(self):
        """(round 39, N5-6) "Texas" / "Tejas" naming a street or a group made an out-of-state event a Texas one when no
        state came after its city. It is read as if not written: the city decides."""
        for loc, title in (("Iglesia San José, 1234 Texas Ave, Shreveport", "Roundup"),
                           ("Iglesia, Texas St, Bossier City", "Roundup"), ("Calle Texas 45, Monterrey", "Roundup"),
                           ("Grupo Tejas, Oklahoma City", "Roundup"), ("Salón, Tulsa", "Grupo Tejas Aniversario"),
                           ("Centro, Avenida Tejas 10, Reynosa", "Taller")):
            with self.subTest(loc=loc, title=title):
                self.assertFalse(texas(loc, title))
        for loc, title in (("1234 Texas Ave, Houston", "Roundup"), ("Salón, Dallas", "Grupo Tejas Aniversario"),
                           ("Grupo Tejas, 100 Texas St, Garland, TX", "Roundup"), ("Lake Murray Lodge", "Texas-Oklahoma Roundup"),
                           ("Maude Cobb Convention Center", "XLII Reunión de A.A. Zona Norte de Texas"),
                           ("Iglesia, Tyler", "Grupo Hispano de Texas Aniversario")):
            with self.subTest(loc=loc, title=title):
                self.assertTrue(texas(loc, title))
        # the place as written stays the event's place
        self.assertEqual(E.decide({"title": "Roundup", "location_raw": "1234 Texas Ave, Houston"})["location"],
                         "1234 Texas Ave, Houston")

    def test_a_groups_or_a_venues_own_name_is_not_where_the_event_is(self):
        """(round 39, N5-5) A Mexican state or a country in a group's or a venue's name ("Grupo Chihuahua", "Salón
        Jalisco") made a Texas event in Fort Worth or Dallas — with no ", TX" after the city — an event elsewhere. A
        title naming another place as its subject still does ("Arkansas State Convention" in Texarkana)."""
        for loc, title in (("Grupo Chihuahua, Fort Worth", "Roundup"), ("Salón Jalisco, Dallas", "Roundup"),
                           ("Iglesia Catolica, Houston", "Aniversario del Grupo Nuevo León"),
                           ("Grupo Guatemala, Houston", "Roundup"), ("Restaurante Michoacán, Garland", "Taller"),
                           ("Grupo Chihuahua, Fort Worth, TX", "Roundup")):
            with self.subTest(loc=loc, title=title):
                self.assertTrue(texas(loc, title))
        for loc, title in (("Convention Center, Texarkana", "Arkansas State Convention"),
                           ("Hilton University of Florida Conference Center, Gainesville", "Florida State Convention"),
                           ("Lodge, Dallas", "Georgia Mountain Roundup"), ("Hotel, Plano", "Convención de Chile"),
                           ("Grupo Esperanza, Monterrey, Nuevo León", "Aniversario"), ("Grupo Chihuahua, Juárez", "Roundup"),
                           ("Salón Jalisco, Guadalajara, Jalisco", "Roundup"), ("Iglesia, Dallas", "grupo chihuahua - Chihuahua")):
            with self.subTest(loc=loc, title=title):
                self.assertFalse(texas(loc, title))

    def test_the_cached_events_keep_their_answer(self):
        """Every event of data/raw/events_external.json (October 2026) reads the same as with the old city
        list — the one Texas event stays Texas."""
        env = json.loads((ROOT / "data" / "raw" / "events_external.json").read_text(encoding="utf-8"))
        known = {"79th Powell River Rally 2026": False, "36th Vancouver RoundUp": False,
                 "International Secular Conference Phoenix 2026": False, "Taller mensual LV": False,
                 "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS ( A.A. Un Camino a la vida )": True,
                 "14th Chiang Mai Roundup 2026": False, "III Convención Hispana del estado de Alabama": False}
        for e in (env.get("cache") or {}).values():
            ev = (e or {}).get("ev")
            if ev and ev.get("title") in known:
                self.assertEqual(bool(E.decide(ev).get("texas")), known[ev["title"]], ev["title"])


# --------------------------------------------------------------------------- the city and state of a place
class CityAndState(unittest.TestCase):
    def place(self, location: str) -> tuple:
        loc = E.parse_location(location)
        return loc["city"], loc["state"], loc["country"]

    def test_a_city_in_capitals_before_the_state_and_zip(self):
        """La Viña's calendar writes "Maude Cobb . Convenció center LONGVIEW TX 75604": no comma, the city in
        capitals, the ZIP right after the state. It reads as Longview, TX (it read as no city and no state)."""
        self.assertEqual(self.place("Maude Cobb . Convenció center LONGVIEW TX 75604"), ("Longview", "TX", "USA"))
        self.assertEqual(self.place("Centro Comunitario KILGORE TX 75662-1234"), ("Kilgore", "TX", "USA"))
        self.assertEqual(self.place("DALLAS TX 75201"), ("Dallas", "TX", "USA"))
        self.assertEqual(self.place("DALLAS TX"), ("Dallas", "TX", "USA"))
        self.assertEqual(self.place("FORT WORTH, TX 76102"), ("Fort Worth", "TX", "USA"))
        self.assertEqual(self.place("TULSA OK 74103"), ("Tulsa", "OK", "USA"))
        # (round 50) displayed as a place reads: the venue (a lone dot gone, "Convenció center" → "Convention Center"),
        # the city as a name, the state and ZIP code as written — no word added (it was shown as written, garbled)
        self.assertEqual(E.parse_location("Maude Cobb . Convenció center LONGVIEW TX 75604")["display"],
                         "Maude Cobb Convention Center, Longview, TX 75604")

    def test_a_bare_zip(self):
        self.assertEqual(self.place("Dallas TX 75247"), ("Dallas", "TX", "USA"))
        self.assertEqual(self.place("Longview, TX, 75604"), ("Longview", "TX", "USA"))
        self.assertEqual(self.place("Tyler TX"), ("Tyler", "TX", "USA"))

    def test_a_venues_name_is_never_the_city(self):
        """With no comma before the state, a venue's name runs into the city: only what can only be the city is
        read (the Texas city at its end, else one word in capitals after any acronym, or a "Las …" / "El …" place
        name) — never the venue's words (they reached the events' JSON-LD addressLocality and their pages)."""
        for loc, city in (("GRUPO NUEVA VIDA GARLAND TX", "Garland"), ("CENTRO HISPANO DALLAS TX", "Dallas"),
                          ("Club AA DALLAS TX 75211", "Dallas"), ("First UMC GARLAND TX", "Garland"),
                          ("Sheraton DALLAS HOTEL TX", None), ("Hotel Adolphus Dallas TX", "Dallas")):
            with self.subTest(loc=loc):
                self.assertEqual(self.place(loc), (city, "TX", "USA"))
        for loc, city, state in (("LAS VEGAS NV 89109", "Las Vegas", "NV"), ("Las Vegas NV 89109", "Las Vegas", "NV"),
                                 ("Caesars Palace LAS VEGAS NV 89109", "Las Vegas", "NV"),
                                 ("Club AA TOPEKA KS 66603", "Topeka", "KS"),
                                 ("CENTRO HISPANO DEL NORTE TULSA OK 74103", None, "OK")):
            with self.subTest(loc=loc):
                self.assertEqual(self.place(loc), (city, state, "USA"))

    def test_a_citys_capitals_as_written(self):
        """A city's name keeps the capitals it is written with ("McKinney", "DeSoto", "McAllen": never "Mckinney");
        written all in capitals it reads as a name ("MCKINNEY" → "McKinney"), and an acronym stays one ("DFW")."""
        for loc, city in (("McKinney TX 75069", "McKinney"), ("DeSoto TX 75115", "DeSoto"), ("McAllen TX", "McAllen"),
                          ("Iglesia Cristiana DeSoto TX 75115", "DeSoto"), ("123 Main St McKinney TX 75069", "McKinney"),
                          ("MCKINNEY TX 75069", "McKinney"), ("DESOTO TX", "DeSoto"), ("MCKINNEY, TX 75069", "McKinney"),
                          ("DESOTO, TX", "DeSoto"), ("McKinney, TX 75069", "McKinney"), ("DFW, TX", "DFW"),
                          ("FORT WORTH TX 76102", "Fort Worth"), ("Ft. Worth TX", "Ft. Worth"),
                          ("Lake Dallas TX 75065", "Lake Dallas"), ("SOUTH HOUSTON TX", "South Houston")):
            with self.subTest(loc=loc):
                self.assertEqual(self.place(loc), (city, "TX", "USA"))

    def test_a_texas_city_with_a_word_in_lower_case_or_no_state(self):
        """(round 38b) A Texas city written with a word in lower case reads as a name ("Fort worth TX" → "Fort Worth":
        it stayed "Fort worth", mixed case kept whatever its capitals); one with no state after it, found among the
        well-known Texas cities, too ("2010 Main St, MCKINNEY" → "McKinney": it stayed "MCKINNEY"). A name's own
        capitals stay ("McKinney", "DeSoto", "Ft. Worth", "DFW"), and so do its little words ("Villa del Sol"); a place
        elsewhere is left as written."""
        for loc, city in (("Fort worth TX", "Fort Worth"), ("Fort worth, TX", "Fort Worth"), ("fort worth, TX", "Fort Worth"),
                          ("Grand prairie TX 75050", "Grand Prairie"), ("Iglesia Bautista Fort worth TX", "Fort Worth"),
                          ("McKinney TX", "McKinney"), ("McKinney, TX", "McKinney"), ("DeSoto, TX", "DeSoto"),
                          ("Ft. Worth, TX", "Ft. Worth"), ("DFW, TX", "DFW"), ("Villa del Sol, TX", "Villa del Sol")):
            with self.subTest(loc=loc):
                self.assertEqual(self.place(loc), (city, "TX", "USA"))
        for loc, city in (("2010 Main St, MCKINNEY", "McKinney"), ("2010 Main St, mckinney", "McKinney"),
                          ("Hotel Adolphus, 1321 Commerce St, Dallas", "Dallas"), ("Iglesia San Juan Diego, Houston", "Houston"),
                          ("100 Elm St, DESOTO", "DeSoto"), ("100 Elm St, Fort worth", "Fort Worth")):
            with self.subTest(loc=loc):
                self.assertEqual(self.place(loc), (city, None, None))
        self.assertEqual(self.place("Isle of Palms, SC"), ("Isle of Palms", "SC", "USA"))
        # a venue's name and then a Texas city, no comma: the city ("Joe Allen" may be a person's name — nothing tells)
        self.assertEqual(self.place("Joe Allen TX"), ("Allen", "TX", "USA"))

    def test_every_texas_place_reads_as_itself(self):
        """Every place of data/geo/texas_places.json, written "Name TX 75000" with no comma, reads as that place —
        never a shorter city at its end ("Lake Dallas" is not Dallas, "Santa Anna" not Anna) nor other capitals;
        written in capitals, as that place by name ("LAKE DALLAS" → "Lake Dallas", "MCGREGOR" → "McGregor") or as
        no city (a name of three words or more), never a wrong one."""
        import re
        places = json.loads((ROOT / "data" / "geo" / "texas_places.json").read_text(encoding="utf-8"))
        inner = {"desoto": "DeSoto", "decordova": "DeCordova", "dekalb": "DeKalb"}
        def name(key: str) -> str:
            return " ".join(inner.get(w) or (("Mc" + w[2].upper() + w[3:]) if re.match(r"mc[a-z]", w) else w[:1].upper() + w[1:])
                            for w in key.split(" "))
        wrong, caps = [], []
        for key in places:
            n = name(key)
            if E.parse_location(f"{n} TX 75000")["city"] != n:
                wrong.append((n, E.parse_location(f"{n} TX 75000")["city"]))
            got = E.parse_location(f"{n.upper()} TX 75000")["city"]
            if got is not None and got != n:
                caps.append((n.upper(), got))
        self.assertGreater(len(places), 1000)
        self.assertEqual(wrong, [])
        self.assertEqual(caps, [])

    def test_two_capitals_at_the_end_are_not_always_a_state(self):
        """After a word in capitals, two letters are a state only when they are a US state's code with a ZIP
        after them, or TX: a text in capitals may end in any short word."""
        self.assertEqual(self.place("SALON AB"), ("SALON AB", None, None))
        self.assertEqual(self.place("COME ON IN"), ("COME ON IN", None, None))
        self.assertEqual(self.place("SALON DE LA"), ("SALON DE LA", None, None))
        self.assertEqual(self.place("Vancouver BC"), ("Vancouver", None, "Canada"))

    def test_a_cached_event_gets_them_on_the_next_sync(self):
        """decide() runs on every sync from the cache's raw fields (as data/raw/events_external.json keeps the
        Longview page, November 2026): the cached event gets its city and state without its page fetched again."""
        cached = {"title": "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS ( A.A. Un Camino a la vida )",
                  "start": "2027-01-29", "end": "2027-01-31", "all_day": True, "lang": "es",
                  "location_raw": "Maude Cobb . Convenció center LONGVIEW TX 75604",
                  "location": "Maude Cobb . Convenció center LONGVIEW TX 75604", "online": False, "texas": True}
        got = E.decide(cached)
        self.assertEqual((got.get("city"), got.get("state"), got.get("country"), got.get("texas")),
                         ("Longview", "TX", "USA", True))
        self.assertEqual(E.build_item(LONGVIEW, got)["extra"]["city"], "Longview")


class WordsLanguage(unittest.TestCase):
    """(round 43) event_lang: the event's own city is no word of a language ("65th El Paso Jamboree" was Spanish by its "El")."""

    def lang(self, url: str, title: str, location: str, summary: str = "") -> str:
        return E.event_lang(url, E.decide({"title": title, "location_raw": location, "summary": summary, "lang": "es"}))

    def test_a_citys_name(self):
        self.assertEqual(self.lang(GV + "2027-02-12/65th-el-paso-jamboree", "65th El Paso Jamboree", "El Paso, Texas"), "en")
        self.assertEqual(self.lang(LV + "2027-02-12/x", "El Paso", "El Paso, Texas"), "es", "nothing left: its magazine's")
        self.assertEqual(self.lang(GV + "2027-02-12/x", "Del Rio Roundup", "Del Rio, TX"), "en")

    def test_words_of_a_language(self):
        self.assertEqual(self.lang(GV + "2027-02-12/x", "Convención de El Paso", "El Paso, Texas"), "es")
        self.assertEqual(self.lang(GV + "2027-02-12/x", "65th El Paso Jamboree", "El Paso, Texas", "Reunión de los grupos del área, con taller."), "es")
        self.assertEqual(self.lang(LV + "2027-02-12/x", "The Meeting of the Groups in El Paso", "El Paso, Texas"), "en")
        self.assertEqual(self.lang(LONGVIEW, "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS", "Maude Cobb, Longview, TX 75604"), "es")

    def test_a_cached_event_gets_it_on_the_next_sync(self):
        src = (ROOT / "scripts" / "sync" / "events_external.py").read_text(encoding="utf-8")
        self.assertEqual(src.count('["lang"] = event_lang('), 2, "where a page is read, and at every run for the ones in the cache")


# --------------------------------------------------------------------------- P3-11: dates
def page(start: str, end: str | None, when: str, location: str = "Dallas, TX") -> str:
    ld = {"@type": "Event", "name": "Roundup", "startDate": start, "location": {"name": location}}
    if end:
        ld["endDate"] = end
    return (f'<script type="application/ld+json">{json.dumps(ld)}</script><h1>Roundup</h1>'
            f'<div class="field--name-field-daterange"><div class="field__item">{when}</div></div>'
            f'<div class="field--name-field-event-location"><div class="field__item">{location}</div></div>')


class Dates(unittest.TestCase):
    def ev(self, *a, **k) -> dict:
        return E.parse_event(page(*a, **k), GV + "2026-11-07/roundup")

    def test_a_day_without_a_time_is_all_day(self):
        ev = self.ev("2026-11-07", "2026-11-08", "November 7, 2026 - November 8, 2026")
        self.assertEqual((ev["all_day"], ev["start"], ev["end"]), (True, "2026-11-07", "2026-11-08"))
        one = self.ev("2026-11-07", None, "November 7, 2026")
        self.assertEqual((one["all_day"], one["start"], one.get("end")), (True, "2026-11-07", None))

    def test_local_midnight_without_a_clock_time_is_all_day(self):
        ev = self.ev("2026-11-07T00:00:00-0600", "2026-11-09T00:00:00-0600", "November 7, 2026 - November 8, 2026")
        self.assertEqual((ev["all_day"], ev["start"], ev["end"]), (True, "2026-11-07", "2026-11-08"),
                         "an end at midnight is the moment it is over: the 8th is its last day")
        east = self.ev("2026-11-07T00:00:00-0500", "2026-11-09T00:00:00-0500", "November 7, 2026 - November 8, 2026")
        self.assertEqual((east["all_day"], east["start"], east["end"]), (True, "2026-11-07", "2026-11-08"),
                         "midnight in the offset the page writes: the 7th, not 11 PM on the 6th in Central time")

    def test_drupals_noon_utc_dates_stay_all_day(self):
        ev = self.ev("2027-01-29T06:00:00-0600", "2027-01-31T06:00:00-0600", "Enero 29, 2027 - Enero 31, 2027")
        self.assertEqual((ev["all_day"], ev["start"], ev["end"]), (True, "2027-01-29", "2027-01-31"))

    def test_written_ranges_without_json_ld_give_a_start_and_an_end(self):
        # no JSON-LD: the written dates are read — a range of days too, numbers day first on La Viña's pages
        def written(when: str, url: str, notes=None) -> dict:
            html = (f'<h1>Roundup</h1><div class="field--name-field-daterange"><div class="field__item">{when}</div></div>'
                    '<div class="field--name-field-event-location"><div class="field__item">Dallas, TX</div></div>')
            return E.parse_event(html, url, notes)

        gv, lv = GV + "2026-10-02/fall-roundup", LV + "2026-10-02/reunion-de-otono"
        for when, url, want in (
                ("October 2 - 4, 2026", gv, ("2026-10-02", "2026-10-04")),
                ("Oct. 30 – Nov. 1, 2026", gv, ("2026-10-30", "2026-11-01")),
                ("Friday, October 2, 2026 - Sunday, October 4, 2026", gv, ("2026-10-02", "2026-10-04")),
                ("October 2, 2026 7:00pm - October 4, 2026 12:00pm", gv, ("2026-10-02", "2026-10-04")),
                ("del 2 al 4 de octubre de 2026", lv, ("2026-10-02", "2026-10-04")),
                ("2 - 4 de octubre de 2026", lv, ("2026-10-02", "2026-10-04")),
                ("02/10/2026 - 04/10/2026", lv, ("2026-10-02", "2026-10-04")),      # day first on aalavina.org
                # Drupal's dates with times: the last piece with a whole day is the end
                ("Thu, 10/01/2026 - 12:00 - Sun, 10/04/2026 - 12:00", GV + "2026-10-01/retreat", ("2026-10-01", "2026-10-04")),
                ("October 2, 2026", gv, ("2026-10-02", None))):
            with self.subTest(when=when):
                ev = written(when, url)
                self.assertEqual((ev["start"], ev.get("end"), ev["all_day"]), (*want, True))
        # numbers that could be read two ways: the reading that gives the first day in the page's own address wins
        # (/events/2026-05-10/… — on either site, whatever its usual order), and then there is nothing to say
        notes: list[str] = []
        for url, day in ((GV + "2026-10-05/workshop", "2026-10-05"), (GV + "2026-05-10/workshop", "2026-05-10"),
                         (LV + "2026-05-10/taller", "2026-05-10"), (LV + "2026-10-05/taller", "2026-10-05")):
            with self.subTest(url=url):
                self.assertEqual(written("10/05/2026", url, notes)["start"], day)
                self.assertEqual(written("10/05/2026 - 10/07/2026", url, notes)["start"], day)
        self.assertEqual(written("10/05/2026 - 12/05/2026", LV + "2026-05-10/taller")["end"], "2026-05-12")
        self.assertEqual(notes, [])
        # …neither reading is the address's day: read month first, and said, with the page, in the notes main()
        # puts in stats.warnings
        ev = written("10/05/2026", GV + "2026-10-04/workshop", notes)
        self.assertEqual(ev["start"], "2026-10-05")
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith("grapevine event workshop: “10/05/2026” could be October 5 or May 10"), notes)
        # … and on La Viña's pages too (review of round 7: the day-first reading was kept with nothing said — an event
        # moved to "11/12/2026" kept its address and was listed on December 11): the site's order stands, and is said
        notes.clear()
        ev = written("11/12/2026", LV + "2026-10-20/taller-mensual", notes)
        self.assertEqual(ev["start"], "2026-12-11")
        self.assertEqual(notes, ["lavina event taller-mensual: “11/12/2026” could be read two ways and neither gives the "
                                 "date in the page's address (2026-10-20) — read as 2026-12-11. Check the event's date"])
        ev = written("11/05/2026 - 11/07/2026", LV + "2026-10-01/x", notes)
        self.assertEqual((ev["start"], ev["end"]), ("2026-05-11", "2026-07-11"))
        self.assertEqual(len(notes), 2)
        written("25/10/2026", LV + "2026-10-20/otro", notes)                 # one reading only: nothing to say
        self.assertEqual(len(notes), 2)

    def test_a_written_time_is_a_timed_event(self):
        ev = self.ev("2026-11-07T19:00:00-0600", "2026-11-07T21:00:00-0600", "November 7, 2026 7:00pm - 9:00pm")
        self.assertEqual((ev["all_day"], ev["start"], ev["end"]), (False, "2026-11-08T01:00:00Z", "2026-11-08T03:00:00Z"))
        midnight = self.ev("2026-12-31T00:00:00-0600", None, "December 31, 2026 12:00 am")
        self.assertFalse(midnight["all_day"], "a midnight start the page writes out is a real time")


# --------------------------------------------------------------------------- F-16: saved pages
class SavedPages(unittest.TestCase):
    def test_the_real_la_vina_page(self):
        ev = E.parse_event(fx("lv-event-longview.html"), LONGVIEW)
        self.assertEqual(ev["title"], "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS ( A.A. Un Camino a la vida )")
        self.assertEqual((ev["start"], ev["end"], ev["all_day"]), ("2027-01-29", "2027-01-31", True))
        # (round 50: displayed as a place reads — parse_location's tidy display; nothing added)
        self.assertEqual(ev["location"], "Maude Cobb Convention Center, Longview, TX 75604")
        self.assertEqual((ev["city"], ev["state"], ev["country"]), ("Longview", "TX", "USA"))
        self.assertTrue(ev["texas"])
        self.assertEqual(ev["lang"], "es")
        self.assertNotIn("summary", ev, "only contacts' e-mail addresses: no description is kept")
        self.assertNotIn("example.org", json.dumps(ev))
        self.assertNotIn("image", ev, "the generic AA logo is not a flyer")
        item = E.build_item(LONGVIEW, ev)
        self.assertEqual((item["category"], item["extra"]["scope"], item["extra"]["site"]), ("lv-calendar", "texas", "lavina"))
        self.assertTrue(item["id"].startswith("ev:lvcal:"))

    def test_an_out_of_state_page(self):
        ev = E.parse_event(fx("gv-event-gainesville.html"), GAINESVILLE)
        self.assertFalse(ev["texas"])
        self.assertFalse(E.relevant(GAINESVILLE, ev))
        self.assertEqual(ev["website"], "https://convention.example.org/")
        self.assertTrue(ev["image"].endswith("/fl-convention-flyer.jpg"))
        dump = json.dumps(ev)
        for private in ("pat@example.org", "555", "010-0199"):
            self.assertNotIn(private, dump)

    def test_a_dates_only_page_without_a_state(self):
        ev = E.parse_event(fx("gv-event-dallas-dates.html"), DALLAS)
        self.assertEqual((ev["start"], ev["end"], ev["all_day"]), ("2026-11-07", "2026-11-08", True))
        self.assertTrue(ev["texas"])
        self.assertEqual((ev["city"], ev["organizer"]), ("Dallas", "District 12"))
        self.assertNotIn("events calendar", ev["summary"].lower())

    def test_an_online_workshop_with_its_time(self):
        ev = E.parse_event(fx("lv-event-zoom.html"), ZOOM)
        self.assertEqual((ev["start"], ev["end"], ev["all_day"]), ("2026-10-23T00:00:00Z", "2026-10-23T01:30:00Z", False))
        self.assertEqual((ev["platform"], ev["online_url"], ev["location"]),
                         ("Zoom", "https://us06web.zoom.us/j/12345678901", "Zoom"))
        self.assertTrue(E.relevant(ZOOM, ev))
        self.assertEqual(E.build_item(ZOOM, ev)["extra"]["scope"], "online")
        dump = json.dumps(ev)
        self.assertNotIn("comite@example.org", dump)
        self.assertNotIn("010-0123", dump)

    def test_sitemap_and_calendar_discovery(self):
        http = FakeWeb()
        urls, err = E.discover_from_sitemap(http, "https://www.aagrapevine.org", {}, date(2026, 10, 1))
        self.assertIsNone(err)
        self.assertEqual(urls, {LONGVIEW, GAINESVILLE, DALLAS, ZOOM})
        urls, err = E.discover_from_calendars(http, date(2026, 10, 1))
        self.assertIsNone(err)
        self.assertEqual(urls, {ZOOM, LONGVIEW})


class Summaries(unittest.TestCase):
    def test_phone_numbers_go_and_dates_stay(self):
        """(round 39, N5-8) A summary loses every phone number (anonymity: a contact's number never reaches the site) —
        but no longer a day or a span of years, which the phone rule cut out too ("Join us through for speakers",
        "Convención del Panel )")."""
        words = " for speakers, workshops and fellowship at the hotel."
        for text, want in (
                ("Join us 2026-11-20 through 2026-11-22" + words, "Join us 2026-11-20 through 2026-11-22" + words),
                ("Convención del Panel 77 (2027-2028) con oradores, talleres y compañerismo para todos.",
                 "Convención del Panel 77 (2027-2028) con oradores, talleres y compañerismo para todos."),
                ("Panel 2027-28 assembly" + words, "Panel 2027-28 assembly" + words),
                ("Call 214-555-0100 2026-11-20" + words, "Call 2026-11-20" + words)):
            with self.subTest(text=text):
                self.assertEqual(E.safe_summary(text), want)
        for phone in ("214-555-0100", "(214) 555-0100", "+52 81 1234 5678", "+1 (214) 555-0100", "972.555.0199",
                      "81-8123-4567", "555-0100", "2141-555-0100", "(2027) 555-2028"):
            with self.subTest(phone=phone):
                got = E.safe_summary(f"Tel: {phone} or 2026-11-20 —{words}")
                self.assertFalse(set(phone) & set("0123456789") & set(got.replace("2026-11-20", "")), got)
                self.assertIn("2026-11-20", got)


class FakeWeb:
    """The calendar's web pages, answered from the fixtures (`pages` maps an event URL to a page text)."""

    class Resp:
        def __init__(self, status: int, text: str = ""):
            self.status_code, self.text, self.encoding = status, text, "utf-8"

    def __init__(self, pages: dict[str, str] | None = None, sitemap: bool = True):
        self.pages = pages if pages is not None else {u: fx(f) for u, f in PAGES.items()}
        self.sitemap = sitemap
        self.down: set[str] = set()        # pages the sitemap lists that answer 404 (being edited, a deploy)
        self.requests_made = 0
        self.asked: list[str] = []

    def get_text(self, url: str, **kw):
        self.requests_made += 1
        if url.endswith("/sitemap.xml"):
            # page 1's <lastmod> moves when its list changes (the sitemap is re-read only then)
            stamp = f"2026-10-05T11:{len(self.pages):02d}:41+00:00"
            return fx("sitemap-index.xml").replace("2026-10-05T11:02:41+00:00", stamp) if self.sitemap else None
        if url.endswith("sitemap.xml?page=1"):
            page1 = fx("sitemap-page-1.xml")
            extra = "".join(f"<url><loc>{u}</loc></url>" for u in self.pages if u not in page1)
            return page1.replace("</urlset>", extra + "</urlset>")
        if url.endswith("sitemap.xml?page=2"):
            return fx("sitemap-page-2.xml")
        if url.endswith("/calendario-de-eventos"):
            return fx("lv-calendar.html")
        return None

    def get(self, url: str, **kw):
        self.requests_made += 1
        self.asked.append(url)
        return self.Resp(200, self.pages[url]) if url in self.pages and url not in self.down else self.Resp(404)


class Runs(unittest.TestCase):
    """main() over the saved pages, data/raw redirected to a temporary folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gv-evx-"))
        p = mock.patch.object(common, "RAW_DIR", self.tmp)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_on(self, today: date, web: FakeWeb) -> dict:
        # the run's moment: 3 AM Central that day (the nightly full update), so the cache's times move with the days
        now = datetime(today.year, today.month, today.day, 9, 0, tzinfo=timezone.utc)
        with mock.patch.object(E, "shared_session", lambda: web), mock.patch.object(E, "_today", lambda: today),                 mock.patch.object(E, "_now", lambda: now):
            E.main([])
        return json.loads((self.tmp / "events_external.json").read_text(encoding="utf-8"))

    def test_a_whole_run(self):
        env = self.run_on(date(2026, 10, 6), FakeWeb())
        self.assertTrue(env["ok"])
        by = {i["url"]: i for i in env["items"]}
        self.assertEqual(set(by), {LONGVIEW, DALLAS, ZOOM}, "the Florida convention is not listed")
        self.assertEqual({u: by[u]["extra"]["scope"] for u in by}, {LONGVIEW: "texas", DALLAS: "texas", ZOOM: "online"})
        self.assertEqual((by[DALLAS]["extra"]["start"], by[DALLAS]["extra"]["end"], by[DALLAS]["extra"]["all_day"]),
                         ("2026-11-07", "2026-11-08", True))
        self.assertEqual(env["stats"]["texas"], 2)
        self.assertNotIn("example.org", json.dumps(env["items"]))

    def test_a_long_event_stays_listed_until_its_last_day(self):
        """A convention from Oct 1 to Oct 8: its URL carries Oct 1, which drops out of the two-day window on
        Oct 4 — it must stay on the calendar until the 8th, and leave on the 9th."""
        long_url = GV + "2026-10-01/week-long-retreat"
        text = page("2026-10-01", "2026-10-08", "October 1, 2026 - October 8, 2026", "Retreat Center, Tyler, TX")
        web = FakeWeb({long_url: text, ZOOM: fx("lv-event-zoom.html")})
        self.assertIn(long_url, {i["url"] for i in self.run_on(date(2026, 9, 30), web)["items"]})
        env = self.run_on(date(2026, 10, 6), web)
        self.assertIn(long_url, {i["url"] for i in env["items"]}, "still running on its sixth day")
        self.assertIn(long_url, env["cache"], "its cache entry is kept while it runs")
        env = self.run_on(date(2026, 10, 8), web)
        self.assertIn(long_url, {i["url"] for i in env["items"]}, "its last day")
        env = self.run_on(date(2026, 10, 9), web)
        self.assertNotIn(long_url, {i["url"] for i in env["items"]})
        # removed from the calendar while it runs: gone at once (a complete sitemap is the whole truth)
        self.run_on(date(2026, 10, 3), web)
        web.pages.pop(long_url)
        self.assertNotIn(long_url, {i["url"] for i in self.run_on(date(2026, 10, 6), web)["items"]})

    def test_a_range_and_a_date_note_in_a_whole_run(self):
        # (the odd page's address says Oct 4, its date "10/05/2026" — October 5 or May 10: neither is that day)
        rng, odd = GV + "2026-10-09/fall-roundup", GV + "2026-10-04/workshop"

        def written(when: str) -> str:
            return (f'<h1>Roundup</h1><div class="field--name-field-daterange"><div class="field__item">{when}</div></div>'
                    '<div class="field--name-field-event-location"><div class="field__item">Tyler, TX</div></div>')

        env = self.run_on(date(2026, 10, 1), FakeWeb({rng: written("October 9 - 11, 2026"), odd: written("10/05/2026")}))
        by = {i["url"]: i["extra"] for i in env["items"]}
        self.assertEqual((by[rng]["start"], by[rng]["end"]), ("2026-10-09", "2026-10-11"))
        self.assertEqual(len(env["stats"]["warnings"]), 1)
        self.assertIn("grapevine event workshop: “10/05/2026” could be", env["stats"]["warnings"][0])

    def test_one_404_keeps_the_event_two_a_week_apart_remove_it(self):
        """(round 39, N2-6) A page the calendar still lists that answers 404 once (being edited, a deploy in progress)
        removed its event for good: it was marked gone and never asked for again. Now it is only missing: the event
        stays listed and the page is asked again the next night; a second 404 at least a week after the first
        removes it."""
        url = GV + "2027-03-05/spring-roundup"
        web = FakeWeb({url: page("2027-03-05", "2027-03-07", "March 5, 2027 - March 7, 2027", "Hotel, Tyler, TX"),
                       ZOOM: fx("lv-event-zoom.html")})
        listed = lambda env: url in {i["url"] for i in env["items"]}       # noqa: E731
        self.assertTrue(listed(self.run_on(date(2026, 10, 1), web)))
        web.down.add(url)
        env = self.run_on(date(2026, 10, 16), web)        # its 14-day re-check: 404
        self.assertTrue(listed(env), "one 404: the event stays")
        self.assertEqual(env["cache"][url]["missing_since"], "2026-10-16T09:00:00Z")
        self.assertIn("ev", env["cache"][url])
        self.assertEqual(env["stats"]["missing"], 1)
        web.asked.clear()
        env = self.run_on(date(2026, 10, 17), web)        # asked again the next night: still 404, not a week yet
        self.assertEqual(web.asked, [url])
        self.assertTrue(listed(env))
        env = self.run_on(date(2026, 10, 24), web)        # a week after the first 404: gone
        self.assertFalse(listed(env))
        self.assertTrue(env["cache"][url]["gone"])
        self.assertNotIn("ev", env["cache"][url])
        self.assertNotIn("missing_since", env["cache"][url])
        # still listed by the sitemap: asked again every three days — and back when it answers
        web.asked.clear()
        self.run_on(date(2026, 10, 25), web)
        self.assertNotIn(url, web.asked)
        web.down.clear()
        env = self.run_on(date(2026, 10, 27), web)
        self.assertIn(url, web.asked)
        self.assertTrue(listed(env), "a gone page that answers again is back")
        self.assertNotIn("gone", env["cache"][url])

    def test_a_404_then_a_200_and_a_new_page_that_404s_once(self):
        url, new = GV + "2027-03-05/spring-roundup", GV + "2027-04-09/district-workshop"
        web = FakeWeb({url: page("2027-03-05", None, "March 5, 2027", "Hotel, Tyler, TX"),
                       new: page("2027-04-09", None, "April 9, 2027", "Iglesia, Dallas, TX")})
        web.down.add(new)                                  # listed by the sitemap before its page answers
        env = self.run_on(date(2026, 10, 1), web)
        self.assertEqual({i["url"] for i in env["items"]}, {url})
        self.assertNotIn("gone", env["cache"][new])
        web.down = {url}
        env = self.run_on(date(2026, 10, 15), web)         # the new page answers; the old one's re-check is a 404
        self.assertEqual({i["url"] for i in env["items"]}, {url, new}, "the new page was asked again")
        self.assertIn("missing_since", env["cache"][url])
        web.down = set()
        env = self.run_on(date(2026, 10, 16), web)
        self.assertEqual({i["url"] for i in env["items"]}, {url, new})
        self.assertNotIn("missing_since", env["cache"][url], "a 200 ends it")
        # a page removed from a complete sitemap still leaves at once
        web.pages.pop(new)
        self.assertEqual({i["url"] for i in self.run_on(date(2026, 10, 17), web)["items"]}, {url})

    def test_a_page_an_older_run_marked_gone_is_asked_again(self):
        """A cache entry the old rule marked gone after one 404, while the sitemap still lists the page: asked again
        (every three days) and back when it answers."""
        url = GV + "2027-03-05/spring-roundup"
        web = FakeWeb({url: page("2027-03-05", None, "March 5, 2027", "Hotel, Tyler, TX")})
        common.save_raw("events_external", [], ok=True, extra={"cache": {url: {"at": "2026-10-10T09:00:00Z", "gone": True,
                                                                              "http": 404}}, "sitemap": {}})
        env = self.run_on(date(2026, 10, 12), web)
        self.assertEqual(env["items"], [], "not three days yet")
        env = self.run_on(date(2026, 10, 13), web)
        self.assertEqual([i["url"] for i in env["items"]], [url])

    def test_an_event_moved_to_a_later_day_keeps_its_place(self):
        """(round 39, N5-12) A page's address keeps the day it was first posted for ("/events/2026-09-12/…"); an event
        moved to February 12 dropped out — of the discovery, the cache, and the list — once that old day was a month
        back. It stays while it is to come: through the saved sitemap list, a re-read sitemap and the calendar
        fallback. An event that is over leaves the cache as before, and so does one that started long ago."""
        moved, over = GV + "2026-09-12/fall-roundup", GV + "2026-09-12/district-workshop"
        series = GV + "2026-08-01/summer-series"
        web = FakeWeb({moved: page("2027-02-12", "2027-02-14", "February 12, 2027 - February 14, 2027", "Hotel, Tyler, TX"),
                       over: page("2026-09-12", None, "September 12, 2026", "Iglesia, Dallas, TX"),
                       series: page("2026-08-01", "2027-06-30", "August 1, 2026 - June 30, 2027", "Club, Plano, TX"),
                       ZOOM: fx("lv-event-zoom.html")})
        listed = lambda env: {i["url"] for i in env["items"]}       # noqa: E731
        env = self.run_on(date(2026, 8, 1), web)
        self.assertTrue({moved, over, series} <= listed(env))
        env = self.run_on(date(2026, 9, 10), web)
        self.assertTrue({moved, over} <= listed(env))
        env = self.run_on(date(2026, 11, 28), web)                  # the sitemap's saved list (its lastmod is the same)
        self.assertIn(moved, listed(env))
        self.assertIn(moved, env["cache"])
        self.assertIn(moved, env["sitemap"]["pages"][next(iter(env["sitemap"]["pages"]))]["events"])
        self.assertNotIn(over, env["cache"], "an event that is over leaves the cache")
        self.assertNotIn(series, listed(env), "an event that started months ago leaves as before (LONG_EVENT_DAYS)")
        web.pages[GV + "2027-01-15/new-event"] = page("2027-01-15", None, "January 15, 2027", "Hall, Dallas, TX")
        env = self.run_on(date(2026, 12, 1), web)                   # a new lastmod: the sitemap page is read again
        self.assertIn(moved, listed(env))
        web.sitemap = False
        env = self.run_on(date(2026, 12, 2), web)
        self.assertEqual(env["stats"]["discovery"], "calendar")
        self.assertIn(moved, listed(env), "kept from the cache on a partial day")
        urls, _err = E.discover_from_calendars(FakeWeb(), date(2026, 12, 1), {LV + "2026-10-22/taller-mensual-lv"})
        self.assertEqual(urls, {ZOOM, LONGVIEW}, "a calendar listing in `keep` is found whatever its date")
        # once it is over, it leaves
        web.sitemap = True
        env = self.run_on(date(2027, 2, 15), web)
        self.assertNotIn(moved, listed(env))
        self.assertNotIn(moved, env["cache"])

    def test_a_page_that_names_no_charset_is_read_as_utf8(self):
        """(round 39, N5-7) `requests` reads a "text/html" answer that names no charset as ISO-8859-1: a Spanish title
        became "REUNIÃ\x93N". The page is read as UTF-8 then — and in the charset it names when it names one."""
        import requests

        def answer(text: str, ctype: str, enc: str = "utf-8") -> requests.Response:
            r = requests.Response()
            r.status_code, r._content = 200, text.encode(enc)
            r.headers["Content-Type"] = ctype
            r.encoding = requests.utils.get_encoding_from_headers(r.headers)       # as requests does
            return r

        title = "XLII REUNIÓN DE A.A. ZONA NORTE DE TEXAS — Convención"
        html = page("2027-01-29", "2027-01-31", "Enero 29, 2027 - Enero 31, 2027", "Centro, Longview, TX").replace(
            "Roundup", title)
        self.assertEqual(common.response_text(answer(html, "text/html")).count("REUNIÓN"), 2)
        self.assertIn("Viña", common.response_text(answer("<p>Viña</p>", "text/html; charset=ISO-8859-1", "latin-1")))

        class Web(FakeWeb):
            def get(self, url: str, **kw):
                self.requests_made += 1
                return answer(self.pages[url], "text/html") if url in self.pages else self.Resp(404)

        env = self.run_on(date(2026, 10, 1), Web({LONGVIEW: html}))
        self.assertEqual([i["title"] for i in env["items"]], [title])

    def test_the_calendar_fallback_keeps_a_running_long_event(self):
        long_url = GV + "2026-10-01/week-long-retreat"
        text = page("2026-10-01", "2026-10-08", "October 1, 2026 - October 8, 2026", "Retreat Center, Tyler, TX")
        web = FakeWeb({long_url: text, ZOOM: fx("lv-event-zoom.html")})
        self.run_on(date(2026, 9, 30), web)
        web.sitemap = False                                # the calendar page does not list it
        env = self.run_on(date(2026, 10, 6), web)
        self.assertEqual(env["stats"]["discovery"], "calendar")
        self.assertIn(long_url, {i["url"] for i in env["items"]})


if __name__ == "__main__":
    unittest.main()
