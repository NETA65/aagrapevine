"""Round 52 · Three on the Vine / Tres en racimo (/games/tic-tac-toe/ and /es/games/tic-tac-toe/ — Committee › Games) —
the game's logic, src/assets/js/tic-tac-toe-core.js (window.GVTicTacToe), run in Node.js in a vm context where
games-core.js ran first, as the build runs it (eleventy/game-cores.js gameCore). Its question cards' file
(content/games/tic-tac-toe.csv, its checker eleventy/filters/tic-tac-toe.js) has tests/test_tic_tac_toe_csv.py.

  * Module    — the module's names; its plain-script syntax (an older phone runs it: no ?. or ??, no arrow functions, no
                let / const) and its purity (no page, storage, network, clock or Math.random); the build runs this file.
  * Board     — the lines of 3 × 3 (three in a row: 8), 4 × 4 (four: 10) and 5 × 5 (four: 28): straight, k long, each
                once, every cell's own list.
  * Settings  — normalize never throws on junk (and never reaches Object.prototype), a base under it, every value from
                its list, the names one line of 20 characters at most; a link gives the very same settings back but
                never the names; a link of another game, or none, is null; who starts.
  * Game      — wins on rows, columns and both diagonals on every size; a full board is a draw (not with Harvest); a
                move on a taken square, off the board or after the end changes nothing; the events in their order.
  * Harvest   — each side keeps K pieces, the oldest goes (and its square gets a new card); the wilting piece is the
                next to go, on its owner's turn only; a line that needs the oldest piece is no line; 60 turns is a draw.
  * Computer  — Hard on 3 × 3 never loses: every line of the other player's, either one starting, each Hard move one of
                the best (an independent minimax here); Medium always wins when it can and blocks an immediate loss;
                Easy can lose and takes a win about 60 % of the time; only legal moves on every size, with and without
                Harvest; the same state and the same random numbers make the same move; 5 × 5 within its NODE budget
                (and quick); Hard beats a random player on the big boards and with Harvest.
  * Cards     — the eligible cards (level by difficulty, themes, English / Spanish / Both), the chips' counts, ready;
                the deck deals every card once before any comes back (then reshuffled, with the note), never a card
                already on the board while another is left; options keep the right answer (shuffled, 3 or 4 choices,
                the two languages paired); a question, "Ask for help" once a player a game, an answer right or not
                quite (a fresh card, the turn passes), the computer's answers at 55 / 75 / 90 %.
  * Series    — best of 1, 3 or 5: over once the lead cannot be caught or the games are played; a tie is shared.
  * Sample    — the build's no-JS board: the grapes win on a diagonal, every empty square with its card's theme, one
                card asked — the same every build.
  * Print     — (the print stage, SPEC §G.4) the set's settings: what, the board's size (the game's at first), the
                language (the cards' at first), how many cards, the code, the paper, the Meetings & contact strip (kept on
                by the page's infoAlways, never by a link); never in the game's own link unless chosen; the board & pieces
                page for every size, paper and language count: the biggest board that leaves the rules their box, the
                pieces under it inside the body (a full board of each side and spares), never bigger than a square, each
                cut edge once; the cards: the pool shuffled by the code (the same code, the very same cards, choices and
                pages; another code, another deal), 3 or 4 choices by level, "both" only cards in both languages, 8 a
                page; nothing to print with cards only and none in reach.

Skipped without Node.js (needs_modules=False: no npm package is needed).

    python -m unittest tests.test_r52_tic_tac_toe_core -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import ROOT, run_js  # noqa: E402

CORE = "src/assets/js/tic-tac-toe-core.js"

LOAD = r"""
import vm from "node:vm";
const vmctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), vmctx, { filename: "games-core.js" });
vm.runInContext(fs.readFileSync("src/assets/js/tic-tac-toe-core.js", "utf8"), vmctx, { filename: "tic-tac-toe-core.js" });
const G = vmctx.GVGames, T = vmctx.GVTicTacToe;
const plain = (v) => JSON.parse(JSON.stringify(v));
const polluted = () => Object.keys(Object.prototype).length + Object.keys(Array.prototype).length +
  vm.runInContext("Object.keys(Object.prototype).length + Object.keys(Array.prototype).length + (({}).polluted ? 1 : 0)", vmctx);
// a game played from a list of squares (no Questions), each move checked
const playAll = (s, starter, cells) => {
  let st = T.newGame(s, { starter }).state;
  const evs = [];
  for (const c of cells) { const r = T.play(st, c, G.rng("p")); if (!r.ok) throw new Error("illegal " + c); st = r.state; evs.push(r.events); }
  return { st, evs };
};
const ITEMS = input && input.items ? input.items : [];
"""


def card(cid, theme="grapevine", level=1, en=True, es=True, note=""):
    """A card as eleventy/filters/tic-tac-toe.js gives it."""
    def lang(L, on):
        return (f"Q {cid} {L}", f"A {cid} {L}", [f"X1 {cid} {L}", f"X2 {cid} {L}", f"X3 {cid} {L}"]) if on else ("", "", [])
    qe, ae, xe = lang("en", en)
    qs, as_, xs = lang("es", es)
    return {"id": cid, "theme": theme, "level": level, "q": {"en": qe, "es": qs}, "a": {"en": ae, "es": as_},
            "x": {"en": xe, "es": xs}, "note": {"en": note if en else "", "es": note if es else ""}}


THEMES = ["grapevine", "lavina", "history", "books", "steps", "traditions", "concepts", "service", "fun"]
# 9 themes × levels 1–3, both languages; plus a few one-language cards
ITEMS = [card(f"{t}-{lv}-{i}", t, lv) for t in THEMES for lv in (1, 2, 3) for i in range(2)] + [
    card("only-en", "fun", 1, es=False), card("only-es", "fun", 1, en=False), card("only-en-2", "books", 2, es=False)]


def core(case: unittest.TestCase, js: str, data=None):
    """Run `js` (it calls out(value)) with GVGames as G and GVTicTacToe as T; returns the value."""
    payload = {"items": ITEMS}
    if data:
        payload.update(data)
    return run_js(case, LOAD + js, data=payload, needs_modules=False, timeout=300)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


class Module(unittest.TestCase):
    API = ["VERSION", "LANGS", "QLANGS", "SIZES", "ROW", "THEMES", "THEME_ICONS", "DIFFS", "QLEVELS", "CHOICES", "ACCURACY",
           "AI", "BUDGET", "BUDGET_DEEP", "STARTS", "PIECES", "BEST_OF", "NAME_MAX", "MOVE_LIMIT", "MIN_CARDS", "THINK_MS", "COMPUTER",
           "SAMPLE_MOVES", "OPEN", "SETTINGS", "DEFAULTS", "normalize", "starterOf", "nameOf", "encode", "decode", "fromHash",
           "geometry", "newGame", "play", "legalMoves", "wilting", "status", "think", "thinkMs", "scores3", "eligible",
           "themeCounts", "ready", "newDeck", "deal", "options", "question", "help", "answer", "computerAnswer", "randFrom",
           "newSeries", "record", "seriesLeft", "sample",
           # the print stage (SPEC §G.4)
           "PWHAT", "PSIZES", "PLANGS", "PCOUNTS", "PAPERS", "PRINT_KEYS", "CARDS_PAGE", "SAMPLE_CODE", "LAY", "BOARD_MIN",
           "PIECE", "SPARES", "printSize", "printLang", "boardPlan", "printCards", "printPlan"]

    def test_the_module_and_its_plain_script(self):
        r = core(self, r"""
          const w = { GVGames: G };
          vm.runInContext(fs.readFileSync("src/assets/js/tic-tac-toe-core.js", "utf8"), vm.createContext({ window: w }));
          const none = {};
          vm.runInContext(fs.readFileSync("src/assets/js/tic-tac-toe-core.js", "utf8"), vm.createContext({ window: none }));
          out({ keys: Object.keys(T), browser: Object.keys(w.GVTicTacToe), without: "GVTicTacToe" in none, v: T.VERSION,
                sizes: T.SIZES, row: T.ROW, themes: T.THEMES, icons: T.THEME_ICONS, q: T.QLEVELS, ch: T.CHOICES,
                acc: T.ACCURACY, ai: T.AI, limit: T.MOVE_LIMIT, name: T.NAME_MAX, min: T.MIN_CARDS, think: T.THINK_MS,
                pieces: T.PIECES, best: T.BEST_OF, dflt: T.DEFAULTS });""")
        self.assertEqual(r["keys"], self.API)
        self.assertEqual(r["browser"], self.API, "window.GVTicTacToe in a browser")
        self.assertFalse(r["without"], "without games-core.js it defines nothing (the page says it could not start)")
        self.assertRegex(r["v"], r"^\d+\.\d+\.\d+$")
        self.assertEqual((r["sizes"], r["row"]), ([3, 4, 5], {"3": 3, "4": 4, "5": 4}))
        self.assertEqual(r["themes"], THEMES)
        self.assertEqual(sorted(r["icons"]), sorted(THEMES))
        self.assertEqual(r["q"], {"easy": [1], "medium": [1, 2], "hard": [2, 3]})
        self.assertEqual(r["ch"], {"easy": 3, "medium": 3, "hard": 4})
        self.assertEqual(r["acc"], {"easy": 0.55, "medium": 0.75, "hard": 0.9})
        self.assertEqual(r["ai"], {"easy": {"win": 0.6, "block": 0.4, "best": 0}, "medium": {"win": 1, "block": 1, "best": 0.65},
                                   "hard": {"win": 1, "block": 1, "best": 1}})
        self.assertEqual((r["limit"], r["name"], r["min"], r["think"]), (60, 20, 3, [400, 700]))
        self.assertEqual(r["pieces"], {"vine": {"icons": ["grape", "leaf"], "words": ["grapes", "leaves"]},
                                       "table": {"icons": ["coffee", "book-open"], "words": ["coffee", "books"]}})
        self.assertEqual(r["best"], [1, 3, 5])
        self.assertEqual(r["dflt"], {"v": 1, "players": 1, "ai": "medium", "start": "alternate", "pieces": "vine", "size": 3,
                                     "questions": True, "harvest": False, "qlang": "en", "qlevel": "easy", "off": [], "best": 3,
                                     "names": ["", ""], "pwhat": "both", "psize": 0, "plang": "game", "pcount": 18, "pcode": "",
                                     "paper": "letter", "info": True, "infoAlways": False})
        # every icon is a real one (Lucide, or the site's own), never a piece's
        lucide = ROOT / "node_modules" / "lucide-static" / "icons"
        if lucide.is_dir():
            for name in list(r["icons"].values()) + [i for p in r["pieces"].values() for i in p["icons"]]:
                self.assertTrue((lucide / f"{name}.svg").is_file() or (ROOT / "src/_includes/icons" / f"{name}.svg").is_file(), name)
        self.assertFalse(set(r["icons"].values()) & {"grape", "leaf", "coffee", "book-open"})
        src = read(ROOT / CORE)
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = "\n".join(line.split("//")[0] for line in code.splitlines())
        self.assertNotRegex(code, r"\?\.[A-Za-z_(\[]|\?\?|^\s*(import|export)\s")
        for bad in ("=>", "let ", "const ", "class ", "async ", "document", "localStorage", "sessionStorage", "fetch(",
                    "navigator", "XMLHttpRequest", "indexedDB", "location", "Date.now", "new Date", "innerHTML", "eval(",
                    "Math.random", "crypto.", "performance", "setTimeout"):
            self.assertNotIn(bad, code, bad)
        self.assertEqual(code.count("window"), 2, "only the last line's: window.GVTicTacToe (globalThis in Node)")
        self.assertIn('typeof window !== "undefined" ? window : globalThis', code)

    def test_the_build_runs_this_very_file(self):
        f = read(ROOT / "eleventy" / "filters" / "tic-tac-toe.js")
        self.assertIn('const CORE = "src/assets/js/tic-tac-toe-core.js"', f)
        self.assertIn('gameCore(CORE, "GVTicTacToe")', f)
        r = run_js(self, r"""
          const m = await imp("eleventy/filters/tic-tac-toe.js");
          out({ themes: m.themes(), keys: Object.keys(m.tttCore()).length });""")
        self.assertEqual(r["themes"], THEMES)
        self.assertEqual(r["keys"], len(self.API))


class Board(unittest.TestCase):
    def test_the_lines_of_each_size(self):
        r = core(self, "out([3, 4, 5, 9, 'x'].map((n) => T.geometry(n)));")
        want = {3: (3, 3, 8), 4: (4, 4, 10), 5: (5, 4, 28)}
        for g in r[:3]:
            n, k, count = want[g["size"]]
            with self.subTest(size=n):
                self.assertEqual((g["n"], g["k"], g["cells"], len(g["lines"])), (n, k, n * n, count))
                seen = set()
                for line in g["lines"]:
                    self.assertEqual(len(line), k)
                    self.assertNotIn(tuple(line), seen)
                    seen.add(tuple(line))
                    rows = [c // n for c in line]
                    cols = [c % n for c in line]
                    dr, dc = rows[1] - rows[0], cols[1] - cols[0]
                    self.assertIn((dr, dc), [(0, 1), (1, 0), (1, 1), (1, -1)])
                    for i in range(1, k):
                        self.assertEqual((rows[i] - rows[i - 1], cols[i] - cols[i - 1]), (dr, dc), "a straight line")
                for c in range(n * n):
                    self.assertEqual(sorted(g["through"][c]), [i for i, line in enumerate(g["lines"]) if c in line])
        self.assertEqual((r[3]["size"], r[4]["size"]), (3, 3), "an unknown size is 3 × 3")


class Settings(unittest.TestCase):
    def test_junk_is_never_a_problem(self):
        r = core(self, r"""
          const junk = [null, undefined, 0, 1, "x", [], [1, 2], { players: 9, ai: "god", start: "me", pieces: "chess", size: 7,
            questions: "maybe", harvest: {}, qlang: "fr", qlevel: 4, off: { a: 1 }, best: 4, names: "Bill", v: 9, extra: 1 },
            JSON.parse('{"__proto__": {"polluted": 1}, "constructor": 1, "size": "5", "off": "fun", "players": "2"}'),
            { names: ["  Ann\n\tMarie  ", "\u0000Bob " + "x".repeat(40)], off: ["fun", "nope", "books", "fun"], best: "5",
              questions: "0", harvest: "1", qlang: "both", size: 4 }];
          const res = junk.map((j) => plain(T.normalize(j)));
          out({ res, polluted: polluted(), base: plain(T.normalize({ size: "x" }, { qlang: "es", size: 5, ai: "bad" })),
                over: plain(T.normalize({ qlang: "en" }, { qlang: "es" })) });""")
        self.assertEqual(r["polluted"], 0)
        dflt = r["res"][0]
        for s in r["res"]:
            self.assertEqual(sorted(s), sorted(dflt))
            self.assertIn(s["players"], [1, 2])
            self.assertIn(s["size"], [3, 4, 5])
            self.assertIn(s["best"], [1, 3, 5])
            self.assertEqual(len(s["names"]), 2)
        self.assertEqual(r["res"][7], dflt, "every bad value falls back to its default")
        self.assertEqual((r["res"][8]["size"], r["res"][8]["off"], r["res"][8]["players"]), (5, ["fun"], 2))
        last = r["res"][9]
        self.assertEqual(last["names"], ["Ann Marie", "Bob xxxxxxxxxxxxxxxx"], "one line, 20 characters at most")
        self.assertEqual(last["off"], ["books", "fun"], "known themes, each once, in the game's order")
        self.assertEqual((last["best"], last["questions"], last["harvest"], last["qlang"], last["size"]), (5, False, True, "both", 4))
        self.assertEqual((r["base"]["qlang"], r["base"]["size"], r["base"]["ai"]), ("es", 5, "medium"))
        self.assertEqual(r["over"]["qlang"], "en", "the settings' own value over the base's")

    def test_a_link_round_trip_never_names(self):
        r = core(self, r"""
          const rand = G.rng("links"), res = [];
          const any = (l) => l[Math.floor(rand() * l.length)];
          for (let i = 0; i < 300; i++) {
            const s = T.normalize({ players: any([1, 2]), ai: any(T.DIFFS), start: any(T.STARTS), pieces: any(["vine", "table"]),
              size: any(T.SIZES), questions: rand() < 0.5, harvest: rand() < 0.5, qlang: any(T.QLANGS), qlevel: any(T.DIFFS),
              off: T.THEMES.filter(() => rand() < 0.3), best: any(T.BEST_OF), names: ["Ann", "Team & Co, = #1"] });
            const h = T.encode(s), back = plain(T.fromHash(h, { qlang: "es" }));
            res.push({ s: plain(s), h, back });
          }
          out({ res, none: [T.fromHash(""), T.fromHash("#main"), T.fromHash("#ws=1&lang=es"), T.fromHash(null)],
                partial: plain(T.fromHash("#ttt=1&size=5", { qlang: "es" })), dec: plain(T.decode("#size=4&names=Bob&zzz=1")),
                hostile: ["#ttt=1&__proto__=x&constructor=1&size=%E0%A4%A", "#ttt=1&off=fun,%zz,books", "#" + "ttt=1&".repeat(5000),
                          "ttt=1&size=4"].map((h) => plain(T.fromHash(h))), polluted: polluted(),
                first: T.encode(T.normalize({}))});""")
        for x in r["res"]:
            back = dict(x["back"])
            want = dict(x["s"])
            self.assertEqual(back.pop("names"), ["", ""], "the names stay on the device")
            want.pop("names")
            self.assertEqual(back, want)
            self.assertNotIn("Ann", x["h"])
            self.assertNotIn("names", x["h"])
            self.assertTrue(x["h"].startswith("#ttt=1&"))
        self.assertEqual(r["none"], [None, None, None, None])
        self.assertEqual((r["partial"]["size"], r["partial"]["qlang"], r["partial"]["ai"]), (5, "es", "medium"))
        self.assertEqual(r["dec"], {"size": 4}, "only this game's keys, never the names")
        self.assertEqual(r["hostile"][0]["size"], 3)
        self.assertEqual(r["hostile"][1]["off"], [], "a list with a bad item is left out whole")
        self.assertEqual(r["hostile"][3]["size"], 4, "a whole address without # reads too")
        self.assertEqual(r["polluted"], 0)
        self.assertEqual(r["first"], "#ttt=1&players=1&ai=medium&start=alternate&pieces=vine&size=3&questions=1&harvest=0"
                                     "&qlang=en&qlevel=easy&best=3")

    def test_who_starts_and_the_names(self):
        r = core(self, r"""
          const s = (start) => T.normalize({ start });
          out({ p1: [0, 1, 2, 3].map((i) => T.starterOf(s("p1"), i)), p2: [0, 1, 2].map((i) => T.starterOf(s("p2"), i)),
                alt: [0, 1, 2, 3, -1, "x"].map((i) => T.starterOf(s("alternate"), i)),
                names: [T.nameOf(T.normalize({ names: ["  Ann  ", "Bob"] }), 0), T.nameOf(T.normalize({ names: ["Ann", "Bob"] }), 1), T.nameOf(null, 0)],
                unseen: T.normalize({ names: ["\u200b", " \u202eAna\u202c María\u200f "] }).names,
                joiners: T.normalize({ names: ["\u200d\u200c", "Lu\ufeffz"] }).names });""")
        self.assertEqual(r["p1"], [0, 0, 0, 0])
        self.assertEqual(r["p2"], [1, 1, 1])
        self.assertEqual(r["alt"], [0, 1, 0, 1, 0, 0])
        self.assertEqual(r["names"], ["Ann", "Bob", ""])
        # characters nobody sees: a name of them is no name (the default words show), and none turns a name around
        self.assertEqual(r["unseen"], ["", "Ana María"])
        self.assertEqual(r["joiners"], ["", "Luz"])


class Game(unittest.TestCase):
    def test_every_line_wins_on_every_size(self):
        r = core(self, r"""
          const res = [];
          for (const size of [3, 4, 5]) {
            const g = T.geometry(size), s = T.normalize({ size, questions: false });
            for (const line of g.lines) {
              // player 0 fills the line; player 1 plays on squares of no line of player 0's
              const other = [];
              for (let c = 0; c < g.cells && other.length < line.length; c++) {
                if (line.includes(c)) continue;
                // (never three — or four — of player 1's in a row either)
                const trial = other.concat(c);
                if (g.lines.some((l) => l.every((x) => trial.includes(x)))) continue;
                other.push(c);
              }
              const moves = [];
              line.forEach((c, i) => { moves.push(c); if (i < line.length - 1) moves.push(other[i]); });
              const { st, evs } = playAll(s, 0, moves);
              res.push({ size, line, over: st.over, winner: st.winner, got: st.line, reason: st.reason, last: evs[evs.length - 1] });
            }
          }
          out(res);""")
        self.assertEqual(len(r), 8 + 10 + 28)
        for x in r:
            with self.subTest(size=x["size"], line=x["line"]):
                self.assertTrue(x["over"])
                self.assertEqual((x["winner"], x["reason"]), (0, "line"))
                self.assertEqual(sorted(x["got"]), sorted(x["line"]))
                self.assertEqual([e["type"] for e in x["last"]], ["grow", "win"])

    def test_a_full_board_is_a_draw_and_bad_moves_change_nothing(self):
        r = core(self, r"""
          const s = T.normalize({ questions: false });
          const { st, evs } = playAll(s, 0, [0, 4, 8, 1, 7, 6, 2, 5, 3]);
          let fresh = T.newGame(s, { starter: 1 });
          const a = T.play(fresh.state, 4, G.rng("a"));
          out({ st: plain(st), last: evs[evs.length - 1], start: fresh.events, a: a.events, turn: a.state.turn,
                taken: T.play(a.state, 4).ok, off: [T.play(a.state, 9).ok, T.play(a.state, -1).ok, T.play(a.state, 1.5).ok, T.play(a.state, "x").ok],
                over: T.play(st, 0).ok, legal: T.legalMoves(a.state), legalOver: T.legalMoves(st), status: plain(T.status(st)),
                same: JSON.stringify(T.play(a.state, 4).state) === JSON.stringify(a.state) });""")
        st = r["st"]
        self.assertTrue(st["over"])
        self.assertEqual((st["draw"], st["winner"], st["reason"], st["grown"], st["turns"]), (True, -1, "full", 9, 9))
        self.assertEqual(r["last"], [{"type": "grow", "player": 0, "cell": 3}, {"type": "draw", "reason": "full"}])
        self.assertEqual(r["start"], [{"type": "turn", "player": 1}])
        self.assertEqual(r["a"], [{"type": "grow", "player": 1, "cell": 4}, {"type": "turn", "player": 0}])
        self.assertEqual(r["turn"], 0)
        self.assertFalse(r["taken"])
        self.assertEqual(r["off"], [False, False, False, False])
        self.assertFalse(r["over"])
        self.assertTrue(r["same"])
        self.assertEqual(r["legal"], [0, 1, 2, 3, 5, 6, 7, 8])
        self.assertEqual(r["legalOver"], [])
        self.assertEqual(r["status"], {"over": True, "winner": -1, "line": [], "draw": True, "reason": "full", "turn": 0})


class Harvest(unittest.TestCase):
    def test_the_oldest_goes_and_wilts_first(self):
        r = core(self, r"""
          const s = T.normalize({ questions: false, harvest: true });
          let st = T.newGame(s, { starter: 0 }).state;
          const log = [];
          // grapes 0, 4, 8 would be a line — but leaves block at 8 first; then grapes 2 (4th piece: 0 goes)
          for (const c of [0, 1, 4, 8, 5, 3]) {
            const before = { w0: T.wilting(st, 0), w1: T.wilting(st, 1), wt: T.wilting(st) };
            const res = T.play(st, c, G.rng("h"));
            st = res.state;
            log.push({ c, before, ev: res.events, vines: plain(st.vines), board: plain(st.board) });
          }
          out({ log, st: plain(st) });""")
        log = r["log"]
        # after 0,1,4,8,5: grapes 0,4,5 (3 = K): its oldest (0) wilts on its turn
        self.assertEqual(log[4]["vines"], [[0, 4, 5], [1, 8]])
        self.assertEqual(log[4]["ev"][-1], {"type": "turn", "player": 1})
        # leaves grow a 3rd (3): grapes now to move, holding K: the wilting event names 0
        self.assertEqual(log[5]["ev"], [{"type": "grow", "player": 1, "cell": 3}, {"type": "turn", "player": 0},
                                        {"type": "wilting", "player": 0, "cell": 0}])
        self.assertEqual(log[5]["vines"], [[0, 4, 5], [1, 8, 3]])
        r2 = core(self, r"""
          const s = T.normalize({ questions: false, harvest: true });
          let st = T.newGame(s, { starter: 0 }).state;
          for (const c of [0, 1, 4, 8, 5, 3]) st = T.play(st, c, G.rng("h")).state;
          const w = { mine: T.wilting(st), other: T.wilting(st, 1) };
          // grapes grow at 6: 0 is harvested; 3? no — grapes 4, 5, 6: no line
          const a = T.play(st, 6, G.rng("h"));
          // a line that needs the oldest piece is no line: leaves 1, 8, 3 → next leaves piece harvests 1
          out({ w, a: a.events, vines: plain(a.state.vines), board: plain(a.state.board), over: a.state.over });""")
        self.assertEqual(r2["w"], {"mine": 0, "other": 1})
        self.assertEqual(r2["a"][:2], [{"type": "grow", "player": 0, "cell": 6}, {"type": "harvest", "player": 0, "cell": 0}])
        self.assertEqual(r2["vines"], [[4, 5, 6], [1, 8, 3]])
        self.assertEqual(r2["board"][0], -1)
        self.assertFalse(r2["over"])
        # leaves 1, 4? — a line through the wilting piece: leaves hold 0, 3 and wilting 6; growing 6's partner…
        r3 = core(self, r"""
          const s = T.normalize({ questions: false, harvest: true });
          // leaves (1) hold 0, 3, 6 would be a line — but 0 was its first: grow 0, 3, then 6 as its 4th? No: with K = 3
          // leaves 0, 3 then 7, then 6: 0 goes as 6 grows, so 0-3-6 is no line
          let st = T.newGame(s, { starter: 1 }).state;
          for (const c of [0, 4, 3, 8, 7, 2]) st = T.play(st, c, G.rng("h")).state;
          const before = plain(st.vines);
          const res = T.play(st, 6, G.rng("h"));
          out({ before, ev: res.events, over: res.state.over, vines: plain(res.state.vines) });""")
        self.assertEqual(r3["before"], [[4, 8, 2], [0, 3, 7]])
        self.assertEqual([e["type"] for e in r3["ev"]], ["grow", "harvest", "turn", "wilting"])
        self.assertFalse(r3["over"], "0-3-6 needed the harvested piece")
        self.assertEqual(r3["vines"], [[4, 8, 2], [3, 7, 6]])

    def test_never_full_and_sixty_turns_is_a_draw(self):
        r = core(self, r"""
          const s = T.normalize({ questions: true, harvest: true, qlevel: "easy", qlang: "en" });
          let res = T.newGame(s, { starter: 0, items: ITEMS, rand: G.rng("long") }), st = res.state;
          const types = [];
          let turns = 0;
          // every card missed: nobody grows, the turns run out
          while (!st.over && turns < 100) {
            const cell = T.legalMoves(st)[0], q = T.question(st, cell, ITEMS, s, G.rng("q" + turns));
            const wrong = q.right === 0 ? 1 : 0;
            res = T.answer(st, q, wrong, G.rng("a" + turns));
            if (!res.ok) throw new Error("not ok");
            st = res.state;
            turns++;
            types.push(res.events.map((e) => e.type).join(","));
          }
          // Harvest with the computer on both sides: K pieces a side, the board never full
          const s4 = T.normalize({ questions: false, harvest: true, size: 4, ai: "hard" });
          let g = T.newGame(s4, { starter: 0 }).state, most = 0;
          const rand = G.rng("long-4");
          while (!g.over) { g = T.play(g, T.think(g, s4, rand).cell, rand).state; most = Math.max(most, g.vines[0].length, g.vines[1].length); }
          out({ turns, st: plain(st), last: types[types.length - 1], before: types[types.length - 2], g: { turns: g.turns, reason: g.reason, winner: g.winner }, most });""")
        self.assertEqual(r["turns"], 60)
        self.assertEqual((r["st"]["over"], r["st"]["draw"], r["st"]["reason"], r["st"]["turns"], r["st"]["grown"]), (True, True, "long", 60, 0))
        self.assertEqual(r["last"], "wrong,fresh,draw")
        self.assertEqual(r["before"], "wrong,fresh,turn")
        self.assertLessEqual(r["most"], 4, "never more than K = 4 pieces a side")
        self.assertIn(r["g"]["reason"], ("line", "long"))
        if r["g"]["reason"] == "long":
            self.assertEqual(r["g"]["turns"], 60)


class Computer(unittest.TestCase):
    def test_hard_never_loses_on_3x3(self):
        r = core(self, r"""
          const L = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
          const won = (b, p) => L.some((l) => l.every((c) => b[c] === p));
          // an independent minimax: the outcome for the side to move (1 win, 0 draw, -1 loss)
          const memo = new Map();
          const val = (b, t) => {
            const key = b.join(",") + t;
            if (memo.has(key)) return memo.get(key);
            let best = -2;
            for (let c = 0; c < 9; c++) if (b[c] === -1) {
              b[c] = t;
              const v = won(b, t) ? 1 : b.includes(-1) ? -val(b, 1 - t) : 0;
              b[c] = -1;
              best = Math.max(best, v);
            }
            if (best === -2) best = 0;
            memo.set(key, best);
            return best;
          };
          const s = T.normalize({ questions: false, ai: "hard", players: 1 });
          let games = 0, losses = 0, notBest = 0, draws = 0, wins = 0;
          const walk = (st) => {
            if (st.over) { games++; if (st.winner === 0) losses++; else if (st.winner === 1) wins++; else draws++; return; }
            if (st.turn === 1) {
              const b = st.board.slice(), m = T.think(st, s, G.rng(b.join("")));
              const best = val(b, 1);
              b[m.cell] = 1;
              const v = won(b, 1) ? 1 : b.includes(-1) ? -val(b, 0) : 0;
              if (v !== best) notBest++;
              walk(T.play(st, m.cell).state);
              return;
            }
            for (const c of T.legalMoves(st)) walk(T.play(st, c).state);
          };
          for (const starter of [0, 1]) walk(T.newGame(s, { starter }).state);
          out({ games, losses, notBest, draws, wins });""")
        self.assertEqual(r["losses"], 0, "the computer at Hard never loses")
        self.assertEqual(r["notBest"], 0, "every Hard move is one of the best")
        self.assertGreater(r["games"], 500, "every line of the other player's, either starting")
        self.assertGreater(r["wins"], 0)
        self.assertGreater(r["draws"], 0)

    def test_medium_wins_and_blocks_easy_can_lose(self):
        r = core(self, r"""
          const rand = G.rng("positions");
          const res = { medWin: 0, medWinOk: 0, medBlock: 0, medBlockOk: 0, easyWin: 0, easyTook: 0, easyLost: 0, easyGames: 0 };
          for (let i = 0; i < 3000; i++) {
            // a random 3 × 3 position, not over, player 1 to move
            let st = T.newGame(T.normalize({ questions: false }), { starter: 1 }).state;
            const n = 2 + Math.floor(rand() * 5);
            for (let j = 0; j < n && !st.over; j++) { const m = T.legalMoves(st); st = T.play(st, m[Math.floor(rand() * m.length)]).state; }
            if (st.over || st.turn !== 1) continue;
            const sc = T.scores3(st), wins = [], threats = [];
            const L = T.geometry(3).lines;
            for (const c of T.legalMoves(st)) {
              for (const [p, list] of [[1, wins], [0, threats]]) {
                const b = st.board.slice(); b[c] = p;
                if (L.some((l) => l.every((x) => b[x] === p))) list.push(c);
              }
            }
            const med = T.think(st, T.normalize({ ai: "medium" }), G.rng("m" + i));
            if (wins.length) { res.medWin++; if (wins.includes(med.cell) && med.how === "win") res.medWinOk++; }
            else if (threats.length) { res.medBlock++; if (threats.includes(med.cell) && med.how === "block") res.medBlockOk++; }
            if (wins.length) { res.easyWin++; if (T.think(st, T.normalize({ ai: "easy" }), G.rng("e" + i)).how === "win") res.easyTook++; }
          }
          // Easy against a perfect player
          for (let i = 0; i < 60; i++) {
            let st = T.newGame(T.normalize({ questions: false }), { starter: i % 2 }).state;
            const r2 = G.rng("easy-game-" + i);
            while (!st.over) {
              let c;
              if (st.turn === 1) c = T.think(st, T.normalize({ ai: "easy" }), r2).cell;
              else { const sc = T.scores3(st), top = Math.max(...sc.filter((x) => x !== null)); c = sc.indexOf(top); }
              st = T.play(st, c).state;
            }
            res.easyGames++;
            if (st.winner === 0) res.easyLost++;
          }
          out(res);""")
        self.assertGreater(r["medWin"], 100)
        self.assertEqual(r["medWinOk"], r["medWin"], "Medium always takes a win")
        self.assertGreater(r["medBlock"], 100)
        self.assertEqual(r["medBlockOk"], r["medBlock"], "Medium always blocks an immediate loss")
        share = r["easyTook"] / r["easyWin"]
        self.assertGreater(share, 0.5)
        self.assertLess(share, 0.7, "Easy takes a win about 60 % of the time")
        self.assertGreater(r["easyLost"], 0, "Easy can lose")

    def test_legal_moves_only_and_deterministic(self):
        r = core(self, r"""
          const bad = [], diff = [];
          let moves = 0;
          for (const size of [3, 4, 5]) for (const harvest of [false, true]) for (const ai of T.DIFFS) for (let g = 0; g < 3; g++) {
            const s = T.normalize({ size, harvest, ai, questions: false });
            let st = T.newGame(s, { starter: g % 2 }).state;
            const rand = G.rng(`legal-${size}-${harvest}-${ai}-${g}`), other = G.rng(`other-${g}`);
            while (!st.over) {
              let c;
              if (st.turn === 1) {
                const a = T.think(st, s, G.rng("same" + st.turns)), b = T.think(plain(st), s, G.rng("same" + st.turns));
                if (JSON.stringify(a) !== JSON.stringify(b)) diff.push({ size, harvest, ai });
                c = T.think(st, s, rand).cell;
                if (!T.legalMoves(st).includes(c)) bad.push({ size, harvest, ai, c });
                moves++;
              } else { const m = T.legalMoves(st); c = m[Math.floor(other() * m.length)]; }
              const res = T.play(st, c, rand);
              if (!res.ok) { bad.push({ size, harvest, ai, c, illegal: true }); break; }
              st = res.state;
            }
          }
          out({ bad, diff, moves, over: T.think(T.play(T.play(T.play(T.play(T.play(
            T.newGame(T.normalize({ questions: false }), {}).state, 0).state, 3).state, 1).state, 4).state, 2).state, T.normalize({}), G.rng("x")) });""")
        self.assertEqual(r["bad"], [])
        self.assertEqual(r["diff"], [], "the same state and random numbers make the same move")
        self.assertGreater(r["moves"], 200)
        self.assertEqual(r["over"]["cell"], -1)

    def test_the_node_budget_on_5x5(self):
        r = core(self, r"""
          const res = [];
          for (const harvest of [false, true]) for (const ai of ["medium", "hard"]) for (let g = 0; g < 2; g++) {
            const s = T.normalize({ size: 5, harvest, ai, questions: false });
            let st = T.newGame(s, { starter: g }).state;
            const rand = G.rng(`budget-${harvest}-${ai}-${g}`);
            while (!st.over) {
              const t0 = process.hrtime.bigint();
              const m = T.think(st, s, rand);
              const ms = Number(process.hrtime.bigint() - t0) / 1e6;
              res.push({ harvest, ai, nodes: m.nodes, depth: m.depth, ms, how: m.how });
              st = T.play(st, m.cell, rand).state;
            }
          }
          out({ res, budget: T.BUDGET, deep: T.BUDGET_DEEP });""")
        self.assertEqual(r["deep"], 20000)
        for x in r["res"]:
            # (Hard on a plain 5 x 5 board searches deeper: BUDGET_DEEP — round 52's final review)
            cap = r["deep"] if (x["ai"] == "hard" and not x["harvest"]) else r["budget"][x["ai"]]
            self.assertLessEqual(x["nodes"], cap, x)
        searched = [x for x in r["res"] if x["how"] in ("best", "block") and x["nodes"]]
        self.assertTrue(searched)
        self.assertTrue(all(x["depth"] >= 1 for x in searched))
        self.assertGreaterEqual(max(x["depth"] for x in searched), 3, "deep enough to see a threat coming")
        # the node caps above are what keep a move quick (a few ms to a few tens of ms here; an old phone ~10× slower);
        # the clock only guards against a hang — a tight limit in ms fails on a busy runner (262 ms seen while the
        # browser suite ran alongside), so it is generous on purpose
        self.assertLess(max(x["ms"] for x in r["res"]), 3000)

    def test_hard_holds_a_plain_5x5_from_every_first_square(self):
        """(round 52's final review) 5 x 5 four-in-a-row is a draw with perfect play: whatever square the visitor opens
        on, Hard against Hard from there never lets the opener win (with the old 2,500 nodes the opener won 9 of 25,
        and a visitor who opened in the centre beat Hard every game)."""
        r = core(self, r"""
          const res = [];
          for (const seed of ["a", "b"]) for (let first = 0; first < 25; first++) {
            const s = T.normalize({ size: 5, harvest: false, ai: "hard", questions: false });
            let st = T.newGame(s, { starter: 0 }).state;
            const rand = G.rng(`deep-${seed}-${first}`);
            st = T.play(st, first, rand).state;
            let slowest = 0;
            while (!st.over) {
              const t0 = process.hrtime.bigint();
              const m = T.think(st, s, rand);
              slowest = Math.max(slowest, Number(process.hrtime.bigint() - t0) / 1e6);
              st = T.play(st, m.cell, rand).state;
            }
            res.push({ seed, first, winner: st.winner, slowest });
          }
          out(res);""")
        for x in r:
            with self.subTest(first=x["first"], seed=x["seed"]):
                self.assertNotEqual(x["winner"], 0, "the opener won against Hard")
        # how quick a move is: the node caps of test_the_node_budget_on_5x5; the clock only guards against a hang
        # (a tight limit in ms failed on a busy PC: 262 ms against 250)
        self.assertLess(max(x["slowest"] for x in r), 3000)

    def test_hard_leaves_no_forced_win_where_a_visitor_beat_it(self):
        """(round 52's fix check, F1) With 10,000 nodes Hard lost every game to fixed lines on a plain 5 x 5 board —
        the visitor's 11, 8, 16, 9, 6, 1 won down column 2, and the positions after 11-13-8, 13-11-9, 7-17-18 and
        11-13-5 (the visitor's squares, Hard's old reply, the visitor's) were won by force; with 20,000 nodes alone two
        positions four moves on still lost. Hard's reply in each now leaves the visitor no forced win: an exact 5 x 5
        four-in-a-row solver below (bitboards, a table: can the side to move force a win?) — a few seconds. Every
        visitor line of up to six moves was checked the same way when this was written (ops/r52/fix2/game exh.mjs)."""
        r = core(self, r"""
          const C = 25, FULL = (1 << C) - 1, LINES = [];
          for (let r = 0; r < 5; r++) for (let q = 0; q < 5; q++) for (const [dr, dc] of [[0, 1], [1, 0], [1, 1], [1, -1]]) {
            const er = r + dr * 3, ec = q + dc * 3;
            if (er < 0 || er > 4 || ec < 0 || ec > 4) continue;
            let m = 0; for (let j = 0; j < 4; j++) m |= 1 << ((r + dr * j) * 5 + q + dc * j); LINES.push(m);
          }
          const THRU = []; for (let i = 0; i < C; i++) THRU.push(LINES.filter((l) => l >> i & 1));
          const winsAt = (m, i) => { for (const l of THRU[i]) if ((m & l) === l) return true; return false; };
          const pc = (x) => { let n = 0; while (x) { x &= x - 1; n++; } return n; };
          const order = (cands, me, op) => {
            const h = new Map();
            for (const i of cands) { let v = 0; for (const l of THRU[i]) { if (!(l & op)) v += 1 + 2 * pc(l & me); if (!(l & me)) v += 1 + pc(l & op); } h.set(i, v); }
            return cands.sort((x, y) => h.get(y) - h.get(x) || x - y);
          };
          const TT = new Map();
          // the side to move: can it force a win (wins), can it keep the other side from one (holds)?
          const step = (me, op, attack) => {
            const all = me | op;
            if ((all & FULL) === FULL) return !attack;
            const key = attack ? me * 33554432 + op : -(me * 33554432 + op) - 1, t = TT.get(key);
            if (t !== undefined) return t;
            const empty = []; for (let i = 0; i < C; i++) if (!(all >> i & 1)) empty.push(i);
            let res = false;
            if (empty.some((i) => winsAt(me | (1 << i), i))) res = true;
            else {
              const blocks = empty.filter((i) => winsAt(op | (1 << i), i));
              if (blocks.length <= 1) for (const i of order(blocks.length ? blocks : empty, me, op)) if (!step(op, me | (1 << i), !attack)) { res = true; break; }
            }
            TT.set(key, res);
            return res;
          };
          const visitorWins = (st) => { let a = 0, b = 0; st.board.forEach((p, i) => { if (p === 0) a |= 1 << i; else if (p === 1) b |= 1 << i; }); return step(a, b, true); };
          const s = T.normalize({ size: 5, harvest: false, ai: "hard", questions: false });
          const res = [];
          for (const before of [[11, 13, 8], [13, 11, 9], [7, 17, 18], [11, 13, 5], [12, 8, 1, 11, 3, 2, 19], [12, 8, 19, 17, 9, 14, 1]]) {
            let st = T.newGame(s, { starter: 0 }).state;
            for (const c of before) st = T.play(st, c, G.rng("p")).state;
            const m = T.think(st, s, G.rng("fix-" + before.join(",")));
            st = T.play(st, m.cell, G.rng("p")).state;
            res.push({ before: before.join(","), reply: m.cell, over: st.over, lost: !st.over && visitorWins(st) });
          }
          // the visitor's fixed line, square by square while its squares are free: never a win against Hard
          let st = T.newGame(s, { starter: 0 }).state;
          const rand = G.rng("fix-line"), line = [11, 8, 16, 9, 6, 1], played = [];
          for (const c of line) {
            if (st.over || st.board[c] !== -1) break;
            st = T.play(st, c, rand).state; played.push(c);
            if (!st.over) st = T.play(st, T.think(st, s, rand).cell, rand).state;
          }
          out({ res, line: { played, winner: st.over ? st.winner : null } });""")
        for x in r["res"]:
            with self.subTest(before=x["before"]):
                self.assertFalse(x["lost"], f"after {x['before']} Hard's {x['reply']} leaves the visitor a forced win")
        self.assertNotEqual(r["line"]["winner"], 0, r["line"])

    def test_hard_beats_a_random_player_on_the_big_boards(self):
        r = core(self, r"""
          const res = {};
          for (const [size, harvest] of [[4, false], [5, false], [3, true], [4, true], [5, true]]) {
            let won = 0, lost = 0;
            for (let g = 0; g < 10; g++) {
              const s = T.normalize({ size, harvest, ai: "hard", questions: false });
              let st = T.newGame(s, { starter: g % 2 }).state;
              const rand = G.rng(`rnd-${size}-${harvest}-${g}`);
              while (!st.over) {
                const c = st.turn === 1 ? T.think(st, s, rand).cell : T.legalMoves(st)[Math.floor(rand() * T.legalMoves(st).length)];
                st = T.play(st, c, rand).state;
              }
              if (st.winner === 1) won++; else if (st.winner === 0) lost++;
            }
            res[`${size}${harvest ? "h" : ""}`] = { won, lost };
          }
          out(res);""")
        for key, x in r.items():
            with self.subTest(board=key):
                self.assertEqual(x["lost"], 0)
                self.assertGreaterEqual(x["won"], 8)

    def test_think_time(self):
        r = core(self, "const rand = G.rng('t'); const v = []; for (let i = 0; i < 2000; i++) v.push(T.thinkMs(rand)); out({ min: Math.min(...v), max: Math.max(...v) });")
        self.assertGreaterEqual(r["min"], 400)
        self.assertLessEqual(r["max"], 700)
        self.assertLess(r["min"], 420)
        self.assertGreater(r["max"], 680)


class Cards(unittest.TestCase):
    def test_the_eligible_cards(self):
        r = core(self, r"""
          const ids = (s) => T.eligible(ITEMS.concat([null, { id: "x" }, ITEMS[0]]), s).map((i) => i.id);
          out({ easy: ids({ qlevel: "easy", qlang: "en" }), medium: ids({ qlevel: "medium", qlang: "es" }),
                hard: ids({ qlevel: "hard", qlang: "both" }), both1: ids({ qlevel: "easy", qlang: "both" }),
                off: ids({ qlevel: "easy", qlang: "en", off: ["fun", "books"] }),
                counts: T.themeCounts(ITEMS, { qlevel: "easy", qlang: "en", off: ["fun"] }),
                ready: [T.ready(ITEMS, { qlevel: "easy" }), T.ready(ITEMS, { off: T.THEMES }), T.ready(ITEMS, { qlevel: "easy", qlang: "es", off: T.THEMES.filter((t) => t !== "fun") })] });""")
        self.assertEqual(len(r["easy"]), 9 * 2 + 1)
        self.assertIn("only-en", r["easy"])
        self.assertNotIn("only-es", r["easy"])
        self.assertEqual(len(r["medium"]), 9 * 4 + 1)
        self.assertIn("only-es", r["medium"])
        self.assertNotIn("only-en-2", r["medium"])
        self.assertEqual(len(r["hard"]), 9 * 4, "Both: only cards in both languages")
        self.assertTrue(all("-1-" not in i for i in r["hard"]), "Hard: levels 2–3")
        self.assertNotIn("only-en", r["both1"])
        self.assertNotIn("only-es", r["both1"])
        self.assertFalse(any(i.startswith(("fun", "books", "only")) for i in r["off"]))
        self.assertEqual(len(r["easy"]), len(set(r["easy"])), "a card once, junk left out")
        self.assertEqual(r["counts"]["fun"], 3, "a chip's number counts its theme as if it were on")
        self.assertEqual(r["counts"]["books"], 2)
        self.assertEqual([x["ok"] for x in r["ready"]], [True, False, True])
        self.assertEqual(r["ready"][2], {"ok": True, "count": 3, "need": 3})

    def test_the_deck_deals_every_card_before_any_comes_back(self):
        r = core(self, r"""
          const s = T.normalize({ qlevel: "medium", qlang: "en" });
          let deck = T.newDeck(ITEMS, s, G.rng("deck"));
          const n = deck.all.length, first = [], second = [];
          let re1 = [];
          for (let i = 0; i < n; i++) { const d = T.deal(deck, G.rng("d" + i), []); first.push(d.id); re1.push(d.reshuffled); deck = d.deck; }
          const d2 = T.deal(deck, G.rng("again"), []);
          deck = d2.deck; second.push(d2.id);
          // never a card in avoid while another is left
          let deck3 = T.newDeck(ITEMS, s, G.rng("deck3")), avoidOk = true;
          const avoid = deck3.ids.slice(0, 5);
          for (let i = 0; i < n - 5; i++) { const d = T.deal(deck3, G.rng("a" + i), avoid); if (avoid.includes(d.id)) avoidOk = false; deck3 = d.deck; }
          // fewer cards than squares: a 5 × 5 board from 4 cards
          const few = ITEMS.filter((it) => it.theme === "fun" && it.level === 1 && it.q.en);
          const g = T.newGame(T.normalize({ size: 5, qlevel: "easy", qlang: "en", off: T.THEMES.filter((t) => t !== "fun") }), { items: ITEMS, rand: G.rng("few") });
          out({ n, first, re1, d2: d2.reshuffled, round: deck.round, second, avoidOk, empty: plain(T.deal(T.newDeck([], s, G.rng("e")), G.rng("e"), [])),
                junk: plain(T.deal(null, G.rng("j"))), few: few.length, cards: g.state.cards, evs: g.events.map((e) => e.type) });""")
        self.assertEqual(sorted(r["first"]), sorted(set(r["first"])), "no repeat until the deck runs out")
        self.assertEqual(len(r["first"]), r["n"])
        self.assertFalse(any(r["re1"]))
        self.assertTrue(r["d2"], "then reshuffled, with the note")
        self.assertEqual(r["round"], 2)
        self.assertTrue(r["avoidOk"])
        self.assertEqual((r["empty"]["id"], r["junk"]["id"]), ("", ""))
        self.assertEqual(len(r["cards"]), 25)
        self.assertTrue(all(r["cards"]), "every square has a card, even from a small deck")
        self.assertEqual(len(set(r["cards"])), r["few"])
        self.assertIn("reshuffle", r["evs"])
        self.assertEqual(r["evs"][-2:], ["deal", "turn"])

    def test_options_keep_the_right_answer(self):
        r = core(self, r"""
          const it = ITEMS[0], seen = { 3: [0, 0, 0], 4: [0, 0, 0, 0] }, bad = [];
          for (const count of [3, 4]) for (let i = 0; i < 2000; i++) {
            const o = T.options(it, count, G.rng(`o-${count}-${i}`));
            if (o.choices.length !== count) bad.push("count");
            const right = o.choices[o.right];
            if (right.key !== "a" || right.en !== it.a.en || right.es !== it.a.es) bad.push("right");
            const keys = o.choices.map((c) => c.key);
            if (new Set(keys).size !== count || keys.filter((k) => k === "a").length !== 1) bad.push("keys");
            for (const c of o.choices) if (c.key !== "a") {
              const k = Number(c.key[1]) - 1;
              if (c.en !== it.x.en[k] || c.es !== it.x.es[k]) bad.push("paired");
            }
            seen[count][o.right]++;
          }
          out({ bad, seen });""")
        self.assertEqual(r["bad"], [])
        for count, spread in r["seen"].items():
            for n in spread:
                self.assertGreater(n, 2000 / int(count) * 0.8, f"the right answer anywhere among {count}")

    def test_a_question_help_and_answers(self):
        r = core(self, r"""
          const s = T.normalize({ qlevel: "hard", qlang: "both", players: 2 });
          let g = T.newGame(s, { starter: 0, items: ITEMS, rand: G.rng("qa") }).state;
          const q = T.question(g, 4, ITEMS, s, G.rng("q1"));
          const h1 = T.help(g, q, G.rng("h1"));
          const h2 = T.help(h1.state, h1.question, G.rng("h2"));
          const outChoice = T.answer(h1.state, h1.question, h1.question.out[0], G.rng("x"));
          const wrong = q.choices.findIndex((c, i) => i !== q.right && !h1.question.out.includes(i));
          const miss = T.answer(h1.state, h1.question, wrong, G.rng("miss"));
          // player 1 may still ask; player 0 not again
          const q2 = T.question(miss.state, 4, ITEMS, s, G.rng("q2"));
          const h3 = T.help(miss.state, q2, G.rng("h3"));
          const right = T.answer(h3.state, h3.question, h3.question.right, G.rng("right"));
          const stale = T.answer(right.state, q2, q2.right, G.rng("stale"));
          out({ q, h1: { ok: h1.ok, removed: h1.removed, out: h1.question.out, help: h1.state.help, ev: h1.events, qOut: q.out },
                h2: h2.ok, outChoice: outChoice.ok, miss: { ok: miss.ok, right: miss.right, ev: miss.events, card: miss.state.cards[4],
                turn: miss.state.turn, turns: miss.state.turns }, h3: { ok: h3.ok, help: h3.state.help },
                right: { right: right.right, ev: right.events, board: right.state.board[4], card: right.state.cards[4] }, stale: stale.ok,
                taken: T.question(right.state, 4, ITEMS, s, G.rng("t")), none: T.question(g, 99, ITEMS, s, G.rng("t")) });""")
        q = r["q"]
        self.assertEqual(len(q["choices"]), 4, "Hard: 4 choices")
        self.assertEqual(q["lang"], "both")
        self.assertTrue(q["q"]["en"] and q["q"]["es"])
        self.assertIn(q["theme"], THEMES)
        self.assertEqual(q["out"], [])
        self.assertTrue(r["h1"]["ok"])
        self.assertNotEqual(r["h1"]["removed"], q["right"])
        self.assertEqual(r["h1"]["out"], [r["h1"]["removed"]])
        self.assertEqual(r["h1"]["qOut"], [], "the question given is not changed")
        self.assertEqual(r["h1"]["help"], [True, False])
        self.assertEqual(r["h1"]["ev"], [{"type": "help", "player": 0, "removed": r["h1"]["removed"]}])
        self.assertFalse(r["h2"], "once a game")
        self.assertFalse(r["outChoice"], "a choice taken away cannot be chosen")
        m = r["miss"]
        self.assertTrue(m["ok"])
        self.assertFalse(m["right"])
        self.assertEqual(m["ev"][0]["type"], "wrong")
        self.assertEqual(m["ev"][0]["right"], q["right"])
        self.assertEqual([e["type"] for e in m["ev"]], ["wrong", "fresh", "turn"])
        self.assertNotEqual(m["card"], q["id"], "the square gets a fresh card")
        self.assertEqual((m["turn"], m["turns"]), (1, 1))
        self.assertTrue(r["h3"]["ok"])
        self.assertEqual(r["h3"]["help"], [True, True])
        self.assertTrue(r["right"]["right"])
        self.assertEqual([e["type"] for e in r["right"]["ev"]], ["right", "grow", "turn"])
        self.assertEqual((r["right"]["board"], r["right"]["card"]), (1, ""))
        self.assertFalse(r["stale"])
        self.assertIsNone(r["taken"])
        self.assertIsNone(r["none"])

    def test_a_card_opened_again_shows_the_same_choices(self):
        """(review L1) A card's choices are drawn when it is dealt: opening it again — after "Choose another square" —
        never reshuffles them or swaps a wrong answer, so peeking twice never shows which answer is always there; a
        choice help took away stays away for the player who asked (only for them), and goes with the card."""
        r = core(self, r"""
          const res = {};
          for (const qlevel of ["easy", "hard"]) {
            const s = T.normalize({ qlevel, qlang: "both", players: 2 });
            const g = T.newGame(s, { starter: 0, items: ITEMS, rand: G.rng("same-" + qlevel) }).state;
            let same = 0, total = 0;
            for (let cell = 0; cell < 9; cell++) {
              const a = T.question(g, cell, ITEMS, s, G.rng("open-a-" + cell)), b = T.question(g, cell, ITEMS, s, G.rng("open-b-" + cell));
              total++;
              if (JSON.stringify(a.choices) === JSON.stringify(b.choices) && a.right === b.right) same++;
            }
            res[qlevel] = { same, total, n: T.question(g, 0, ITEMS, s, G.rng("n")).choices.length, opts: g.opts.filter(Boolean).length };
          }
          // help, then "Choose another square" (nothing answered): the choice stays away for that player only
          const s = T.normalize({ qlevel: "hard", qlang: "en", players: 2 });
          let g = T.newGame(s, { starter: 0, items: ITEMS, rand: G.rng("help-esc") }).state;
          const q = T.question(g, 4, ITEMS, s, G.rng("h-q")), h = T.help(g, q, G.rng("h-h"));
          const again = T.question(h.state, 4, ITEMS, s, G.rng("h-again"));
          // the grapes answer another square wrong: the leaves open square 4 — no help of theirs there
          const q0 = T.question(h.state, 0, ITEMS, s, G.rng("h-q0"));
          const miss = T.answer(h.state, q0, q0.right === 0 ? 1 : 0, G.rng("h-miss"));
          const theirs = T.question(miss.state, 4, ITEMS, s, G.rng("h-theirs"));
          // the leaves grow on square 4 (right): the card is gone, and the grapes' help with it
          const grow = T.answer(miss.state, theirs, theirs.right, G.rng("h-grow"));
          // no opts (an older state): choices still come, from rand
          const old = Object.assign(JSON.parse(JSON.stringify(g)), { opts: undefined, helpAt: undefined });
          out({ res, q: plain(q), h: { ok: h.ok, removed: h.removed, helpAt: plain(h.state.helpAt) }, again: plain(again),
                theirs: { out: theirs.out, choices: plain(theirs.choices) }, grow: { helpAt: plain(grow.state.helpAt), opt: grow.state.opts[4] },
                old: T.question(old, 4, ITEMS, s, G.rng("old")).choices.length });""")
        for lvl, want in (("easy", 3), ("hard", 4)):
            x = r["res"][lvl]
            self.assertEqual(x["same"], x["total"], f"{lvl}: every card shows the same choices however often it is opened")
            self.assertEqual(x["n"], want)
            self.assertEqual(x["opts"], 9, "each square's choices drawn when its card was dealt")
        q, h, again = r["q"], r["h"], r["again"]
        self.assertTrue(h["ok"])
        self.assertEqual(h["helpAt"][0], {"cell": 4, "id": q["id"], "key": q["choices"][h["removed"]]["key"]})
        self.assertIsNone(h["helpAt"][1])
        self.assertEqual(again["choices"], q["choices"], "the same card, the same choices")
        self.assertEqual(again["out"], [h["removed"]], "the choice help took away stays away after going back to the board")
        self.assertEqual(r["theirs"]["out"], [], "the other player's own help is still theirs to ask: nothing taken away for them")
        self.assertEqual(r["theirs"]["choices"], q["choices"])
        self.assertEqual(r["grow"]["helpAt"], [None, None], "the help goes with the card")
        self.assertIsNone(r["grow"]["opt"])
        self.assertEqual(r["old"], 4)

    def test_after_a_reshuffle_no_card_comes_straight_back(self):
        """(review L4) The cards on the board when the deck is shuffled again count as dealt in the new round: once one
        is asked it does not come back before that round runs out; with Harvest the square that opens never gets the
        card just answered right; and the same card is never asked twice in a row."""
        r = core(self, r"""
          const six = ITEMS.filter((it) => it.level === 1 && it.q.en && it.q.es).slice(0, 6);
          let deck = T.newDeck(six, T.normalize({ qlevel: "easy", qlang: "en" }), G.rng("six"));
          const ids = deck.all.slice();
          // deal four, two of them stay "on the board"
          const dealt = [];
          for (let i = 0; i < 4; i++) { const d = T.deal(deck, G.rng("x" + i), []); dealt.push(d.id); deck = d.deck; }
          const board = dealt.slice(0, 2);
          for (let i = 0; i < 2; i++) { const d = T.deal(deck, G.rng("y" + i), board); dealt.push(d.id); deck = d.deck; }
          // the deck has run out: the next deal shuffles again, the board's two cards count as dealt
          const re = T.deal(deck, G.rng("re"), board);
          deck = re.deck;
          const head = deck.ids.slice(0, 2).sort(), pos = deck.pos;
          // the board's cards are asked (off the board): the rest of the round never deals them
          const rest = [];
          for (let i = 0; i < 3; i++) { const d = T.deal(deck, G.rng("z" + i), [re.id]); rest.push(d.id); deck = d.deck; }
          // Harvest with Questions: right answers only, a small deck — never the card just answered on the square that
          // opens, never the same card asked twice in a row
          const few = T.normalize({ qlevel: "medium", qlang: "en", harvest: true, players: 2, off: ["lavina", "history", "books", "steps", "traditions", "concepts"] });
          let backToBack = 0, sameFresh = 0, asks = 0, reshuffles = 0;
          for (let gno = 0; gno < 60; gno++) {
            const rand = G.rng("hv-" + gno);
            let st = T.newGame(few, { starter: gno % 2, items: ITEMS, rand }).state, last = "";
            while (!st.over) {
              const moves = T.legalMoves(st), cell = moves[Math.floor(rand() * moves.length)];
              const q = T.question(st, cell, ITEMS, few, rand);
              asks++;
              if (q.id === last) backToBack++;
              last = q.id;
              const res = T.answer(st, q, rand() < 0.7 ? q.right : (q.right + 1) % q.choices.length, rand);
              for (const e of res.events) { if (e.type === "fresh" && e.id === q.id) sameFresh++; if (e.type === "reshuffle") reshuffles++; }
              st = res.state;
            }
          }
          out({ ids, board: board.slice().sort(), reshuffled: re.reshuffled, round: deck.round, head, pos, first: re.id, rest,
                backToBack, sameFresh, asks, reshuffles, eligible: T.eligible(ITEMS, few).length });""")
        self.assertTrue(r["reshuffled"])
        self.assertEqual(r["round"], 2)
        self.assertEqual(r["head"], r["board"], "the board's cards first: dealt in the new round already")
        self.assertEqual(r["pos"], 3, "the two on the board and the one dealt")
        self.assertNotIn(r["first"], r["board"])
        self.assertEqual(len(set([r["first"], *r["rest"]])), 4, "the round deals each card once")
        self.assertFalse(set(r["rest"]) & set(r["board"]), "a card that was on the board does not come back this round")
        self.assertEqual(len(r["ids"]), 6)
        self.assertEqual(r["eligible"], 13, "Grapevine, Service and Fun at Medium (and the English-only Fun card): 13 cards")
        self.assertGreater(r["reshuffles"], 20, "a small deck: shuffled again many times")
        self.assertGreater(r["asks"], 500)
        self.assertEqual(r["sameFresh"], 0, "the card just answered never comes straight back on the square that opens")
        self.assertEqual(r["backToBack"], 0, "never the same card asked twice in a row")

    def test_the_computer_answers_at_its_level(self):
        r = core(self, r"""
          const q = { choices: [{}, {}, {}, {}], right: 2, out: [0] };
          const res = {};
          for (const ai of T.DIFFS) {
            let right = 0, outPicked = 0;
            const rand = G.rng("ans-" + ai);
            for (let i = 0; i < 6000; i++) { const a = T.computerAnswer(q, ai, rand); if (a.right) right++; if (a.choice === 0) outPicked++; if (a.right !== (a.choice === 2)) throw new Error("right?"); }
            res[ai] = { share: right / 6000, outPicked };
          }
          out(res);""")
        for ai, want in (("easy", 0.55), ("medium", 0.75), ("hard", 0.9)):
            self.assertAlmostEqual(r[ai]["share"], want, delta=0.025)
            self.assertEqual(r[ai]["outPicked"], 0)

    def test_a_series_goes_on_through_the_same_deck(self):
        r = core(self, r"""
          const s = T.normalize({ qlevel: "medium", qlang: "en" });
          const g1 = T.newGame(s, { items: ITEMS, rand: G.rng("s1") }).state;
          const g2 = T.newGame(s, { items: ITEMS, rand: G.rng("s2"), deck: g1.deck }).state;
          const g3 = T.newGame(T.normalize({ qlevel: "hard", qlang: "en" }), { items: ITEMS, rand: G.rng("s3"), deck: g1.deck }).state;
          out({ p1: g1.deck.pos, p2: g2.deck.pos, same: g2.deck.all.join() === g1.deck.all.join(), p3: g3.deck.pos,
                overlap: g1.cards.filter((c) => g2.cards.includes(c)).length, noQ: T.newGame(T.normalize({ questions: false }), {}).state.deck });""")
        self.assertEqual(r["p1"], 9)
        self.assertEqual(r["p2"], 18, "the next game deals on from the same deck")
        self.assertTrue(r["same"])
        self.assertEqual(r["overlap"], 0, "no card of game 1 in game 2 while the deck lasts")
        self.assertEqual(r["p3"], 9, "other settings: a new deck")
        self.assertIsNone(r["noQ"])

    def test_rand_from_a_uint32_source(self):
        r = core(self, r"""
          const vals = [0, 4294967295, 2147483648, NaN, -5, "x"];
          let i = 0;
          const rnd = T.randFrom(() => vals[i++]);
          out(vals.map(() => rnd()).concat([T.randFrom(null)()]));""")
        self.assertEqual(r[0], 0)
        self.assertLess(r[1], 1)
        self.assertEqual(r[2], 0.5)
        self.assertEqual(r[3:], [0, 0, 0, 0])


class Series(unittest.TestCase):
    def test_best_of(self):
        r = core(self, r"""
          const game = (w) => ({ over: true, winner: w });
          const run = (best, results) => {
            let sr = T.newSeries({ best });
            const trail = [];
            for (const w of results) { sr = T.record(sr, game(w)); trail.push([sr.over, sr.winner, T.seriesLeft(sr)]); }
            return trail;
          };
          out({ b1: run(1, [0]), b1d: run(1, [-1]), b3: run(3, [0, 0]), b3d: run(3, [0, -1, -1]), b3t: run(3, [0, 1, -1]),
                b5: run(5, [1, 1, 0, 1]), b5lead: run(5, [0, 0, 0]), after: plain(T.record(T.record(T.newSeries({ best: 1 }), game(1)), game(0))),
                notOver: plain(T.record(T.newSeries({}), { over: false, winner: 0 })), junk: plain(T.record(null, game(0))) });""")
        self.assertEqual(r["b1"], [[True, 0, 0]])
        self.assertEqual(r["b1d"], [[True, -1, 0]], "a drawn best of 1: shared")
        self.assertEqual(r["b3"], [[False, -1, 2], [True, 0, 1]], "2 wins of 3: the lead cannot be caught")
        self.assertEqual(r["b3d"], [[False, -1, 2], [False, -1, 1], [True, 0, 0]])
        self.assertEqual(r["b3t"], [[False, -1, 2], [False, -1, 1], [True, -1, 0]], "a tie after 3: shared")
        self.assertEqual(r["b5"][-1], [True, 1, 1])
        self.assertEqual(r["b5lead"], [[False, -1, 4], [False, -1, 3], [True, 0, 2]])
        self.assertEqual((r["after"]["wins"], r["after"]["games"]), ([0, 1], 1), "an ended series counts no more")
        self.assertEqual(r["notOver"]["games"], 0)
        self.assertEqual(r["junk"]["best"], 3)


class Sample(unittest.TestCase):
    def test_the_build_sample(self):
        r = core(self, r"""
          const a = plain(T.sample(ITEMS, T.normalize({ qlang: "es" }), "GV65"));
          const b = plain(T.sample(ITEMS, T.normalize({ qlang: "es" }), "GV65"));
          out({ a, same: JSON.stringify(a) === JSON.stringify(b), none: plain(T.sample([], T.normalize({}), "GV65")),
                table: plain(T.sample(ITEMS, T.normalize({ pieces: "table", size: 5, harvest: true }), "GV65")) });""")
        a = r["a"]
        self.assertTrue(r["same"])
        self.assertEqual((a["ok"], a["size"], a["winner"], sorted(a["line"])), (True, 3, 0, [2, 4, 6]))
        pieces = [c["piece"] for c in a["cells"]]
        self.assertEqual(pieces, [1, -1, 0, -1, 0, -1, 0, 1, -1])
        self.assertEqual([c["i"] for c in a["cells"] if c["win"]], [2, 4, 6])
        for c in a["cells"]:
            if c["piece"] == -1:
                self.assertIn(c["theme"], THEMES)
                self.assertTrue(c["icon"])
            else:
                self.assertEqual(c["theme"], "")
        q = a["question"]
        self.assertEqual(q["cell"], 1)
        self.assertEqual(q["lang"], "es")
        self.assertEqual(len(q["choices"]), 3)
        self.assertEqual(q["choices"][q["right"]]["key"], "a")
        self.assertEqual(a["pieces"], ["grape", "leaf"])
        self.assertIsNone(r["none"]["question"])
        self.assertEqual(r["none"]["winner"], 0)
        self.assertEqual((r["table"]["size"], r["table"]["pieces"]), (3, ["coffee", "book-open"]), "always the 3 × 3 sample")


class Print(unittest.TestCase):
    """The print stage: a table set's settings, its board & pieces page and its question cards (SPEC §G.4)."""

    def test_the_settings_and_the_link(self):
        r = core(self, r"""
          const d = T.normalize({});
          out({ d: [d.pwhat, d.psize, d.plang, d.pcount, d.pcode, d.paper, d.info, d.infoAlways],
                junk: plain(T.normalize({ pwhat: "all", psize: 6, plang: "fr", pcount: 10, pcode: "O0I1", paper: "legal", info: "maybe" })),
                code: [T.normalize({ pcode: "k7q2" }).pcode, T.normalize({ pcode: " gv-65 " }).pcode, T.normalize({ pcode: "" }).pcode],
                size: [T.printSize({ size: 4 }), T.printSize({ size: 4, psize: 5 }), T.printSize({ psize: 3, size: 5 })],
                lang: [T.printLang({ qlang: "es" }), T.printLang({ qlang: "es", plang: "en" }), T.printLang({ qlang: "both" }), T.printLang({ plang: "both" })],
                plain: T.encode(T.normalize({ pcode: "" })),
                full: T.encode(T.normalize({ pwhat: "cards", psize: 5, plang: "both", pcount: 0, pcode: "K7Q2", paper: "a4", info: false })),
                back: plain(T.fromHash(T.encode(T.normalize({ pwhat: "board", psize: 4, plang: "es", pcount: 36, pcode: "T3T3", paper: "a4", info: false })))),
                always: [T.normalize({ info: false }, { infoAlways: true }).info, T.normalize({ info: false }, { infoAlways: false }).info,
                         T.fromHash("#ttt=1&info=0", { infoAlways: true }).info, T.decode("#ttt=1&infoAlways=1").infoAlways,
                         T.normalize({ infoAlways: true, info: false }, { infoAlways: false }).info, T.normalize(T.normalize({}, { infoAlways: true })).infoAlways],
                alwaysLink: T.encode(T.normalize({ info: false }, { infoAlways: true })), keys: T.PRINT_KEYS });""")
        self.assertEqual(r["d"], ["both", 0, "game", 18, "", "letter", True, False])
        j = r["junk"]
        self.assertEqual([j[k] for k in ("pwhat", "psize", "plang", "pcount", "pcode", "paper", "info")], ["both", 0, "game", 18, "", "letter", True])
        self.assertEqual(r["code"], ["K7Q2", "GV65", ""])
        self.assertEqual(r["size"], [4, 5, 3], "the game's size until one is chosen")
        self.assertEqual(r["lang"], ["es", "en", "both", "both"], "the cards' language until one is chosen")
        self.assertNotRegex(r["plain"], r"pwhat|psize|plang|pcount|pcode|paper|info", "the game's link as it was")
        self.assertTrue(r["full"].endswith("&pwhat=cards&psize=5&plang=both&pcount=0&pcode=K7Q2&paper=a4&info=0"), r["full"])
        b = r["back"]
        self.assertEqual([b[k] for k in ("pwhat", "psize", "plang", "pcount", "pcode", "paper", "info")], ["board", 4, "es", 36, "T3T3", "a4", False])
        self.assertEqual(r["always"], [True, False, True, None, False, True],
                         "the page's rule keeps the strip on; never from a link; the page's base wins over what was kept")
        self.assertNotIn("info", r["alwaysLink"])
        self.assertEqual(r["keys"], ["pwhat", "psize", "plang", "pcount", "pcode", "paper", "info"])

    def test_the_board_and_pieces_page(self):
        r = core(self, r"""
          const res = [];
          for (const paper of ["letter", "a4"]) for (const n of [3, 4, 5]) for (const info of [true, false]) for (const langs of [1, 2]) {
            const box = G.sheetBox(paper, "portrait"), strip = info ? G.infoBox(box.area.w) : null;
            res.push({ paper, n, info, langs, b: plain(T.boardPlan(n, box, strip, langs)), box: plain(box) });
          }
          out({ res, lay: T.LAY, piece: T.PIECE, min: T.BOARD_MIN, spares: T.SPARES, odd: plain(T.boardPlan(7, null, null, 9)) });""")
        lay, piece = r["lay"], r["piece"]
        for x in r["res"]:
            b = x["b"]
            with self.subTest(paper=x["paper"], n=x["n"], info=x["info"], langs=x["langs"]):
                self.assertEqual((b["n"], b["k"]), (x["n"], 3 if x["n"] == 3 else 4))
                self.assertGreaterEqual(b["side"], 4.6, "a big board")
                self.assertAlmostEqual(b["side"] + b["gap"] + b["how"]["w"], x["box"]["area"]["w"], delta=0.011)
                self.assertGreaterEqual(b["how"]["w"], lay["how2" if x["langs"] == 2 else "how"] - 0.001)
                # the pieces: a full board of each side, and its spares
                self.assertEqual(b["per"], -(-x["n"] * x["n"] // 2) + r["spares"][str(x["n"])])
                self.assertEqual(len(b["tiles"]), 2 * b["per"])
                self.assertEqual([t["p"] for t in b["tiles"]].count(0), b["per"])
                self.assertLessEqual(b["tile"], min(piece["max"], b["cell"] * piece["ofCell"]) + 0.011, "never bigger than a square")
                self.assertGreaterEqual(b["tile"], max(piece["min"], b["cell"] * piece["least"]) - 0.011)
                self.assertLessEqual(b["cols"] * b["tile"], x["box"]["area"]["w"] + 1e-9)
                self.assertLessEqual(b["side"] + b["gap"] + lay["piecesHead"] + b["rows"] * b["tile"], b["body"]["h"] + 1e-9, "inside the body")
                cells = {(t["r"], t["c"]) for t in b["tiles"]}
                self.assertEqual(len(cells), len(b["tiles"]), "one piece a place")
                self.assertTrue(all(0 <= t["r"] < b["rows"] and 0 <= t["c"] < b["cols"] for t in b["tiles"]))
                for t in b["tiles"]:
                    self.assertEqual(t["t"], t["r"] == 0 or (t["r"] - 1, t["c"]) not in cells)
                    self.assertEqual(t["l"], t["c"] == 0 or (t["r"], t["c"] - 1) not in cells)
                if b["split"]:
                    first = max(t["r"] for t in b["tiles"] if t["p"] == 0)
                    self.assertTrue(all(t["r"] > first for t in b["tiles"] if t["p"] == 1), "the second side on rows of its own")
                self.assertAlmostEqual(b["sw"], 24 * (piece["ink"] / 72) / b["icon"], delta=0.01)
        self.assertEqual((r["odd"]["n"], r["odd"]["langs"]), (3, 1), "an unknown size is 3 × 3")

    def test_the_cards_dealt_by_their_code(self):
        r = core(self, r"""
          const s = (o) => T.normalize(Object.assign({ qlang: "en", qlevel: "easy", pcode: "K7Q2" }, o));
          const ids = (p) => p.cards.map((c) => c.id);
          const a = plain(T.printPlan(ITEMS, s({}), { lang: "en" })), again = plain(T.printPlan(ITEMS, s({}), { lang: "en" }));
          const other = plain(T.printPlan(ITEMS, s({ pcode: "T3T3" }), { lang: "en" }));
          const hard = plain(T.printPlan(ITEMS, s({ qlevel: "hard", pcount: 0 }), { lang: "en" }));
          const both = plain(T.printPlan(ITEMS, s({ plang: "both", qlevel: "easy", pcount: 0 }), { lang: "es" }));
          const off = T.THEMES.slice();
          out({ a, same: JSON.stringify(a) === JSON.stringify(again), other: ids(other), hard, both,
                board: plain(T.printPlan(ITEMS, s({ pwhat: "board" }), { lang: "en" })),
                cards: plain(T.printPlan(ITEMS, s({ pwhat: "cards", pcount: 9 }), { lang: "en" })),
                none: plain(T.printPlan(ITEMS, s({ pwhat: "cards", off }), { lang: "en" })),
                noneBoth: plain(T.printPlan(ITEMS, s({ off }), { lang: "en" })),
                short: plain(T.printPlan(ITEMS, s({ pcount: 36, off: off.filter((t) => t !== "fun") }), { lang: "en" })),
                es: plain(T.printPlan(ITEMS, s({ plang: "es", paper: "a4", info: false }), { lang: "en" })),
                code: T.printPlan(ITEMS, s({ pcode: "" }), { lang: "en" }).code });""")
        a = r["a"]
        self.assertTrue(r["same"], "the same code and settings: the very same set")
        self.assertTrue(a["ok"])
        self.assertEqual((a["paper"], a["langs"], a["size"], a["code"], a["want"], len(a["cards"])), ("letter", ["en"], 3, "K7Q2", 18, 18))
        self.assertEqual(a["pool"], 19, "level 1, English: two of each theme, and only-en")
        self.assertEqual([c["n"] for c in a["cards"]], list(range(1, 19)))
        self.assertEqual(len({c["id"] for c in a["cards"]}), 18, "never a card twice")
        for c in a["cards"]:
            self.assertEqual(len(c["choices"]), 3)
            self.assertEqual(c["choices"][c["right"]]["key"], "a")
            self.assertEqual(c["letter"], "ABC"[c["right"]])
            self.assertEqual(c["icon"], {"grapevine": "newspaper", "lavina": "languages", "history": "history", "books": "library", "steps": "footprints",
                                         "traditions": "scroll-text", "concepts": "landmark", "service": "hand-helping", "fun": "smile"}[c["theme"]])
        self.assertNotEqual(r["other"], [c["id"] for c in a["cards"]], "another code, another deal")
        self.assertEqual([p["kind"] for p in a["pages"]], ["board", "cards", "cards", "cards"])
        self.assertEqual([(p["from"], p["to"], len(p["cards"])) for p in a["pages"][1:]], [(1, 8, 8), (9, 16, 8), (17, 18, 2)])
        self.assertEqual(a["total"], 4)
        self.assertTrue(a["strip"] and a["strip"]["room"] > 0.5)
        self.assertAlmostEqual(a["card"]["h"] * 4, a["board"]["body"]["h"], delta=0.04)
        self.assertAlmostEqual(a["card"]["w"] * 2, a["box"]["area"]["w"], delta=0.02)
        h = r["hard"]
        self.assertEqual(h["pool"], 37, "levels 2–3 in English: 36 + only-en-2")
        self.assertEqual(len(h["cards"]), 37, "all of them")
        self.assertTrue(all(len(c["choices"]) == 4 for c in h["cards"]))
        self.assertEqual({c["letter"] for c in h["cards"]}, set("ABCD"), "the right answer in every place")
        b = r["both"]
        self.assertEqual(b["langs"], ["es", "en"], "the page's language leads a set in both")
        self.assertEqual(b["pool"], 18, "both languages only")
        self.assertTrue(all(c["q"]["en"] and c["q"]["es"] for c in b["cards"]))
        self.assertEqual([p["kind"] for p in r["board"]["pages"]], ["board"])
        self.assertEqual((r["board"]["cards"], r["board"]["want"], r["board"]["pool"]), ([], 0, 19))
        self.assertEqual([p["kind"] for p in r["cards"]["pages"]], ["cards", "cards"])
        self.assertIsNone(r["cards"]["board"])
        self.assertFalse(r["none"]["ok"], "cards only, none in reach: nothing prints")
        self.assertEqual((r["noneBoth"]["ok"], [p["kind"] for p in r["noneBoth"]["pages"]]), (True, ["board"]))
        sh = r["short"]
        self.assertTrue(sh["short"])
        self.assertEqual((sh["pool"], len(sh["cards"])), (3, 3), "fun at level 1: two cards and only-en")
        es = r["es"]
        self.assertEqual((es["langs"], es["paper"], es["strip"], es["box"]["page"]["w"]), (["es"], "a4", None, 8.27))
        self.assertEqual(r["code"], "GV65", "a set with no code yet: the sample's")


if __name__ == "__main__":
    unittest.main()
