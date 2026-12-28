"""Round 43 · Committee › Games: what every game's page and sheet shares since the owner's requests of December 3, 2026 —
the two rows of tabs on a game's own page, the Meetings & contact strip of Bingo's cards on the other games' sheets,
"© <the current year> grapevine.neta65.org", typed instructions on two lines, no "Find more at …" — the offline checks
(the shared code in Node.js, and what a real build writes). What a browser draws and measures is
tests/browser/test_r43_games.py; each game's own tests hold its own sheets.

  * Copyright   — GVGames.copyright: "© 2026 <site>", the © and the year kept together, nothing without a site.
  * Intro       — introText (as typed, at most 1000 characters: a link stays a link) and introLines (one line break at
                  most): hostile values never throw, both are stable (the same again when read back).
  * Strip       — infoBox: the boxes' heights (a fixed height for a width, never smaller for a narrower one, compact never
                  taller than normal, Large print never smaller, the QR code 0.6 in or more, the words 7 pt or more —
                  Large print 9 —, null where there is no room); infoForms: the words in both languages, the longest
                  first, the "dated" and "plain" ones only while our Grapevine Meeting's first date is ahead, a meeting
                  the settings do not have left out; infoPieces: a time range and an address are pieces of their own,
                  broken only at an address's places, the words kept, no line starting with "·"; infoGuess: a size the
                  box takes.
  * Build       — eleventy/filters/games.js: gamesInfo hands over exactly bingo.info's facts the strip prints and
                  Bingo's own words in both languages (nothing else: no meeting link, ID or code); gamesStrip is
                  GVGames' own answer.
  * Bars        — {% gamesNav %}: the committee's row (the seven tabs, Games the section: aria-current="true") and the
                  games' (All games, then the seven games in the hub's order, the page's own with aria-current="page"), both
                  languages, every game; the words; each game's page calls it once, right after its hero, and its first
                  section starts as the Committee pages' do; the script and the styles (the fades: 2.5rem, at most a tenth
                  of the row and what is hidden).
  * Paper       — areas/games.css: no automatic hyphens on a sheet, a printed sheet a hair shorter than its page, no room
                  under the sheets for a notice of the screen; the strip's line heights are its own in every game, the ones
                  the build's estimate (GVGames INFO_CSS) counts; the line under the instructions' box is said when the
                  typing rests, and takes no room while it is empty.
  * Built       — the fourteen pages as built: the bars first under the hero (the one page-overlap block), #gm-info and the
                  QR codes once on each page with the games' words (not on Bingo's: it has its own), no page says "Find
                  more at …", the sample sheets have the 0.4-inch margin, "© <the build's year> …" (data-lastmod="skip")
                  and — Word Search — the strip, whose words are the settings'; the Instructions box has no maxlength.
  * Family      — the seven games that print in one order and with the same words: title, instructions, name line, "Meetings &
                  contact" (its switch and its line), paper, orientation, ink; the small print of a sample: which sheet at
                  the left, our site with its © at the right, once.

The build: Eleventy with the site's own config and data, ONLY the games pages (games*), on a fixed day. A few seconds.
Skipped without Node.js or the site's npm packages (npm ci).

    python -m unittest tests.test_r43_games -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

LANGS = ("en", "es")
SLUGS = ["bingo", "word-search", "crossword", "missing-titles", "prize-wheel", "raffle", "tic-tac-toe"]
KEYS = {"bingo": "bingo", "word-search": "word_search", "crossword": "crossword", "missing-titles": "missing_titles",
        "prize-wheel": "prize_wheel", "raffle": "raffle", "tic-tac-toe": "tic_tac_toe"}
# the games that print nothing — no Meetings & contact switch, no sample sheet, no small print (round 52: Three on the
# Vine was here until its printed table set came — SPEC §G.4)
SCREEN_ONLY: set[str] = set()
COMMITTEE = ["meetings", "events", "documents", "photos", "bulletin", "games", "tracker"]
PAGES = {(L, s): ("/es" if L == "es" else "") + f"/games/{s}/" for L in LANGS for s in SLUGS}
POOL = ROOT / "tests" / "fixtures" / "bingo_csv" / "pool.csv"
WORDS_POOL = ROOT / "tests" / "fixtures" / "word_search_csv" / "pool.csv"
DAY = "2026-11-18"
NB = " "
# made-up facts, shaped as bingo.info's (never the committee's settings), with the characters the real ones have
INFO = {
    "email": "us@example.org", "site": "grapes.example.org",
    "gvMeeting": {"en": "1st Wednesday of the month, 7 – 8 PM Central, Google Meet, from Jan 6",
                  "es": "cada primer miércoles del mes, 7–8 p. m. (hora del Centro), por Google Meet, desde el 6 de enero"},
    "gvMeetingMid": {"en": "1st Wed · 7 PM · Google Meet, from Jan 6", "es": "1.er mié. · 7 p. m. · Google Meet, desde el 6 de enero"},
    "gvMeetingShortFrom": {"en": "1st Wed · 7 PM, from January", "es": "1.er mié. · 7 p. m., desde enero"},
    "gvMeetingMidPlain": {"en": "1st Wed · 7 PM · Google Meet", "es": "1.er mié. · 7 p. m. · Google Meet"},
    "gvMeetingShort": {"en": "1st Wed · 7 PM", "es": "1.er miércoles · 7 p. m."},
    "committeeMeeting": {"en": "3rd Wednesday of the month, 7 – 8 PM Central, Google Meet",
                         "es": "cada tercer miércoles del mes, 7–8 p. m. (hora del Centro), por Google Meet"},
    "committeeMeetingMid": {"en": "3rd Wed · 7 PM · Google Meet", "es": "3.er mié. · 7 p. m. · Google Meet"},
    "committeeMeetingShort": {"en": "3rd Wed · 7 PM", "es": "3.er miércoles · 7 p. m."},
}

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
const G = vmctx.GVGames;
const plain = (v) => (v === undefined ? null : JSON.parse(JSON.stringify(v)));
"""


def core(case: unittest.TestCase, js: str, data=None):
    return run_js(case, LOAD + js, data=data, needs_modules=False)


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def i18n() -> dict:
    out: dict = {}
    for f in sorted((ROOT / "src" / "_i18n").glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


def strip_words(s: dict) -> dict:
    return {L: {k: s["bingo.card." + k][L] for k in ("info_h", "gv_meeting", "gv_meeting_short", "committee_meeting",
                                                    "committee_short", "write_us", "qr")} for L in LANGS}


# ---------------------------------------------------------------------------------------------- © and instructions
class Copyright(unittest.TestCase):
    def test_the_line(self):
        r = core(self, r"""out([G.copyright("grapevine.neta65.org", 2026), G.copyright(" x.org ", "2027"), G.copyright("x.org"),
                               G.copyright("x.org", "soon"), G.copyright("", 2026), G.copyright(null, 2026), G.copyright({}, [])]);""")
        self.assertEqual(r, [f"©{NB}2026 grapevine.neta65.org", f"©{NB}2027 x.org", "© x.org", "© x.org", "", "", ""])


class Intro(unittest.TestCase):
    def test_kept_as_typed_and_one_line_break_on_the_sheet(self):
        r = core(self, r"""
          const values = ["Find  the words.", "  Circle it.\n\n  Cross it off.\nShow it.  ", "a\r\nb", "x\u0007y\tz", "\n\n", "", null, 12, {}, ["a"],
                          "w ".repeat(900), "🍇".repeat(600), "end\ud83c"];
          out({ text: values.map((v) => G.introText(v)), lines: values.map((v) => G.introLines(v)), max: G.INTRO_MAX,
                stable: values.every((v) => { const t = G.introText(v), l = G.introLines(v);
                  return G.introText(t) === t && G.introLines(l) === l && G.introLines(t) === l; }) });""")
        self.assertEqual(r["max"], 1000)
        self.assertEqual(r["text"][:4], ["Find  the words.", "  Circle it.\n\n  Cross it off.\nShow it.  ", "a\nb", "x y z"])
        self.assertEqual(r["lines"][:4], ["Find the words.", "Circle it.\nCross it off. Show it.", "a\nb", "x y z"])
        self.assertEqual(r["lines"][4:10], ["", "", "", "12", "", ""])
        self.assertTrue(r["stable"], "read back, the same again (a link, the saved settings)")
        self.assertTrue(all(len(t.encode("utf-16-le")) // 2 <= 1000 for t in r["text"]))
        self.assertTrue(all(t.count("\n") <= 1 for t in r["lines"]), "one line break at most")


# ---------------------------------------------------------------------------------------------- the strip
class Strip(unittest.TestCase):
    def test_the_box_is_a_fixed_height_for_a_width(self):
        r = core(self, r"""
          const widths = [];
          for (let w = 1.6; w <= 11.2; w = Math.round((w + 0.05) * 100) / 100) widths.push(w);
          const kinds = { normal: {}, compact: { compact: true }, large: { large: true }, largeCompact: { large: true, compact: true } };
          const boxes = {};
          for (const k of Object.keys(kinds)) boxes[k] = widths.map((w) => plain(G.infoBox(w, kinds[k])));
          out({ widths, boxes, none: [G.infoBox(1.59), G.infoBox(0), G.infoBox(NaN), G.infoBox("x"), G.infoBox(null, null), G.infoBox(-3)].map(plain),
                text: plain(G.infoBox("7.7")), gap: G.INFO.gap });""")
        self.assertEqual(r["none"], [None] * 6, "no room (or no width): no strip")
        self.assertEqual(r["text"]["w"], 7.7)
        B, W = r["boxes"], r["widths"]
        for k, boxes in B.items():
            for w, b in zip(W, boxes):
                with self.subTest(kind=k, w=w):
                    self.assertEqual((b["w"], b["gap"], b["room"]), (w, 0.1, round(b["h"] + 0.1, 3)))
                    self.assertGreaterEqual(b["qr"], 0.6, "a code a phone reads, its quiet zone with it")
                    self.assertGreaterEqual(b["min"], 9 if "large" in k else 7, "never under 7 pt (Large print 9)")
                    self.assertGreaterEqual(b["pt"], b["min"])
                    self.assertGreaterEqual(b["h"], b["qr"] + 0.1)
                    self.assertEqual(b["dir"], "col" if w < (3 if b["large"] else 2.2) else "row")
                    self.assertEqual(b["cap"], "side" if b["compact"] and not b["large"] and w >= 5.2 else "under")
            for a, b, w in zip(boxes, boxes[1:], W[1:]):
                self.assertLessEqual(b["h"], a["h"], f"{k} {w}: a wider place never needs a taller strip")
        for n, c, lg, lc in zip(B["normal"], B["compact"], B["large"], B["largeCompact"]):
            self.assertLessEqual(c["h"], n["h"], "compact: never taller")
            self.assertLessEqual(lc["h"], lg["h"])
            self.assertGreaterEqual(lg["h"], n["h"], "Large print: never smaller")
            self.assertGreaterEqual(lc["h"], c["h"])
        # the spec's strip across a Letter page: about 0.75–0.85 in (compact), never an inch
        at = {k: B[k][W.index(7.7)]["h"] for k in B}
        self.assertTrue(0.7 <= at["compact"] <= at["normal"] <= 0.9, at)
        self.assertEqual(r["gap"], 0.1)

    def test_the_words_longest_first_in_both_languages(self):
        words = strip_words(i18n())
        r = core(self, r"""
          const F = (info) => ({ en: plain(G.infoForms(info, input.words.en, "en")), es: plain(G.infoForms(info, input.words.es, "es")) });
          const past = Object.assign({}, input.info, { gvMeetingShortFrom: null, gvMeetingMidPlain: null });
          out({ now: F(input.info), past: F(past), noGv: F({ email: "a@b.org", site: "", committeeMeeting: input.info.committeeMeeting,
                  committeeMeetingMid: input.info.committeeMeetingMid, committeeMeetingShort: input.info.committeeMeetingShort }),
                write: F({ email: "a@b.org", site: "b.org" }), nothing: [G.infoForms({}, {}, "en"), G.infoForms(null), G.infoForms([], null, "es")].map(plain) });""",
                 {"info": INFO, "words": words})
        for L in LANGS:
            w, forms = words[L], r["now"][L]
            with self.subTest(lang=L):
                self.assertEqual([f["id"] for f in forms], ["long", "mid", "dated", "plain", "short", "least"])
                by = {f["id"]: f for f in forms}
                self.assertEqual({f["h"] for f in forms}, {w["info_h"]})
                self.assertEqual({f["qr"] for f in forms}, {w["qr"]})
                self.assertEqual(by["long"]["lines"], [
                    {"label": w["gv_meeting"], "text": INFO["gvMeeting"][L]},
                    {"label": w["committee_meeting"], "text": INFO["committeeMeeting"][L]},
                    {"label": w["write_us"], "text": "us@example.org · grapes.example.org"}])
                self.assertEqual([ln["text"] for ln in by["mid"]["lines"][:2]], [INFO["gvMeetingMid"][L], INFO["committeeMeetingMid"][L]])
                self.assertEqual([ln["label"] for ln in by["mid"]["lines"]], [w["gv_meeting_short"], w["committee_short"], w["write_us"]])
                # while our meeting's first date is ahead: its short line with that date, then its middle one without it
                self.assertEqual([ln["text"] for ln in by["dated"]["lines"][:2]], [INFO["gvMeetingShortFrom"][L], INFO["committeeMeetingMid"][L]])
                self.assertEqual(by["plain"]["lines"][0]["text"], INFO["gvMeetingMidPlain"][L])
                self.assertEqual([ln["text"] for ln in by["short"]["lines"][:2]], [INFO["gvMeetingShort"][L], INFO["committeeMeetingShort"][L]])
                self.assertEqual(by["least"]["lines"][2]["text"], "us@example.org", "the QR code leads to the site")
                # (past that day the two are gone by themselves)
                self.assertEqual([f["id"] for f in r["past"][L]], ["long", "mid", "short", "least"])
                # a meeting the settings do not have is left out; with none, how to write to us
                self.assertEqual([ln["label"] for ln in r["noGv"][L][0]["lines"]], [w["committee_meeting"], w["write_us"]])
                self.assertEqual([[ln["text"] for ln in f["lines"]] for f in r["write"][L]], [["a@b.org · b.org"], ["a@b.org"]])
        self.assertEqual(r["nothing"], [[], [], []])

    def test_a_line_in_pieces(self):
        r = core(self, r"""
          out(input.lines.map((t) => plain(G.infoPieces(t))));""",
                 {"lines": [INFO["gvMeeting"]["en"], INFO["gvMeeting"]["es"], "grapevine@neta65.org · grapevine.neta65.org",
                            "a 10:30 – 11:45 AM b", "see neta65.org/a/b", "", "no address here"]})
        en, es, us, clock, path, empty, words = r
        self.assertEqual([p["t"] for p in en if p["kind"] == "time"], ["7 – 8 PM"])
        self.assertEqual([p["t"] for p in es if p["kind"] == "time"], ["7–8 p. m."])
        self.assertEqual([p["t"] for p in clock if p["kind"] == "time"], ["10:30 – 11:45 AM"])
        self.assertEqual([(p["kind"], p["parts"]) for p in us], [
            ("address", ["grapevine@", f"neta65.org{NB}·"]), ("", [" "]), ("address", ["grapevine", ".neta65", ".org"])])
        self.assertEqual(path[-1]["parts"], ["neta65", ".org/", "a/", "b"])
        self.assertEqual((empty, [p["t"] for p in words]), ([], ["no address here"]))
        for line, pieces in zip([INFO["gvMeeting"]["en"], INFO["gvMeeting"]["es"]], (en, es)):
            got = "".join(p["t"] for p in pieces)
            self.assertEqual(got.replace(NB, " "), line.replace(NB, " "), "the same words")
            self.assertEqual("".join("".join(p["parts"]) for p in pieces), got)
            self.assertNotRegex(got, r"(?<! | )·|[^ ]·", "a · always after a no-break space")

    def test_the_builds_guess_is_one_the_box_takes(self):
        words = strip_words(i18n())
        r = core(self, r"""
          const res = [];
          for (const L of ["en", "es"]) for (const o of [{}, { compact: true }, { large: true }, { large: true, compact: true }])
            for (const w of [1.7, 2.3, 3.2, 5.1, 7.47, 7.7, 10.2, 10.89]) {
              const b = G.infoBox(w, o), g = G.infoGuess(b, G.infoForms(input.info, input.words[L], L));
              res.push({ L, o, w, id: g.form.id, pt: g.pt, min: b.min, max: b.pt });
            }
          out({ res, none: [G.infoGuess(null, []), G.infoGuess(G.infoBox(7), [])].map(plain) });""", {"info": INFO, "words": words})
        self.assertEqual(r["none"], [None, None])
        for x in r["res"]:
            with self.subTest(**{k: str(v) for k, v in x.items()}):
                self.assertTrue(x["min"] <= x["pt"] <= x["max"])
                if not x["o"] and x["w"] >= 7.4:
                    self.assertEqual(x["id"], "long", "a strip across a page says the whole of it, in both languages")


# ---------------------------------------------------------------------------------------------- at build time
class Build(unittest.TestCase):
    def test_the_facts_and_the_words_are_bingos(self):
        r = run_js(self, r"""
          const F = await imp("eleventy/filters/games.js");
          const bingo = (await imp("src/_data/bingo.js")).default();
          const games = (await imp("src/_data/games.js")).default();
          const data = filters.gamesInfo(bingo.info, games.site);
          out({ data, real: bingo.info, site: games.site, copy: games.copyright, keys: F.STRIP_INFO, words: F.STRIP_WORDS,
                empty: filters.gamesInfo(null), strip: filters.gamesStrip(input.info, "es", 7.7, {}), large: filters.gamesStrip(input.info, "en", 7.7, { large: true }),
                narrow: filters.gamesStrip(input.info, "en", 1), nothing: filters.gamesStrip({}, "en", 7.7), home: filters.gamesStrip(Object.assign({ home: { es: "https://x/es/" } }, input.info), "es", 7.7) });""",
                   data={"info": INFO}, env={"MONTHLY_NOW": DAY})
        s = i18n()
        self.assertEqual(r["data"]["words"], strip_words(s))
        # (round 44: and `optional` — games.contactOptional, the owner's config/site.yml games.contact_optional:
        # tests/test_r44_games.py)
        self.assertEqual(set(r["data"]), {"site", "info", "words", "optional"})
        self.assertIs(r["data"]["optional"], False, "no third argument: the strip required (the safe side)")
        self.assertEqual(r["data"]["site"], r["site"])
        self.assertEqual(r["data"]["info"], {k: r["real"].get(k) or None for k in r["keys"]}, "bingo.info's own facts, never a copy")
        self.assertEqual(set(r["keys"]), {"email", "site", "gvMeeting", "gvMeetingMid", "gvMeetingShortFrom", "gvMeetingMidPlain",
                                          "gvMeetingShort", "committeeMeeting", "committeeMeetingMid", "committeeMeetingShort"})
        # never how to join a meeting (a link, an ID, a code): only when and on what platform
        self.assertNotRegex(json.dumps(r["data"]["info"]), r"(?i)https?://|meet\.google|zoom\.us|meeting id|passcode|\bPIN\b")
        self.assertEqual(set(r["empty"]["info"].values()), {None})
        self.assertEqual(r["copy"], f"©{NB}2026 {r['site']}", "the build's year, in the site's zone (the no-JS samples only)")
        st = r["strip"]
        self.assertEqual((st["id"], st["h"], st["box"]["w"], st["qr"]), ("long", s["bingo.card.info_h"]["es"], 7.7, ""))
        self.assertEqual([ln["label"] for ln in st["lines"]], [s["bingo.card." + k]["es"] for k in ("gv_meeting", "committee_meeting", "write_us")])
        self.assertEqual("".join(p["t"] for p in st["lines"][0]["pieces"]).replace(NB, " "), INFO["gvMeeting"]["es"].replace(NB, " "))
        self.assertTrue(r["large"]["box"]["large"] and r["large"]["pt"] >= 9)
        self.assertEqual(r["home"]["qr"], s["bingo.card.qr"]["es"], "a code where the settings have a home page")
        self.assertEqual((r["narrow"], r["nothing"]), (None, None))

    def test_the_shared_pieces_are_used(self):
        base = read("src", "_includes", "layouts", "base.njk")
        self.assertIn('<script type="application/json" id="gm-info">{{ bingo.info | gamesInfo(games.site, games.contactOptional) | jsonScript | safe }}</script>', base)
        for L in LANGS:
            self.assertIn('cmQrSymbol("gm-qr-' + L + '")', base)
        ui = read("src", "assets", "js", "games-ui.js")
        self.assertIn('group("gm-info")', ui)
        self.assertNotIn("innerHTML", ui[ui.index("/* ---------------- on a sheet"):ui.index("/* ---------------- the preview")])
        css = read("src", "assets", "css", "areas", "games.css")
        self.assertIn("padding: var(--m, 0.4in);", css)
        self.assertEqual(css.count("svg[data-icon-sprite], .gm-qr-defs)"), 3, "the QR codes stay on paper")


# ---------------------------------------------------------------------------------------------- the two rows of tabs
TAB = re.compile(r'<a href="([^"]+)" class="cm-subnav-link( is-current| is-section)?"( aria-current="(?:page|true)")?>'
                 r'<svg[^>]*><use href="#i-([a-z0-9-]+)"/></svg><span>([^<]*)</span></a>')


class Bars(unittest.TestCase):
    def test_the_shortcode(self):
        r = run_js(self, r"""
          const C = await imp("eleventy/filters/committee.js");
          const sc = {};
          C.default(new Proxy({}, { get: (_t, name) => (name === "addShortcode" ? (n, fn) => { sc[n] = fn; } : () => {}) }));
          const games = (await imp("src/_data/games.js")).default();
          const bars = {};
          for (const L of ["en", "es"]) for (const g of games.shown) bars[L + " " + g.slug] = sc.gamesNav(L, g.slug, games.shown);
          out({ bars, shown: games.shown, hub: { en: sc.committeeNav("en", "games", {}), es: sc.committeeNav("es", "games", {}) } });""")
        s = i18n()
        self.assertEqual([g["slug"] for g in r["shown"]], SLUGS)
        self.assertEqual([g.get("tab") for g in r["shown"]], [None] * 5 + ["games.subnav.raffle", "games.subnav.tic_tac_toe"],
                         "the names too long for a tab (round 52: Tres en racimo, in Spanish)")
        for L in LANGS:
            pre = "/es" if L == "es" else ""
            names = [s[g.get("tab") or f"games.list.{g['key']}.name"][L] for g in r["shown"]]
            for slug in SLUGS:
                with self.subTest(lang=L, game=slug):
                    html = r["bars"][f"{L} {slug}"]
                    self.assertTrue(html.startswith('<div class="cm-subnav-bar container-page page-overlap"><div class="cm-subnav is-two">'))
                    rows = re.findall(r'<nav class="cm-subnav-row( is-games)?" aria-label="([^"]+)"><div class="cm-subnav-scroll">(.*?)</div></nav>', html)
                    self.assertEqual([(c, a) for c, a, _ in rows], [("", s["committee.subnav.aria"][L]), (" is-games", s["games.subnav.aria"][L])],
                                     "two navigations, each with its own name")
                    com, gms = (TAB.findall(x) for _, _, x in rows)
                    self.assertEqual([t[0] for t in com], [f"{pre}/{k}/" for k in COMMITTEE])
                    self.assertEqual([t[4] for t in com], [s[f"committee.subnav.{k}"][L] for k in COMMITTEE])
                    # Games: the section the page is in — still a link back, aria-current="true", never "page"
                    self.assertEqual([(t[0], t[1], t[2]) for t in com if t[1] or t[2]], [(f"{pre}/games/", " is-section", ' aria-current="true"')])
                    self.assertEqual([t[0] for t in gms], [f"{pre}/games/"] + [f"{pre}/games/{x}/" for x in SLUGS])
                    self.assertEqual([t[4] for t in gms], [s["games.subnav.all"][L], *names])
                    self.assertEqual([t[3] for t in gms], ["dices"] + [g["icon"] for g in r["shown"]])
                    self.assertEqual([(t[0], t[1], t[2]) for t in gms if t[1] or t[2]], [(f"{pre}/games/{slug}/", " is-current", ' aria-current="page"')])
                    self.assertTrue(all(len(t[4]) <= 18 for t in gms), "short enough for a tab")
            # the hub keeps the committee bar alone, Games its page
            self.assertNotIn("cm-subnav-row", r["hub"][L])
            self.assertIn('aria-current="page"', r["hub"][L])

    def test_every_games_page_right_under_its_hero(self):
        pages = sorted(f.name for f in (ROOT / "src" / "pages").glob("games-*.njk"))
        self.assertEqual(pages, sorted(f"games-{s}.njk" for s in SLUGS))
        for slug in SLUGS:
            src = read("src", "pages", f"games-{slug}.njk")
            with self.subTest(page=slug):
                self.assertEqual(len(re.findall(r"\{%-?\s*gamesNav\b", src)), 1)
                self.assertRegex(src, r'\{% endcall %\}\s*\{% gamesNav lang, "' + slug + r'", games\.shown %\}')
                self.assertNotIn("page-start", src, "the bars are the page's one block tucked into the hero")
                self.assertIn("section container-page pt-10 sm:pt-12", src)
        others = [f.relative_to(ROOT).as_posix() for f in (ROOT / "src").rglob("*.njk")
                  if "gamesNav" in f.read_text(encoding="utf-8") and not re.fullmatch(r"games(-[a-z-]+)?\.njk", f.name)]
        self.assertEqual(others, [])

    def test_the_script_and_the_styles(self):
        app = read("src", "assets", "js", "app.js")
        fn = app[app.index("function centerSubnavs()"):app.index("function subnavEdges(nav)")]
        self.assertIn('document.querySelectorAll(".cm-subnav-scroll")', fn)
        self.assertIn('nav.querySelector(".is-current, .is-section")', fn, "each row brings its own tab into view")
        css = read("src", "assets", "css", "areas", "committee.css")
        self.assertIn(".cm-subnav-link.is-section { background: var(--c-gv-soft);", css)
        forced = re.search(r"@media \(forced-colors: active\) \{\s*\.cm-subnav-link\.is-current:not.*?\n  \}", css, re.S).group(0)
        self.assertIn(".cm-subnav-link.is-section > span { text-decoration: underline;", forced, "the section is marked without colour too")
        self.assertIn("--fade: min(2.5rem, 10%); --fade-l: min(var(--fade), var(--off-l, 100%)); --fade-r: min(var(--fade), var(--off-r, 100%));", css)
        for side in ("l", "r"):
            self.assertIn(f'nav.style.setProperty("--off-{side}", ', app)


class Paper(unittest.TestCase):
    def test_a_sheet_is_printed_paper(self):
        css = read("src", "assets", "css", "areas", "games.css")
        self.assertIn(".gm-sheet, .gm-sheet * { hyphens: manual; }", css)
        paper = css[css.index("@media print {"):css.index("WITHOUT JAVASCRIPT, A BROKEN START")]
        self.assertIn(".gm-print > .gm-sheet { height: calc(var(--ph, 11in) - 0.007in); padding-bottom: calc(var(--m, 0.4in) - 0.007in); }", paper)
        body = re.search(r":root\[data-print\] body \{([^}]*)\}", paper).group(1)
        self.assertIn("padding: 0 !important;", body)

    def test_the_line_under_the_box_is_said_when_the_typing_rests(self):
        macro = read("src", "_includes", "macros", "games.njk")
        self.assertIn('x-effect="window.GVGamesUI && GVGamesUI.showNote($el, introNote())"></p>', macro)
        self.assertNotIn('aria-live="', macro.split("#}", 1)[1], "said by announce (games-ui.js showNote), never at every key")
        # (empty, it takes no room)
        css = read("src", "assets", "css", "areas", "games.css")
        self.assertEqual(re.findall(r"\.gm-intro-note[^{]*\{([^}]*)\}", css), [" margin-top: 0; "])

    def test_the_strips_line_heights(self):
        css = read("src", "assets", "css", "areas", "games.css")
        self.assertIn(".gm-sheet-info :is(.gm-sheet-info-h, .gm-sheet-info-li, figcaption) { line-height: var(--lh); }", css)
        sizes = re.search(r"var INFO_CSS = \{([^}]*)\}", read("src", "assets", "js", "games-core.js")).group(1)
        est = {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", sizes)}
        self.assertIn(f".gm-sheet-info-li {{ --lh: {est['lh']};", css)
        self.assertIn(f".gm-sheet-info-h {{ --lh: {est['head']}; --mb: {est['headGap']}pt;", css)
        own = [f.name for f in (ROOT / "src" / "assets" / "css" / "areas").glob("*.css")
               if f.name != "games.css" and re.search(r"gm-sheet-info[^{}]*\{[^}]*line-height", f.read_text(encoding="utf-8"))]
        self.assertEqual(own, [], "one rule for every game")


# ---------------------------------------------------------------------------------------------- the pages as built
BUILD_JS = r"""
process.env.ONLY = "games";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r43-games-"));
try {
  const elev = new Eleventy("src", dir, { quietMode: true, configPath: "eleventy.config.js" });
  const pages = await elev.toJSON();
  const bingo = (await imp("src/_data/bingo.js")).default();
  const games = (await imp("src/_data/games.js")).default();
  const want = new Set(input.urls);
  out({ pages: Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content])), info: bingo.info, games });
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
"""
_BUILT: dict = {}


def built(case: unittest.TestCase) -> dict:
    """The fourteen games' pages (once for the module): {pages, info, games, soup: {(lang, slug): BeautifulSoup}}."""
    if not _BUILT:
        r = run_js(case, BUILD_JS, data={"urls": list(PAGES.values())}, timeout=600,
                   env={"MONTHLY_NOW": DAY, "BINGO_CSV": str(POOL), "WORDSEARCH_CSV": str(WORDS_POOL), "BINGO_WEEKLY": "", "STRICT_BUILD": "", "ONLY": ""})
        from bs4 import BeautifulSoup
        case.assertEqual([u for u in PAGES.values() if u not in r["pages"]], [], "pages the build did not write")
        r["soup"] = {k: BeautifulSoup(r["pages"][u], "lxml") for k, u in PAGES.items()}
        _BUILT.update(r)
    return _BUILT


class Family(unittest.TestCase):
    """The games read as one: the same things in the same order, under the same words (Bingo's own words for its cards)."""

    # the controls of a sheet's settings, as a visitor meets them: (what it is, its element) — a game has the ones it needs
    ORDER = [("title", "#wds-title, #xw-title, #mtl-title, #whl-title, #bgo-title"),
             ("instructions", "textarea#wds-intro, textarea#xw-intro, textarea#mtl-intro, textarea#bgo-rules"),
             ("name", r'input[\:checked="s.name"], input[\:checked="s.showName"]'),
             # (the Meetings & contact switch: Alpine's while a visitor may turn it off, greyed out while the owner
             # requires the strip — round 44, tests/test_r44_games.py)
             ("info", "input.gm-info-switch, input.bgo-info-switch"),
             ("paper", "[id$=-paper-l]"), ("orientation", "[id$=-orient-l]"), ("ink", "[id$=-ink-l]")]
    HAS = {"word-search": ["title", "instructions", "name", "info", "paper", "orientation", "ink"],
           "crossword": ["title", "instructions", "name", "info", "paper", "orientation"],
           "missing-titles": ["title", "instructions", "name", "info", "paper", "orientation", "ink"],
           "bingo": ["title", "instructions", "name", "info", "paper", "orientation", "ink"],
           # (the wheel's title, language and ink are its look, on the screen too: before what prints)
           "prize-wheel": ["title", "ink", "info", "paper", "orientation"],
           # (round 52: a table set — always portrait, its own title, no ink choice: thin lines of ink only)
           "tic-tac-toe": ["info", "paper"]}

    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_one_order(self):
        for (L, slug), soup in self.b["soup"].items():
            if slug not in self.HAS:
                continue                # (the raffle draws numbers: its printed list has the switch alone)
            with self.subTest(lang=L, game=slug):
                at = {id(e): i for i, e in enumerate(soup.select_one("main").find_all(True))}
                found = []
                for what, css in self.ORDER:
                    els = soup.select_one("main").select(css)
                    self.assertLessEqual(len(els), 1, what)
                    found += [(at[id(e)], what) for e in els]
                self.assertEqual([w for _, w in sorted(found)], self.HAS[slug])

    def test_the_same_words(self):
        for (L, slug), soup in self.b["soup"].items():
            if slug in SCREEN_ONLY:
                continue
            with self.subTest(lang=L, game=slug):
                boxes = soup.select("main input.gm-info-switch, main input.bgo-info-switch")
                self.assertEqual(len(boxes), 1, "one switch")
                self.assertEqual(boxes[0].parent.get_text(strip=True), self.s["games.ui.info"][L])
                line = soup.select_one("#" + boxes[0]["aria-describedby"])
                help_ = self.s["raffle.info_help" if slug == "raffle" else "games.ui.info_help"][L]
                # (greyed out while the owner requires the strip: the same line, then "Always printed…")
                if boxes[0].has_attr("disabled"):
                    help_ += " " + self.s["raffle.info_always" if slug == "raffle" else "games.ui.info_always"][L]
                self.assertEqual(line.get_text(strip=True), help_)
                for sel, key in (("[id$=-paper-l]", "paper"), ("[id$=-orient-l]", "orient"), ("[id$=-ink-l]", "ink")):
                    for e in soup.select("main " + sel):
                        self.assertEqual(e.get_text(strip=True), self.s["games.ui." + key][L])
                        group = soup.select_one(f'[aria-labelledby="{e["id"]}"]')
                        self.assertIn(" ".join(group["class"]), ("gm-chips", "bgo-chips"), "the same kind of control")

    def test_the_small_print(self):
        for (L, slug), soup in self.b["soup"].items():
            if slug in SCREEN_ONLY:
                continue
            foot = soup.select_one("main .gm-sample .gm-sheet-foot, main .bgo-sample .bgo-foot, main .rfl-print-foot .gm-sheet-foot")
            with self.subTest(lang=L, game=slug):
                self.assertIsNotNone(foot)
                kids = [" ".join(p["class"]) for p in foot.find_all(recursive=False)]
                if slug == "bingo":
                    self.assertEqual(kids, ["bgo-anon", "bgo-meta"])
                    self.assertTrue(foot.get_text().endswith(self.b["games"]["copyright"]), "at the very end: the right")
                    continue
                self.assertEqual([k for k in kids if not k.startswith("mtl-")], ["gm-sheet-meta", "gm-sheet-copy"])
                if slug != "raffle":    # (its words come from the script, as it prints)
                    # (Missing Titles' own line about the books has the Shop's whole address)
                    self.assertEqual(sum(p.get_text().count(self.b["games"]["site"]) for p in foot.select("p:not(.mtl-books)")), 1)
                    self.assertTrue(foot.select_one(".gm-sheet-meta").get_text(strip=True))
        self.assertIn(".gm-sheet-copy { margin-inline-start: auto; white-space: nowrap; }", read("src", "assets", "css", "areas", "games.css"))


class Built(unittest.TestCase):
    def setUp(self):
        self.b = built(self)
        self.s = i18n()

    def test_the_bars_first_under_the_hero(self):
        for (L, slug), soup in self.b["soup"].items():
            with self.subTest(lang=L, game=slug):
                kids = [k for k in soup.select_one("main").find_all(recursive=False) if k.name not in ("script", "template", "dialog")]
                self.assertIn("gv-hero", kids[0].get("class", []), "the hero first")
                self.assertEqual((kids[1].name, kids[1].get("class")), ("div", ["cm-subnav-bar", "container-page", "page-overlap"]))
                self.assertEqual(len(soup.select("main .page-overlap")), 1)
                self.assertEqual(soup.select("main .page-start"), [])
                self.assertEqual([n["aria-label"] for n in kids[1].select("nav")], [self.s["committee.subnav.aria"][L], self.s["games.subnav.aria"][L]])
                self.assertEqual([a["href"] for a in kids[1].select('[aria-current="page"]')], [PAGES[L, slug]])
                self.assertEqual([a["href"] for a in kids[1].select('[aria-current="true"]')], [("/es" if L == "es" else "") + "/games/"])
                # an unnamed or twice-named navigation would be unclear to a screen reader
                names = [n.get("aria-label") for n in soup.select("nav")]
                self.assertEqual(len(names), len(set(names)), names)

    def test_the_strips_facts_and_codes_once_a_page(self):
        for (L, slug), soup in self.b["soup"].items():
            with self.subTest(lang=L, game=slug):
                data = soup.select("script#gm-info")
                if slug == "bingo":
                    self.assertEqual((data, soup.select("#gm-qr-en, #gm-qr-es")), ([], []), "Bingo has its own (bingo.info in #bingo-data)")
                    continue
                self.assertEqual(len(data), 1)
                raw = data[0].string
                self.assertFalse(set("<>&") & set(raw), "no <, > or & in the JSON")
                d = json.loads(raw)
                self.assertEqual(d["words"], strip_words(self.s))
                for k, v in d["info"].items():
                    self.assertEqual(v, self.b["info"].get(k) or None, k)
                home = self.b["info"].get("home") or {}
                self.assertEqual([x["id"] for x in soup.select("svg.gm-qr-defs symbol")], [f"gm-qr-{x}" for x in LANGS if home.get(x)])

    def test_nothing_says_find_more_at(self):
        for (L, slug), url in PAGES.items():
            with self.subTest(lang=L, game=slug):
                self.assertNotRegex(self.b["pages"][url], r"Find more at|Encuentra más en aalavina")
        for f in ("word-search", "crossword", "prize-wheel", "missing-titles", "raffle"):
            for name in (f"src/assets/js/{f}.js", f"src/assets/js/{f}-core.js"):
                self.assertNotRegex(read(*name.split("/")), r"Find more at|Encuentra más en|sheetWord\([^)]*\"more\"", name)

    def test_the_sample_sheets_margin_and_copyright(self):
        site = self.b["games"]["site"]
        for (L, slug), soup in self.b["soup"].items():
            if slug in ("bingo", "raffle") or slug in SCREEN_ONLY:
                continue                # (Bingo's card has its own; the raffle prints no sample)
            with self.subTest(lang=L, game=slug):
                sheet = soup.select_one(".gm-sample .gm-sheet")
                self.assertIsNotNone(sheet)
                self.assertIn("--m:0.4in", sheet["style"])
                copy = sheet.select_one(".gm-sheet-foot .gm-sheet-copy")
                self.assertEqual((copy.get_text(), copy["data-lastmod"]), (f"©{NB}2026 {site}", "skip"))

    def test_the_word_searchs_strip_and_its_instructions(self):
        info = self.b["info"]
        for L in LANGS:
            soup = self.b["soup"][L, "word-search"]
            with self.subTest(lang=L):
                strip = soup.select_one(".gm-sample .gm-sheet > .gm-sheet-info")
                self.assertEqual(strip is not None, bool(info.get("email") or info.get("site") or info.get("gvMeeting") or info.get("committeeMeeting")))
                if strip is None:
                    continue
                self.assertEqual(strip["lang"], L)
                self.assertIn("--iw:7.7in;--ih:0.86in;--iq:0.6in", strip["style"])
                self.assertEqual(strip.select_one(".gm-sheet-info-h").get_text(), self.s["bingo.card.info_h"][L])
                want = []
                for key, label in (("gvMeeting", "gv_meeting"), ("committeeMeeting", "committee_meeting")):
                    if info.get(key):
                        want.append(self.s["bingo.card." + label][L] + ": " + info[key][L])
                want.append(self.s["bingo.card.write_us"][L] + ": " + " · ".join(x for x in (info.get("email"), info.get("site")) if x))
                got = [p.get_text() for p in strip.select(".gm-sheet-info-li")]
                self.assertEqual([g.replace(NB, " ") for g in got], [w.replace(NB, " ") for w in want], "the settings' own words, the longest form")
                if (info.get("home") or {}).get(L):
                    self.assertEqual(strip.select_one("figure use")["href"], f"#gm-qr-{L}")
                    self.assertEqual(strip.select_one("figcaption").get_text(), self.s["bingo.card.qr"][L])
                # the form: the switch, and an Instructions box with no limit of characters
                box = soup.select_one("textarea#wds-intro")
                self.assertFalse(box.has_attr("maxlength"))
                self.assertIn("wds-intro-note", box["aria-describedby"].split())
                note = soup.select_one("#wds-intro-note")
                self.assertFalse(note.has_attr("aria-live"), "said when the typing rests (games-ui.js showNote)")
                switch = soup.select_one("input.gm-info-switch")
                self.assertEqual(switch.parent.get_text(strip=True), self.s["games.ui.info"][L])
                self.assertEqual(self.s["games.ui.info"][L], self.s["bingo.card.info_h"][L], "the strip's own name")
                self.assertEqual((switch["aria-describedby"], switch.get(":aria-describedby"), soup.select_one("#gm-info-note")), ("gm-info-help", None, None),
                                 "its own line only (Missing Titles' second line: test_r43_titles)")

    def test_the_word_search_core(self):
        """Word Search, the game to copy: the setting info (on at first, in the link only when off, an old link's "link"
        ignored), the instructions as typed, the strip's size on a full page."""
        r = run_js(self, LOAD + r"""
          vm.runInContext(fs.readFileSync("src/assets/js/word-search-core.js", "utf8"), vmctx);
          const W = vmctx.GVWordSearch;
          const N = (raw) => plain(W.normalize(raw));
          const s = W.normalize({ code: "K7Q2" }), land = W.normalize({ code: "K7Q2", orient: "landscape" });
          out({ def: s.info, hash: W.encode(s), off: W.encode(W.normalize({ code: "K7Q2", info: false })),
                back: W.fromHash("#ws=1&code=K7Q2&info=0").info, old: [W.fromHash("#ws=1&code=K7Q2&link=0"), N({ link: false })].map(plain),
                intro: N({ intro: "Line one\nLine two " + "x".repeat(400) }).intro, round: W.fromHash(W.encode(W.normalize({ intro: "a\nb, c & 50%" }))).intro,
                strip: { p: plain(W.stripPlan(s, "words", "normal")), c: plain(W.stripPlan(s, "words", "compact")), l: plain(W.stripPlan(land, "clues", "normal")),
                         hid: plain(W.stripPlan(land, "hidden", "normal")), off: plain(W.stripPlan(W.normalize({ info: false }), "words")) },
                // (the column under the list as wide as a 13 × 13 grid as tall as the page leaves it: 3.4 in at most,
                // Large print 4.4 — Letter 3.9, A4 the 4.4)
                side: [{}, { large: true }, { large: true, paper: "a4" }].map((o) => {
                  const st = W.stripPlan(W.normalize(Object.assign({ code: "K7Q2", orient: "landscape" }, o)), "words", "normal", { rows: 13, cols: 13 });
                  return [st.side.w, st.side.large, st.side.compact]; }),
                limit: W.LIMITS.intro === undefined });""", needs_modules=False)
        self.assertTrue(r["def"])
        self.assertNotIn("info", r["hash"])
        self.assertIn("&info=0", r["off"])
        self.assertFalse(r["back"])
        self.assertTrue(all("link" not in x and x["info"] for x in r["old"]), "an old link's or saved `link` means nothing now")
        self.assertEqual(len(r["intro"]), len("Line one\nLine two ") + 400, "no limit of characters but a link's")
        self.assertEqual(r["round"], "a\nb, c & 50%")
        self.assertTrue(r["limit"])
        st = r["strip"]
        self.assertEqual((st["p"]["full"]["w"], st["p"]["side"], st["p"]["left"]), (7.7, None, None))
        self.assertLess(st["c"]["full"]["h"], st["p"]["full"]["h"])
        self.assertEqual((st["l"]["full"]["w"], st["l"]["side"]["w"], st["l"]["left"]["w"]), (10.2, 3.2, 6.76))
        self.assertIsNone(st["hid"]["left"])
        self.assertEqual(st["off"], {"full": None, "side": None, "left": None})
        self.assertEqual(r["side"], [[3.4, False, False], [3.9, True, False], [4.4, True, False]],
                         "Large print's own strip under its list, in a column as wide as the grid leaves it (SIDE_W_LARGE)")


if __name__ == "__main__":
    unittest.main()
