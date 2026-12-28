"""The monthly digest is written twice — by the website (/digest/, eleventy/filters/community.js →
buildMonthlyDigest) and by the e-mail (scripts/notify/send_digest.py, standard library only so the
e-mail job needs no Node.js). Their rules are copies of each other ("keep them equal"); this test
builds the same editions with BOTH and compares what each one picked, so a rule changed on one side
only fails here instead of drifting quietly:

  the edition (the month covered, the month it comes out in), the month's news by group (the photo albums
  and their photo counts, the podcast/YouTube twins, the Instagram posts, the counts), the Instagram
  accounts (each one's count and newest posts), the magazine issues whose stories came out in the month
  (stories of the month, all of the issue's, free ones, "current", highlights, label, theme), the Area 65 /
  Texas writers, the events that took place (the committee meeting included) and the guest speaker of the
  committee meeting the toolkit's pointer names (the month it comes out in, while that meeting is ahead).

Two data sets: a small one made for the edge cases (a bulletin post that expired the day before, seen
in the small hours of the 1st; a post scheduled with `publish:`; posts saved after the month their date
names; a video and an Instagram post at 11:30 PM
on the last day; stories published on the last day and on the 1st, stories without a pub_date; a removed
story of a newer issue; committee files added after the month their name dates them to; an album with a
photo of the next month; a dated flyer; a skipped committee meeting …) and the repository's own data for
several editions. TextSmoke renders the WhatsApp / e-mail text of the page and DaySpelling compares how
the page and the e-mail write an event's days (the other rendered words are not compared with the
e-mail's — tests/test_send_digest.py checks those). Skipped without Node.js and the site's npm packages
(tests/nodejs.py).

    python -m unittest tests.test_digest_parity -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
import test_send_digest as SD  # noqa: E402  (its fixture: a realistic September 2026 edition)

from scripts.notify import send_digest as D  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# What buildMonthlyDigest picked, in the same shape as summary() below.
PICK_JS = r"""
const C = await imp("eleventy/filters/community.js");
const summary = (md) => ({
  edition: { key: md.edition.key, out: md.edition.out },
  news: Object.fromEntries(Object.entries(md.news).map(([k, v]) => [k, v.map((i) => i.id)])),
  albums: md.news.drive.filter((i) => i._album).map((i) => [i.id, i._count]),
  twins: md.news.episode.filter((i) => i._twin).map((i) => [i.id, i._twin.id]),
  instagram: md.instagram.map((a) => [a.key, a.username, a.count, a.newest.map((p) => p.id)]),
  counts: md.counts,
  archive: md.archive,
  total: md.total,
  issues: md.issues.map((i) => ({ pub: i.pub, key: i.key, count: i.count, total: i.total, free: i.free, current: i.current,
                                  highlights: i.highlights.map((a) => a.id), label_en: i.label.en, theme: i.theme })),
  writers: { neta65: md.writers.neta65.map((i) => i.id || i.url), texas: md.writers.texas.map((i) => i.id || i.url) },
  events: md.events.map((e) => e.id),
  speaker: md.toolkit.speaker ? [md.toolkit.speaker.ymd, md.toolkit.speaker.name, md.toolkit.speaker.topic.en, md.toolkit.speaker.topic.es] : null,
});
let db, site;
if (input.dir) {
  const fs = await import("node:fs");
  db = {};
  for (const f of fs.readdirSync(input.dir)) if (f.endsWith(".json")) db[f.slice(0, -5)] = JSON.parse(fs.readFileSync(input.dir + "/" + f, "utf8"));
  if (!db.spotlight) db.spotlight = { items: [] };
  // as src/_data/db.js does (since round 37): the cancelled events out of the events, and the flyers only they use
  // out of the uploads (eleventy/cancelled-events.js — send_digest.py site_events / cancelled_flyer_ids)
  const K = await imp("eleventy/cancelled-events.js");
  if (db.events) K.splitCancelled(db.events, input.events_dir || "-none-");
  if (db.events) K.hideCancelledFlyers(db);
  site = input.site;
} else {
  db = (await imp("src/_data/db.js")).default();
  site = (await imp("src/_data/site.js")).default();
}
const res = {};
for (const [month, now] of input.cases) {
  res[`${month}@${now}`] = summary(C.buildMonthlyDigest(db, { site, now: new Date(now), month: month || undefined }));
}
out(res);
"""


def summary(data: dict) -> dict:
    """What send_digest.collect picked, in the shape PICK_JS writes."""
    return {
        "edition": {"key": data["edition"]["key"], "out": data["edition"]["out"]},
        "news": {g: [i["id"] for i in v] for g, v in data["groups"].items()},
        "albums": [[i["id"], i["_count"]] for i in data["groups"]["drive"] if i.get("_album")],
        "twins": [[i["id"], i["_twin"]["id"]] for i in data["groups"]["episode"] if i.get("_twin")],
        "instagram": [[a["key"], a["username"], a["count"], [p["id"] for p in a["newest"]]] for a in data["instagram"]],
        "counts": D.counts(data),
        # (round 50) the covers of older issues (an archive import), and the count without them: "N new in <month>"
        "archive": D.archive_counts(data),
        "total": D.news_count(data),
        "issues": [{"pub": i["pub"], "key": i["key"], "count": i["count"], "total": i["total"], "free": i["free"],
                    "current": i["current"], "highlights": [a["id"] for a in i["highlights"]], "label_en": i["label"]["en"],
                    "theme": i["theme"]} for i in data["issues"]],
        "writers": {k: [i.get("id") or i.get("url") for i in v] for k, v in data["writers"].items()},
        "events": [e["id"] for e in data["events"]],
        "speaker": [s["ymd"], s["name"], s["topic"]["en"], s["topic"]["es"]] if (s := data.get("speaker")) else None,
    }


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Parity:
    maxDiff = None

    """Compare JS and Python for each (month, now)."""

    def compare(self, js: dict, cases: list[tuple[str, datetime]], highlights: int, max_per: int) -> None:
        for month, now in cases:
            key = f"{month}@{iso(now)}"
            py = summary(D.collect(now, month or None, max_per, highlights))
            with self.subTest(edition=key):
                self.assertIn(key, js)
                for field in py:
                    with self.subTest(field=field):
                        self.assertEqual(js[key][field], py[field], f"{key}: community.js and send_digest.py differ on {field}")


# the edge-case fixture's settings: August's committee meeting (the 19th) was skipped
EDGE_CONFIG = SD.CONFIG.replace("skip_dates: []", 'skip_dates: ["2026-08-19"]')


class FixtureParity(SD.DigestCase, Parity):
    config = EDGE_CONFIG

    def test_the_edge_cases(self):
        self.full_month()
        # bulletin posts: one that expired on the last day of the month (gone on the 1st in the small hours
        # too, Central time), one that lasts through the 1st, one written in August and scheduled for
        # September 2 (`publish:`), one scheduled for October 2; and — each counts on the day it was added
        # to the site — one written in August but saved on September 10, one dated September 28 but saved
        # on October 3, after the September e-mail, one dated with its event's day (October 10, expiring
        # then) but saved on September 25
        self.write("announcements", {"items": [
            SD.item("ann:1", "announcement", "committee", "2026-09-05", "New GVR orientation", url="/bulletin/#new",
                    extra={"body_md": "Join us **Saturday**.", "pinned": True}),
            SD.item("ann:sep30", "announcement", "committee", "2026-09-06", "Until the 30th", extra={"expires": "2026-09-30"}),
            SD.item("ann:oct1", "announcement", "committee", "2026-09-07", "Until the 1st", extra={"expires": "2026-10-01"}),
            SD.item("ann:sched", "announcement", "committee", "2026-08-28", "Scheduled for September", extra={"publish": "2026-09-02"}),
            SD.item("ann:later", "announcement", "committee", "2026-09-20", "Scheduled for October", extra={"publish": "2026-10-02"}),
            SD.item("ann:aug-saved", "announcement", "committee", "2026-08-20", "Saved in September", first_seen="2026-09-10T14:00:00Z"),
            SD.item("ann:saved-oct", "announcement", "committee", "2026-09-28", "Saved on October 3", first_seen="2026-10-03T14:00:00Z"),
            SD.item("ann:ahead", "announcement", "committee", "2026-10-10", "Fall Assembly sign-ups",
                    first_seen="2026-09-25T15:00:00Z", extra={"expires": "2026-10-10"}),
        ]})
        # August: a booth and a committee meeting that was skipped (settings) — the August digest has the booth only
        events = json.loads((self.site_dir / "events.json").read_text(encoding="utf-8"))["items"]
        # October's committee meeting has a guest speaker (the sync's extra.speaker): the September digest's pointer
        # names them while that meeting is ahead (the edition read on October 20 too), never once it has begun
        for e in events:
            if e["id"] == "ev:committee:2026-10-21":
                e["extra"]["speaker"] = {"name": "Rick W.", "position": {"en": "Past delegate", "es": "Ex delegado"},
                                         "topic": {"en": "How the committee works", "es": "Cómo trabaja el comité"}}
        self.write("events", {"items": events + [
            SD.event("ev:aug-ws", "2026-08-22T15:00:00Z", "2026-08-22T18:00:00Z", "August workshop")]})
        # the magazines: a story whose pub_date could not be worked out counts on its issue's earliest one
        # (the October Grapevine's: September 23); one of an issue without any pub_date is in no edition (never
        # by first_seen); a removed story of a newer issue does not make the October issue old — /read/ does
        # not list it (read.js live()), and neither does the e-mail
        articles = json.loads((self.site_dir / "articles.json").read_text(encoding="utf-8"))
        articles["items"] += [
            dict(SD.article("gv:nopd", "gv", "2026-10", None, "No pub_date"), first_seen="2026-10-03T12:00:00Z"),
            dict(SD.article("gv:nodates", "gv", "2026-07", None, "An issue without dates"), first_seen="2026-09-24T12:00:00Z"),
            dict(SD.article("gv:gone-nov", "gv", "2026-11", "2026-09-28", "Removed"), status="gone"),
        ]
        self.write("articles", articles)
        # Instagram: a removed post, and a post of another account (after the magazines')
        ig = json.loads((self.site_dir / "instagram.json").read_text(encoding="utf-8"))
        ig["items"] += [dict(SD.post("ig:gone", "lv", "2026-09-11T15:00:00Z"), status="gone"),
                        SD.post("ig:other", "xx", "2026-09-15T15:00:00Z")]
        self.write("instagram", ig)
        cfg = yaml.safe_load(EDGE_CONFIG)
        site = {**cfg["site"], "meeting": cfg.get("meeting") or {}, "digest": cfg.get("digest") or {}, "links": {},
                "recurring_events": []}
        cases = [("", SD.OCT1),                                                   # the September digest goes out
                 ("", datetime(2026, 10, 1, 6, 30, tzinfo=timezone.utc)),         # 1:30 AM CDT on October 1
                 ("", datetime(2026, 10, 20, 15, 5, tzinfo=timezone.utc)),        # later in October
                 ("2026-10", SD.OCT1),                                            # a preview of October on the 1st
                 ("", datetime(2026, 11, 1, 15, 5, tzinfo=timezone.utc)),         # the October digest (late uploads)
                 ("2026-08", datetime(2026, 9, 1, 15, 5, tzinfo=timezone.utc))]   # August's (its meeting skipped)
        js = run_js(self, PICK_JS, data={"dir": str(self.site_dir), "site": site, "cases": [[m, iso(n)] for m, n in cases]})
        highlights = int((cfg.get("digest") or {}).get("highlights") or 3)
        max_per = int((cfg.get("digest") or {}).get("per_section") or 5)
        self.compare(js, cases, highlights, max_per)
        # and the rules themselves
        early = summary(D.collect(datetime(2026, 10, 1, 6, 30, tzinfo=timezone.utc), None, max_per, highlights))
        self.assertEqual(early["news"]["announcement"], ["ann:1", "ann:ahead", "ann:aug-saved", "ann:oct1", "ann:sched"])  # pinned, then newest
        self.assertIn("yt:late", early["news"]["video"])                                        # 11:30 PM CDT on the 30th
        self.assertIn("lv:a2", early["news"]["article"])                                        # published on the 30th
        self.assertNotIn("gv:a5", early["news"]["article"])                                     # … on October 2
        self.assertEqual(early["albums"], [["album:f:Booth", 3]])                               # the October photos are not in it
        self.assertNotIn("flyer", json.dumps(early["news"]))
        self.assertEqual(early["news"]["drive"], ["doc:aug", "album:f:Booth", "doc1"])           # added in September
        self.assertIn("gv:nopd", early["news"]["article"])                                       # its issue's day
        self.assertNotIn("gv:nodates", json.dumps(early))                                         # no day: never
        self.assertEqual([i["current"] for i in early["issues"] if i["key"] == "2026-10"], [True])  # the removed story
        self.assertEqual(early["instagram"], [["gv", "alcoholicsanonymous_gv", 4, ["ig:g4", "ig:g3", "ig:g2"]],
                                              ["lv", "alcoholicosanonimos_lv", 1, ["ig:l1"]], ["xx", "xx", 1, ["ig:other"]]])
        later = summary(D.collect(datetime(2026, 11, 1, 15, 5, tzinfo=timezone.utc), None, max_per, highlights))
        self.assertEqual(later["news"]["announcement"], ["ann:saved-oct", "ann:later"])            # saved / scheduled in October
        self.assertEqual(later["news"]["drive"], ["doc:min", "album:f:Booth"])                    # October's uploads
        self.assertEqual(later["albums"], [["album:f:Booth", 2]])                                # ph4 and the late ph5
        self.assertEqual(js[f"2026-08@{iso(cases[5][1])}"]["events"], ["ev:rec:2026-08-08", "ev:aug-ws"])   # no meeting: skipped
        self.assertEqual(js[f"2026-10@{iso(SD.OCT1)}"]["events"], ["ev:early"])                # only what has started
        self.assertEqual(early["speaker"], ["2026-10-21", "Rick W.", "How the committee works", "Cómo trabaja el comité"])
        self.assertIsNone(later["speaker"], "November's meeting has no record with a speaker")


class CancelledParity(SD.DigestCase, Parity):
    """Since round 37 a cancelled event (content/events `cancelled: true` → events.json `cancelled`; one still among the
    events that is marked so, or whose own file says so, or that is in both lists — the build's cut, src/_data/db.js)
    took place nowhere: neither the page nor the e-mail lists it among the month's events; and a Drive flyer only
    cancelled events use is no upload of the month (one another event uses too still is)."""

    HEADER = "\n".join(["---", "title: x", "status: cancelled", "---", ""])     # its file (the sync has not read it)
    FLY_OFF, FLY_SHARED = "1FlyerOffxxxxxxxxxxxxxxxx", "1FlyerSharedxxxxxxxxxxxxx"

    def test_cancelled_events_and_their_flyers(self):
        self.full_month()
        events_dir = self.tmp_path / "events"
        events_dir.mkdir()
        (events_dir / "2026-09-19-sep-file.md").write_text(self.HEADER, encoding="utf-8")
        flyer = lambda fid: f"https://drive.google.com/file/d/{fid}/view"   # noqa: E731
        events = json.loads((self.site_dir / "events.json").read_text(encoding="utf-8"))["items"]
        self.write("events", {"items": events + [
            SD.event("ev:manual:sep-live", "2026-09-05T15:00:00Z", "2026-09-05T17:00:00Z", "Live workshop",
                     flyer_url=flyer(self.FLY_SHARED)),
            SD.event("ev:manual:sep-off", "2026-09-12T15:00:00Z", "2026-09-12T17:00:00Z", "Marked cancelled",
                     cancelled=True, flyer_url=flyer(self.FLY_OFF)),
            SD.event("ev:manual:sep-file", "2026-09-19T15:00:00Z", "2026-09-19T17:00:00Z", "Its file says so",
                     file="content/events/2026-09-19-sep-file.md"),
            SD.event("ev:manual:sep-both", "2026-09-20T15:00:00Z", "2026-09-20T17:00:00Z", "In both lists"),
        ], "cancelled": [
            SD.event("ev:manual:sep-split", "2026-09-26T15:00:00Z", "2026-09-26T17:00:00Z", "Split by the sync",
                     cancelled=True, flyer_url=flyer(self.FLY_SHARED)),
            SD.event("ev:manual:sep-both", "2026-09-20T15:00:00Z", "2026-09-20T17:00:00Z", "In both lists", cancelled=True),
        ]})
        drive = json.loads((self.site_dir / "drive.json").read_text(encoding="utf-8"))
        drive["items"] += [SD.item(f"drive:{fid}", "photo", "drive", "2026-09-15", f"{fid}.jpg", category="flyers",
                                   url=flyer(fid), extra={"file_id": fid}) for fid in (self.FLY_OFF, self.FLY_SHARED)]
        self.write("drive", drive)
        cfg = yaml.safe_load(SD.CONFIG)
        site = {**cfg["site"], "meeting": cfg.get("meeting") or {}, "digest": cfg.get("digest") or {}, "links": {},
                "recurring_events": []}
        cases = [("", SD.OCT1)]
        with mock.patch.object(D, "EVENTS_DIR", events_dir):
            js = run_js(self, PICK_JS, data={"dir": str(self.site_dir), "site": site, "events_dir": str(events_dir),
                                             "cases": [[m, iso(n)] for m, n in cases]})
            self.compare(js, cases, 2, 3)
            sep = summary(D.collect(SD.OCT1, None, 3, 2))
        self.assertIn("ev:manual:sep-live", sep["events"])
        for iid in ("ev:manual:sep-off", "ev:manual:sep-file", "ev:manual:sep-both", "ev:manual:sep-split"):
            self.assertNotIn(iid, sep["events"])
        self.assertIn(f"drive:{self.FLY_SHARED}", sep["news"]["drive"])
        self.assertNotIn(f"drive:{self.FLY_OFF}", sep["news"]["drive"])


class AlbumNames(SD.DigestCase):
    """(round 39, N4-4) A photo album's name in the digest — the page's (community.js monthNews → albumTitle) and the
    e-mail's (send_digest.py month_news `_names`) alike: never a machine translation of the committee's Drive folder
    name (the model wrote "International-Equivallent" and "2026 Pantallas"), the folder's own name instead; a name
    that is not a machine translation (a hand-written one, overrides.yml) stays."""

    NAMES_JS = r"""
const conf = await imp("eleventy.config.js");
const C = await imp("eleventy/filters/community.js");
const db = {};        // (fs: the harness's — tests/nodejs.py)
for (const f of fs.readdirSync(input.dir)) if (f.endsWith(".json")) db[f.slice(0, -5)] = JSON.parse(fs.readFileSync(input.dir + "/" + f, "utf8"));
if (!db.spotlight) db.spotlight = { items: [] };
const t = (k, l, v) => conf.translateKey(k, l, v);
const md = C.buildMonthlyDigest(db, { site: input.site, now: new Date(input.now) });
out(md.news.drive.filter((i) => i._album).map((i) => [i.id, C.albumTitle(i, "en", t), C.albumTitle(i, "es", t), i.machine]));
"""

    def test_the_folder_name_never_its_machine_translation(self):
        self.full_month()
        drive = json.loads((self.site_dir / "drive.json").read_text(encoding="utf-8"))
        world = [SD.photo(f"w{i}", "2026-09-14", "International-Equivalent", first_seen="2026-09-14T15:00:00Z") for i in (1, 2)]
        for p in world:       # as the sync wrote it before round 39: a machine translation, marked as one
            p["i18n"]["album"] = {"en": "International-Equivalent", "es": "International-Equivallent"}
            p["machine"] = ["es"]
        archive = SD.photo("h1", "2026-09-15", "Historical Archive", first_seen="2026-09-15T15:00:00Z")
        archive["i18n"]["album"] = {"en": "Historical Archive", "es": "Archivo histórico"}     # hand-written (overrides.yml)
        drive["items"] += world + [archive]
        self.write("drive", drive)
        cfg = yaml.safe_load(SD.CONFIG)
        site = {**cfg["site"], "meeting": cfg.get("meeting") or {}, "digest": cfg.get("digest") or {}, "links": {},
                "recurring_events": []}
        rows = run_js(self, self.NAMES_JS, data={"dir": str(self.site_dir), "site": site, "now": iso(SD.OCT1)})
        page = {row[0]: row[1:3] for row in rows}
        mail_rows = [i for i in D.collect(SD.OCT1, None, 3, 2)["groups"]["drive"] if i.get("_album")]
        mail = {i["id"]: i["_names"] for i in mail_rows}
        # no name of an album row is a machine translation, so nothing on it says "Auto-translated" (digest.njk
        # ui.autoNote): its `machine` is empty, on the page and in the e-mail alike
        self.assertEqual({row[0]: row[3] for row in rows}, {k: [] for k in page})
        self.assertEqual({i["id"]: i["machine"] for i in mail_rows}, {k: [] for k in mail})
        self.assertEqual(mail["album:f:International-Equivalent"], {"en": "International-Equivalent", "es": "International-Equivalent"})
        self.assertEqual(mail["album:f:Historical Archive"], {"en": "Historical Archive", "es": "Archivo histórico"})
        self.assertEqual(page["album:f:International-Equivalent"], ["Photos: International-Equivalent", "Fotos: International-Equivalent"])
        self.assertEqual(page["album:f:Historical Archive"], ["Photos: Historical Archive", "Fotos: Archivo histórico"])
        self.assertNotIn("Equivallent", json.dumps([page, mail], ensure_ascii=False))


class CoverParity(SD.DigestCase, Parity):
    """The magazine covers (drive.py extra.cover — community.js isCover = send_digest.is_cover) are ONE row per
    magazine per month, on the page and in the e-mail alike — counted on the day the site first had them
    (first_seen), whatever issue they are of — never one row per cover album; the intro counts them one by one
    ("4 magazine covers"), and the row reads "Grapevine covers: 3 added" / "Portadas de Grapevine: 3 agregadas"."""

    ROWS_JS = r"""
const conf = await imp("eleventy.config.js");
const C = await imp("eleventy/filters/community.js");
const db = {};        // (fs: the harness's — tests/nodejs.py)
for (const f of fs.readdirSync(input.dir)) if (f.endsWith(".json")) db[f.slice(0, -5)] = JSON.parse(fs.readFileSync(input.dir + "/" + f, "utf8"));
if (!db.spotlight) db.spotlight = { items: [] };
const t = (k, l, v) => conf.translateKey(k, l, v);
const md = C.buildMonthlyDigest(db, { site: input.site, now: new Date(input.now) });
const rows = md.news.drive.filter((i) => i._covers);
out({
  rows: rows.map((i) => [i.id, i._count, i.url, C.albumTitle(i, "en", t), C.albumTitle(i, "es", t)]),
  intro: [C.digestIntro(md, "en", t), C.digestIntro(md, "es", t)],
  text: C.monthlyDigestText(md, ["en", "es"], "whatsapp", input.site, t, {}),
});
"""

    @staticmethod
    def cover(iid: str, pub: str, key: str, first_seen: str) -> dict:
        y, m = int(key[:4]), int(key[5:])
        c = {"pub": pub, "year": y, "month": m if pub == "gv" else None, "issue": (m + 1) // 2 if pub == "lv" else None,
             "months": [m] if pub == "gv" else [m, m + 1], "key": key}
        mag = "Grapevine" if pub == "gv" else "La Viña"
        return SD.photo(iid, f"{key}-01", f"{mag} covers {y}", first_seen=first_seen, extra={"cover": c})

    def test_one_row_per_magazine_per_month(self):
        self.full_month()
        drive = json.loads((self.site_dir / "drive.json").read_text(encoding="utf-8"))
        drive["items"] += [
            self.cover("gv:c2015", "gv", "2015-07", "2026-09-20T15:00:00Z"),        # the back catalogue: added in September
            self.cover("gv:c10", "gv", "2026-10", "2026-09-20T15:00:00Z"),
            self.cover("gv:c11", "gv", "2026-11", "2026-09-28T15:00:00Z"),          # next month's issue, added in September
            self.cover("lv:c09", "lv", "2026-09", "2026-09-21T15:00:00Z"),
            self.cover("gv:c12", "gv", "2026-12", "2026-10-05T15:00:00Z"),          # added in October: October's
            self.cover("lv:c11", "lv", "2026-11", "2026-10-30T15:00:00Z"),
        ]
        self.write("drive", drive)
        cfg = yaml.safe_load(SD.CONFIG)
        site = {**cfg["site"], "meeting": cfg.get("meeting") or {}, "digest": cfg.get("digest") or {}, "links": {},
                "recurring_events": []}
        nov1 = datetime(2026, 11, 1, 15, 5, tzinfo=timezone.utc)
        cases = [("", SD.OCT1), ("", nov1), ("2026-10", SD.OCT1)]
        js = run_js(self, PICK_JS, data={"dir": str(self.site_dir), "site": site, "cases": [[m, iso(n)] for m, n in cases]})
        self.compare(js, cases, 2, 3)
        sep = summary(D.collect(SD.OCT1, None, 3, 2))
        self.assertEqual(sep["news"]["drive"], ["covers:gv", "doc:aug", "covers:lv", "album:f:Booth", "doc1"])
        self.assertEqual(sep["albums"], [["covers:gv", 3], ["covers:lv", 1], ["album:f:Booth", 3]])
        self.assertEqual((sep["counts"]["album"], sep["counts"]["cover"], sep["counts"]["drive"]), (1, 4, 2))
        oct_ = summary(D.collect(nov1, None, 3, 2))
        self.assertEqual([a for a in oct_["albums"] if a[0].startswith("covers:")], [["covers:lv", 1], ["covers:gv", 1]])
        # the words: the page's (community.js albumTitle, digestIntro, the WhatsApp text) and the e-mail's (build_rows)
        rows = run_js(self, self.ROWS_JS, data={"dir": str(self.site_dir), "site": site, "now": iso(SD.OCT1)})
        self.assertEqual(rows["rows"], [["covers:gv", 3, "/photos/?mag=gv#covers", "Grapevine covers: 3 added", "Portadas de Grapevine: 3 agregadas"],
                                        ["covers:lv", 1, "/photos/?mag=lv#covers", "La Viña covers: 1 added", "Portadas de La Viña: 1 agregada"]])
        # (round 50) the intro counts the month's NEWS covers only: the 2015 one is the back catalogue, an archive
        # addition (community.js coverIsArchive = send_digest.cover_is_archive) — the rows above still list all four,
        # and `counts` still counts them; the page and the e-mail alike (compare: `archive`, `total`)
        self.assertEqual(sep["archive"], {"cover": 1})
        self.assertIn("3 magazine covers", rows["intro"][0])
        self.assertIn("3 portadas de las revistas", rows["intro"][1])
        self.assertIn("• Grapevine covers: 3 added\n  Portadas de Grapevine: 3 agregadas\n", rows["text"])
        self.assertIn("/photos/?mag=gv#covers", rows["text"])
        data = D.collect(SD.OCT1, None, 3, 2)
        links = D.Links("https://example.org/site")
        for lang, page in (("en", rows["rows"][0][3]), ("es", rows["rows"][0][4])):
            got, _more = D.build_rows("drive", data["groups"]["drive"], lang, links, "/", 5)
            row = next(r for r in got if r["title"].startswith(("Grapevine", "Portadas de Grapevine")))
            self.assertEqual((row["title"], row["meta"]), (page, ""))
            self.assertEqual(row["url"], "https://example.org/site" + ("/es" if lang == "es" else "") + "/photos/?mag=gv#covers")
        self.assertIn("3 magazine covers", D.count_list(data, "en"))
        self.assertIn("3 portadas de las revistas", D.count_list(data, "es"))
        # the e-mail's intro is the page's, word for word — the archive's covers left out of both alike (the e-mail
        # twin of content-15: a rule changed on one side only turns this red)
        self.assertEqual([D.intro(data, "en"), D.intro(data, "es")], rows["intro"])
        self.assertEqual(D.news_count(data), sum(D.counts(data).values()) - 1)


class RealDataParity(unittest.TestCase, Parity):
    def test_the_repositorys_data(self):
        cfg = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
        digest = cfg.get("digest") or {}
        highlights = D._positive(digest.get("highlights"), 3)
        max_per = D._positive(digest.get("per_section"), 5)
        today = datetime.now(timezone.utc).replace(microsecond=0)
        last = D.edition_of(today)["key"]                        # the digest on /digest/ today

        def sent(month: str) -> datetime:                        # the 1st of the month after it, 15:05 UTC
            y, m = (int(x) for x in D.month_add(month, 1).split("-"))
            return datetime(y, m, 1, 15, 5, tzinfo=timezone.utc)
        cases = [("", today), (last, sent(last)), (D.month_add(last, -1), sent(D.month_add(last, -1))), (D.month_add(last, 1), today)]
        js = run_js(self, PICK_JS, data={"cases": [[m, iso(n)] for m, n in cases]})
        self.compare(js, cases, highlights, max_per)
        self.assertTrue(json.dumps(js))


class TextSmoke(unittest.TestCase):
    """The page's WhatsApp / e-mail texts of the September digest (MONTHLY_NOW = October 1): the new order,
    the one pointer to October's toolkit, nothing of what is current."""

    SCRIPT = r"""
const conf = await imp("eleventy.config.js");
const C = await imp("eleventy/filters/community.js");
const db = (await imp("src/_data/db.js")).default();
const site = (await imp("src/_data/site.js")).default();
const md = filters.cmMonthlyDigest(db, site);
const t = (k, l, v) => conf.translateKey(k, l, v);
const media = { title: filters.mediaTitle, cleanTitle: filters.mediaCleanTitle, videoKind: filters.mediaVideoKind };
out({
  key: md.edition.key,
  wa: C.monthlyDigestText(md, ["en"], "whatsapp", site, t, media),
  waBi: C.monthlyDigestText(md, ["en", "es"], "whatsapp", site, t, media),
  mailBi: C.monthlyDigestText(md, ["es", "en"], "email", site, t, media),
  viaFilter: filters.cmDigestText(md, ["en"], "whatsapp", site).length > 0,
});
"""

    def test_the_september_texts(self):
        r = run_js(self, self.SCRIPT, env={"MONTHLY_NOW": "2026-10-01T15:05:00Z"})
        self.assertEqual(r["key"], "2026-09")
        wa = r["wa"]
        self.assertTrue(wa.startswith("*NETA 65 Grapevine / La Viña — September 2026 digest*\n_Everything new on the site in September_\n"))
        for needle in ("📅 *Events in September*", "📖 *New in the magazines*", "🗓️ *Coming up in October*"):
            self.assertIn(needle, wa)
        self.assertEqual(wa.count("/monthly/2026-10/"), 1)
        heads = [wa.index(h) for h in ("📅 *Events in September*", "📖 *New in the magazines*", "🗓️ *Coming up in October*") if h in wa]
        self.assertEqual(heads, sorted(heads))
        # none of the old "coming up" sections (their headings and markers; a file may be called "Share your story")
        for gone in ("*Next committee meeting*", "*Put it to work*", "Every week:", "Grapevine meetings near you:", "✍️", "📚",
                     "*Book of the Month", "📬", "Subscriptions from", "💬", "daily quote", "zoom.us", "meet.google.com",
                     "tel:", "every month", "{", "undefined", "NaN"):
            self.assertNotIn(gone, wa)
        self.assertIn("*NETA 65 Grapevine / La Viña — September 2026 digest / Resumen de septiembre de 2026*", r["waBi"])
        self.assertIn("🗓️ *Coming up in October / Lo que viene en octubre*", r["waBi"])
        self.assertIn("NETA 65 Grapevine / La Viña — Resumen de septiembre de 2026 / September 2026 digest", r["mailBi"])
        self.assertIn("LO QUE VIENE EN OCTUBRE / COMING UP IN OCTOBER", r["mailBi"])
        self.assertIn("/es/monthly/2026-10/", r["mailBi"])
        self.assertNotIn("*", r["mailBi"].split("\n", 1)[1].replace("•", ""))       # the e-mail style: no *bold*
        self.assertTrue(r["viaFilter"])
        # Instagram (while instagram.json still has September's posts): each account's count and ONE link to
        # the site's Instagram page — never the posts one by one in a message
        if "📸" in wa:
            ig = wa[wa.index("📸"):]
            ig = ig[:ig.index("\n\n")]
            self.assertRegex(ig, r"^📸 \*Instagram \(\d+\)\*\n(• (Grapevine|La.Viña) @\w+: \d+ posts?\n)+  https://\S+/instagram/$")
            self.assertNotIn("instagram.com/p/", wa)
            self.assertLess(wa.index("🎬") if "🎬" in wa else 0, wa.index("📸"))


class DaySpelling(unittest.TestCase):
    """An event's days read the same on the page (and its texts: community.js eventWhen with time: false,
    cmEventDays) and in the e-mail (send_digest.event_row): "Sat, Sep 12" / "sáb, 12 de sept", over several
    days "Fri, Jun 25 – Sun, Jun 27", with the year when it is another year. The page capitalizes a day that
    starts a line; the e-mail writes it inside a line."""

    # (each with the last day of the month it is listed in: the edition's)
    EVENTS = [
        (SD.event("ev:one", "2026-09-12T22:00:00Z", "2026-09-13T01:00:00Z", "Booth"), "2026-09-30"),
        (SD.event("ev:late", "2026-10-01T04:30:00Z", "2026-10-01T06:00:00Z", "Late on the 30th"), "2026-09-30"),
        (SD.event("ev:days", "2027-06-25", "2027-06-27", "Summer Assembly", all_day=True), "2027-06-30"),
        (SD.event("ev:year", "2026-12-31", "2027-01-02", "New Year", all_day=True), "2026-12-31"),
        (SD.event("ev:mar", "2027-03-19T14:00:00Z", "2027-03-21T20:00:00Z", "Spring Assembly"), "2027-03-31"),
    ]
    SCRIPT = r"""
const C = await imp("eleventy/filters/community.js");
const res = {};
for (const [ev, last] of input.events) for (const l of ["en", "es"]) res[`${ev.id}|${l}`] = C.eventWhen(ev, l, Date.parse(`${last}T12:00:00Z`), { time: false });
out(res);
"""

    def test_the_page_and_the_email_write_the_same_days(self):
        js = run_js(self, self.SCRIPT, data={"events": self.EVENTS})
        links = D.Links("https://example.org")
        for ev, last in self.EVENTS:
            for lang in ("en", "es"):
                with self.subTest(event=ev["id"], lang=lang):
                    page = js[f"{ev['id']}|{lang}"]
                    mail = D.event_row(ev, lang, links, date.fromisoformat(last))["when"]
                    self.assertEqual(page[:1].lower() + page[1:], mail[:1].lower() + mail[1:])
        self.assertEqual(js["ev:one|es"], "Sáb, 12 de sept")
        self.assertEqual(js["ev:late|en"], "Wed, Sep 30")                       # 11:30 PM CDT: one day
        self.assertEqual(js["ev:days|es"], "Vie, 25 de jun – dom, 27 de jun")
        self.assertEqual(js["ev:year|en"], "Thu, Dec 31, 2026 – Sat, Jan 2, 2027")


class IssueThemes(unittest.TestCase):
    """An issue's theme (monthly.js issueTheme = send_digest.issue_theme): the issue's own, its stories', else the
    magazine's call for stories in editorial.json — Grapevine's editorial calendar and La Viña's yearly themes."""

    DB = {
        "articles": {"issues": [{"id": "lv:2026-09", "publication": "lv", "key": "2026-09", "theme": "Servicio en AA",
                                 "i18n": {"theme": {"en": "AA Service", "es": "Servicio en AA"}}}], "items": []},
        "editorial": {"items": [
            {"id": "ed:gv:2027-12:a", "kind": "topic", "status": "ok", "title": "Remote Communities", "lang": "en",
             "extra": {"publication": "gv", "issue_key": "2027-12"}, "i18n": {"title": {"en": "Remote Communities", "es": "Comunidades remotas"}}},
            {"id": "ed:gv:2027-12:b", "kind": "topic", "status": "ok", "title": "Sober Holidays!", "lang": "en",
             "extra": {"publication": "gv", "issue_key": "2027-12"}, "i18n": {"title": {"en": "Sober Holidays!", "es": "¡Fiestas sobrias!"}}},
            {"id": "ed:lv:2026-09:x", "kind": "topic", "status": "ok", "title": "El amor al servicio", "lang": "es",
             "extra": {"publication": "lv", "issue_key": "2026-09"}},
            {"id": "ed:lv:2027-05:recaidas", "kind": "topic", "status": "ok", "title": "Recaídas", "lang": "es",
             "extra": {"publication": "lv", "issue_key": "2027-05"}, "i18n": {"title": {"en": "Relapses", "es": "Recaídas"}}},
            {"id": "ed:lv:2027-07:prisiones", "kind": "topic", "status": "ok", "title": "Prisiones", "lang": "es",
             "extra": {"publication": "lv", "issue_key": "2027-07"}},
            {"id": "ed:lv:any:x", "kind": "topic", "status": "ok", "title": "Mi Primer Paso", "lang": "es",
             "extra": {"publication": "lv", "evergreen": True}},
        ]},
    }
    CASES = [("lv", "2026-09"), ("lv", "2027-05"), ("lv", "2027-07"), ("lv", "2027-09"), ("gv", "2027-12"), ("gv", "2027-11")]

    def test_the_page_and_the_email_name_an_issue_alike(self):
        js = run_js(self, """const M = await imp("eleventy/filters/monthly.js");
out(input.cases.flatMap(([p, k]) => ["en", "es"].map((l) => M.issueTheme(input.db, p, k, l))));""",
                    data={"db": self.DB, "cases": self.CASES})
        mail = [D.issue_theme(self.DB["articles"], self.DB["editorial"]["items"], p, k, lang)
                for p, k in self.CASES for lang in ("en", "es")]
        self.assertEqual(mail, js)
        self.assertEqual(mail, ["AA Service", "Servicio en AA",                       # the issue itself (not its call)
                                "Relapses", "Recaídas", "Prisiones", "Prisiones",     # La Viña's yearly themes
                                "", "",                                               # nothing known
                                "Remote Communities / Sober Holidays!", "Comunidades remotas / ¡Fiestas sobrias!", "", ""])


class IssueNames(unittest.TestCase):
    """An issue's name from its key (read.js issueName = send_digest.issue_name): ONE style for La Viña's issues and
    deadlines on the site and in the e-mail — "September–October 2026", "septiembre–octubre de 2026"."""

    CASES = [(k, p, lang, s) for k in ("2026-09", "2027-05", "2027-11", "2026-12", "2026-10", "", "2026-1", "2026-13")
             for p in ("lv", "gv") for lang in ("en", "es") for s in (False, True)]

    def test_the_page_and_the_email_name_an_issue_alike(self):
        js = run_js(self, """const R = await imp("eleventy/filters/read.js");
out(input.map(([k, p, l, s]) => R.issueName(k, p, l, s)));""", data=self.CASES)
        mail = [D.issue_name(k, p, lang, sentence=s) for k, p, lang, s in self.CASES]
        self.assertEqual(mail, js)
        self.assertIn("May–June 2027", mail)
        self.assertIn("mayo–junio de 2027", mail)


class SortOrder(unittest.TestCase):
    def test_ties_are_broken_like_localeCompare(self):
        """Items with the same date are listed by id, titles by title — the website sorts them with
        JavaScript's localeCompare; send_digest.js_order must give the same order."""
        words = ["drive:1fC3vvsu0CG-XdUagGDb_fgiw", "drive:1Fs9t4jxeMXemu_FQP", "drive:1fc3", "drive:1FC3", "pod:abc",
                 "pdf:9372f4b13305", "yt:_abc", "yt:-abc", "yt:Abc", "yt:abc", "Área 65", "Arlington", "arlington", "Écrire",
                 "ecrire", "écrire", "Ecrire", "Zeta", "alpha beta", "alpha-beta", "alpha_beta", "alpha1", "Alpha", "ñandú",
                 "nube", "oso", "A Halloween to Remember", "At Wit's End", "At Wit’s End", "“Quoted”", "(Paren)", "10 ways",
                 "9 ways", "—dash", "¡Hola!", "¿Qué?", "…more", "’s", "‘x", "”q", "«gui»", "Mi GPS", "Mi GPS", "Mi-GPS"]
        js = run_js(self, "out(input.slice().sort((a, b) => a.localeCompare(b, 'en-US')))", data=words, needs_modules=False)
        self.assertEqual(sorted(words, key=D.js_order), js)


class SeeAllPages(unittest.TestCase):
    """Where each list's "See all" goes: the same page on /digest/ and What's New (community.js GROUPS) and in the
    e-mail (MEDIA_GROUPS, DRIVE_PAGE). (Round 41) The new videos' goes to Watch with every kind on — Watch hides the
    weekly open meetings' recordings and the podcast episodes by default, and the list may hold some."""

    def test_the_page_and_the_email_send_to_the_same_pages(self):
        r = run_js(self, 'const C = await imp("eleventy/filters/community.js"); '
                         'out(Object.fromEntries(Object.entries(C.GROUPS).map(([k, g]) => [k, g.page])));')
        for key, page in D.MEDIA_GROUPS:
            self.assertEqual(r[key], page, key)
        self.assertEqual(r["drive"], D.DRIVE_PAGE)
        self.assertEqual(r["video"], "/watch/?type=video,short,weekly,podcast#videos", "every kind: the list there has every new video")
        njk = (ROOT / "src" / "pages" / "digest.njk").read_text(encoding="utf-8")
        self.assertIn('dgList("video", "circle-play", "bg-grape-soft text-grape", "' + r["video"] + '")', njk)


if __name__ == "__main__":
    unittest.main()
