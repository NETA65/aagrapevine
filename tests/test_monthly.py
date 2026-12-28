"""The Monthly toolkit (/monthly/): eleventy/filters/monthly.js builds it, src/_i18n/monthly.json words it,
src/pages/monthly.njk (the hub) and monthly-month.njk (one page per month) show it, src/assets/js/monthly.js
keeps it true between builds.

  * Strings   — every monthly.* text in English AND Spanish with the same {placeholders}; the site's
                wording rules; every key the templates, the poster and the model ask for exists.
  * Model     — one month's PLAN (monthModel) on a small October 2026 data set, "now" fixed: the dates in
                order with their "over" instant and link, the outside calendar's events, the La Viña issue
                and the Grapevine theme after the magazines' next issues are synced, deadlines and Book of
                the Month offers.
  * Now       — what is LIVE in the current month (monthNow): the next committee meeting, the next issue
                already online, the pointers (daily quote, What's New, the bulletin, Instagram, the
                subscription price, the Grapevine meetings count).
  * IssueLinks — the month's issues on the site: story counts and the /read/ links (monthIssueLinks).
  * Message   — the month as a WhatsApp / e-mail text (monthMessage), one language or both.
  * Templates / Browser — the pages' structure and the browser code's contract (read as text).
  * RealData  — every month of the window, both languages, from the repository's own data.
  * MachineThemes — a machine-translated theme is marked as one (the model's machine / orig, the message's
                original words and note, the pages' marks); Spanish words in the middle of a line.
  * PosterNote — the Spanish poster's "translated automatically" note sits beside the italic originals it explains
                (under Grapevine's deadlines, else under the theme), once — never under La Viña's own topics.
  * PosterEveryDate — round 26b: every date of the month on the poster, in each of the six layouts and both
                languages (no "+N more on the website"); its blocks name the columns they may move to and their place
                in the reading order (the page's fit, src/assets/js/monthly.js); the share picture and the PNG wait
                for the fit.
  * MonthCalendar — "Add this month's dates to my calendar": the month's .ics file (monthIcs) — RFC 5545
                as /events.ics writes it, the same UIDs, the story deadlines as all-day entries.
  * PastMonths — the 12 months before keep a redirect page for printed posters' QR codes, out of the sitemap.
  * HubPosters / Print — the hub shows the months in miniature (no full poster); the poster's print page
                is named, never the whole site's.

The Model, Now, IssueLinks, Message and RealData checks run the JavaScript with Node.js (tests/nodejs.py,
I18N_STRICT=1) and are skipped without Node.js or the site's npm packages.

    python -m unittest tests.test_monthly -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import glob
import html
import json
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

NOW_A = "2026-10-05T17:00:00Z"        # Monday, October 5, 2026, noon in Texas
NOW_B = "2026-10-22T06:00:00Z"        # 1 AM on October 22: the October committee meeting is over
PLACEHOLDER = re.compile(r"\{(\w+)\}")
SITE = {"url": "https://example.org/site", "title": "Grapevine / La Viña",
        "meeting": {"week_of_month": 3, "weekday": "wednesday", "start": "19:00", "end": "20:00", "platform": "Zoom"},
        "recurring_events": []}


def i18n_all() -> dict:
    out = {}
    for f in sorted(glob.glob(str(ROOT / "src" / "_i18n" / "*.json"))):
        out.update(json.loads(Path(f).read_text(encoding="utf-8")))
    return out


# ------------------------------------------------------------------ a small data set (October 2026)
def item(iid: str, kind: str, **kw) -> dict:
    it = {"id": iid, "kind": kind, "status": kw.pop("status", "ok"), "title": kw.pop("title", iid),
          "url": kw.pop("url", f"https://example.com/{iid}"), "date": kw.pop("date", None), "lang": kw.pop("lang", "en"),
          "category": kw.pop("category", None), "source": kw.pop("source", "committee"), "extra": kw.pop("extra", {}),
          "i18n": kw.pop("i18n", {}), "machine": []}
    it.update(kw)
    return it


def event(iid: str, start: str, end: str | None, title: str, **kw) -> dict:
    extra = {"start": start, "end": end, **kw.pop("extra", {})}
    return item(iid, "event", date=start, title=title, extra=extra,
                i18n={"title": {"en": title, "es": kw.pop("title_es", f"ES {title}")}}, **kw)


def story(iid: str, pub: str, key: str, free: bool = False, **ex) -> dict:
    labels = {"gv:2026-10": ("October 2026", "Octubre 2026"), "gv:2026-11": ("November 2026", "Noviembre 2026"),
              "lv:2026-09": ("September / October 2026", "Septiembre / Octubre 2026")}[f"{pub}:{key}"]
    themes = {"gv:2026-10": {"en": "Loneliness", "es": "Soledad"}, "gv:2026-11": {"en": "Classic Grapevine", "es": "Grapevine clásica"},
              "lv:2026-09": {"en": "Service in AA", "es": "Servicio en AA"}}[f"{pub}:{key}"]
    return item(iid, "article", source="grapevine" if pub == "gv" else "lavina", category=pub, date=f"{key}-01",
                extra={"publication": pub, "issue_key": key, "issue_label": labels[1] if pub == "lv" else labels[0],
                       "issue_theme": themes["es" if pub == "lv" else "en"], "free": free,
                       "issue_url": f"https://example.com/issue/{pub}-{key}", "pub_date": f"{key}-01", **ex},
                i18n={"title": {"en": iid, "es": iid}, "issue_label": {"en": labels[0], "es": labels[1]}, "issue_theme": themes})


def full_db() -> dict:
    return {
        "events": {"items": [
            event("ev:ws-oct3", "2026-10-03T19:00:00Z", "2026-10-03T22:00:00Z", "Grapevine Writing Workshop — Arlington",
                  url="https://neta65.org/event/arlington", extra={"city": "Arlington"}),
            # a timed event without an end: over one hour after it starts — every page's rule (committee.js
            # eventSpan): 11:30 AM CDT → 12:30 PM CDT, 17:30 UTC
            event("ev:talk", "2026-10-05T16:30:00Z", None, "Service talk", url="https://neta65.org/event/talk"),
            event("ev:rec:2026-10-10", "2026-10-10T22:00:00Z", "2026-10-11T01:00:00Z", "GV/LV booth at CityWide Dallas",
                  category="recurring", url="https://citywidedallasaa.org", extra={"recurring": True, "series": "citywide", "city": "Dallas"}),
            event("ev:gone", "2026-10-12T19:00:00Z", None, "Cancelled workshop", status="gone"),
            event("ev:ws-oct17", "2026-10-18T00:00:00Z", "2026-10-18T02:00:00Z", "La Viña Recording Workshop — Duncanville",
                  url="https://neta65.org/event/duncanville", extra={"city": "Duncanville"}),
            event("ev:committee:2026-10-21", "2026-10-22T00:00:00Z", "2026-10-22T01:00:00Z", "Committee meeting",
                  category="committee", url="/meetings/", extra={"recurring": True, "location": "Zoom"}),
            event("ev:feed", "2026-10-24T15:00:00Z", "2026-10-24T17:00:00Z", "NETA 65 Service Workshop", source="calendar",
                  category="neta65", url="https://neta65.org/event/service", extra={"city": "Plano"}),
            event("ev:assembly", "2026-10-30", "2026-11-01", "Fall Assembly", extra={"all_day": True, "tentative": True, "city": "Tyler"}),
            event("ev:rec:2026-11-14", "2026-11-14T23:00:00Z", "2026-11-15T02:00:00Z", "GV/LV booth at CityWide Dallas",
                  category="recurring", url="https://citywidedallasaa.org", extra={"recurring": True, "series": "citywide", "city": "Dallas"}),
        ]},
        "editorial": {"items": [
            item("ed:gv:2026-10", "topic", title="Dealing with Loneliness", source="grapevine",
                 extra={"publication": "gv", "issue_key": "2026-10", "deadline": "2026-03-01"}),
            item("ed:gv:2027-05", "topic", title="Fun in Sobriety", source="grapevine",
                 extra={"publication": "gv", "issue_key": "2027-05", "deadline": "2026-10-01"}),
            item("ed:gv:2027-06", "topic", title="Emotional Sobriety", source="grapevine",
                 extra={"publication": "gv", "issue_key": "2027-06", "deadline": "2026-10-15"},
                 i18n={"title": {"en": "Emotional Sobriety", "es": "Sobriedad emocional"}}),
            item("ed:gv:2027-07", "topic", title="Prison Issue", source="grapevine",
                 extra={"publication": "gv", "issue_key": "2027-07", "deadline": "2026-11-01"}),
        ] + [item(f"ed:lv:t{i}", "topic", title=f"Tema {i}", lang="es", source="lavina", extra={"publication": "lv", "evergreen": True},
                  i18n={"title": {"en": f"Topic {i}", "es": f"Tema {i}"}}) for i in range(4)]},
        # issues[] has already moved on to the NEXT issues (synced late in October): October keeps its
        # Grapevine theme and its La Viña issue from the stories
        "articles": {"issues": [
            {"id": "gv:2026-11", "publication": "gv", "key": "2026-11", "label": "November 2026", "theme": "Classic Grapevine",
             "url": "https://www.aagrapevine.org/magazine-issue/november-2026",
             "i18n": {"theme": {"en": "Classic Grapevine", "es": "Grapevine clásica"}, "label": {"en": "November 2026", "es": "Noviembre 2026"}}},
            {"id": "lv:2026-11", "publication": "lv", "key": "2026-11", "label": "Noviembre / Diciembre 2026", "theme": "Navidad sobria",
             "url": "https://www.aalavina.org/edicion/noviembre-diciembre-2026",
             "i18n": {"theme": {"en": "A sober Christmas", "es": "Navidad sobria"},
                      "label": {"en": "November / December 2026", "es": "Noviembre / Diciembre 2026"}}},
        ], "items": [
            story("gv:o1", "gv", "2026-10", free=True), story("gv:o2", "gv", "2026-10"), story("gv:o3", "gv", "2026-10"),
            story("gv:n1", "gv", "2026-11"),
            story("lv:s1", "lv", "2026-09"), story("lv:s2", "lv", "2026-09", free=True),
        ]},
        "weekly_open": {"items": [
            item("weekly_open", "meeting", title="Grapevine Weekly Open AA Meeting", source="grapevine",
                 i18n={"title": {"en": "Grapevine Weekly Open AA Meeting", "es": "Grapevine Weekly Open AA Meeting"},
                       "when": {"en": "Wednesdays at 11:00 AM Central", "es": "Los miércoles a las 11:00 a. m. (hora del Centro)"}}),
            item("weekly_open_lv", "meeting", title="Reunión Abierta de La Viña", source="lavina", lang="es", extra={"starts": "2026-11-05"},
                 i18n={"title": {"en": "La Viña Open Meeting", "es": "Reunión Abierta de La Viña"},
                       "when": {"en": "Thursdays at 11:00 AM Central", "es": "Los jueves a las 11:00 a. m. (hora del Centro)"}}),
        ]},
        "shop": {"botm": [
            {"id": "botm:gv", "pub": "gv", "title": "No Matter What", "discount_pct": 20, "starts": "2026-09-15", "ends": "2026-10-14", "lang": "en"},
            {"id": "botm:lv", "pub": "lv", "title": "Frente a Frente", "discount_pct": 20, "starts": "2026-09-15", "ends": "2026-10-14", "lang": "es"},
        ], "subscriptions": [{"pub": "gv", "region": "us", "plans": [{"type": "digital", "term_months": 1, "price": 2.99},
                                                                    {"type": "print", "term_months": 12, "price": 36.0}]}]},
        "quote": {"items": [{"id": "quote:gv", "pub": "gv", "text": "One day at a time.", "url": "https://www.aagrapevine.org/daily-quote",
                             "date": "2026-10-04"}]},
        "instagram": {"profiles": {"gv": {"username": "alcoholicsanonymous_gv"}, "lv": {"username": "@alcoholicosanonimos_lv"}}},
        "whatsnew": {"items": [
            {"id": "wn:sep", "status": "ok", "wn_date": "2026-09-30T12:00:00Z"},
            {"id": "wn:1", "status": "ok", "wn_date": "2026-10-01T12:00:00Z"},
            {"id": "wn:2", "status": "ok", "wn_date": "2026-10-04T12:00:00Z"},
            {"id": "wn:later", "status": "ok", "wn_date": "2026-10-07T12:00:00Z"},
            {"id": "wn:gone", "status": "gone", "wn_date": "2026-10-02T12:00:00Z"},
        ]},
        "announcements": {"items": [
            item("ann:pinned", "announcement", title="Pinned post", date="2026-10-02", extra={"pinned": True, "slug": "pinned-post"}),
            item("ann:new", "announcement", title="Newest post", date="2026-10-04", extra={"slug": "newest-post"}),
            item("ann:expired", "announcement", title="Expired post", date="2026-10-01", extra={"expires": "2026-10-03"}),
        ]},
        "meetings": {"items": [{"id": f"m{i}", "day": i % 7, "time": "19:00", "in_area": i < 3, "attendance": "in_person", "name": f"Group {i}",
                                "city": f"City {i}"} for i in range(5)]},
        "audio_project": {"gv": {"phone": "(559) 726-1216", "tel": "+15597261216"}, "lv": {"phone": "(559) 670-1601", "tel": "+15596701601"}},
    }


CARRY = {
    "ways": [{"id": "newcomer", "icon": "hand-heart", "title": {"en": "Give it to a newcomer", "es": "Dale un ejemplar a un recién llegado"},
              "text": {"en": "x", "es": "x"}},
             {"id": "group-topic", "icon": "messages-square", "title": {"en": "Bring it to your group", "es": "Llévala a tu grupo"},
              "text": {"en": "x", "es": "x"}}],
    "tips": {"2026-10": [{"way": "newcomer", "text": {"en": "So many newcomers feel isolated.", "es": "Muchos recién llegados se sienten aislados."}},
                         {"way": "group-topic", "text": {"en": "Members rarely raise this topic.", "es": "Los miembros rara vez sacan este tema."}}]},
}
CARRY["wayById"] = {w["id"]: w for w in CARRY["ways"]}

# Build the models, the live extras, the issue links and the messages with the site's own code.
JS = r"""
const M = await imp("eleventy/filters/monthly.js");
const conf = await imp("eleventy.config.js");
const t = (k, l, v) => conf.translateKey(k, l, v);
const { db, site, carry } = input;
const res = {};
for (const [name, now, key] of input.runs) {
  const d = new Date(now);
  const mm = { en: M.monthModel(key, db, carry, site, "en", d), es: M.monthModel(key, db, carry, site, "es", d) };
  const nw = { en: M.monthNow(db, site, "en", d), es: M.monthNow(db, site, "es", d) };
  const iss = { en: M.monthIssueLinks(db, mm.en), es: M.monthIssueLinks(db, mm.es) };
  const msg = {};
  for (const langs of [["en"], ["es"], ["en", "es"], ["es", "en"]])
    for (const style of ["whatsapp", "email"]) msg[`${langs.join("+")}:${style}`] = M.monthMessage({ mm, nw, iss }, langs, style, site, t);
  res[name] = { mm, nw, iss, msg };
}
out(res);
"""


def run(case: unittest.TestCase, runs: list[tuple[str, str, str]], db: dict | None = None) -> dict:
    return run_js(case, JS, data={"db": db or full_db(), "site": SITE, "carry": CARRY, "runs": runs})


class Strings(unittest.TestCase):
    def test_monthly_strings_in_both_languages(self):
        strings = json.loads((ROOT / "src" / "_i18n" / "monthly.json").read_text(encoding="utf-8"))
        for key, v in strings.items():
            with self.subTest(key=key):
                self.assertTrue(v.get("en", "").strip() and v.get("es", "").strip(), key)
                self.assertEqual(sorted(PLACEHOLDER.findall(v["en"])), sorted(PLACEHOLDER.findall(v["es"])), key)
                for lang in ("en", "es"):
                    # "documents", never "PDF"; the site never describes how it updates itself
                    self.assertNotRegex(v[lang], r"\bPDFs?\b|crawl|scrap|robot|\bbots?\b", key)

    def test_put_it_to_work_never_says_donate(self):
        """config/carry.yml ("Put this issue to work": the month pages and the poster's tips) never asks for a
        donation: Grapevine and La Viña take none (a gift subscription is a purchase) — the booth's rule,
        tests/test_booth_csv.py. Every text in the file, English and Spanish."""
        # config/carry.yml as the committee keeps it — left to the Code check (scripts/ops/gate_tests.py
        # CONTENT_TESTS: a donation word there must never keep the site from updating)
        import yaml
        data = yaml.safe_load((ROOT / "config" / "carry.yml").read_text(encoding="utf-8"))
        texts: list[tuple[str, str]] = []

        def walk(node, where):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, f"{where}.{k}")
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{where}[{i}]")
            elif isinstance(node, str):
                texts.append((where, node))

        walk(data, "carry")
        self.assertGreater(len([w for w, _t in texts if ".tips." in w]), 100)
        refused = re.compile(r"\w*donat\w*|donaci\w*|donativ\w*", re.I)
        self.assertEqual([f"{w}: {t}" for w, t in texts if refused.search(t)], [])

    def test_every_key_asked_for_exists(self):
        strings = i18n_all()
        used = set()
        files = ["src/pages/monthly.njk", "src/pages/monthly-month.njk", "src/_includes/macros/monthly.njk",
                 "eleventy/filters/monthly.js", "src/pages/digest.njk", "eleventy/filters/community.js"]
        key_re = re.compile(r"[\"']((?:monthly|report|read|community|committee|home|shop|nav|common|media)\.[a-z0-9_]+(?:\.[a-z0-9_]+)*)[\"']")
        for f in files:
            used |= set(key_re.findall((ROOT / f).read_text(encoding="utf-8")))
        used = {k for k in used if not k.endswith(("_", "."))}               # a key built from parts ("community.lang_name_" + l)
        missing = sorted(k for k in used if k not in strings)
        self.assertEqual(missing, [])
        for k in sorted(used):
            self.assertTrue(strings[k].get("en") and strings[k].get("es"), k)
        self.assertIn("monthly.msg_footer", used)                        # the message's words are among them


class Model(unittest.TestCase):
    def setUp(self):
        self.r = run(self, [("a", NOW_A, "2026-10")])["a"]

    def test_the_dates_of_the_month(self):
        m = self.r["mm"]["en"]
        self.assertEqual([d["id"] for d in m["dates"]], ["ev:ws-oct3", "ev:talk", "ev:rec:2026-10-10", "ev:ws-oct17", "ev:committee:2026-10-21",
                                                        "ev:feed", "ev:assembly"])      # the outside calendar's event too; never a gone one
        by = {d["id"]: d for d in m["dates"]}
        self.assertEqual([d["id"] for d in m["dates"] if d["past"]], ["ev:ws-oct3"])  # over by an instant, not a day
        self.assertEqual((by["ev:committee:2026-10-21"]["href"], by["ev:committee:2026-10-21"]["external"]), ("/meetings/#committee-meeting", False))
        self.assertEqual(by["ev:committee:2026-10-21"]["overAt"], "2026-10-22T01:00:00.000Z")
        # (since round 37 an event's own page — eleventy/filters/event-links.js: a series' date its series' page,
        # here — no series in SITE's settings — the date's own; never its outside page any more, its page links there)
        self.assertEqual((by["ev:rec:2026-10-10"]["href"], by["ev:rec:2026-10-10"]["external"]), ("/events/ev-rec-2026-10-10/", False))
        self.assertEqual((by["ev:feed"]["category"], by["ev:feed"]["kind"]), ("neta65", "event"))
        # the place once: the city after the title only when the title does not already name it (the page's
        # row, the poster and the message)
        self.assertEqual({k: (by[k]["city"], by[k]["place"]) for k in ("ev:ws-oct3", "ev:rec:2026-10-10", "ev:feed", "ev:assembly", "ev:talk")},
                         {"ev:ws-oct3": ("Arlington", ""), "ev:rec:2026-10-10": ("Dallas", ""), "ev:feed": ("Plano", "Plano"),
                          "ev:assembly": ("Tyler", "Tyler"), "ev:talk": ("", "")})
        self.assertEqual(self.r["mm"]["es"]["dates"][0]["place"], "", "the Spanish title names it too")
        # an all-day event: over at midnight Central after its last day (November 1: daylight saving ends)
        self.assertEqual(by["ev:assembly"]["overAt"], "2026-11-02T06:00:00.000Z")
        self.assertEqual(by["ev:assembly"]["range"], "Oct 30–Nov 1")
        # a timed event without an end is over one hour after it starts (the rule of /events/ and the home page
        # too): the talk began half an hour before NOW_A (noon CDT) and is not over yet; its time has no end
        self.assertEqual((by["ev:talk"]["overAt"], by["ev:talk"]["past"], by["ev:talk"]["time"]),
                         ("2026-10-05T17:30:00.000Z", False, "11:30 AM"))
        self.assertEqual(by["ev:ws-oct17"]["time"], "7–9 PM")                       # a no-break space: never split

    def test_deadlines_and_book_of_the_month(self):
        m = self.r["mm"]["en"]
        self.assertEqual([(d["id"], d["overAt"]) for d in m["deadlines"]],
                         [("ed:gv:2027-06", "2026-10-16T05:00:00.000Z"), ("ed:gv:2027-07", "2026-11-02T06:00:00.000Z")])
        self.assertEqual([(b["id"], b["overAt"], b["past"]) for b in m["botm"]],
                         [("botm:gv", "2026-10-15T05:00:00.000Z", False), ("botm:lv", "2026-10-15T05:00:00.000Z", False)])

    def test_the_issues_after_the_next_ones_are_synced(self):
        en, es = self.r["mm"]["en"], self.r["mm"]["es"]
        # the Grapevine theme: the one the issue's stories carry, not the editorial calendar's call for stories
        self.assertEqual((en["gv"]["theme"], es["gv"]["theme"]), ("Loneliness", "Soledad"))
        self.assertEqual(en["gv"]["url"], "https://example.com/issue/gv-2026-10")
        # La Viña's September / October issue, from its stories (issues[] only has November / December now) — named
        # from its key in the site's one style for La Viña's issues (the stories' own label is "September / October")
        # (round 50: `out` — its stories are on the site)
        self.assertEqual(en["lv"], {"key": "2026-09", "theme": "Service in AA", "themeLang": "en", "machine": False, "orig": "",
                                    "label": "September–October 2026", "url": "https://example.com/issue/lv-2026-09", "cover": "",
                                    "out": True})
        self.assertEqual((es["lv"]["theme"], es["lv"]["themeLang"], es["lv"]["label"]), ("Servicio en AA", "es", "Septiembre–Octubre 2026"))


class Now(unittest.TestCase):
    def setUp(self):
        self.r = run(self, [("a", NOW_A, "2026-10"), ("b", NOW_B, "2026-10")])

    def test_the_next_committee_meeting(self):
        nc = self.r["a"]["nw"]["en"]["nextCommittee"]
        self.assertEqual((nc["ymd"], nc["thisMonth"], nc["time"], nc["zone"], nc["platform"], nc["overAt"]),
                         ("2026-10-21", True, "7–8 PM", "Central", "Zoom", "2026-10-22T01:00:00.000Z"))
        # once October's is over: November's, worked out from the rule (events.json has no record of it)
        nb = self.r["b"]["nw"]["en"]["nextCommittee"]
        self.assertEqual((nb["ymd"], nb["thisMonth"], nb["dayLabel"]), ("2026-11-18", False, "Nov 18"))
        self.assertEqual(self.r["b"]["nw"]["es"]["nextCommittee"]["dayLabel"], "18 de noviembre")

    def test_the_pointers(self):
        en, es = self.r["a"]["nw"]["en"], self.r["a"]["nw"]["es"]
        self.assertTrue(en["quote"])                                           # the home page shows a quote of Oct 4
        self.assertEqual([p["username"] for p in en["instagram"]], ["alcoholicsanonymous_gv", "alcoholicosanonimos_lv"])
        self.assertEqual([p["username"] for p in es["instagram"]], ["alcoholicosanonimos_lv", "alcoholicsanonymous_gv"])
        self.assertEqual((en["news"]["n"], en["news"]["sinceLabel"], es["news"]["sinceLabel"]), (2, "Oct 1", "1 de octubre"))
        # "the newest:" is the newest post by its day (Oct 4) — not the pinned one /bulletin/ lists first (Oct 2)
        self.assertEqual((en["bulletin"]["n"], en["bulletin"]["top"]), (2, {"title": "Newest post", "href": "/bulletin/#newest-post"}))
        self.assertEqual((en["subsFrom"], en["gvm"]), (2.99, {"inArea": 3, "nearby": 2}))
        self.assertEqual(en["audio"]["lv"], {"phone": "(559) 670-1601", "tel": "+15596701601"})

    def test_the_newest_bulletin_post(self):
        # a post dated Oct 1 but scheduled for Oct 5 (publish:) appeared that morning: it is the newest; on the
        # same day, /bulletin/'s order decides (the pinned post first)
        db = full_db()
        db["announcements"]["items"].append(item("ann:sched", "announcement", title="Scheduled post", date="2026-10-01",
                                                 extra={"publish": "2026-10-05", "slug": "scheduled-post"}))
        top = run(self, [("a", NOW_A, "2026-10")], db)["a"]["nw"]["en"]["bulletin"]
        self.assertEqual((top["n"], top["top"]["title"]), (3, "Scheduled post"))
        db = full_db()
        db["announcements"]["items"][0]["date"] = "2026-10-04"            # the pinned post, the same day as the newest
        top = run(self, [("a", NOW_A, "2026-10")], db)["a"]["nw"]["en"]["bulletin"]["top"]
        self.assertEqual(top["title"], "Pinned post")

    def test_a_stale_quote_is_not_pointed_to(self):
        db = full_db()
        db["quote"]["items"][0]["date"] = "2026-10-01"                         # the magazine stopped: 4 days old
        self.assertFalse(run(self, [("a", NOW_A, "2026-10")], db)["a"]["nw"]["en"]["quote"])

    def test_the_next_issues_already_online(self):
        en, es = self.r["a"]["nw"]["en"]["outNext"], self.r["a"]["nw"]["es"]["outNext"]
        self.assertEqual(en, [
            {"pub": "gv", "theme": "Classic Grapevine", "machine": False, "issue": "November 2026", "monthKey": "2026-11",
             "monthLabel": "November 2026", "monthUrl": "/monthly/2026-11/"},
            {"pub": "lv", "theme": "A sober Christmas", "machine": False, "issue": "November–December 2026", "monthKey": "2026-11",
             "monthLabel": "November 2026", "monthUrl": "/monthly/2026-11/"}])
        self.assertEqual([o["pub"] for o in es], ["lv", "gv"])
        self.assertEqual(es[0]["issue"], "noviembre–diciembre de 2026")


class RuleBuiltDates(unittest.TestCase):
    """The dates the toolkit works out itself: a monthly series' months past the dates events.json lists (its
    `months_ahead`), and the committee meeting of a month events.json has no record of. The settings are read
    the way the daily sync reads them (eleventy.config.js monthlyRule): any spelling the sync accepts gives the
    sync's date and time — never a build that stops, a booth on a Wednesday, a missing booth or "5–8 AM"; the
    series' own rule is the one build_data wrote into events.json (extra.rule)."""

    JS = r"""
const M = await imp("eleventy/filters/monthly.js");
const C = await imp("eleventy/filters/community.js");
const res = {};
for (const [name, site, key, noRule] of input.runs) {
  const db = JSON.parse(JSON.stringify(input.db));
  if (noRule) for (const e of db.events.items) delete e.extra.rule;       // data from before extra.rule
  try {
    const m = M.monthModel(key, db, {}, site, "en", new Date(input.now));
    // (the times keep the site's no-break space before "PM": compared here as a plain space)
    res[name] = m.dates.filter((d) => d.kind !== "event").map((d) => `${d.kind} ${d.chip.wd}, ${d.dayLabel} · ${d.time.replace(/\u00a0/g, " ")} · ${d.overAt}`);
  } catch (e) { res[name] = "throws " + e.message; }
}
// the monthly digest's committee meeting of September (community.js monthEventsHeld → meetingByRule)
try {
  res.digest = C.monthEventsHeld({ events: { items: [] } }, { key: "2026-09", first: "2026-09-01", last: "2026-09-30" },
    { meeting: { start: "7pm", end: "8pm" } }, Date.parse("2026-10-01T15:00:00Z")).map((e) => [e.id, e.extra.start, e.extra.end]);
} catch (e) { res.digest = "throws " + e.message; }
out(res);
"""
    BOOTH = {"key": "citywide-dallas", "title": "GV/LV booth at CityWide Dallas", "week_of_month": 2, "weekday": "saturday",
             "start": "17:00", "end": "20:00", "skip_dates": []}
    MEETING = {"week_of_month": 3, "weekday": "wednesday", "start": "19:00", "end": "20:00", "platform": "Zoom"}

    def db(self) -> dict:
        # events.json lists the booth's next two dates (months_ahead: 2), with the rule build_data read
        rule = {"week_of_month": 2, "weekday": "saturday", "start": "17:00", "end": "20:00"}
        return {"events": {"items": [
            event(f"ev:recurring:citywide-dallas:{d}", s, e, "GV/LV booth at CityWide Dallas", category="recurring",
                  url="https://citywidedallasaa.org", extra={"recurring": True, "series": "citywide-dallas", "city": "Dallas", "rule": rule})
            for d, s, e in (("2026-10-10", "2026-10-10T22:00:00Z", "2026-10-11T01:00:00Z"),
                            ("2026-11-14", "2026-11-14T23:00:00Z", "2026-11-15T02:00:00Z"))]}}

    def run_rules(self, runs: list) -> dict:
        return run_js(self, self.JS, data={"db": self.db(), "now": NOW_A, "runs": runs})

    def test_a_later_months_booth_whatever_the_spelling(self):
        want = ["recurring Sat, Apr 10 · 5–8 PM · 2027-04-11T01:00:00.000Z", "committee Wed, Apr 21 · 7–8 PM · 2027-04-22T01:00:00.000Z"]
        spellings = {
            "as written": {}, "key with spaces": {"key": "CityWide Dallas"}, "key in capitals": {"key": "CityWide-Dallas"},
            "plural day": {"weekday": "Saturdays"}, "Spanish day": {"weekday": "sábado"}, "a word": {"week_of_month": "second"},
            "2nd": {"week_of_month": "2nd"}, "5pm": {"start": "5pm", "end": "8pm"}, "5:00 PM": {"start": "5:00 PM", "end": "8:00 PM"},
            "5 PM": {"start": "5 PM", "end": "8 PM"},
        }
        runs = []
        for name, change in spellings.items():
            site = {"meeting": self.MEETING, "recurring_events": [dict(self.BOOTH, **change)]}
            runs += [[name, site, "2027-04", False], [name + " (no extra.rule)", site, "2027-04", True]]
        # the same key twice: the sync keeps the first entry — one booth, not two
        runs.append(["twice", {"meeting": self.MEETING, "recurring_events": [self.BOOTH, dict(self.BOOTH, title="Again")]}, "2027-04", False])
        got = self.run_rules(runs)
        for name, _, _, _ in runs:
            with self.subTest(settings=name):
                self.assertEqual(got[name], want)

    def test_the_end_and_the_skip_dates(self):
        site = lambda **ch: {"meeting": self.MEETING, "recurring_events": [dict(self.BOOTH, **ch)]}
        no_end = {k: v for k, v in self.BOOTH.items() if k != "end"}
        got = self.run_rules([
            # no end (or one not after the start): one hour, as build_data makes it (MonthlyRule.span)
            ["no end", {"meeting": self.MEETING, "recurring_events": [no_end]}, "2027-04", True],
            ["end before start", site(end="8:00"), "2027-04", True],
            # one skip date written without brackets, as the sync reads it (check_skip_dates)
            ["skip one", site(skip_dates="2027-04-10"), "2027-04", False],
            ["skip list", site(skip_dates=["2027-04-10"]), "2027-04", False],
            ["skip another month", site(skip_dates="2027-05-08"), "2027-04", False],
            # an end earlier on the clock, at most 12 hours later: the next morning (meeting.py overnight)
            ["overnight", site(start="22:00", end="01:00"), "2027-04", True],
        ])
        self.assertEqual(got["overnight"][0], "recurring Sat, Apr 10 · 10 PM–1 AM · 2027-04-11T06:00:00.000Z")
        self.assertEqual(got["no end"][0], "recurring Sat, Apr 10 · 5–6 PM · 2027-04-10T23:00:00.000Z")
        self.assertEqual(got["end before start"][0], "recurring Sat, Apr 10 · 5–6 PM · 2027-04-10T23:00:00.000Z")
        for name in ("skip one", "skip list"):
            self.assertEqual([r for r in got[name] if r.startswith("recurring")], [], name)
        self.assertEqual(got["skip another month"][0], "recurring Sat, Apr 10 · 5–8 PM · 2027-04-11T01:00:00.000Z")

    def test_the_committee_meeting_rule(self):
        runs = []
        timeless = {k: v for k, v in self.MEETING.items() if k not in ("start", "end")}
        for name, meeting in {
            "7pm": {"start": "7pm", "end": "8pm"}, "7:00 PM": {"start": "7:00 PM", "end": "8:00 PM"}, "19": {"start": 19, "end": 20},
            # no end, or one that is not after the start: a one-hour meeting (as on /events/ and /meetings/)
            "18:30": {"start": "18:30"}, "20:30 / 20:00": {"start": "20:30", "end": "20:00"},
            "sábado / third": {"weekday": "sábado", "week_of_month": "third"}, "skip": {"skip_dates": "2027-04-21"},
        }.items():
            runs.append([name, {"meeting": dict(timeless, **meeting), "recurring_events": []}, "2027-04", False])
        got = self.run_rules(runs)
        self.assertEqual(got["7pm"], ["committee Wed, Apr 21 · 7–8 PM · 2027-04-22T01:00:00.000Z"])
        self.assertEqual(got["7:00 PM"], got["7pm"])
        self.assertEqual(got["19"], got["7pm"])
        self.assertEqual(got["18:30"], ["committee Wed, Apr 21 · 6:30–7:30 PM · 2027-04-22T00:30:00.000Z"])
        self.assertEqual(got["20:30 / 20:00"], ["committee Wed, Apr 21 · 8:30–9:30 PM · 2027-04-22T02:30:00.000Z"])
        self.assertEqual(got["sábado / third"], ["committee Sat, Apr 17 · 7–8 PM · 2027-04-18T01:00:00.000Z"])
        self.assertEqual(got["skip"], [])
        # the digest: September's meeting from the rule, at 7 PM Central (never a stopped build)
        self.assertEqual(got["digest"], [["ev:committee:2026-09-16", "2026-09-17T00:00:00.000Z", "2026-09-17T01:00:00.000Z"]])


class IssueLinks(unittest.TestCase):
    def test_counts_and_links(self):
        r = run(self, [("oct", NOW_A, "2026-10"), ("nov", NOW_A, "2026-11")])
        oct_en, oct_es = r["oct"]["iss"]["en"], r["oct"]["iss"]["es"]
        self.assertEqual([(i["pub"], i["key"], i["count"], i["free"], i["readHref"]) for i in oct_en],
                         [("gv", "2026-10", 3, 1, "/read/#archive-title"), ("lv", "2026-09", 2, 1, "/read/#archive-title")])
        self.assertEqual([i["pub"] for i in oct_es], ["lv", "gv"])              # La Viña first in Spanish
        self.assertEqual((oct_en[1]["label"], oct_es[0]["label"]), ("September–October 2026", "Septiembre–Octubre 2026"))
        # November: Grapevine's issue is the newest on /read/; La Viña's has no stories yet
        self.assertEqual([(i["pub"], i["count"], i["readHref"]) for i in r["nov"]["iss"]["en"]], [("gv", 1, "/read/#gv-current")])


class Message(unittest.TestCase):
    def setUp(self):
        self.r = run(self, [("a", NOW_A, "2026-10"), ("b", NOW_B, "2026-10"), ("nov", NOW_A, "2026-11")])
        # the texts keep the site's no-break spaces ("La Viña", "7:00 PM"): compared here as plain spaces
        self.plain = {name: {k: v.replace(" ", " ") for k, v in r["msg"].items()} for name, r in self.r.items()}

    def test_every_variant_is_clean(self):
        for name in ("a", "b", "nov"):
            for variant, text in self.r[name]["msg"].items():
                with self.subTest(month=name, variant=variant):
                    self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))
                    self.assertNotRegex(text, r"\{|undefined|NaN|\bnull\b|\b(monthly|report|community|committee|read|shop)\.[a-z_]+")
                    self.assertNotIn("\n\n\n", text)
                    if variant.endswith(":email"):
                        self.assertNotIn("*", text)
                        self.assertNotRegex(text, "[\U0001F300-\U0001FAFF☀-➿]")      # no emoji in an e-mail

    def test_the_english_whatsapp_text(self):
        wa = self.plain["a"]["en:whatsapp"]
        self.assertTrue(wa.startswith("*Grapevine & La Viña · NETA 65 — October 2026*\n_Carry the message_\n\n📖 *In the magazines*\n"))
        heads = ["📖 *In the magazines*", "💡 *Put it to work*", "📅 *Dates in October*", "🔁 *Every week*", "✍️ *Share your story*",
                 "📚 *Book of the Month — 20% off through Oct 14*", "🖼️ The toolkit and poster for October: https://example.org/site/monthly/2026-10/"]
        self.assertEqual([wa.index(h) for h in heads], sorted(wa.index(h) for h in heads))
        for line in ("• Grapevine, October 2026: “Loneliness” — 3 stories · 1 free to read",
                     "• La Viña, September–October 2026 (in Spanish): “Service in AA” — 2 stories · 1 free to read",
                     "  All the stories: https://example.org/site/read/",
                     "• Give it to a newcomer: So many newcomers feel isolated.",
                     "• Sat, Oct 10 · 5–8 PM Central · every month — GV/LV booth at CityWide Dallas",
                     "• Sat, Oct 17 · 7–9 PM Central — La Viña Recording Workshop — Duncanville\n",   # the place once
                     "• Wed, Oct 21 · 7–8 PM Central — Committee meeting (Zoom) — all AA members welcome",
                     "• Sat, Oct 24 · 10 AM–12 PM Central — NETA 65 Service Workshop — Plano",
                     "• Oct 30–Nov 1 · details to be confirmed — Fall Assembly — Tyler",
                     "  How to join the committee meeting: https://example.org/site/meetings/#committee-meeting",
                     "• Grapevine Weekly Open AA Meeting — Wednesdays at 11:00 AM Central, on Zoom",
                     "• Grapevine meetings near you: 3 meetings every week in our Area, plus 2 in nearby areas",
                     "• Oct 15 — “Emotional Sobriety” (Grapevine, June 2027 issue)",
                     "• La Viña — no deadline, in Spanish: “Tema 2”",
                     "🎙️ Record it by phone: Grapevine (559) 726-1216 · La Viña (559) 670-1601",
                     "• “No Matter What” (Grapevine)", "📬 Subscriptions from $2.99 a month: https://example.org/site/shop/#subscriptions"):
            self.assertIn(line, wa)
        self.assertNotIn("Arlington", wa)                   # October 3: over
        self.assertNotIn("Next committee meeting", wa)      # this month's is still to come
        self.assertNotIn("Cancelled", wa)

    def test_late_in_the_month_and_a_later_month(self):
        wa = self.plain["b"]["en:whatsapp"]
        self.assertNotIn("Committee meeting (Zoom)", wa)                                   # October 21 is over
        self.assertIn("• Next committee meeting: Wed, Nov 18 · 7–8 PM Central — Zoom", wa)       # like the rows
        # in the middle of the line, after the colon, the Spanish weekday is lower-case (as the page writes it)
        self.assertIn("• Próxima reunión del comité: mié, 18 de noviembre · 7–8 p. m. (hora del Centro) — Zoom",
                      self.plain["b"]["es:whatsapp"])
        self.assertIn("• Mon, Oct 5 · 11:30 AM Central — Service talk", self.plain["a"]["en:whatsapp"])     # still on at noon
        self.assertNotIn("Service talk", self.plain["b"]["en:whatsapp"])                                 # over by October 22
        self.assertNotIn("Book of the Month", wa)                                           # the offer ended Oct 14
        self.assertIn("📬 Subscriptions from", wa)
        nov = self.plain["nov"]["en:whatsapp"]
        self.assertIn("• Sat, Nov 14 · 5–8 PM Central · every month — GV/LV booth at CityWide Dallas", nov)
        self.assertIn("• Wed, Nov 18 · 7–8 PM Central — Committee meeting (Zoom)", nov)
        # (this data's English title doesn't say the meeting is in Spanish: the line does — round 39, N4-6)
        self.assertIn("• La Viña Open Meeting (in Spanish) — Thursdays at 11:00 AM Central, on Zoom — starting Nov 5", nov)
        for live in ("Grapevine meetings near you", "Subscriptions from", "Next committee meeting"):
            self.assertNotIn(live, nov)                                                     # the live parts: this month only

    def test_spanish_and_bilingual(self):
        es = self.plain["a"]["es:whatsapp"]
        self.assertTrue(es.startswith("*La Viña y Grapevine · NETA 65 — Octubre de 2026*\n_Lleva el mensaje_\n"))
        self.assertLess(es.index("• La Viña, septiembre–octubre de 2026: “Servicio en AA”"), es.index("• Grapevine, octubre de 2026 (en inglés): “Soledad”"))
        self.assertIn("📅 *Fechas de octubre*", es)
        self.assertIn("🎙️ Grábala por teléfono: La Viña (559) 670-1601 · Grapevine (559) 726-1216", es)
        self.assertIn("https://example.org/site/es/monthly/2026-10/", es)
        bi = self.plain["a"]["en+es:whatsapp"]
        self.assertIn("📖 *In the magazines / En las revistas*", bi)
        self.assertIn("  “Soledad”", bi)                                                     # the other language's theme
        self.assertIn("• Oct 15 — “Emotional Sobriety / Sobriedad emocional” (Grapevine, June 2027 issue)", bi)
        mail = self.plain["a"]["es+en:email"]
        self.assertIn("FECHAS DE OCTUBRE / DATES IN OCTOBER\n------------------------------------\n", mail)
        self.assertIn("- Grábala por teléfono:", mail)


class OneEvening(unittest.TestCase):
    """(round 39, P3-6) A timed event that only runs past midnight — 8 PM to 1 AM — is one evening on the month's page, its
    poster and its message, in both languages: no second day and no "Dec 11–12" range (central-time.js spansDays, the
    rule /events/, Home and the event pages use). It is still over at its real end. A weekend (Friday evening to Sunday
    noon) and an all-day event over two days keep their range."""

    def setUp(self):
        db = {"events": {"items": [
            event("ev:late", "2026-12-11T20:00:00-06:00", "2026-12-12T01:00:00-06:00", "Holiday dance", extra={"city": "Dallas"}),
            event("ev:weekend", "2026-12-18T18:00:00-06:00", "2026-12-20T12:00:00-06:00", "Winter retreat"),
            event("ev:two-days", "2026-12-26", "2026-12-27", "Service days", extra={"all_day": True}),
        ]}}
        self.r = run(self, [("dec", "2026-12-01T18:00:00Z", "2026-12")], db=db)["dec"]

    def rows(self, lang: str) -> dict:
        return {d["id"]: d for d in self.r["mm"][lang]["dates"]}

    def test_the_rows(self):
        for lang in ("en", "es"):
            late = self.rows(lang)["ev:late"]
            with self.subTest(lang=lang):
                self.assertEqual((late["ymd"], late["endYmd"], late["endDay"], late["range"]), ("2026-12-11", "2026-12-11", "", ""))
                self.assertEqual(late["overAt"], "2026-12-12T07:00:00.000Z", "over at 1 AM, its real end")
        self.assertEqual(self.rows("en")["ev:late"]["time"].replace(" ", " "), "8 PM–1 AM")
        self.assertEqual(self.rows("es")["ev:late"]["time"].replace(" ", " "), "8 p. m.–1 a. m.")
        want = {"en": {"ev:weekend": ("Sunday, December 20", "Dec 18–20"), "ev:two-days": ("Sunday, December 27", "Dec 26–27")},
                "es": {"ev:weekend": ("domingo 20 de diciembre", "18–20 de diciembre"),
                       "ev:two-days": ("domingo 27 de diciembre", "26–27 de diciembre")}}
        for lang, rows in want.items():
            for iid, (end_day, rng) in rows.items():
                with self.subTest(lang=lang, event=iid):
                    self.assertEqual((self.rows(lang)[iid]["endDay"], self.rows(lang)[iid]["range"]), (end_day, rng))

    def test_the_message(self):
        en = self.r["msg"]["en:whatsapp"].replace(" ", " ")
        es = self.r["msg"]["es:whatsapp"].replace(" ", " ")
        self.assertIn("• Fri, Dec 11 · 8 PM–1 AM Central — Holiday dance — Dallas", en)
        self.assertNotIn("Dec 11–12", en)
        self.assertIn("• Vie, 11 de diciembre · 8 p. m.–1 a. m. (hora del Centro) — ES Holiday dance — Dallas", es)
        self.assertNotIn("11–12 de diciembre", es)
        self.assertIn("• Dec 18–20 · ", en)
        self.assertIn("• 26–27 de diciembre — ", es)

    def test_a_timed_weekend_gives_the_day_at_both_ends(self):
        # (round 39) Friday 6 PM to Sunday noon: never "6 PM–12 PM", which reads as one evening — the row, the
        # poster and the message say the day at each end, as Home does; one evening past midnight keeps its clock range
        self.assertEqual(self.rows("en")["ev:weekend"]["time"].replace("\u00a0", " "), "Fri 6 PM – Sun 12 PM")
        self.assertEqual(self.rows("es")["ev:weekend"]["time"].replace("\u00a0", " "), "Vie 6 p. m. – Dom 12 p. m.")
        self.assertEqual(self.rows("en")["ev:two-days"]["time"], "", "an all-day event has no time")
        en = self.r["msg"]["en:whatsapp"].replace("\u00a0", " ")
        es = self.r["msg"]["es:whatsapp"].replace("\u00a0", " ")
        self.assertIn("Fri 6 PM – Sun 12 PM Central — Winter retreat", en)
        self.assertNotIn("6 PM–12 PM", en)
        self.assertIn("Vie 6 p. m. – Dom 12 p. m. (hora del Centro)", es)


def lv_theme(key: str, theme: str, deadline: str, en: str | None = None) -> dict:
    """A dated La Viña topic as scripts/sync/editorial.py reads it from La Viña's yearly themes document (en: its
    English words — a machine translation — when the translation has run; None: not translated yet)."""
    y, m = map(int, key.split("-"))
    months = (["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"],
              ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])
    return item(f"ed:lv:{key}:{theme.lower()}", "topic", title=theme, lang="es", source="lavina", category="lv",
                url="https://www.aalavina.org/temas.pdf",
                extra={"publication": "lv", "issue_key": key, "issue_label": f"{months[0][m - 1]} / {months[0][m]} {y}",
                       "deadline": deadline, "theme": theme, "evergreen": False},
                i18n={"title": {"en": en or theme, "es": theme},
                      "issue_label": {"en": f"{months[1][m - 1]} / {months[1][m]} {y}", "es": f"{months[0][m - 1]} / {months[0][m]} {y}"}},
                machine=["en"] if en else [])


def lv_db() -> dict:
    db = full_db()
    db["editorial"]["items"] += [lv_theme("2027-01", "Nuevos", "2026-07-30"), lv_theme("2027-03", "Apadrinamiento", "2026-09-03", "Sponsorship"),
                                 lv_theme("2027-05", "Recaídas", "2026-10-17", "Relapses"), lv_theme("2027-07", "Prisiones", "2026-12-15")]
    return db


class LaVinaThemes(unittest.TestCase):
    """La Viña's yearly themes (its dated topics in db.editorial): its deadlines in the month model, the poster's
    calendar, the hub's chips and the message; its issue of a month not out yet named from them."""

    def setUp(self):
        if not getattr(LaVinaThemes, "_r", None):          # the models once for the class (node is slow to start)
            LaVinaThemes._r = run(self, [("oct", NOW_A, "2026-10"), ("dec", NOW_A, "2026-12"), ("jan", NOW_A, "2027-01")], lv_db())
        self.r = LaVinaThemes._r

    def test_the_deadlines_of_the_month(self):
        en, es = self.r["oct"]["mm"]["en"], self.r["oct"]["mm"]["es"]
        # October 17 only: September 3 is over, December 15 is another month's. The issue reads as /contribute/, Home
        # and the slides write the same deadline ("May–June 2027"; the data's own label is "May / June 2027")
        self.assertEqual(en["lvDeadlines"], [{
            "id": "ed:lv:2027-05:recaídas", "pub": "lv", "theme": "Recaídas", "themeLang": "es", "gloss": "Relapses",
            "glossMachine": True, "issueKey": "2027-05", "issueLabel": "May–June 2027", "due": "2026-10-17",
            "dueLabel": "Oct 17", "dueLong": "Oct 17, 2026", "overAt": "2026-10-18T05:00:00.000Z"}])
        self.assertEqual([(d["theme"], d["gloss"], d["issueLabel"], d["dueLong"]) for d in es["lvDeadlines"]],
                         [("Recaídas", "", "mayo–junio de 2027", "17 de octubre de 2026")])
        self.assertIn("deadline", en["calendar"]["marks"]["17"])
        self.assertEqual([d["id"] for d in en["deadlines"]], ["ed:gv:2027-06", "ed:gv:2027-07"])   # Grapevine's as before
        dec = self.r["dec"]["mm"]["en"]["lvDeadlines"]
        self.assertEqual([(d["theme"], d["gloss"], d["glossMachine"]) for d in dec], [("Prisiones", "", False)])   # not translated yet

    def test_its_issue_before_it_is_out(self):
        # December: November–December's issue is synced (issues[]) — its own theme wins
        self.assertEqual(self.r["dec"]["mm"]["en"]["lv"]["theme"], "A sober Christmas")
        # January 2027: nothing synced yet — the yearly themes name it (Spanish until it has English words)
        jan_en, jan_es = self.r["jan"]["mm"]["en"]["lv"], self.r["jan"]["mm"]["es"]["lv"]
        # (round 50: not `out` — none of its stories yet: an event's page says "Coming soon" under it)
        self.assertEqual(jan_en, {"key": "2027-01", "theme": "Nuevos", "themeLang": "es", "machine": False, "orig": "",
                                  "label": "January–February 2027", "url": "", "cover": "", "out": False})
        self.assertEqual((jan_es["theme"], jan_es["themeLang"], jan_es["label"]), ("Nuevos", "es", "Enero–Febrero 2027"))

    def test_the_message(self):
        wa = self.r["oct"]["msg"]["en:whatsapp"].replace(" ", " ")
        gv = wa.index("• Oct 15 — “Emotional Sobriety” (Grapevine, June 2027 issue)")
        lv = wa.index("• Oct 17 — “Recaídas” (La Viña, in Spanish, May–June 2027 issue)")
        topics = wa.index("• La Viña — no deadline, in Spanish:")
        self.assertLess(gv, lv)
        self.assertLess(lv, topics)
        es = self.r["oct"]["msg"]["es:whatsapp"].replace(" ", " ")
        lv_es = es.index("• 17 de octubre — “Recaídas” (La Viña, edición de mayo–junio de 2027)")
        self.assertLess(lv_es, es.index("• La Viña — sin fecha límite:"))
        # La Viña first; Grapevine's line says its stories go in English
        self.assertLess(es.index("• La Viña — sin fecha límite:"), es.index("(Grapevine, en inglés, edición de junio de 2027)"))

    def test_the_templates_show_them(self):
        month = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        hub = (ROOT / "src" / "pages" / "monthly.njk").read_text(encoding="utf-8")
        poster = (ROOT / "src" / "_includes" / "macros" / "monthly.njk").read_text(encoding="utf-8")
        lv_card = month[month.index("{% set lvCard %}"):month.index("{% set gvCard %}")]
        self.assertIn("{% for d in m.lvDeadlines %}", lv_card)
        self.assertIn('lang="{{ d.themeLang }}"', lv_card)
        self.assertIn("{% for d in m.lvDeadlines %}", poster[:poster.index("{%- else %}")])      # the Spanish poster
        self.assertIn("m.lvDeadlines", hub)
        self.assertIn('<span lang="{{ c.lang }}">', hub)


class Templates(unittest.TestCase):
    """The pages' structure (read as text): the order of the toolkit's cards, the message tool, the chips."""

    def setUp(self):
        self.month = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        self.hub = (ROOT / "src" / "pages" / "monthly.njk").read_text(encoding="utf-8")

    def test_a_place_is_said_once(self):
        # the Dates card's rows and the poster print dateRow.place (the city unless the title names it, with its
        # state out of Texas): "Grapevine Writing Workshop — Arlington", never "… — Arlington · Arlington"; a row
        # that can be joined online says "Online" too, after its place when it has one (round 26b: "Riverside, CA ·
        # Online", La Viña's hybrid workshop; La Viña's monthly workshop on Zoom: "Online"); a committee meeting its
        # platform, or "Online" once it is over (committeeRow)
        poster = (ROOT / "src" / "_includes" / "macros" / "monthly.njk").read_text(encoding="utf-8")
        self.assertIn('{% if d.kind == "committee" %} · {{ d.platform or ("monthly.online" | t(lang)) }}{% else %}{% if d.place %} · '
                      '{{ d.place }}{% endif %}{% if d.online %} · {{ "monthly.online" | t(lang) }}{% endif %}{% endif %}', self.month)
        # (the poster's line joins its parts with " · " — round 26b fix: no part starts with the separator)
        self.assertRegex(poster, r"\{%- else -%\}\s*\{%- if d\.place %\}\{% set _m = mparts\.push\(d\.place\) %\}\{% endif -%\}"
                                 r"\s*\{%- if d\.online %\}\{% set _m = mparts\.push\(\"monthly\.online\" \| t\(lang\)\) %\}\{% endif -%\}")
        self.assertNotIn("mparts.push(d.city)", poster)
        for name, t in (("monthly-month.njk", self.month), ("macros/monthly.njk", poster)):
            self.assertNotIn("· {{ d.city }}", t, name)

    def test_the_month_page(self):
        t = self.month
        ids = ["mp-poster", "mp-message", "mp-issues", "mp-tips", "mp-dates", "mp-weekly", "mp-stories", "mp-botm", "mp-keep"]
        at = [t.index(f'id="{i}"') for i in ids]
        self.assertEqual(at, sorted(at))
        self.assertIn("ui.pageNav(", t)
        for i in ids[:1] + ids[1:3] + ["mp-dates", "mp-weekly", "mp-stories", "mp-botm", "mp-keep"]:
            self.assertIn(f'"#{i}', t)
        keep = t.index('id="mp-keep"')
        opened = t.rindex("{% if nx %}", 0, keep)
        self.assertNotIn("{% endif %}", t[opened:keep])                     # #mp-keep only on the current month
        self.assertRegex(t, r'<fieldset[^>]*data-js-only')
        self.assertRegex(t, r'<div class="[^"]*" data-js-only>\s*<button[^>]*@click="copy\(\'wa\', \$el\)"')
        for kind in ("wa", "email"):
            self.assertRegex(t, rf'<pre id="mp-msg-{kind}-one" class="cm-pre" x-show="!bi" role="region" tabindex="0"')
            self.assertRegex(t, rf'<pre id="mp-msg-{kind}-bi" class="cm-pre" x-show="bi" x-cloak role="region" tabindex="0"')
        self.assertIn('x-data="mpMessage"', t)
        self.assertIn("data-mp-over=", t)
        self.assertIn("data-mp-over-badge", t)
        # the "Over" badge only on this month's rows: nothing on a later month's page could ever show it
        badge = t.index("data-mp-over-badge")
        self.assertIn("{% if m.isCurrent %}<span", t[t.rindex("\n", 0, badge):badge])
        # … and it is a word of its own: a real space after it on both rows (the page's text, copy and paste
        # and screen readers read "Over Wednesday, October 21", never "OverWednesday")
        self.assertEqual(t.count('{{ "monthly.over" | t(lang) }}</span> {% endif %}'), 2)
        self.assertIn('data-mp-newmonth="{{ m.next }}"', t)
        self.assertIn("/contribute/' | lurl(lang) }}#record", t)
        # the Bulletin row of "Keep up all month": two links, so no link covers the row; both are tap-links and
        # the number of posts is said in words (never a bare number)
        row = t[t.index("{% if nx.bulletin.n %}"):]
        row = row[:row.index("{% endif %}\n")]
        self.assertNotIn("after:inset-0", row)
        self.assertEqual(row.count("tap-link"), 2)
        self.assertIn('"monthly.bulletin_n_one" if nx.bulletin.n == 1 else "monthly.bulletin_n"', row)
        self.assertNotIn('<span class="badge-muted">{{ nx.bulletin.n }}</span>', row)
        # the new-month notice's link is a tap-link (44px on phones), on the hub too
        for page in (t, self.hub):
            notice = page[page.index("data-mp-newmonth="):]
            self.assertRegex(notice[:notice.index("</a>")], r'<a class="tap-link ')

    def test_the_hub(self):
        h = self.hub
        self.assertIn("{% set nx = db | mpNow(site, lang) -%}", h.replace("{%- set nx", "{% set nx"))
        self.assertRegex(h, r'<ul [^>]*data-mp-chips>')
        self.assertIn('<li class="{{ c.cls }}" data-mp-chip data-mp-over="{{ c.over }}">', h)
        self.assertIn('href="{{ monthUrl }}#mp-message"', h)
        self.assertIn("data-mp-newmonth=", h)
        self.assertIn('"monthly.digest_last"', h)


class Browser(unittest.TestCase):
    """src/assets/js/monthly.js and the digest's page script (read as text)."""

    def test_monthly_js(self):
        js = (ROOT / "src" / "assets" / "js" / "monthly.js").read_text(encoding="utf-8")
        early_return = js.index("if (!poster || !dl) return;")
        for needle in ('Alpine.data("mpMessage"', "[data-mp-over]", "[data-mp-chips]", "[data-mp-newmonth]", '"alpine:init"',
                       "visibilitychange", "data-mp-over-badge"):
            self.assertLess(js.index(needle), early_return, needle)          # runs on the hub too (no poster there)
        # the digest's choice of language: one for both tools
        self.assertIn('localStorage.getItem("gv-digest-bi")', js)
        self.assertIn('localStorage.setItem("gv-digest-bi"', js)
        for m in re.finditer(r"localStorage\.", js):
            line = js[js.rindex("\n", 0, m.start()):js.index("\n", m.start())]
            self.assertIn("try {", line)                                     # every storage access in try/catch

    def test_the_picture_maker_offline(self):
        # (round 39, N8-2) the button names the file it loads on first use (data-sw-keep: a page saved for offline keeps
        # it — sw-core.js laterUrls), and when it can't be fetched, or the device is offline, the message says so
        js = (ROOT / "src" / "assets" / "js" / "monthly.js").read_text(encoding="utf-8")
        self.assertIn('dl.getAttribute("data-sw-keep")', js)
        self.assertIn('dl.getAttribute("data-failed-offline")', js)
        self.assertIn("navigator.onLine === false", js)
        page = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        button = page[page.index("data-mp-download"):]
        button = button[:button.index(">")]
        self.assertIn('''data-failed-offline="{{ 'monthly.failed_offline' | t(lang) }}"''', button)
        self.assertIn('''data-sw-keep="{{ '/assets/vendor/html-to-image.js' | url }}"''', button)
        strings = i18n_all()
        self.assertIn("internet", strings["monthly.failed_offline"]["en"])
        self.assertIn("internet", strings["monthly.failed_offline"]["es"])
        self.assertNotIn("browser", strings["monthly.failed_offline"]["en"])

    def test_the_digest_page_knows_when_it_is_stale(self):
        js = (ROOT / "src" / "assets" / "js" / "community.js").read_text(encoding="utf-8")
        self.assertIn('getAttribute("data-stale-after")', js)
        self.assertIn("stale: false", js)
        page = (ROOT / "src" / "pages" / "digest.njk").read_text(encoding="utf-8")
        self.assertIn('data-stale-after="{{ md.staleAfter }}"', page)
        self.assertIn('x-show="stale" x-cloak role="status"', page)


class RealData(unittest.TestCase):
    """Every month of the window, both languages, from the repository's own data."""

    SCRIPT = r"""
const M = await imp("eleventy/filters/monthly.js");
const db = (await imp("src/_data/db.js")).default();
const site = (await imp("src/_data/site.js")).default();
const carry = (await imp("src/_data/carry.js")).default();
const res = [];
for (const key of M.windowKeys()) {
  for (const lang of ["en", "es"]) {
    const m = filters.mpMonth(key, db, carry, site, lang);
    const iss = filters.mpIssues(key, db, carry, site, lang);
    const now = filters.mpNow(db, site, lang);
    const msgs = [];
    for (const langs of [[lang], [lang, lang === "es" ? "en" : "es"]])
      for (const style of ["whatsapp", "email"]) msgs.push(filters.mpMessage(key, db, carry, site, langs, style));
    res.push({ key, lang, dates: m.dates.length, overAt: m.dates.every((d) => /^\d{4}-\d{2}-\d{2}T/.test(d.overAt)),
               issues: iss.length, now: !!now.key, msgs });
  }
}
out(res);
"""

    def test_every_month_builds(self):
        res = run_js(self, self.SCRIPT)
        self.assertEqual(len(res), 26)
        for r in res:
            with self.subTest(month=r["key"], lang=r["lang"]):
                self.assertTrue(r["overAt"] and r["now"])
                for text in r["msgs"]:
                    self.assertGreaterEqual(len(text), 300)
                    self.assertNotRegex(text, r"\{|undefined|NaN|\b(monthly|report|community|committee)\.[a-z_]+")


# ------------------------------------------------------------------ machine-translated themes, words mid-sentence
def mt_db() -> dict:
    """The October data set with the Spanish words of Grapevine's themes marked as machine translations (the data's
    `machine`: the October issue's stories, the June 2027 issue's call for stories)."""
    db = full_db()
    for st in db["articles"]["items"]:
        if st["extra"]["publication"] == "gv":
            st["machine"] = ["es"]
    for it in db["editorial"]["items"]:
        if it["id"] == "ed:gv:2027-06":
            it["machine"] = ["es"]
    return db


class MachineThemes(unittest.TestCase):
    """P4-11: the Spanish toolkit marks a machine-translated theme as one, the site's way: the model knows it (machine)
    and Grapevine's own English words (orig, themeEn); the message gives the original words and ends with the
    monthly digest's note; the pages mark it (the icon; the original in italics with /read/'s note); the Spanish
    Grapevine deadline line says the stories go in English; "Los jueves …" goes on in lower case after a dash."""

    def setUp(self):
        if not getattr(MachineThemes, "_r", None):
            MachineThemes._r = run(self, [("a", NOW_A, "2026-10")], mt_db())["a"]
        self.r = MachineThemes._r
        self.s = i18n_all()

    def test_the_model(self):
        es, en = self.r["mm"]["es"], self.r["mm"]["en"]
        self.assertEqual((es["gv"]["theme"], es["gv"]["machine"], es["gv"]["orig"]), ("Soledad", True, "Loneliness"))
        self.assertEqual((en["gv"]["theme"], en["gv"]["machine"], en["gv"]["orig"]), ("Loneliness", False, ""))
        dl = {d["id"]: d for d in es["deadlines"]}
        self.assertEqual((dl["ed:gv:2027-06"]["theme"], dl["ed:gv:2027-06"]["machine"], dl["ed:gv:2027-06"]["themeEn"]),
                         ("Sobriedad emocional", True, "Emotional Sobriety"))
        self.assertFalse(dl["ed:gv:2027-07"]["machine"])

    def test_the_message(self):
        es = self.r["msg"]["es:whatsapp"].replace("\u00a0", " ")
        note = self.s["monthly.msg_machine"]
        self.assertIn("• Grapevine, octubre de 2026 (en inglés): “Soledad” — 3 historias · 1 gratis para leer\n  “Loneliness”\n", es)
        self.assertIn("• 15 de octubre — “Sobriedad emocional / Emotional Sobriety” (Grapevine, en inglés, edición de junio de 2027)", es)
        self.assertIn("• 1 de noviembre — “Prison Issue” (Grapevine, en inglés, edición de julio de 2027)", es)
        self.assertIn(f"\n{note['es']}\n\n🖼️ ", es)                                   # the note, above the footer
        bi = self.r["msg"]["es+en:email"].replace("\u00a0", " ")
        self.assertEqual(bi.count("“Loneliness”"), 1, "the other language's line is the original: said once")
        self.assertIn(f"{note['es']} / {note['en']}", bi)
        for variant in ("en:whatsapp", "en:email"):
            self.assertNotIn(note["en"], self.r["msg"][variant], "the English words are Grapevine's own")
        # without the data's `machine`: no note (the October data set as the other tests read it)
        plain = run(self, [("a", NOW_A, "2026-10")])["a"]["msg"]["es:whatsapp"]
        self.assertNotIn(note["es"], plain)
        self.assertNotIn("  “Loneliness”", plain)

    def test_words_in_the_middle_of_a_line(self):
        es = self.r["msg"]["es:whatsapp"].replace("\u00a0", " ")
        self.assertIn("• Grapevine Weekly Open AA Meeting (en inglés) — los miércoles a las 11:00 a. m. (hora del Centro), por Zoom", es)
        self.assertNotIn("— Los ", es)
        r = run_js(self, """
            const M = await imp("eleventy/filters/monthly.js");
            out(input.map(([s, l]) => M.midSentence(s, l)));""",
                   data=[["Los jueves a las 11:00 a. m.", "es"], ["Jueves, 11:00 a. m.", "es"], ["La Viña los jueves", "es"],
                         ["AA en línea", "es"], ["Thursdays at 11:00 AM", "en"], ["", "es"], ["cada jueves", "es"]])
        self.assertEqual(r, ["los jueves a las 11:00 a. m.", "jueves, 11:00 a. m.", "La Viña los jueves", "AA en línea",
                             "Thursdays at 11:00 AM", "", "cada jueves"])

    def test_a_title_left_untranslated_is_not_marked(self):
        # The data's `machine` on Spanish words that are the English ones ("Classic Grapevine" left in English, as in
        # the real editorial calendar): no mark, no original beside it, no note — /read/'s rule (read.js tr)
        db = full_db()
        for it in db["editorial"]["items"]:
            if it["id"] == "ed:gv:2027-07":
                it.update(machine=["es"], i18n={"title": {"en": "Prison Issue", "es": "Prison Issue"}})
        db["editorial"]["items"].append(item("ed:gv:2026-12", "topic", title="Classic Grapevine", source="grapevine", machine=["es"],
                                             extra={"publication": "gv", "issue_key": "2026-12", "deadline": "2026-07-01"},
                                             i18n={"title": {"en": "Classic Grapevine", "es": "Classic Grapevine"}}))
        nov = next(i for i in db["articles"]["issues"] if i["id"] == "gv:2026-11")
        nov.update(machine=["es"], i18n={**nov["i18n"], "theme": {"en": "Classic Grapevine", "es": "Classic Grapevine"}})
        r = run(self, [("oct", NOW_A, "2026-10"), ("nov", NOW_A, "2026-11"), ("dec", NOW_A, "2026-12")], db)
        es = r["oct"]["mm"]["es"]
        self.assertFalse({d["id"]: d for d in es["deadlines"]}["ed:gv:2027-07"]["machine"])
        self.assertFalse(next(o for o in r["oct"]["nw"]["es"]["outNext"] if o["pub"] == "gv")["machine"])
        for name in ("nov", "dec"):
            with self.subTest(month=name):
                gv = r[name]["mm"]["es"]["gv"]
                self.assertEqual((gv["theme"], gv["machine"], gv["orig"]), ("Classic Grapevine", False, ""))
        for name in ("oct", "nov", "dec"):
            msg = r[name]["msg"]["es:whatsapp"]
            self.assertNotIn(self.s["monthly.msg_machine"]["es"], msg, name)
            self.assertNotIn("Prison Issue / Prison Issue", msg)

    def test_the_pages_mark_it(self):
        month = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        hub = (ROOT / "src" / "pages" / "monthly.njk").read_text(encoding="utf-8")
        macros = (ROOT / "src" / "_includes" / "macros" / "monthly.njk").read_text(encoding="utf-8")
        # the mark (contribute.njk's: the icon, "Auto-translated" for screen readers) and /read/'s note and italics
        for page in (month, hub):
            self.assertIn('{%- set mtMark -%}<span class="auto-note align-middle"', page)
            self.assertIn('<span class="sr-only">{{ "common.auto_translated" | t(lang) }}</span>', page)
        self.assertIn('"read.mt_note_en" if lang == "es" else "read.mt_note_es"', month)
        self.assertIn('{{ mp.orig(x, lang, "es" if p == "lv" else "en") }}', month)               # In the magazines
        self.assertIn("{% if m.gv.machine %} {{ mtMark | safe }}{% endif %}", month)              # the tips' subtitle
        self.assertIn("{{ mp.orig({ machine: d.machine", month)                                  # Grapevine's deadlines
        self.assertIn("{% if o.machine %} {{ mtMark | safe }}{% endif %}", month)                 # the next issue online
        for needle in ('{{ mp.orig(m.gv, lang, "en") }}', '{{ mp.orig(m.lv, lang, "es") }}', "mt: d.machine",
                       "{% if c.mt %} {{ mtMark | safe }}{% endif %}", "{% if pm.gv.machine %} {{ mtMark | safe }}{% endif %}",
                       "{% if nm.gv and nm.gv.machine %} {{ mtMark | safe }}{% endif %}"):
            self.assertIn(needle, hub)
        # the Spanish poster: the original words in italics and the note once
        self.assertIn('<p class="mp-orig mp-orig--theme" lang="en">{{ m.gv.orig }}</p>', macros)
        self.assertIn('<span class="mp-orig" lang="en">{{ d.themeEn }}</span>', macros)
        self.assertIn('<p class="mp-mtnote">{{ "read.mt_note_en" | t(lang) }}</p>', macros)


# (round 39, N4-6) The weekly open meetings' rows: each says when it is in the other language. The month's poster's
# "Every week online" block (macros/monthly.njk weekly) built with the build's own Eleventy; the district report's lines.
WEEKLY_JS = r"""
process.env.ONLY = "-none-";
const M = await imp("eleventy/filters/monthly.js");
const R = await imp("eleventy/filters/report.js");
const conf = await imp("eleventy.config.js");
const t = (k, l, v) => conf.translateKey(k, l, v);
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const { db, site, carry } = input;
const now = new Date(input.now);
const mm = { en: M.monthModel("2026-11", db, carry, site, "en", now), es: M.monthModel("2026-11", db, carry, site, "es", now) };
const msg = {};
for (const lang of ["en", "es"]) {
  msg[lang] = M.monthMessage({ mm, nw: { [lang]: M.monthNow(db, site, lang, now) }, iss: { [lang]: M.monthIssueLinks(db, mm[lang]) } },
                             [lang], "whatsapp", site, t);
}
const report = R.reportModel(db, {}, carry, site, now);
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-weekly-lang-"));
let pages;
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js", config(cfg) {
    for (const lang of ["en", "es"]) {
      cfg.addTemplate(`mp-wk-${lang}.njk`, '{% import "macros/monthly.njk" as mp with context %}{{ mp.weekly(m, lang) }}',
                      { m: mm[lang], lang, layout: false, permalink: `/mp-wk-${lang}/index.html`, eleventyExcludeFromCollections: true, sitemap: false });
    }
  } });
  pages = Object.fromEntries((await elev.toJSON()).filter((p) => /^\/mp-wk-/.test(p.url || "")).map((p) => [p.url.slice(7, -1), p.content]));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
const weeklyOf = (lang) => report.langs[lang].sections.find((s) => s.id === "weekly").text;
out({ rows: { en: mm.en.weekly, es: mm.es.weekly }, msg, poster: pages, report: { en: weeklyOf("en"), es: weeklyOf("es") } });
"""


class WeeklyLanguage(unittest.TestCase):
    """(round 39, N4-6) On /es/ the toolkit said "Grapevine Weekly Open AA Meeting — los miércoles …" and never that the
    meeting is in English. Each weekly row now has langNote — "(en inglés)" after Grapevine's on /es/, "(in Spanish)"
    after La Viña's in English unless its title already says so — and titleLang (the English title's lang="en" on
    /es/); the page's Every week card, the poster (and its height estimate), the message and the district report print
    it."""

    @classmethod
    def setUpClass(cls):
        cls.r = {}

    def result(self, name: str) -> dict:
        if name not in WeeklyLanguage.r:
            db = full_db()
            if name == "says":           # La Viña's English title says its language, as the synced data's does
                lv = db["weekly_open"]["items"][1]
                lv["i18n"]["title"]["en"] = "La Viña Open Meeting (in Spanish)"
            WeeklyLanguage.r[name] = run_js(self, WEEKLY_JS, data={"db": db, "site": SITE, "carry": CARRY,
                                                                   "now": "2026-11-10T17:00:00Z"}, timeout=300)
        return WeeklyLanguage.r[name]

    def test_the_rows(self):
        r = self.result("plain")
        es = {w["pub"]: w for w in r["rows"]["es"]}
        en = {w["pub"]: w for w in r["rows"]["en"]}
        self.assertEqual((es["gv"]["title"], es["gv"]["langNote"], es["gv"]["titleLang"]),
                         ("Grapevine Weekly Open AA Meeting", "(en inglés)", "en"))
        self.assertEqual((es["lv"]["langNote"], es["lv"]["titleLang"]), ("", "es"))
        self.assertEqual((en["gv"]["langNote"], en["gv"]["titleLang"]), ("", "en"))
        self.assertEqual((en["lv"]["title"], en["lv"]["langNote"], en["lv"]["titleLang"]), ("La Viña Open Meeting", "(in Spanish)", "en"))
        says = {w["pub"]: w for w in self.result("says")["rows"]["en"]}
        self.assertEqual((says["lv"]["title"], says["lv"]["langNote"]), ("La Viña Open Meeting (in Spanish)", ""), "said once")

    def test_the_message_and_the_report(self):
        r = self.result("says")
        es = r["msg"]["es"].replace("\u00a0", " ")
        self.assertIn("• Grapevine Weekly Open AA Meeting (en inglés) — los miércoles a las 11:00 a. m. (hora del Centro), por Zoom", es)
        en = r["msg"]["en"].replace("\u00a0", " ")
        self.assertIn("• La Viña Open Meeting (in Spanish) — Thursdays", en)
        self.assertNotIn("(in Spanish) (in Spanish)", en)
        self.assertNotIn("Grapevine Weekly Open AA Meeting (in English)", en)
        self.assertIn("Grapevine Weekly Open AA Meeting (en inglés) — los miércoles", r["report"]["es"].replace("\u00a0", " "))
        self.assertNotIn("(in English)", r["report"]["en"])
        self.assertNotIn("(in Spanish) (in Spanish)", r["report"]["en"])

    def test_the_poster_and_the_page(self):
        p = self.result("plain")["poster"]
        self.assertIn('<strong lang="en">Grapevine Weekly Open AA Meeting</strong> (en inglés)', p["es"])
        self.assertIn("<strong>Reunión Abierta de La Viña</strong>", p["es"])
        self.assertIn("<strong>Grapevine Weekly Open AA Meeting</strong>", p["en"])
        self.assertIn("<strong>La Viña Open Meeting</strong> (in Spanish)", p["en"])
        page = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        card = page[page.index('id="mp-weekly"'):]
        card = card[:card.index("</section>")]
        self.assertIn('{% if w.titleLang != lang %} lang="{{ w.titleLang }}"{% endif %}>{{ w.title }}</strong>{% if w.langNote %} {{ w.langNote }}{% endif %}', card)


# The poster itself (src/_includes/macros/monthly.njk poster), made by the build's own Eleventy and filters (no page of
# src/pages: ONLY), for October 2026's Spanish model (mt_db: Grapevine's theme and one of its deadlines machine-
# translated) and for variants of it.
POSTER_NOTE_JS = r"""
process.env.ONLY = "-none-";
const M = await imp("eleventy/filters/monthly.js");
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const { db, site, carry } = input;
const now = new Date(input.now);
const es = M.monthModel("2026-10", db, carry, site, "es", now), en = M.monthModel("2026-10", db, carry, site, "en", now);
const plain = (ds) => ds.map((d) => ({ ...d, machine: false }));
const ownTheme = { ...es.gv, machine: false, orig: "" };
const cases = {
  themeOnly: { m: { ...es, deadlines: [] }, lang: "es" },                        // no Grapevine deadline this month
  both: { m: es, lang: "es" },
  themeAndOwnDeadlines: { m: { ...es, deadlines: plain(es.deadlines) }, lang: "es" },
  deadlineOnly: { m: { ...es, gv: ownTheme }, lang: "es" },
  none: { m: { ...es, gv: ownTheme, deadlines: plain(es.deadlines) }, lang: "es" },
  english: { m: en, lang: "en" },
};
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-poster-note-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js", config(cfg) {
    for (const [name, c] of Object.entries(cases)) {
      cfg.addTemplate(`mp-note-${name}.njk`, '{% import "macros/monthly.njk" as mp with context %}{{ mp.poster(m, lang, site, "t") }}',
                      { ...c, layout: false, permalink: `/mp-note-${name}/index.html`, eleventyExcludeFromCollections: true, sitemap: false });
    }
  } });
  const pages = await elev.toJSON();
  out(Object.fromEntries(pages.filter((p) => /^\/mp-note-/.test(p.url || "")).map((p) => [p.url.slice(9, -1), p.content])));
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class PosterNote(unittest.TestCase):
    """Round-7 review: the Spanish poster's "Títulos traducidos automáticamente del inglés — originales en cursiva" sat
    under La Viña's own Spanish topics whenever the month had no Grapevine deadline (5 of the 13 Spanish posters, and
    their share pictures). The note now goes beside the italic originals it explains — once."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if PosterNote.r is None:
            PosterNote.r = run_js(self, POSTER_NOTE_JS, data={"db": mt_db(), "site": SITE, "carry": CARRY, "now": NOW_A}, timeout=300)
        self.r = PosterNote.r

    @staticmethod
    def notes(html: str) -> dict:
        """Where the note is: {section: count} (mp-story, mp-issue …), and how many in the story's Grapevine block."""
        out = {}
        for kind, body in re.findall(r'<section class="mp-b (mp-[\w-]+)"[^>]*>(.*?)</section>', html, re.S):
            n = body.count('<p class="mp-mtnote">')
            if n:
                out[kind] = out.get(kind, 0) + n
        gvdl = re.search(r'<div class="mp-gvdl">(.*?)</div>', html, re.S)
        out["in Grapevine's deadlines"] = gvdl.group(1).count('<p class="mp-mtnote">') if gvdl else 0
        out["total"] = html.count('<p class="mp-mtnote">')
        return out

    def test_the_six_cases_built(self):
        self.assertEqual(sorted(self.r), sorted(["themeOnly", "both", "themeAndOwnDeadlines", "deadlineOnly", "none", "english"]))
        for name, html in self.r.items():
            with self.subTest(case=name):
                self.assertIn("data-mp-poster", html)

    def test_under_the_theme_when_no_deadline_is_machine_translated(self):
        for case in ("themeOnly", "themeAndOwnDeadlines"):
            with self.subTest(case=case):
                html = self.r[case]
                self.assertEqual(self.notes(html), {"mp-issue": 1, "in Grapevine's deadlines": 0, "total": 1})
                self.assertRegex(html, r'<p class="mp-orig mp-orig--theme" lang="en">Loneliness</p>\s*<p class="mp-mtnote">'
                                       r'Títulos traducidos automáticamente del inglés — originales en cursiva</p>')
        self.assertNotIn('<div class="mp-gvdl">', self.r["themeOnly"])

    def test_under_grapevines_deadlines_when_one_is(self):
        for case in ("both", "deadlineOnly"):
            with self.subTest(case=case):
                html = self.r[case]
                self.assertEqual(self.notes(html), {"mp-story": 1, "in Grapevine's deadlines": 1, "total": 1})
                self.assertIn('<span class="mp-orig" lang="en">Emotional Sobriety</span>', html)

    def test_none_without_machine_translated_words(self):
        for case in ("none", "english"):
            with self.subTest(case=case):
                self.assertEqual(self.notes(self.r[case])["total"], 0)


# ------------------------------------------------------------------ every date on the poster (round 26b)
# The poster of a busy October (11 dates: the data set's 7 and 4 more, one of them all day with a city) in each of the six layouts, English and Spanish,
# and a month without a date — made by the build's own Eleventy and filters (no page of src/pages: ONLY).
POSTER_DATES_JS = r"""
process.env.ONLY = "-none-";
const M = await imp("eleventy/filters/monthly.js");
const conf = await imp("eleventy.config.js");
const t = (k, l, v) => conf.translateKey(k, l, v);
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const { db, site, carry } = input;
const now = new Date(input.now);
const LAYOUTS = { editorial: "frost", ticket: "rose", split: "sprout", cork: "rain", cover: "bloom", notebook: "notebook" };
const cases = {}, models = {};
const mm = { en: M.monthModel("2026-10", db, carry, site, "en", now), es: M.monthModel("2026-10", db, carry, site, "es", now) };
for (const lang of ["en", "es"]) {
  const m = mm[lang];
  // (the month's message in the page's language, WhatsApp: the offers and the price change it names)
  const message = M.monthMessage({ mm, nw: { [lang]: M.monthNow(db, site, lang, now) }, iss: { [lang]: M.monthIssueLinks(db, m) } },
                                 [lang], "whatsapp", site, t);
  models[lang] = { density: m.density, dates: m.dates.map((d) => ({ kind: d.kind, title: d.title })), message };
  for (const [layout, design] of Object.entries(LAYOUTS)) cases[`${layout}-${lang}`] = { m: { ...m, layout, design }, lang };
}
cases["empty-en"] = { m: { ...mm.en, dates: [], offers: [], price: null }, lang: "en" };
// no date, but the stores' offers and the price change: the list, without "no dates"
cases["extras-only-es"] = { m: { ...mm.es, dates: [] }, lang: "es" };
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-poster-dates-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js", config(cfg) {
    for (const [name, c] of Object.entries(cases)) {
      cfg.addTemplate(`mp-dates-${name}.njk`, '{% import "macros/monthly.njk" as mp with context %}{{ mp.poster(m, lang, site, "t") }}',
                      { ...c, layout: false, permalink: `/mp-dates-${name}/index.html`, eleventyExcludeFromCollections: true, sitemap: false });
    }
  } });
  const pages = await elev.toJSON();
  out({ models, html: Object.fromEntries(pages.filter((p) => /^\/mp-dates-/.test(p.url || "")).map((p) => [p.url.slice(10, -1), p.content])) });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""


class _Places(HTMLParser):
    """The poster's columns (data-mp-slot) and its blocks: each block that may move (data-mp-move) with the column it
    is built in, and the reading order (data-mp-order) of each column's blocks."""
    VOID = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}

    def __init__(self):
        super().__init__()
        self.stack: list[tuple[str, str | None]] = []
        self.slots: dict[str, list[float]] = {}
        self.movers: list[tuple[str, list[str], str | None]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.VOID:
            return
        here = next((s for _t, s in reversed(self.stack) if s), None)
        if self.stack and self.stack[-1][1] and a.get("data-mp-order") is not None:
            self.slots[self.stack[-1][1]].append(float(a["data-mp-order"]))
        if a.get("data-mp-move") is not None:
            self.movers.append((a.get("class", ""), a["data-mp-move"].split(), here))
        slot = a.get("data-mp-slot")
        if slot:
            self.slots.setdefault(slot, [])
        self.stack.append((tag, slot))

    def handle_endtag(self, tag):
        while self.stack:
            if self.stack.pop()[0] == tag:
                break


# The stores' offers of the busy month (config/site.yml store_offers' shape): one over on the 3rd (left out of the
# current month's poster and message), one for the whole month, one without a first day (a gift: "Through …"), and a
# price change announced in September (data/site/shop.json price_changes' shape) — October says it is coming.
STORE_OFFERS = [
    {"key": "early-2026", "title": "Early offer at the stores", "title_es": "Early offer ES", "starts": "2026-09-20",
     "ends": "2026-10-03", "gv": {"text": "An early offer."}},
    {"key": "shipping-oct", "title": "Free shipping at the Grapevine and La Viña stores",
     "title_es": "Envío gratis en las tiendas de La Viña y Grapevine", "starts": "2026-10-01", "ends": "2026-10-31",
     "gv": {"text": "Free shipping on all Grapevine products."}, "lv": {"text": "Free shipping on all La Viña products."}},
    {"key": "gifts-2026", "title": "Holiday gift offers at the Grapevine and La Viña stores",
     "title_es": "Ofertas de regalo para las fiestas en las tiendas de La Viña y Grapevine", "starts": "2026-10-02",
     "show_starts": False, "ends": "2026-12-31", "icon": "gift", "gv": {"text": "Gift offers."}},
]
PRICE_CHANGE = {"key": "2027-01", "announced": "2026-09-15", "effective": "2027-01-01", "notice_until": "2027-01-31",
                "at": {"announced": "2026-09-15T05:00:00Z", "effective": "2027-01-01T06:00:00Z", "notice_end": "2027-02-01T06:00:00Z"},
                "books_more": 2.0, "yearly": []}


class PosterEveryDate(unittest.TestCase):
    """Round 26b (the owner: "every event of the month on the poster, with smaller borders"): the poster shows EVERY
    date of the month — the page's Dates list — in every layout and language, however busy the month: no "+N more on
    the website". Its blocks say where they may go (data-mp-move: the column the build puts them in first, every
    column named in the poster) and their place in the reading order (data-mp-order, rising down each column), so the
    page's fit (assets/js/monthly.js) can give a busy month's dates the room another column leaves; the share picture
    and the PNG wait for that fit."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if PosterEveryDate.r is None:
            db = full_db()
            db["events"]["items"] += [
                # a Texas city: no state after it (out of state: ev:x5)
                event("ev:x1", "2026-10-08T00:00:00Z", "2026-10-08T01:00:00Z", "District 12 Open House",
                      extra={"city": "Denton", "state": "TX"}),
                event("ev:x2", "2026-10-14T23:00:00Z", "2026-10-15T01:00:00Z", "La Viña Writing Workshop — Garland",
                      extra={"city": "Garland"}),
                event("ev:x3", "2026-10-28T00:00:00Z", "2026-10-28T01:00:00Z", "Delegate's Report", extra={"online": True}),
                # all day, with a city: no range or time before the city on its line (round 26b fix: "Riverside",
                # never "· Riverside")
                event("ev:x4", "2026-10-24", "2026-10-24", "La Viña-Grapevine Workshop", extra={"city": "Riverside", "all_day": True}),
                # out of state and online (La Viña's hybrid workshop in Riverside, CA, Nov 2026): on a North Texas
                # poster because it can be joined online — "Tulsa, OK · Online", never a bare "Tulsa"
                event("ev:x5", "2026-10-17", "2026-10-17", "Hybrid Workshop",
                      extra={"city": "Tulsa", "state": "OK", "online": True, "all_day": True}),
                # a calendar's spaces inside the brackets (La Viña's "XLII … ( A.A. Un camino a la vida )"): the row
                # reads "(A Way of Life)", so no ")" is left on a line of its own
                # (its state spelled out: "Texas" is Texas as "TX" is — "Longview", never "Longview, Texas")
                event("ev:x6", "2026-10-30", "2026-11-01", "XLII Zone Gathering ( A Way of Life )",
                      title_es="XLII Reunión de Zona ( Un camino a la vida )",
                      extra={"city": "Longview", "state": "Texas", "all_day": True}),
            ]
            # the month's other happenings (round 26b, fix round 2): the stores' offers and a price change announced
            db["shop"]["price_changes"] = [PRICE_CHANGE]
            PosterEveryDate.r = run_js(self, POSTER_DATES_JS, data={"db": db, "site": {**SITE, "store_offers": STORE_OFFERS},
                                                                    "carry": CARRY, "now": NOW_A}, timeout=300)
        self.r = PosterEveryDate.r
        self.s = i18n_all()

    def test_every_date_in_every_layout(self):
        self.assertEqual(len(self.r["html"]), 14)
        for name, page in self.r["html"].items():
            if name.startswith(("empty", "extras-only")):
                continue
            lang = name.rsplit("-", 1)[1]
            want = self.r["models"][lang]["dates"]
            with self.subTest(poster=name):
                self.assertEqual(len(want), 13)
                self.assertEqual(self.r["models"][lang]["density"], "dense", "the busiest kind of month")
                rows = re.findall(r'<li class="mp-date mp-date--(?!offer|price)(\w+)">.*?<strong class="mp-date-t">(.*?)</strong>', page, re.S)
                self.assertEqual([k for k, _t in rows], [d["kind"] for d in want])
                self.assertEqual([html.unescape(t) for _k, t in rows],
                                 [self.s["monthly.committee"][lang] if d["kind"] == "committee" else d["title"] for d in want])
                self.assertEqual(page.count('class="mp-b mp-dates"'), 1)
                for gone in ("mp-more", "more on the website", "más en el sitio web"):
                    self.assertNotIn(gone, page)
        self.assertNotIn("monthly.more_dates", self.s)

    def test_the_months_offers_and_price_change(self):
        """The owner: "add all the happenings and events of that month to those posters". After the dates, in the
        Dates block: each offer the stores announced whose days meet the month, then AA Grapevine's price change —
        in the words of the month's message (monthMessage), with the offer's own icon (the truck, the gift) and the
        price change's calendar-clock in place of a date's chip. The current month leaves out an offer already over,
        as its message does. Described only: no price, no link, no "!"."""
        want = {"en": ["Free shipping at the Grapevine and La Viña stores | October 1 – October 31, 2026",
                       "Holiday gift offers at the Grapevine and La Viña stores | Through December 31, 2026",
                       "Grapevine and La Viña prices change on January 1, 2027"],
                "es": ["Envío gratis en las tiendas de La Viña y Grapevine | Del 1 de octubre al 31 de octubre de 2026",
                       "Ofertas de regalo para las fiestas en las tiendas de La Viña y Grapevine | Hasta el 31 de diciembre de 2026",
                       "Los precios de La Viña y Grapevine cambian el 1 de enero de 2027"]}
        row = re.compile(r'<li class="mp-date mp-date--(offer|price)">\s*<span class="mp-chip mp-chip--icon" aria-hidden="true">'
                         r'<svg class="icon mp-chip-i"[^>]*><use href="#i-([\w-]+)"/></svg></span>\s*<span class="mp-date-b">\s*'
                         r'<strong class="mp-date-t">(.*?)</strong>\s*(?:<span class="mp-date-m">(.*?)</span>)?\s*</span>\s*</li>', re.S)
        seen = 0
        for name, page in self.r["html"].items():
            if name.startswith("empty"):
                continue
            lang = name.rsplit("-", 1)[1]
            with self.subTest(poster=name):
                rows = row.findall(page)
                self.assertEqual([k for k, *_r in rows], ["offer", "offer", "price"])
                self.assertEqual([i for _k, i, *_r in rows], ["truck", "gift", "calendar-clock"])
                got = [html.unescape(t) + (" | " + html.unescape(m) if m else "") for _k, _i, t, m in rows]
                self.assertEqual(got, want[lang])
                # the message's own words: 📦 / 🎁 an offer's heading and its days, 📢 the price change
                msg = self.r["models"][lang]["message"]
                said = [f"{a} | {b}" for a, b in re.findall(r"^(?:📦|🎁) \*(.+)\*\n(.+): \S+$", msg, re.M)]
                said += re.findall(r"^📢 (.+): \S+$", msg, re.M)
                self.assertEqual(got, said)
                # the offer over on the 3rd (the current month, October 5): on neither
                self.assertNotIn("Early offer", page)
                self.assertNotIn("Early offer", msg)
                # after every date, in the same list
                at = page.index('<ul class="mp-dlist">')
                ul = page[at:page.index("</ul>", at)]
                kinds = re.findall(r'<li class="mp-date mp-date--(\w+)">', ul)
                self.assertEqual(kinds[-3:], ["offer", "offer", "price"])
                self.assertNotIn("offer", kinds[:-3])
                self.assertNotIn("price", kinds[:-3])
                self.assertNotRegex(ul, r"!|https?:|\$\d")
                seen += 1
        self.assertEqual(seen, 13)
        only = self.r["html"]["extras-only-es"]
        self.assertIn('<ul class="mp-dlist">', only)
        self.assertNotIn(self.s["monthly.no_dates"]["es"], only)

    def test_no_date_line_starts_with_the_separator(self):
        """A date's line under its title joins its parts with " · " (range, time, the place or "Online", the
        committee meeting's words, "tentative"): an all-day event with a city reads "Riverside", never "· Riverside",
        and no part is left empty between two separators."""
        seen = 0
        for name, page in self.r["html"].items():
            if name.startswith(("empty", "extras-only")):
                continue
            with self.subTest(poster=name):
                self.assertNotIn('<span class="mp-date-m"> ·', page)
                metas = [html.unescape(m).strip() for m in re.findall(r'<span class="mp-date-m">(.*?)</span>', page, re.S)]
                self.assertGreaterEqual(len(metas), 10)
                for m in metas:
                    self.assertTrue(m, "an empty line under a date")
                    self.assertFalse(m.startswith("·") or m.endswith("·") or "·  ·" in m or "· ·" in m, m)
                title = "La Viña-Grapevine Workshop" if name.endswith("-en") else "ES La Viña-Grapevine Workshop"
                row = re.search(r'<strong class="mp-date-t">' + re.escape(title) + r'</strong>\s*<span class="mp-date-m">(.*?)</span>',
                                html.unescape(page), re.S)
                self.assertIsNotNone(row, "the all-day workshop is on the poster")
                self.assertEqual(row.group(1), "Riverside")
                seen += 1
        self.assertEqual(seen, 12)

    def test_out_of_state_online_and_brackets(self):
        """An event out of Texas that can be joined online says both, on the poster, the page's row and the message,
        the same way: "Tulsa, OK · Online" / "Tulsa, OK · En línea" (a Texas city has no state after it); a title's
        brackets lose the spaces a calendar left inside them."""
        online = self.s["monthly.online"]
        brackets = {"en": "XLII Zone Gathering (A Way of Life)", "es": "XLII Reunión de Zona (Un camino a la vida)"}
        seen = 0
        for name, page in self.r["html"].items():
            if name.startswith(("empty", "extras-only")):
                continue
            lang = name.rsplit("-", 1)[1]
            text = html.unescape(page)
            with self.subTest(poster=name):
                prefix = "" if lang == "en" else "ES "
                row = re.search(r'<strong class="mp-date-t">' + re.escape(prefix + "Hybrid Workshop") +
                                r'</strong>\s*<span class="mp-date-m">(.*?)</span>', text, re.S)
                self.assertIsNotNone(row, "the out-of-state online workshop is on the poster")
                self.assertEqual(row.group(1), f"Tulsa, OK · {online[lang]}")
                row = re.search(r'<strong class="mp-date-t">' + re.escape(prefix + "District 12 Open House") +
                                r'</strong>\s*<span class="mp-date-m">(.*?)</span>', text, re.S)
                self.assertTrue(row.group(1).endswith(" · Denton"), row.group(1))
                self.assertIn(f'<strong class="mp-date-t">{brackets[lang]}</strong>', text)
                row = re.search(r'<strong class="mp-date-t">' + re.escape(brackets[lang]) +
                                r'</strong>\s*<span class="mp-date-m">(.*?)</span>', text, re.S)
                self.assertTrue(row.group(1).endswith("Longview"), row.group(1))
                at = text.index('<ul class="mp-dlist">')
                self.assertNotRegex(text[at:text.index("</ul>", at)], r"\( |\s\)")
                seen += 1
        self.assertEqual(seen, 12)
        for lang in ("en", "es"):
            with self.subTest(message=lang):
                titles = [d["title"] for d in self.r["models"][lang]["dates"]]
                self.assertIn(brackets[lang], titles)
                msg = self.r["models"][lang]["message"]
                line = next(l for l in msg.splitlines() if "Hybrid Workshop" in l)
                self.assertTrue(line.endswith(f"— Tulsa, OK · {online[lang]}"), line)
                self.assertIn(f"— {brackets[lang]} — Longview", msg)
                self.assertNotIn("Denton, TX", msg)
                self.assertNotIn("Longview, Texas", msg)

    def test_a_month_without_a_date_says_so(self):
        page = self.r["html"]["empty-en"]
        self.assertIn(f'<p class="mp-note">{self.s["monthly.no_dates"]["en"]}</p>', page)
        self.assertNotIn('<ul class="mp-dlist">', page)

    def test_the_blocks_know_their_places(self):
        moving = {"editorial": {"mp-issue", "mp-dates", "mp-weekly", "mp-botm"}, "ticket": {"mp-issue", "mp-dates", "mp-weekly", "mp-botm"},
                  "split": {"mp-story", "mp-dates", "mp-weekly", "mp-botm"}, "cork": {"mp-issue", "mp-dates", "mp-weekly", "mp-botm"},
                  "cover": {"mp-weekly", "mp-botm"}, "notebook": {"mp-weekly", "mp-botm"}}
        for name, page in self.r["html"].items():
            if name.startswith(("empty", "extras-only")):
                continue
            p = _Places()
            p.feed(page)
            with self.subTest(poster=name):
                kinds = set()
                for cls, opts, built_in in p.movers:
                    kind = next(c for c in cls.split() if c.startswith("mp-") and c != "mp-b")
                    kinds.add(kind)
                    self.assertEqual(opts[0], built_in, f"{kind}: the build's own column comes first")
                    self.assertEqual(len(opts), len(set(opts)))
                    for o in opts:
                        # "a+b" (round 27): the dates at the foot of a, flowing on into the head of b — only the
                        # dates, between two columns the poster has, from a column they may also sit in whole
                        for part in o.split("+"):
                            self.assertIn(part, p.slots, f"{kind}: no column {part!r}")
                        if "+" in o:
                            self.assertEqual(kind, "mp-dates", f"{o}: only the dates flow on into the next column")
                            a, b = o.split("+")
                            self.assertNotEqual(a, b)
                            self.assertIn(a, opts, f"{o}: the dates may sit in {a} whole too")
                self.assertEqual(kinds, moving[name.rsplit("-", 1)[0]])
                self.assertEqual(len(kinds), len(p.movers), "each block once")
                for slot, orders in p.slots.items():
                    self.assertEqual(orders, sorted(orders), f"column {slot}: the reading order")
                # the dates are a block of their own wherever they go (the cover's strip and the notebook's row hold them)
                self.assertRegex(page, r'<section class="mp-b mp-dates" data-mp-order="30"')

    # each layout's rule between its two columns: the rule of the stylesheet that sets it, from --mp-split
    SPLIT_RULES = {"editorial": r"\.mp-l-editorial \.mp-body \{[^}]*grid-template-columns: var\(--mp-split, {v}\) 1fr;",
                   "ticket": r"\.mp-ticket \{[^}]*grid-template-columns: minmax\(0, 1fr\) var\(--mp-split, {v}\);",
                   "split": r"\.mp-l-split \.mp-side \{[^}]*width: var\(--mp-split, {v}\);",
                   "cork": r"\.mp-l-cork \.mp-board \{[^}]*grid-template-columns: var\(--mp-split, {v}\) 1fr;",
                   "cover": r"\.mp-l-cover \.mp-cover \{[^}]*grid-template-columns: var\(--mp-split, {v}\) 1fr;",
                   "notebook": r"\.mp-l-notebook \.mp-row \{[^}]*grid-template-columns: var\(--mp-split, {v}\) 1fr;"}

    def test_the_column_rule_and_blocks_together(self):
        """Round 27 (DESIGN-27 §B6, "use the empty space"): a column's blocks sit together at its top (no spreading over
        its height); the rule between a layout's two columns may move a step or two toward the column that needs the
        room — the steps in the poster (data-mp-widths, the build's first: the stylesheet's own; data-mp-sizes: the
        column a larger value widens, then the other), the stylesheet reading --mp-split. The fit (assets/js/monthly.js)
        picks; tests/browser/test_r26b_posters.py checks what it picks."""
        css = (ROOT / "src" / "assets" / "css" / "areas" / "monthly.css").read_text(encoding="utf-8")
        for rule in re.findall(r"\.mp-l-\w+ \.mp-(?:col|content|page|side|main|stub|feature|rail) \{[^}]*\}", css):
            self.assertNotRegex(rule, r"justify-content: space-(?:between|around|evenly)", rule[:60])
        for name, page in self.r["html"].items():
            if name.startswith(("empty", "extras-only")):
                continue
            layout = name.rsplit("-", 1)[0]
            with self.subTest(poster=name):
                tags = re.findall(r'<div class="[^"]*" (?:data-mp-slot="\w+" )?data-mp-widths="([^"]+)" data-mp-sizes="(\w+) (\w+)"', page)
                self.assertEqual(len(tags), 1, "one rule between the columns")
                widths, wide, other = tags[0]
                vals = widths.split()
                self.assertEqual(len(vals), len(set(vals)))
                self.assertGreaterEqual(len(vals), 3)
                unit = re.fullmatch(r"[\d.]+(fr|px)", vals[0]).group(1)
                for v in vals:
                    self.assertRegex(v, rf"^\d+(\.\d+)?{unit}$", "one unit")
                # a step or two each way at most, the build's in the middle
                lower = sum(float(v[:-len(unit)]) < float(vals[0][:-len(unit)]) for v in vals)
                self.assertLessEqual(lower, 2)
                self.assertLessEqual(len(vals) - 1 - lower, 2)
                self.assertRegex(css, self.SPLIT_RULES[layout].replace("{v}", re.escape(vals[0])))
                for slot in (wide, other):
                    self.assertIn(f'data-mp-slot="{slot}"', page)
        # the ticket's and the split's masthead stay inside a narrower column; the ticket's notches stay on its perforation
        self.assertIn(".mp-l-ticket .mp-head { --mp-w: min(540px, calc(912px - var(--mp-split, 372px)));", css)
        self.assertIn(".mp-l-split .mp-head { --mp-w: min(320px, calc(var(--mp-split, 404px) - 84px));", css)
        self.assertIn("right: calc(var(--mp-split, 372px) - 26px);", css)

    def test_the_share_picture_and_the_png_wait_for_the_fit(self):
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from scripts.ops import poster_share as PS
        self.assertIn('poster.hasAttribute("data-mp-fit")', PS.ISOLATE)
        self.assertIn(f"Date.now() - t0 < {PS.FIT_WAIT_MS}", PS.ISOLATE)
        js = (ROOT / "src" / "assets" / "js" / "monthly.js").read_text(encoding="utf-8")
        self.assertIn('p.setAttribute("data-mp-fit", "");', js)
        self.assertIn("Promise.all([loadLib(), fontsReady, fitDone])", js)
        css = (ROOT / "src" / "assets" / "css" / "areas" / "monthly.css").read_text(encoding="utf-8")
        self.assertIn("width: 1080px; height: 1350px;", css)          # the poster's size is kept
        self.assertNotIn(".mp-more", css)

    def test_the_unfitted_poster_and_the_masthead(self):
        """Before its fit (or without JavaScript) a busy poster's columns are clipped (overflow: clip, no box moves),
        never the copy the fit measures (it has no data-mp-poster) nor the fitted poster; a month's name with a
        descender gets room under it (the cover's tagline, in the masthead's corner, keeps its place). The browser
        checks (tests/browser/test_r26b_posters.py MastheadClear, UnfittedClipped) look at what is drawn."""
        css = (ROOT / "src" / "assets" / "css" / "areas" / "monthly.css").read_text(encoding="utf-8")
        js = (ROOT / "src" / "assets" / "js" / "monthly.js").read_text(encoding="utf-8")
        macro = (ROOT / "src" / "_includes" / "macros" / "monthly.njk").read_text(encoding="utf-8")
        clip = re.search(r"\[data-mp-poster\]:not\(\[data-mp-fit\]\) :is\(([^)]*)\) \{ overflow: clip;", css)
        self.assertIsNotNone(clip)
        self.assertIn(".mp-body > .mp-col", clip.group(1))
        # a Spanish poster starts smaller until its fit (its longer words: March, June, September 2027 lost dates),
        # never the copy the fit measures, nor the fitted poster
        self.assertIn('[data-mp-poster]:not([data-mp-fit])[lang="es"] { font-size: 21px; }', css)
        self.assertIn('c.removeAttribute("data-mp-poster");', js)
        self.assertIn('<header class="mp-head{% if r/[gjpqy]/.test(m.name) %} mp-head--desc{% endif %}"', macro)
        self.assertLess(css.index(".mp-head--desc .mp-tag { margin-top: 24px !important; }"), css.index(".mp-l-cover .mp-tag {"))
        heads = [re.search(r'<header class="(mp-head[^"]*)"', p).group(1) for n, p in self.r["html"].items() if not n.startswith("empty")]
        self.assertEqual(set(heads), {"mp-head"}, "October / Octubre: no descender")


# ------------------------------------------------------------------ "Add this month's dates to my calendar"
ICS_JS = r"""
const M = await imp("eleventy/filters/monthly.js");
const C = await imp("eleventy/filters/committee.js");
const { db, site, carry } = input;
const now = new Date(input.now);
const res = {};
for (const [key, lang] of input.runs) {
  const m = M.monthModel(key, db, carry, site, lang, now);
  res[`${key}:${lang}`] = { ics: M.monthIcs(m, db, site, lang, now), path: M.icsPath(key, lang), url: m.icsUrl };
}
// /events.ics as the site writes it: the same events, the same UIDs
res.events = C.buildIcs(C.normalizeEvents(db.events.items, site, "en", { monthsBack: 3, monthsAhead: 12, now }), { lang: "en", now, name: "x" });
res.eventsEs = C.buildIcs(C.normalizeEvents(db.events.items, site, "es", { monthsBack: 3, monthsAhead: 12, now }), { lang: "es", now, name: "x" });
// the titles /events/ shows (its cards: filter cmEvents = normalizeEvents)
res.titles = Object.fromEntries(["en", "es"].map((l) => [l, C.normalizeEvents(db.events.items, site, l, { monthsBack: 3, monthsAhead: 12, now }).map((e) => e.title)]));
if (input.filter) res.filter = filters.mpIcs(input.filter, db, carry, site, "en");
out(res);
"""


def unfold(ics: str) -> list[str]:
    out: list[str] = []
    for line in ics.split("\r\n"):
        if line.startswith(" ") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def vevents(ics: str) -> list[dict]:
    """Each event's own lines (its reminder, a VALARM inside it, is left out: its DESCRIPTION is the alarm's)."""
    evs, cur, alarm = [], None, False
    for line in unfold(ics):
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            evs.append(cur)
            cur = None
        elif line in ("BEGIN:VALARM", "END:VALARM"):
            alarm = line == "BEGIN:VALARM"
        elif cur is not None and not alarm and ":" in line:
            k, v = line.split(":", 1)
            cur[k] = v
    return evs


class MonthCalendar(unittest.TestCase):
    """F-4: each month page links a calendar file of its dates (src/pages/monthly-ics.11ty.js, at icsPath): the month's
    date rows as /events.ics writes them — the same UIDs (a calendar with both keeps one copy), the committee meeting
    with its details —, this month only what is not over, and the story deadlines as all-day entries; valid RFC 5545
    (CRLF, lines folded at 75 octets, TEXT escaped)."""

    def setUp(self):
        db = full_db()
        db["events"]["items"].append(event("ev:qa", "2026-11-07T15:00:00Z", "2026-11-07T17:00:00Z", "Workshop; Q&A, open",
                                           url="https://neta65.org/event/qa", extra={"city": "Plano"}))
        # a calendar's spaces inside the brackets (La Viña's "XLII … ( A.A. Un camino a la vida )")
        db["events"]["items"].append(event("ev:br", "2026-11-20", "2026-11-22", "XLII Zone Gathering ( A Way of Life )",
                                           title_es="XLII Reunión de Zona ( Un camino a la vida )",
                                           extra={"city": "Longview", "all_day": True}))
        site = dict(SITE, url="https://example.org/site")
        self.r = run_js(self, ICS_JS, data={"db": db, "site": site, "carry": CARRY, "now": NOW_A, "filter": "2026-10",
                                            "runs": [["2026-10", "en"], ["2026-10", "es"], ["2026-11", "en"], ["2026-11", "es"]]},
                        env={"MONTHLY_NOW": NOW_A})

    def test_a_valid_calendar(self):
        for name in ("2026-10:en", "2026-10:es", "2026-11:en"):
            ics = self.r[name]["ics"]
            with self.subTest(file=name):
                self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n") and ics.endswith("END:VCALENDAR\r\n"))
                self.assertNotIn("\n", ics.replace("\r\n", ""), "CRLF line ends only")
                for line in ics.split("\r\n"):
                    self.assertLessEqual(len(line.encode("utf-8")), 75, line)
                lines = unfold(ics)
                self.assertEqual(lines.count("BEGIN:VEVENT"), lines.count("END:VEVENT"))
                for ev in vevents(ics):
                    self.assertTrue(ev["UID"].endswith("@neta65-gvlv") and ev.get("DTSTAMP") and ev.get("SUMMARY"))
        self.assertIn("SUMMARY:Workshop\\; Q&A\\, open", unfold(self.r["2026-11:en"]["ics"]))

    def test_the_months_dates_and_deadlines(self):
        evs = {e["UID"]: e for e in vevents(self.r["2026-10:en"]["ics"])}
        site_uids = {e["UID"] for e in vevents(self.r["events"])}
        dated = [u for u in evs if not u.startswith("deadline-")]
        self.assertEqual(sorted(dated), sorted(u for u in dated if u in site_uids), "the same UIDs as /events.ics")
        self.assertNotIn("ev-ws-oct3@neta65-gvlv", evs)                     # October 3: over at build time
        for uid in ("ev-talk@neta65-gvlv", "ev-committee-2026-10-21@neta65-gvlv", "ev-feed@neta65-gvlv", "ev-assembly@neta65-gvlv"):
            self.assertIn(uid, evs)
        self.assertEqual(evs["ev-committee-2026-10-21@neta65-gvlv"]["DTSTART"], "20261022T000000Z")
        self.assertEqual((evs["ev-assembly@neta65-gvlv"]["DTSTART;VALUE=DATE"], evs["ev-assembly@neta65-gvlv"]["DTEND;VALUE=DATE"]),
                         ("20261030", "20261102"))
        dl = evs["deadline-ed-gv-2027-06@neta65-gvlv"]
        self.assertEqual((dl["DTSTART;VALUE=DATE"], dl["DTEND;VALUE=DATE"], dl["TRANSP"]), ("20261015", "20261016", "TRANSPARENT"))
        self.assertEqual(dl["SUMMARY"], "Story deadline: “Emotional Sobriety” — Grapevine")
        self.assertIn("https://example.org/site/contribute/#deadlines", dl["DESCRIPTION"])
        self.assertEqual(dl["CATEGORIES"], "Story deadlines")
        self.assertIn("deadline-ed-gv-2027-07@neta65-gvlv", evs)            # due November 1: on October's page too
        cal = unfold(self.r["2026-10:en"]["ics"])
        self.assertIn("X-WR-CALNAME:NETA 65 Grapevine & La Viña — October 2026", cal)
        # Spanish: its own words and UIDs (as /es/events.ics)
        es = {e["UID"]: e for e in vevents(self.r["2026-10:es"]["ics"])}
        self.assertIn("ev-committee-2026-10-21-es@neta65-gvlv", es)
        self.assertEqual(es["deadline-ed-gv-2027-06-es@neta65-gvlv"]["SUMMARY"],
                         "Fecha límite para historias: “Sobriedad emocional” — Grapevine (en inglés)")
        self.assertIn("X-WR-CALNAME:La Viña y Grapevine de NETA 65 — octubre de 2026", unfold(self.r["2026-10:es"]["ics"]))
        # a later month: every date (the booth of November and its committee meeting, worked out from the rule)
        nov = {e["UID"] for e in vevents(self.r["2026-11:en"]["ics"])}
        self.assertTrue({"ev-rec-2026-11-14@neta65-gvlv", "ev-committee-2026-11-18@neta65-gvlv", "ev-qa@neta65-gvlv"} <= nov, nov)

    def test_a_title_reads_the_same_everywhere(self):
        """The brackets' spaces a calendar left ("( A Way of Life )") go in one place (committee.js tidyBrackets):
        /events/' cards, /events.ics and the month's calendar file read like the poster and the month's Dates row."""
        want = {"en": "XLII Zone Gathering (A Way of Life)", "es": "XLII Reunión de Zona (Un camino a la vida)"}
        for lang, files in (("en", ("2026-11:en", "events")), ("es", ("2026-11:es", "eventsEs"))):
            with self.subTest(lang=lang):
                self.assertIn(want[lang], self.r["titles"][lang])
                self.assertFalse([t for t in self.r["titles"][lang] if re.search(r"[(¿¡] |\s\)", t)])
                for f in files:
                    ics = self.r[f]["ics"] if isinstance(self.r[f], dict) else self.r[f]
                    summary = [e["SUMMARY"] for e in vevents(ics) if e["UID"].startswith("ev-br")]
                    self.assertEqual(summary, [want[lang]], f)

    def test_where_the_file_is(self):
        self.assertEqual((self.r["2026-10:en"]["path"], self.r["2026-10:es"]["path"]),
                         ("/monthly/2026-10/neta65-grapevine-2026-10-en.ics", "/es/monthly/2026-10/neta65-grapevine-2026-10-es.ics"))
        self.assertEqual(self.r["2026-10:en"]["url"], self.r["2026-10:en"]["path"])
        strip = lambda s: re.sub(r"DTSTAMP:\d+T\d+Z", "", s)
        self.assertEqual(strip(self.r["filter"]), strip(self.r["2026-10:en"]["ics"]), "the page's filter writes the same file")
        page = (ROOT / "src" / "pages" / "monthly-ics.11ty.js").read_text(encoding="utf-8")
        self.assertIn('pagination: { data: "monthlyPages"', page)
        self.assertIn("permalink: (data) => icsPath(data.mpage.key, data.mpage.lang)", page)
        self.assertIn("eleventyExcludeFromCollections: true", page)       # not a page: out of the sitemap
        month = (ROOT / "src" / "pages" / "monthly-month.njk").read_text(encoding="utf-8")
        self.assertIn('href="{{ m.icsUrl }}" type="text/calendar"', month)
        self.assertIn('"monthly.ics_link" | t(lang, { month: m.monthName })', month)


class MonthCalendarClock(unittest.TestCase):
    """A month's calendar file has its committee meeting whatever the computer's clock says: the meetings are worked
    out from the build's "now" (committee.js meetingDates, as normalizeEvents is given it) — not from the real date,
    which dropped November 2026's meeting from its file once the computer's clock read 2027, and every meeting from
    a preview build's months (MONTHLY_NOW) far from today."""

    def test_the_computers_clock_changes_nothing(self):
        db = full_db()
        for clock in ("2027-01-01T06:30:00Z", "2027-06-02T15:00:00Z", "2025-01-15T15:00:00Z"):
            with self.subTest(clock=clock):
                r = run_js(self, ICS_JS, data={"db": db, "site": SITE, "carry": CARRY, "now": NOW_A, "runs": [["2026-11", "en"], ["2027-10", "en"]]},
                           now=clock)
                self.assertIn("ev-committee-2026-11-18@neta65-gvlv", {e["UID"] for e in vevents(r["2026-11:en"]["ics"])})
                self.assertIn("ev-committee-2027-10-20@neta65-gvlv", {e["UID"] for e in vevents(r["2027-10:en"]["ics"])}, "the window's last month")

    def test_a_preview_build_far_from_today(self):
        # MONTHLY_NOW=2030-03-05: the March 2030 page lists the meeting of Wednesday, March 20 — and so does its file
        r = run_js(self, r"""
            const M = await imp("eleventy/filters/monthly.js");
            const db = input.db, site = input.site;
            out({ row: M.monthModel("2030-03", db, {}, site, "en").dates.filter((d) => d.kind === "committee").map((d) => d.id),
                  ics: filters.mpIcs("2030-03", db, {}, site, "en"), later: filters.mpIcs("2031-03", db, {}, site, "en") });""",
                   data={"db": full_db(), "site": SITE}, env={"MONTHLY_NOW": "2030-03-05"})
        self.assertEqual(r["row"], ["ev:committee:2030-03-20"])
        self.assertIn("ev-committee-2030-03-20@neta65-gvlv", {e["UID"] for e in vevents(r["ics"])})
        self.assertIn("ev-committee-2031-03-19@neta65-gvlv", {e["UID"] for e in vevents(r["later"])}, "a year on: the window's last month")


class LaterMonthSeries(unittest.TestCase):
    """F-4: a later month's date of a monthly series, worked out from its rule (events.json lists only its next dates),
    is in that month's calendar file too — written from the series' own record."""

    def test_the_booth_in_april(self):
        rule_db = RuleBuiltDates().db()
        site = {"url": "https://example.org/site", "meeting": RuleBuiltDates.MEETING, "recurring_events": [RuleBuiltDates.BOOTH]}
        r = run_js(self, ICS_JS, data={"db": rule_db, "site": site, "carry": {}, "now": NOW_A, "runs": [["2027-04", "en"]]})
        evs = {e["UID"]: e for e in vevents(r["2027-04:en"]["ics"])}
        booth = evs["ev-recurring-citywide-dallas-2027-04-10@neta65-gvlv"]
        self.assertEqual((booth["DTSTART"], booth["DTEND"], booth["SUMMARY"]), ("20270410T220000Z", "20270411T010000Z", "GV/LV booth at CityWide Dallas"))
        self.assertIn("ev-committee-2027-04-21@neta65-gvlv", evs)


# ------------------------------------------------------------------ printed posters' QR codes: 12 months back
class PastMonths(unittest.TestCase):
    """F-5: a poster printed for a month stays on a corkboard: its QR code (the month's page) keeps working for the 12
    months before this one — each a small page that sends the reader to /monthly/ — and those pages stay out of the
    sitemap, the feeds and the search index (out of the collections)."""

    def test_twelve_months_of_redirect_pages(self):
        r = run_js(self, """
            const M = await imp("eleventy/filters/monthly.js");
            const globals = {};
            const cfg = new Proxy({}, { get(_t, name) { return name === "addGlobalData" ? (n, fn) => { globals[n] = fn; } : () => {}; } });
            M.default(cfg, { translateKey: (k) => k });
            out({ past: globals.monthlyPastPages(), keys: globals.monthlyKeys() });""", env={"MONTHLY_NOW": NOW_A})
        past = r["past"]
        self.assertEqual(len(past), 24)
        en = [p["key"] for p in past if p["lang"] == "en"]
        self.assertEqual(en, ["2026-09", "2026-08", "2026-07", "2026-06", "2026-05", "2026-04", "2026-03", "2026-02", "2026-01",
                              "2025-12", "2025-11", "2025-10"])
        self.assertEqual(sorted(p["key"] for p in past if p["lang"] == "es"), sorted(en))
        self.assertFalse(set(en) & set(r["keys"]), "never a month the window has a page for")
        self.assertEqual(r["keys"][0], "2026-10")
        page = (ROOT / "src" / "pages" / "monthly-past.njk").read_text(encoding="utf-8")
        for needle in ("pagination: { data: monthlyPastPages", "sitemap: false", "eleventyExcludeFromCollections: true",
                       '{% include "partials/redirect-head.njk" %}'):
            self.assertIn(needle, page)
        self.assertNotIn("noindex", page)          # (round 43: a redirect with a canonical to /monthly/)
        self.assertIn("if (p.data?.sitemap === false) continue;", (ROOT / "src" / "pages" / "sitemap.11ty.js").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ the hub's posters, printing
class HubPosters(unittest.TestCase):
    """P5-8: the hub no longer carries 14 full posters (~200 KB of its ~380 KB): this month (the hero, the "This
    month" card) and the coming months show a miniature (posterMini: the design and one theme, a few KB, no dates,
    deadlines or QR code), each a link to its month's page where the poster itself is. No script involved: the
    page shows the same with or without JavaScript."""

    def test_the_hub_shows_miniatures(self):
        hub = (ROOT / "src" / "pages" / "monthly.njk").read_text(encoding="utf-8")
        self.assertEqual(hub.count("mp.posterMini("), 3)
        self.assertNotIn("mp.poster(", hub)
        macros = (ROOT / "src" / "_includes" / "macros" / "monthly.njk").read_text(encoding="utf-8")
        mini = macros[macros.index("{% macro posterMini"):]
        mini = mini[:mini.index("{% endmacro %}")]
        for heavy in ("mpQr", "foot(", "dates(", "story(", "botm(", "<h2", "<h3", " id="):
            self.assertNotIn(heavy, mini, heavy)
        self.assertIn("{{ deco(m.design) }}", mini)
        self.assertIn('class="mp-poster mp-mini mp-mini--{{ m.layout }} mp-d-{{ m.design }}"', mini)
        css = (ROOT / "src" / "assets" / "css" / "areas" / "monthly.css").read_text(encoding="utf-8")
        for layout in ("editorial", "ticket", "split", "cork", "cover", "notebook"):
            self.assertIn(f".mp-mini--{layout} ", css, layout)
        js = (ROOT / "src" / "assets" / "js" / "monthly.js").read_text(encoding="utf-8")
        self.assertIn('".mp-stage:not(.mp-stage--thumb) [data-mp-poster]"', js)       # only a month page's poster is fitted
        self.assertNotIn("data-mp-poster", mini)


class Print(unittest.TestCase):
    """P4-9: the poster's print rule is a named page (mp-letter) on the poster itself; no stylesheet has an unnamed
    @page, which would set the paper and margins of every page the site prints (all area files are in every page's
    stylesheet)."""

    def test_named_pages_only(self):
        for f in sorted((ROOT / "src" / "assets" / "css").rglob("*.css")):
            with self.subTest(file=f.name):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"@page\s*\{", "an unnamed @page")
        css = (ROOT / "src" / "assets" / "css" / "areas" / "monthly.css").read_text(encoding="utf-8")
        self.assertIn("@page mp-letter { size: letter; margin: 0.35in; }", css)
        self.assertIn("body.mp-page .mp-stage { page: mp-letter;", css)


if __name__ == "__main__":
    unittest.main()
