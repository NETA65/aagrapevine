"""Round 56 (December 2026) · the live vine in every page's hero (src/assets/js/hero-vine.js). The owner, of the still
picture that came first: "i do not like that it is static canvas. ineed something dynamic and interactive". The script puts
the same vine together from parts (scripts/dev/hero_art/live.py) and moves them. Here its half that runs in a worker runs in
Node, with a graphics card that only writes down what it is told, a clock and a screen of our own (what a browser shows of
it: tests/browser/test_r56_live.py; the still pictures and main.css: tests/test_r56_hero.py):

  * Files    — the parts as AVIF and WebP and their .json: light, every part on the sheet and in the picture, every grape
               in its bunch's box; script, .json and the art's own scripts name the same parts.
  * Moves    — the first picture is the still one exactly: nothing has moved, no light is lit that the still one has not.
               Then a breeze: something always moves, never far and never in jumps. The pointer carries the light and pushes
               what it strokes; a click sends a gust through all of it; scrolling rocks it. Whatever a reader does, no part
               leaves its place by more than it may, and no number breaks.
  * Leaf     — a golden leaf comes loose now and then, and after a click: it sails down between words and cards, never over
               a word, in front of the big bunch and from under the leaves elsewhere, one after the other and never more than
               three; none at rest. On a phone, where words stand everywhere below the grapes, it comes more often and sinks
               on behind them, faint.
  * Rests    — out of sight or in a hidden tab nothing is drawn, and it goes on where it stopped; told to rest it calms
               down and stops by itself; at most 60 pictures a second while a reader plays with it, else at most 40.
  * Gives up — too slow: fewer pixels, twice, then for good; a file that does not come, a graphics card that goes away or
               is not there: it says why, and draws nothing more. AVIF that does not open: the WebP.
  * Page     — what the page's half may not do: load anything before the page is in, or for a reader who has asked for less
               motion, high contrast or Data saver; hold the words, the menu or a link.

    python -m unittest tests.test_r56_live -v
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

IMG = ROOT / "src" / "assets" / "img" / "hero"
SCRIPT = ROOT / "src" / "assets" / "js" / "hero-vine.js"
# scene: the most bytes of its AVIF, WebP and .json
WEIGHT = {"wide": (125_000, 230_000, 10_000), "phone": (45_000, 75_000, 9_000)}

# A worker with the script in it. start({...}) → { told: what it said, draws: what each picture was drawn from, … }
HARNESS = r"""
const source = fs.readFileSync("src/assets/js/hero-vine.js", "utf8");
const sheet = (name) => JSON.parse(fs.readFileSync(`src/assets/img/hero/live-${name}.json`, "utf8"));
const scenes = new Function("return " + /var SCENES = (\{[\s\S]*?\n  \});/.exec(source)[1])();
const VIEW = { wide: { size: [1440, 480], place: [329, 0, 1], words: [[0, -99, 1440, 60], [50, 100, 700, 330]], floor: 440, ratio: 1 },
               phone: { size: [390, 560], place: [-120, -70, 1], words: [[0, -99, 390, 60], [16, 84, 236, 250], [16, 262, 374, 490]], floor: 536, ratio: 2 } };      // words beside the grapes, buttons under them

function card(log, name = "ANGLE (some card)") {
  // a WebGL 2 that draws nothing and writes down each picture: [{ part, moves, lamp, shift, answer }, …, { glow: spots }]
  let program = null, vao = null, buffer = null, ids = 0, picture = null;
  const gl = {
    freed: 0, getExtension: (n) => (n === "WEBGL_lose_context" ? { loseContext() { gl.freed++; } } : n === "WEBGL_debug_renderer_info" ? { UNMASKED_RENDERER_WEBGL: "unmasked" } : null),
    getParameter: (n) => (n === gl.RENDERER ? (/^WebKit/.test(name) ? "WebKit WebGL" : name) : n === "unmasked" ? name.slice(7) : 8), isContextLost: () => false, getShaderParameter: () => true,
    createShader: (type) => ({ type }), shaderSource: (s, text) => { s.text = text; },
    createProgram: () => ({ id: ++ids, text: "", uniforms: [], set: {}, at: {} }),
    attachShader: (p, s) => { p.text += s.text; },
    linkProgram: (p) => {
      const names = (kind) => [...p.text.matchAll(new RegExp("(?:^|;|\\n)\\s*" + kind + " \\w+ ([\\w, ]+)", "g"))].flatMap((m) => m[1].split(",").map((n) => n.trim()));
      p.uniforms = [...new Set(names("uniform"))]; names("in").filter((n) => n.startsWith("a_")).forEach((n, i) => { p.at[n] = i; });
      p.kind = p.at.a_wire !== undefined ? "wire" : p.at.a_spot !== undefined ? "glow" : p.at.a_grape !== undefined ? "grapes" : "part";
    },
    getProgramParameter: (p, what) => (what === gl.ACTIVE_UNIFORMS ? p.uniforms.length : true),
    getActiveUniform: (p, i) => ({ name: p.uniforms[i] }), getUniformLocation: (p, name) => name,
    getAttribLocation: (p, name) => (name in p.at ? p.at[name] : -1),
    useProgram: (p) => { program = p; },
    createBuffer: () => ({ id: ++ids }), bindBuffer: (_t, b) => { buffer = b; }, bufferData: (_t, data) => { if (data.length) buffer.data = data.slice(); },
    bufferSubData: (_t, at, data) => { buffer.data.set(data, at / 4); buffer.last = data.slice(); },
    createVertexArray: () => ({ buffers: {} }), bindVertexArray: (v) => { vao = v; }, vertexAttribPointer: (i) => { if (vao) vao.buffers[i] = buffer; },
    clear: () => { picture = []; log.push(picture); },
    // the string's wire: its points as [x, y, side, seen]; or one half of a falling leaf: its corners as [x, y, u, v]
    drawArrays: (_m, first, n) => picture.push(program.kind === "part" ? { what: "leaf", seen: program.set.u_seen, corners: Array.from({ length: n }, (_, i) => Array.from(vao.buffers[program.at.a_at].data.slice((first + i) * 4, (first + i) * 4 + 4))) } : { what: "wire", shown: program.set.u_shown, points: Array.from({ length: n }, (_, i) => Array.from(vao.buffers[program.at.a_wire].data.slice((first + i) * 4, (first + i) * 4 + 4))) }),
    drawElements: () => picture.push({ what: "part", points: vao.buffers[program.at.a_at].data, moves: vao.buffers[program.at.a_move].data.slice(), ...program.set }),
    drawArraysInstanced: (_m, _f, _n, times) => picture.push(program.kind === "glow" ? { what: "lights", spots: Array.from({ length: times }, (_, i) => Array.from(buffer.last.slice(i * 8, i * 8 + 8))) }
      : { what: "grapes", times, moves: vao.buffers[program.at.a_move].data.slice(), ...program.set })
  };
  ["VERTEX_SHADER", "FRAGMENT_SHADER", "COMPILE_STATUS", "LINK_STATUS", "ACTIVE_UNIFORMS", "ARRAY_BUFFER", "ELEMENT_ARRAY_BUFFER", "RENDERER"].forEach((n, i) => { gl[n] = 1000 + i; });
  for (const n of [1, 2, 4]) gl[`uniform${n}f`] = (name, ...v) => {
    if (name === undefined) throw new Error("a uniform that the program does not have: " + program.kind);
    if (!v.every(Number.isFinite) || v.length !== n) throw new Error(name + ": " + v);
    program.set = { ...program.set, [name]: n === 1 ? v[0] : v };
  };
  return new Proxy(gl, { get: (t, k) => (k in t ? t[k] : typeof k === "string" && /^[A-Z_0-9]+$/.test(k) ? 0 : (t[k] = () => undefined)) });
}

async function start({ scene = "wide", view, on = true, quality = 1, always = false, hz = 60, broken = [], noCard = false, name, again = false, seed = 11 } = {}) {
  const told = [], draws = [], asked = [], listeners = {}; let now = 0, next = null, seen = 0;
  const chance = Object.create(Math, { random: { value: () => (seed = (seed * 16807) % 2147483647) / 2147483647 } });      // the same vine every time
  const canvas = { width: 1, height: 1, getContext: (_k, o) => { canvas.options = o; return noCard ? null : (canvas.gl = card(draws, name)); }, addEventListener: (t, f) => { listeners[t] = f; } };
  const self = { location: { href: "https://site/assets/js/hero-vine.js?v=7" }, postMessage: (m) => told.push(m) };
  const world = { self, Math: chance, performance: { now: () => now }, requestAnimationFrame: (f) => { next = f; return ++seen; }, cancelAnimationFrame: () => { next = null; },
    createImageBitmap: async (blob) => { if (broken.includes("open " + blob)) throw new Error("no such picture"); return { close() {} }; },
    fetch: async (url) => { const f = url.split("/").pop(); asked.push(f); const name = f.split("?")[0];
      return { ok: !broken.includes(name), status: 404, blob: async () => name, json: async () => sheet(scene) }; } };
  new Function(...Object.keys(world), source)(...Object.values(world));
  const w = {
    told, draws, asked, canvas, listeners, data: sheet(scene), set: scenes[scene],
    say: (m) => self.onmessage({ data: m }),
    // `ms` of a screen that shows a picture every 1000 / hz ms; each(i) may do something before each
    pass: (ms, each, step = 1000 / hz) => { for (let i = 0, end = now + ms; now < end - 1e-6; i++) { now += step; if (each) each(i); const f = next; next = null; if (f) f(now); } return w; },
    waiting: () => !!next, now: () => now, last: () => draws[draws.length - 1]
  };
  w.say({ do: "start", canvas, scene, view: view || VIEW[scene], quality, on, always, again });
  for (let i = 0; i < 20; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
  return w;
}
// the moves of all parts and grapes of one picture, as [[dx, dy], …] per draw; and the largest of them
const moves = (picture) => picture.filter((d) => d.moves).map((d) => { const n = d.what === "grapes" ? d.times : d.moves.length / 2; return Array.from({ length: n }, (_, i) => [d.moves[i * 2], d.moves[i * 2 + 1]]); });
const largest = (picture) => Math.max(...moves(picture).flat().map(([x, y]) => Math.hypot(x, y)));
const sound = (picture) => moves(picture).flat().flat().every(Number.isFinite) && picture.filter((d) => d.spots || d.corners).every((d) => (d.spots || d.corners).flat().every(Number.isFinite));
"""


def js(case: unittest.TestCase, script: str, data=None):
    return run_js(case, HARNESS + script, data=data, needs_modules=False)


class Files(unittest.TestCase):
    def test_kind_and_weight(self):
        for scene, most in WEIGHT.items():
            for ext, limit, mark in zip(("avif", "webp", "json"), most, (b"ftypavif", b"WEBP", b'{"width"')):
                with self.subTest(file=f"live-{scene}.{ext}"):
                    data = (IMG / f"live-{scene}.{ext}").read_bytes()
                    self.assertIn(mark, data[:16])
                    self.assertLessEqual(len(data), limit)
        # their address on the site ends with what they hold: a visitor's browser keeps them until they change
        art = re.search(r'var ART = "(\w+)";', SCRIPT.read_text(encoding="utf-8")).group(1)
        both = hashlib.sha256()
        for f in sorted(IMG.glob("live-*")):
            both.update(f.name.encode() + f.read_bytes())
        self.assertEqual(art, both.hexdigest()[:8], "hero-vine.js names another version of the live-* files: scripts/dev/hero_art/build.py writes it")
        # what every page loads of it, as GitHub Pages sends it (the build takes the comments and spaces out too)
        self.assertLess(len(gzip.compress(SCRIPT.read_bytes())), 23_000)

    def test_every_part_is_on_the_sheet_and_in_the_picture(self):
        for scene in WEIGHT:
            data = json.loads((IMG / f"live-{scene}.json").read_text(encoding="utf-8"))
            wide, high = data["sheet"]
            try:
                from PIL import Image
                with Image.open(IMG / f"live-{scene}.webp") as im:
                    self.assertEqual(im.size, (wide, high))
            except ImportError:
                pass
            boxes = []
            for name, (x, y, w, h, left, top, pw, ph) in data["parts"].items():
                with self.subTest(scene=scene, part=name):
                    self.assertTrue(0 <= x and x + w <= wide and 0 <= y and y + h <= high)
                    self.assertTrue(0 <= left and left + pw <= data["width"] and 0 <= top and top + ph <= data["height"])
                    self.assertAlmostEqual(w / pw, h / ph, delta=.02)      # not stretched
                    boxes.append((x, y, x + w, y + h, name))
            for a in boxes:
                for b in boxes:
                    if a < b:
                        self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], f"{a[4]} lies on {b[4]}")
            _, _, _, _, left, top, pw, ph = data["parts"]["main"]
            for x, y, _z, r, sx, sy, sr, shade in data["grapes"]:
                for gx, gy, gr in ((x, y, r), (sx, sy, sr)):               # the grape, and the one whose skin it borrows
                    # (the phone's bunch goes on a little beyond the picture's upper right corner)
                    self.assertTrue(left + gr / 2 <= gx <= left + pw + (-gr / 2 if left + pw < data["width"] else gr), (gx, gr))
                    self.assertTrue(top + (gr / 2 if top else -gr) <= gy <= top + ph - gr / 2, (gy, gr))
                self.assertTrue(.3 < shade <= 1)
            self.assertEqual([g[2] for g in data["grapes"]], sorted((g[2] for g in data["grapes"]), reverse=True))      # far ones first
            self.assertTrue(all(0 <= i < len(data["grapes"]) for i in data["over"]))
            # a grape that is drawn once more must not cover one that hangs nearer: that one is drawn again too, after it
            self.assertEqual(data["over"], sorted(data["over"]))
            for i in data["over"]:
                x, y, _z, r = data["grapes"][i][:4]
                covers = [j for j in range(i + 1, len(data["grapes"])) if j not in data["over"] and math.hypot(data["grapes"][j][0] - x, data["grapes"][j][1] - y) < r + data["grapes"][j][3] - 1.5]
                self.assertEqual(covers, [], f"{scene}: grape {i}")

    def test_the_script_and_the_art_name_the_same_parts(self):
        scenes = js(self, "out(scenes);")
        art = (ROOT / "scripts" / "dev" / "hero_art" / "live.py").read_text(encoding="utf-8")
        for scene, s in scenes.items():
            with self.subTest(scene=scene):
                data = json.loads((IMG / f"live-{scene}.json").read_text(encoding="utf-8"))
                named = {*s["bunches"], *s["leaves"]}
                self.assertEqual(sorted(s["order"]), sorted(named))
                self.assertEqual(named | {"sky"} | ({"loose"} if s.get("falls") else set()), set(data["parts"]))
                self.assertEqual("loose" in data["parts"], f'"{scene}": "loose"' in art)
                block = re.search(rf'"{scene}": \{{(.*?)\}}', art, re.S).group(1)
                self.assertEqual(named, set(re.findall(r'"(\w+)": \(', block)))
                self.assertEqual(s["width"], data["width"])
                for name, b in s["bunches"].items():                       # it hangs from a point over its picture, and ends in it
                    _, _, _, _, left, top, pw, ph = data["parts"][name]
                    self.assertTrue(left < b["pivot"][0] < left + pw, name)
                    self.assertLess(b["pivot"][1], top + ph / 4, name)
                    self.assertAlmostEqual(b["pivot"][1] + b["length"], top + ph, delta=ph * .2, msg=name)


class Moves(unittest.TestCase):
    def test_the_first_picture_is_the_still_one(self):
        r = js(self, r"""
const r = {};
for (const scene of ["wide", "phone"]) {
  const w = await start({ scene, on: false }), p = w.last();
  r[scene] = { wire: p.filter((d) => d.what === "wire").length, live: w.told.some((m) => m.live), draws: p.map((d) => d.what), largest: largest(p), lamp: Math.max(...p.filter((d) => d.u_lamp).map((d) => d.u_lamp[2])),
    shift: Math.max(...p.filter((d) => d.u_shift).map((d) => Math.abs(d.u_shift[0]))), turned: p.filter((d) => d.what === "grapes").map((d) => d.u_turned),
    own: p.filter((d) => d.u_answer).map((d) => d.u_answer[2]), spots: p.filter((d) => d.spots).flatMap((d) => d.spots), lamps: w.data.lamps || [] };
}
out(r);""")
        for scene, p in r.items():
            with self.subTest(scene=scene):
                self.assertTrue(p["live"])
                self.assertEqual((p["largest"], p["lamp"], p["shift"], p["wire"]), (0, 0, 0, 0))
                self.assertEqual(set(p["turned"]), {0})
                self.assertEqual(set(p["own"]), {1})
                # the garden lamps of the still picture, where they are in it and as bright; no other light
                self.assertEqual([[round(v, 2) for v in (s[0], s[1], s[2], s[7])] for s in p["spots"]],
                                 [[round(v, 2) for v in lamp[:4]] for lamp in p["lamps"]])

    def test_the_first_wind_pushes_every_bunch_once(self):
        # its front moves along with what it pushes: asked where a bunch hangs at that moment, some were pushed twice, with a jerk
        r = js(self, r"""
const r = [];
for (let seed = 1; seed < 9; seed++) {
  const w = await start({ seed }); w.pass(4000); let jump = 0;
  w.draws.forEach((p, i) => { if (!i) return; const a = moves(p).flat(), b = moves(w.draws[i - 1]).flat(); jump = Math.max(jump, ...a.map(([x, y], k) => Math.hypot(x - b[k][0], y - b[k][1]))); });
  r.push(jump);
}
out(r);""")
        self.assertLess(max(r), 3.9, r)

    def test_a_breeze_never_far_and_never_in_jumps(self):
        r = js(self, r"""
const r = {};
for (const scene of ["wide", "phone"]) {
  const w = await start({ scene }); w.pass(90000);
  let far = 0, jump = 0, first = 0, still = 0, ok = true;
  w.draws.forEach((p, i) => {
    ok = ok && sound(p); far = Math.max(far, largest(p));
    if (!i) return;
    const a = moves(p).flat(), b = moves(w.draws[i - 1]).flat(), d = Math.max(...a.map(([x, y], k) => Math.hypot(x - b[k][0], y - b[k][1])));
    if (i < 160) first = Math.max(first, d); else jump = Math.max(jump, d);
    if (i > 120 && d < 0.004) still++;
  });
  r[scene] = { skins: Math.min(...w.draws.slice(200).flatMap((p) => p.filter((d) => d.what === "grapes").map((d) => d.u_turned))), pictures: w.draws.length, ok, far, first, jump, still };
}
out(r);""")
        for scene, far, jump in (("wide", 45, 3), ("phone", 30, 1.8)):
            with self.subTest(scene=scene):
                p = r[scene]
                self.assertTrue(p["ok"])
                self.assertGreater(p["far"], far / 9, "it can be seen to move")
                self.assertLess(p["far"], far)
                self.assertLess(p["first"], jump * 1.3, "px from one picture to the next while the first wind wakes it (4 s)")
                self.assertLess(p["jump"], jump, "…and later")
                self.assertEqual(p["still"], 0)
                self.assertGreater(p["skins"], .98, "a grape behind others has a skin of its own as soon as it moves: or theirs shows on it")

    def test_the_pointer_carries_the_light_and_pushes(self):
        r = js(self, r"""
const hangs = (w, name) => { const b = w.data.parts[name], v = VIEW.wide.place; return [b[4] + b[6] / 2 + v[0], b[5] + b[7] * .6 + v[1]]; };
const w = await start(); w.pass(4000);
const turned = () => { w.say({ do: "state", ask: 0 }); return Math.abs(w.told[w.told.length - 1].state.turn); };
const [x, y] = hangs(w, "main"), before = w.last();
// a stroke across the main bunch, 240 px in a quarter of a second
const stroke = (i) => w.say({ do: "move", x: x - 120 + i * 16, y, dt: 1 / 60 });
let swing = 0; const look = () => { swing = Math.max(swing, turned()); };
w.pass(250, stroke); w.pass(300, look); const at = w.last(), lamp = at.find((d) => d.u_lamp).u_lamp;
w.pass(1200, look);
const grapes = w.draws.slice(-90).map((p) => largest([p.find((d) => d.what === "grapes")]));
w.say({ do: "leave" }); w.pass(4000);
const after = w.last().find((d) => d.u_lamp).u_lamp;
out({ target: [x + 120 - VIEW.wide.place[0], y], lamp, turned: swing, grapes: Math.max(...grapes), calmLamp: before.find((d) => d.u_lamp).u_lamp, after, ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertLess(abs(r["lamp"][0] - r["target"][0]) + abs(r["lamp"][1] - r["target"][1]), 20, "the light is where the pointer is")
        self.assertGreater(r["turned"], .09, "the bunch turns under the stroke (radians)")
        self.assertGreater(r["grapes"], 8)
        self.assertGreater(r["lamp"][2], r["calmLamp"][2] * 1.1, "brighter than the firefly's light")
        self.assertLess(r["after"][0], 600 + 260, "…which comes back to the grapes when the pointer has gone")

    def test_a_click_sends_a_gust_through_all_of_it(self):
        r = js(self, r"""
const w = await start(); w.pass(3000);
const rest = await start(); rest.pass(3000);
const from = w.draws.length;
w.say({ do: "gust", x: 900, y: 250, power: 1 }); w.pass(1600); rest.pass(1600);
// how much further every part has gone than in the same breeze without the click
const more = {}, moving = (p) => p.filter((d) => d.moves);
w.draws.slice(from).forEach((p, n) => { const same = moving(rest.draws[from + Math.min(n, rest.draws.length - from - 1)]);
  moving(p).forEach((d, i) => { more[d.what + i] = Math.max(more[d.what + i] || 0, largest([d]) - largest([same[i]])); }); });
out({ more, ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["more"]), 9)
        self.assertEqual(sorted(name for name, px in r["more"].items() if px < 2), ["part0"], r["more"])        # all but the sky

    def test_a_bunch_never_hits_a_stop(self):
        # it stood still in mid-swing for up to a second after a double click, as if the picture hung: now it is held back softly
        r = js(self, r"""
const r = {};
for (const scene of ["wide", "phone"]) for (const [name, clicks] of [["wind", []], ["click", [0]], ["double", [0, 180]], ["three", [0, 180, 360]]]) {
  const w = await start({ scene }), v = VIEW[scene], s = []; w.pass(name === "wind" ? 0 : 3000);
  const main = w.data.parts.main, x = main[4] * v.place[2] + v.place[0] - 40, y = 80; let due = clicks.slice(), at = w.now();
  w.pass(5000, () => { while (due.length && w.now() - at >= due[0]) { due.shift(); w.say({ do: "gust", x, y, power: 1 }); }
    w.say({ do: "state", ask: 0 }); const q = w.told.pop().state; s.push([q.swing, q.turn]); });
  let same = 0, most = 0; s.forEach((q, i) => { if (i && (q[0] === s[i - 1][0] || q[1] === s[i - 1][1]) && w.now() > 0) most = Math.max(most, ++same); else same = 0; });
  r[scene + " " + name] = { most, swing: Math.max(...s.map((q) => Math.abs(q[0]))), turn: Math.max(...s.map((q) => Math.abs(q[1]))) };
}
out(r);""")
        for case, p in r.items():
            with self.subTest(case=case):
                self.assertLessEqual(p["most"], 3, "pictures in a row in which it stood still")
                self.assertLess(p["swing"], .14)
                self.assertLess(p["turn"], .2)
        self.assertGreater(r["wide double"]["swing"], .05)

    def test_a_tap_lets_fireflies_up(self):
        r = js(self, r"""
const near = (w, v, n) => w.draws[w.draws.length - 1].filter((d) => d.spots).flatMap((d) => d.spots).filter((s) => s[3] === 1 && s[7] > .4
  && Math.hypot(s[0] * v.place[2] + v.place[0] - n[0], s[1] * v.place[2] + v.place[1] - n[1]) < 60).length;
const r = {}, v = VIEW.phone, at = [200, 70 + 10];
for (const finger of [true, false]) {
  const w = await start({ scene: "phone", view: { ...v, words: [[0, -99, 390, 60], [16, 300, 370, 490]] } }); w.pass(4000);
  const before = near(w, v, [200, 200]), up = () => { w.say({ do: "state", ask: 0 }); return w.told.pop().state.sparks; }; w.say({ do: "gust", x: 200, y: 200, power: finger ? .7 : 1, finger }); w.pass(120);
  r[finger ? "finger" : "mouse"] = [before, near(w, v, [200, 200])]; r.up = [...(r.up || []), up()]; w.pass(1300); r.up.push(up());
}
// 14 px beside a word, as on a phone's Home page: they fly where there is room, and can be seen for most of a second
const w = await start({ scene: "phone", view: { ...v, words: [[0, -99, 390, 60], [16, 100, 300, 400]] } }); w.pass(4000);
w.say({ do: "gust", x: 314, y: 200, power: .7, finger: true }); w.pass(650); r.beside = near(w, v, [330, 200]);
out(r);""")
        self.assertGreaterEqual(r["finger"][1], r["finger"][0] + 5)
        self.assertLess(r["mouse"][1], 5)
        self.assertGreaterEqual(r["beside"], 5)
        self.assertEqual(r["up"], [7, 0, 0, 0], "fireflies on their own way under a finger, a second later, and with a mouse")

    def test_scrolling_rocks_it(self):
        r = js(self, r"""
const w = await start(); w.pass(3000); const rest = await start(); rest.pass(3000);
w.pass(300, () => w.say({ do: "rock", by: 40 })); rest.pass(300);
out({ rocked: largest(w.last()), rest: largest(rest.last()), ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertGreater(r["rocked"], r["rest"] + 2)

    def test_the_phones_grapes_leave_the_words_alone(self):
        # the words stand right beside the bunch there: 12 px from its outline (main.css .gv-hero-copy::before: its
        # shape-outside, in px of the picture on a 390 px wide phone). Neither the wind nor a tap nor a hard scroll
        # swings it that far
        r = js(self, r"""
const edge = (y) => y < 257 ? 363 : y < 296 ? 363 + (y - 257) / 39 * 21 : y < 332 ? 384 + (y - 296) / 36 * 26 : 999, r = {};      // how far to the right a line may go, in px of the picture (390 px wide phone)
const over = (w, from) => Math.max(...w.draws.slice(from).map((p) => Math.max(...p.filter((e) => e.what === "grapes" && e.times === w.data.grapes.length).flatMap((e) => w.data.grapes.map((g, i) => edge(g[1] + e.moves[i * 2 + 1]) - (g[0] - g[3] + e.moves[i * 2]))))));
for (const seed of [11, 12, 13]) { const w = await start({ scene: "phone", seed }); w.pass(40000); r["wind " + seed] = over(w, 0); }
for (const [name, act] of [["tap", (w) => w.say({ do: "gust", x: 330, y: 160, power: .7, finger: true })], ["scroll", (w) => w.pass(400, () => w.say({ do: "rock", by: 40 }))]]) {
  const w = await start({ scene: "phone" }); w.pass(3000); const from = w.draws.length; act(w); w.pass(6000); r[name] = over(w, from); }
out(r);""")
        for name, px in r.items():
            with self.subTest(case=name):
                self.assertTrue(-30 < px < 0, px)

    def test_nothing_a_reader_does_breaks_it(self):
        r = js(self, r"""
const r = [];
for (const scene of ["wide", "phone"]) {
  const w = await start({ scene }); let n = 7; const chance = () => (n = (n * 16807) % 2147483647) / 2147483647;
  w.pass(20000, (i) => {
    w.say({ do: "move", x: chance() * 4000 - 1000, y: chance() * 2000 - 500, dt: [0, 1e-9, .001, .016, .1, 5, -1][i % 7] });
    if (i % 3 === 0) w.say({ do: "gust", x: chance() * 1500, y: chance() * 500, power: 1 });
    if (i % 5 === 0) w.say({ do: "rock", by: (chance() - .5) * 1e6 });
    if (i % 50 === 0) w.say({ do: "leave" });
    if (i % 90 === 0) w.say({ do: "fit", view: { ...VIEW[scene], size: [300 + chance() * 2000, 200 + chance() * 900] } });
  });
  r.push({ ok: w.draws.every(sound), far: Math.max(...w.draws.map(largest)), gone: w.told.filter((m) => m.gone) });
}
out(r);""")
        for scene, limit in zip(r, (125, 60)):
            self.assertTrue(scene["ok"])
            self.assertEqual(scene["gone"], [])
            self.assertLess(scene["far"], limit)


LEAF = r"""
const SEED = 11;
const V = VIEW.wide, W = { ...V, words: [[0, -99, 1440, 60], [50, 100, 640, 330]], cards: [[1000, 100, 1390, 440]] };
// the falling leaves of a picture, in px of the hero: the corners of both halves, and how much of it is seen
const leaves = (p, v) => { const d = p.filter((e) => e.what === "leaf"), all = [];
  for (let i = 0; i < d.length; i += 2) { const c = [...d[i].corners, ...d[i + 1].corners].map((q) => [q[0] * v.place[2] + v.place[0], q[1] * v.place[2] + v.place[1]]);
    all.push({ seen: d[i].seen, x: c.reduce((n, q) => n + q[0], 0) / 8, y: c.reduce((n, q) => n + q[1], 0) / 8, corners: c }); } return all; };
const state = (w) => { w.say({ do: "state", ask: 0 }); return w.told.pop().state; };
"""


class Leaf(unittest.TestCase):
    def test_now_and_then_one_comes_loose_and_sails_down(self):
        r = js(self, LEAF + r"""
const w = await start({ view: W }), seen = []; w.pass(120000, () => {}); w.draws.forEach((p, i) => { const l = leaves(p, W); if (l.length) seen.push([i, l]); });
const starts = seen.filter(([i], n) => !n || i > seen[n - 1][0] + 1).map(([i]) => i), per = w.draws.length / 120, first = seen.filter(([i]) => i < starts[1]).map(([, l]) => l[0]);
const over = seen.flatMap(([, l]) => l).filter((l) => l.seen > .05).flatMap((l) => l.corners).filter((q) => W.words.some((b) => q[0] > b[0] && q[0] < b[2] && q[1] > b[1] && q[1] < b[3])).length;
let jump = 0; first.forEach((l, i) => { if (i) jump = Math.max(jump, Math.hypot(l.x - first[i - 1].x, l.y - first[i - 1].y)); });
const hid = seen.flatMap(([, l]) => l).filter((l) => l.x > 1000 && l.x < 1390 && l.y > 100).length / seen.length;
out({ first: starts[0] / per, times: starts.length, most: Math.max(...seen.map(([, l]) => l.length)), from: first[0], to: first[first.length - 1], lasts: first.length / per, over, jump, hid, ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertTrue(4 < r["first"] < 9, r)
        self.assertTrue(4 <= r["times"] <= 8, "one every 16 to 30 seconds")
        self.assertEqual(r["most"], 1)
        self.assertLess(r["from"]["seen"], .1, "it does not pop up")
        self.assertGreater(r["to"]["y"] - r["from"]["y"], 250)
        self.assertTrue(3 < r["lasts"] < 9, r["lasts"])
        self.assertEqual(r["over"], 0, "corners of a leaf in the box of a word")
        self.assertLess(r["jump"], 8)
        self.assertLess(r["hid"], .1, "it keeps to the open sky beside the card")

    def test_it_swings_and_goes_along_with_the_wind_and_the_hand(self):
        r = js(self, LEAF + r"""
const view = { ...V, size: [1900, 480], words: [[0, -99, 1900, 60], [50, 100, 640, 330]] };
// one leaf comes loose (a gust without power); each(w, i) may do something to it. Where it was, 4 s long
const way = async (each) => { const w = await start({ view }), at = []; w.pass(2000); w.say({ do: "gust", x: 1560, y: 90, power: 0 });
  w.pass(4000, (i) => { const l = leaves(w.last(), view)[0]; if (l) { at.push(l.x); if (each) each(w, i, l); } }); return at; };
const shape = [], alone = await way((w, i, l) => shape.push([0, 4].map((n) => Math.hypot(l.corners[n + 1][0] - l.corners[n][0], l.corners[n + 1][1] - l.corners[n][1])))), blown = await way((w, i) => { if (i === 60) w.say({ do: "gust", x: 1360, y: 150, power: 1 }); });
const pushed = await way((w, i, l) => { if (i >= 60 && i < 75) w.say({ do: "move", x: l.x - 60 + (i - 60) * 8, y: l.y, dt: 1 / 60 }); });
const turns = alone.map((x, i) => Math.sign(x - alone[i - 1])).filter((s) => s).filter((s, i, a) => i && s !== a[i - 1]).length, most = (a) => Math.max(...a.map((x, i) => x - alone[i]).filter(Number.isFinite));
const whole = shape.map(([a, b]) => a + b);
out({ turns, wide: Math.max(...alone) - Math.min(...alone), blown: most(blown), pushed: most(pushed), narrow: Math.min(...whole) / Math.max(...whole), fold: Math.max(...shape.map(([a, b]) => Math.abs(a - b) / (a + b))) });""")
        self.assertTrue(2 <= r["turns"] <= 4, r)
        self.assertGreater(r["wide"], 30, "px from side to side")
        self.assertGreater(r["blown"], 40, "px that a click takes it along")
        self.assertGreater(r["pushed"], 25, "px that a stroke pushes it")
        self.assertLess(r["narrow"], .8, "it turns: one sees it from the side as well")
        self.assertGreater(r["fold"], .1, "its halves are folded: one looks narrower than the other")

    def test_a_click_takes_one_along_but_never_more_than_three(self):
        r = js(self, LEAF + r"""
const w = await start({ view: W }); w.pass(2000); const r = [state(w).falling];
w.say({ do: "gust", x: 900, y: 250, power: 1 }); w.pass(200); r.push(state(w).falling);
let most = 0; for (let i = 0; i < 80; i++) { w.say({ do: "gust", x: 900, y: 250, power: .1 }); w.pass(100); most = Math.max(most, state(w).falling); } r.push(most);
// a double click: the second leaf follows when the first is on its way, or the two fall as one lump
const d = await start({ view: W }), apart = []; d.pass(2000); d.say({ do: "gust", x: 900, y: 250, power: 1 }); d.pass(200); d.say({ do: "gust", x: 900, y: 250, power: 1 }); d.pass(1000);
const soon = state(d).falling; d.pass(1400); const later = state(d).falling; d.pass(3500);      // (by itself none comes loose before 5 s)
d.draws.map((p) => leaves(p, W)).filter((l) => l.length > 1).forEach((l) => apart.push(Math.hypot(l[0].x - l[1].x, l[0].y - l[1].y)));
w.say({ do: "rest" }); w.pass(4500); const last = leaves(w.last(), W).map((l) => l.seen);
const s = await start({ view: W }); s.pass(4000); s.say({ do: "rest" }); s.pass(5200); r.push(state(s).falling);      // (the first comes loose after 5 to 8 s)
const p = await start({ scene: "phone" }); p.pass(2000); p.say({ do: "gust", x: 300, y: 180, power: .7, finger: true }); p.pass(200);
out({ r, last, double: [soon, later, Math.min(...apart)], tap: state(p).falling });""")
        self.assertEqual(r["r"], [0, 1, 3, 0])
        self.assertEqual(r["double"][:2], [1, 2])
        self.assertGreater(r["double"][2], 40, "px between the two leaves of a double click")
        self.assertTrue(all(seen < .001 for seen in r["last"]), "at rest none hangs in the air")
        self.assertEqual(r["tap"], 1, "a finger's tap does as well")

    def test_on_a_phone_it_sinks_on_behind_the_words(self):
        # (the owner: "the leaves do not fall on phone screen")
        r = js(self, LEAF + r"""
const v = VIEW.phone, w = await start({ scene: "phone" }), all = []; w.pass(120000);
const per = w.draws.length / 120, seen = w.draws.map((p) => leaves(p, v)), at = (l) => Math.min(...v.words.map((b) => Math.hypot(Math.max(b[0] - l.x, 0, l.x - b[2]), Math.max(b[1] - l.y, 0, l.y - b[3]))));
const starts = seen.flatMap((l, i) => (i && l.length > seen[i - 1].length ? [i] : [])), flat = seen.flat(), fresh = starts.map((i) => seen[i][seen[i].length - 1]);
// how bright it is behind words: once it has had half a second to grow faint
const behind = []; let since = 0; seen.forEach((l) => { since = l.length === 1 && at(l[0]) === 0 ? since + 1 : 0; if (since > per / 2) behind.push(l[0].seen); });
let jump = 0; seen.forEach((l, i) => { if (i && l.length === 1 && seen[i - 1].length === 1 && l[0].y > seen[i - 1][0].y - 1) jump = Math.max(jump, Math.abs(l[0].seen - seen[i - 1][0].seen)); });
out({ first: starts[0] / per, times: starts.length, from: Math.min(...fresh.map((l) => l.x)), y: [Math.min(...flat.map((l) => l.y)), Math.max(...flat.map((l) => l.y))], x: [Math.min(...flat.map((l) => l.x)), Math.max(...flat.map((l) => l.x))],
  size: Math.max(...flat.map((l) => Math.max(...l.corners.map((q) => q[0])) - Math.min(...l.corners.map((q) => q[0])))),
  bright: Math.max(...flat.map((l) => l.seen)), behind: [behind.length, Math.min(...behind), Math.max(...behind)], jump, start: Math.max(...fresh.map((l) => l.seen)), ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertTrue(2 < r["first"] < 5, "the first one soon, while the reader looks at the top of the page")
        self.assertTrue(8 <= r["times"] <= 15, "one every 8 to 15 seconds")
        self.assertGreater(r["from"], 235, "from the leaves over the grapes")
        self.assertGreater(r["y"][0], 80, "none behind the menu")
        self.assertGreater(r["y"][1], 555, "down to the foot of the hero")
        self.assertTrue(-10 < r["x"][0] and r["x"][1] < 400, r["x"])
        self.assertTrue(25 < r["size"] < 75, f"large enough to be seen, and no larger than the vine's own leaves: {r['size']} px")
        self.assertGreater(r["bright"], .95)
        self.assertGreater(r["behind"][0], 200)
        self.assertTrue(.25 < r["behind"][1] and r["behind"][2] < .34, f"behind words it is faint, and still there: {r['behind']}")
        self.assertLess(r["jump"], .1)
        self.assertLess(r["start"], .1, "it does not pop up")

    def test_under_a_menu_that_is_higher(self):
        # the app on a phone whose clock and camera take the top of the screen; or a notice under the menu ("You are offline")
        r = js(self, LIGHTS + LEAF + r"""
const old = VIEW.phone, by = 59, down = (b) => [b[0], b[1] + by, b[2], b[3] + by];
const v = { ...old, size: [390, 560 + by], place: [old.place[0], old.place[1] + by, 1], words: [[0, -99, 390, 60 + by], ...old.words.slice(1).map(down)], floor: old.floor + by, menu: 64 + by };
const w = await start({ scene: "phone", view: v }); w.pass(60000);
const seen = w.draws.map((p) => leaves(p, v)), fresh = seen.filter((l, i) => i && l.length > seen[i - 1].length).map((l) => l[l.length - 1].y);
const all = w.draws.slice(100).flatMap((p) => lights(w, v, p, 1)).filter((l) => l.power > .05);
out({ leaves: [fresh.length, Math.min(...fresh)], flies: [all.length, Math.min(...all.map((l) => l.y))], string: Math.min(...string(w, v, w.last()).filter((l) => l.power > .3).map((l) => l.y)) });""")
        self.assertGreater(r["leaves"][0], 3)
        self.assertGreater(r["leaves"][1], 64 + 59 + 15, "a leaf comes loose under the menu, not behind it")
        self.assertGreater(r["flies"][0], 200)
        self.assertGreater(r["flies"][1], 60 + 59)
        self.assertGreater(r["string"], 64 + 59)

    def test_no_room_no_leaf(self):
        # words all over; and a window of 1024 px, where a card hides the vine but for a strip at the window's edge: a leaf was
        # out of the window there after half a second
        r = js(self, LEAF + r"""
const views = { words: { ...V, words: [[0, -99, 1440, 60], [50, 80, 1400, 420]] },
  card: { ...V, size: [1024, 480], place: [320, 0, 1], words: [[0, -99, 1024, 60], [36, 100, 560, 330]], cards: [[590, 100, 988, 440]] } }, r = {};
for (const [name, view] of Object.entries(views)) {
  const w = await start({ view }); w.pass(40000); w.say({ do: "gust", x: 900, y: 250, power: 1 }); w.pass(3000);
  r[name] = w.draws.filter((d) => leaves(d, view).some((l) => l.seen > .02)).length;
}
out(r);""")
        self.assertEqual(r, {"words": 0, "card": 0})

    def test_it_is_out_before_it_touches_a_word_and_stays_out(self):
        # a line of words right across its way, and a word at two of the places where one comes loose
        r = js(self, LEAF + r"""
const view = { ...V, size: [1900, 480], words: [[0, -99, 1900, 60], [50, 100, 640, 330], [960, 110, 1050, 150], [660, 300, 1880, 330]] };
const w = await start({ view }); w.pass(2000);
for (let n = 0; n < 9; n++) { w.say({ do: "gust", x: [1000, 1160, 1360, 1560, 1760][n % 5], y: 90, power: [.2, 1][n % 2] }); w.pass(6000); }
// words on both sides of its way: it fades a little there, and does not grow brighter again behind them
const side = { ...view, words: [...view.words.slice(0, 2), [1430, 230, 1490, 262], [1628, 230, 1690, 262]] }, beside = [];
for (const add of [0, 1, 2, 3, 4, 5]) {      // (where it swings is chance: some of the six pass right between them)
  const q = await start({ view: side, seed: SEED + add }); q.pass(2000); q.say({ do: "gust", x: 1560, y: 90, power: 0 }); q.pass(6000);
  const way = q.draws.map((p) => leaves(p, side)[0]).filter(Boolean), next = way.findIndex((l, i) => i && l.y < way[i - 1].y - 20), light = way.slice(45, next < 0 ? way.length : next).map((l) => l.seen);
  beside.push([Math.min(...light), light.filter((s, i) => i && s > light[i - 1] + .002).length]);
}
const at = (l) => Math.min(...view.words.map((b) => Math.hypot(Math.max(b[0] - l.x, 0, l.x - b[2]), Math.max(b[1] - l.y, 0, l.y - b[3]))));
const all = w.draws.map((p) => leaves(p, view)), over = all.flat().filter((l) => l.seen > .45)
  .flatMap((l) => l.corners.map((q) => [l.x + (q[0] - l.x) * .7, l.y + (q[1] - l.y) * .7])).filter((q) => view.words.some((b) => q[0] > b[0] && q[0] < b[2] && q[1] > b[1] && q[1] < b[3])).length;      // (its picture's own corners are empty)
const fresh = all.flatMap((l, i) => (i && l.length > all[i - 1].length ? [l[l.length - 1]] : []));
out({ n: fresh.length, start: Math.min(...fresh.map(at)), over, below: all.flat().filter((l) => l.y > 330 && l.seen > .02).length, brightest: Math.max(...all.flat().map((l) => l.seen)), beside });""")
        self.assertGreaterEqual(r["n"], 9)
        self.assertGreater(r["start"], 45, "px from the nearest word where one comes loose")
        self.assertEqual((r["over"], r["below"]), (0, 0), "tips over a word; pictures of a leaf that has come through the words")
        self.assertGreater(r["brightest"], .95)
        self.assertTrue(any(.05 < least < .9 for least, _ in r["beside"]), r["beside"])
        self.assertEqual({rises for _, rises in r["beside"]}, {0})

    def test_it_comes_loose_on_the_widest_screens_too(self):
        # (from 3500 px on the vine is larger and hangs higher: every place was too near to the menu)
        r = js(self, LEAF + r"""
const view = { size: [3840, 644], place: [1462.65, -111.5, 1.2696], words: [[0, -99, 3840, 60], [1032, 105, 1985, 330]], cards: [[2328, 100, 2808, 576]], floor: 604, ratio: .8 };
const w = await start({ view }); w.pass(2000); w.say({ do: "gust", x: 2290, y: 200, power: 1 }); w.pass(1000);
out(leaves(w.last(), view));""")
        self.assertEqual(len(r), 1)
        self.assertGreater(r[0]["seen"], .9)

    def test_it_stays_inside_the_window(self):
        r = js(self, LEAF + r"""
const v = { ...V, size: [1100, 480], place: [329, 0, 1] }, w = await start({ view: v }); w.pass(2000);
for (let n = 0; n < 8; n++) { w.say({ do: "gust", x: 1035, y: 80, power: 0.2 }); w.pass(9000); }
const x = w.draws.flatMap((p) => leaves(p, v)).filter((l) => l.seen > .1 && l.y < 480).map((l) => l.x);
out({ n: x.length, from: Math.min(...x), to: Math.max(...x), ok: w.draws.every(sound) });""")
        self.assertTrue(r["ok"])
        self.assertGreater(r["n"], 2000)
        self.assertTrue(700 < r["from"] and r["to"] < 1085, f"px from the left in a window of 1100: {r}")

    def test_at_the_grapes_it_hangs_in_front_of_them(self):
        # behind the grapes that are drawn a second time only yellow splinters of it were to be seen; elsewhere it slips out
        # from under the leaves
        r = js(self, LEAF + r"""
const r = {};
for (const [name, x] of [["bunch", 1000], ["leaves", 1560]]) {
  const w = await start({ view: { ...V, size: [1900, 480] } }); w.pass(2000); w.say({ do: "gust", x, y: 90, power: 1 }); w.pass(1200);
  const what = w.last().map((d) => (d.what === "part" ? "part" : d.what)), last = (kind) => what.lastIndexOf(kind);
  r[name] = { grapesAfter: last("grapes") > what.indexOf("leaf"), leavesAfter: what.slice(what.indexOf("leaf")).filter((d) => d === "part").length, n: what.filter((d) => d === "leaf").length };
}
out(r);""")
        self.assertEqual(r["bunch"], {"grapesAfter": False, "leavesAfter": 2, "n": 2}, "only the two bunches further right are drawn after it")
        self.assertEqual(r["leaves"], {"grapesAfter": True, "leavesAfter": 3, "n": 2}, "the leaves in front are drawn after it")


# kinds of lights (hero-vine.js, the shader "glow"): 0 = far out of focus (garden lamps, the string), 1 = small and sharp, 2 = shine in the air
LIGHTS = r"""
const px = (v, s) => ({ x: s[0] * v.place[2] + v.place[0], y: s[1] * v.place[2] + v.place[1], r: s[2] * v.place[2], kind: s[3], power: s[7] });
const lights = (w, v, p, kind) => p.filter((d) => d.spots).flatMap((d) => d.spots).map((s) => px(v, s)).filter((l) => l.kind === kind);
const string = (w, v, p) => lights(w, v, p, 0).slice((w.data.lamps || []).length);
const gap = (v, l) => Math.min(...v.words.map((b) => Math.hypot(Math.max(b[0] - l.x, 0, l.x - b[2]), Math.max(b[1] - l.y, 0, l.y - b[3]))));
"""


class Lights(unittest.TestCase):
    def test_the_string_keeps_clear_of_words_and_panel(self):
        r = js(self, LIGHTS + r"""
const r = {}, words = (x, y, q, b) => [[0, -99, 4000, 60], [x, y, q, b]];
const views = {
  "wide": ["wide", VIEW.wide], "wide, words end lower": ["wide", { ...VIEW.wide, size: [1440, 644], floor: 604, words: words(50, 100, 700, 420) }],
  "wide, 2560": ["wide", { ...VIEW.wide, size: [2560, 480], place: [954, 0, 1], words: words(368, 100, 1100, 330) }],
  "wide, words down to the panel": ["wide", { ...VIEW.wide, words: words(50, 100, 700, 436) }],
  "wide, a panel reaches far up": ["wide", { ...VIEW.wide, floor: 405, words: words(50, 100, 700, 330) }],
  "wide, room for two lights": ["wide", { ...VIEW.wide, words: [...words(50, 100, 330, 436), [330, 395, 560, 436]] }],
  // the Watch page at 1920 px, with its row of numbers: 39 px high is the strip below their names
  "wide, room for some": ["wide", { size: [1920, 480], place: [595.236, 0, 1], words: [...words(67, 106, 858, 331), [67, 384, 187, 401], [67, 348, 117, 382], [219, 384, 384, 401], [416, 384, 534, 401]], floor: 440, ratio: 1 }],
  "phone": ["phone", VIEW.phone], "phone, 820": ["phone", { size: [820, 448], place: [75, -131, 1.4615], words: words(29, 86, 560, 330), floor: 408, ratio: 2 }],
  "phone, a label in the way": ["phone", { ...VIEW.phone, words: [...words(16, 100, 370, 490), [96, 76, 159, 95]] }],
  "phone, no room": ["phone", { ...VIEW.phone, words: words(16, 66, 370, 530) }],
  "phone, 1920": ["phone", { size: [1920, 480], place: [1175, -131, 1.4615], words: words(48, 100, 1650, 300), floor: 440, ratio: 1 }]
};
for (const [name, [scene, v]] of Object.entries(views)) {
  const w = await start({ scene, view: v }); w.pass(12000);
  const lit = string(w, v, w.last()).filter((l) => l.x > 0 && l.x < v.size[0]);
  const wire = w.last().filter((d) => d.what === "wire").flatMap((d) => d.points).map((q) => [q[0] * v.place[2] + v.place[0], q[1] * v.place[2] + v.place[1], q[3]]).filter((q) => q[2] > .3 && q[0] > 0);
  // how far the wire goes on from the last light that is lit, in gaps between two lights
  const bare = Math.max(0, ...wire.map((q) => Math.min(...lit.map((l) => Math.abs(l.x - q[0]))))) / v.place[2] / w.set.string.gap;
  r[name] = { bare, wire: wire.length, wireNear: Math.min(...wire.map((q) => gap(v, { x: q[0], y: q[1] }))), wireLow: Math.max(...wire.map((q) => q[1] - v.floor)),
    // how far below its wire every light hangs, in its own radii
    hangs: Math.max(...lit.map((l) => { const q = wire.filter((q) => Math.abs(q[0] - l.x) < 9 && q[1] < l.y + 2).map((q) => l.y - q[1]); return q.length ? Math.min(...q) / l.r : 0; })), n: lit.length, of: Array.from({ length: w.set.string.count }, (_, i) => w.set.string.from - w.set.string.gap * i).filter((x) => x * v.place[2] + v.place[0] > 0 && x * v.place[2] + v.place[0] < v.size[0]).length, left: Math.min(...lit.map((l) => l.x)), near: Math.min(...w.draws.slice(-300).flatMap((p) => string(w, v, p).filter((l) => l.power > .1).map((l) => gap(v, l) - l.r))),
    low: Math.max(...lit.map((l) => l.y + l.r - v.floor)), top: lit.filter((l) => l.y < v.words[1][1]).length };
}
out(r);""")
        for name, least in (("wide", 6), ("wide, words end lower", 6), ("wide, 2560", 12), ("phone", 12), ("phone, 820", 20), ("phone, 1920", 40)):
            with self.subTest(view=name):
                p = r[name]
                self.assertGreaterEqual(p["n"], least)
                self.assertLess(p["left"], 100, "it goes on to the left edge")
                self.assertGreater(p["near"], -1, "px between a light and a word")
                self.assertLess(p["low"], 0, "none behind the panel")
                self.assertGreater(p["wire"], 20)
                self.assertGreater(p["wireNear"], 2, "the wire keeps clear of the words as well")
                self.assertLess(p["wireLow"], 0)
                self.assertLess(p["hangs"], 4, "the lights hang from it")
        for name, p in r.items():                                            # it looked like a scratch beside the words
            with self.subTest(view=name):
                self.assertLess(p["bare"], 1.5, "no wire without lights")
                self.assertTrue(p["n"] >= 3 or p["n"] == p["wire"] == 0, p)
                self.assertTrue(p["n"] == 0 or p["n"] >= p["of"] * .8 - 1, "whole, or not at all: in pieces it looks broken")
        self.assertEqual(r["wide, room for some"]["n"], 0)
        self.assertGreaterEqual(r["phone"]["top"], 5)
        self.assertEqual(r["phone, a label in the way"]["top"], 0, "four of six lights under the menu: none, then")
        for name in ("wide, words down to the panel", "wide, a panel reaches far up", "phone, no room"):
            with self.subTest(view=name):
                self.assertTrue(r[name]["n"] == 0 or (r[name]["near"] > -1 and r[name]["low"] < 0), r[name])
                self.assertTrue(r[name]["wire"] == 0 or (r[name]["wireNear"] > 2 and r[name]["wireLow"] < 0), r[name])

    def test_the_string_comes_on_one_by_one_and_stays(self):
        r = js(self, LIGHTS + r"""
const w = await start(), v = VIEW.wide, on = () => string(w, v, w.last()).filter((l) => l.x > -50 && l.power > .3).length, seen = [];
for (const ms of [450, 450, 450, 5000]) { w.pass(ms); seen.push(on()); }
w.say({ do: "leave" }); w.say({ do: "rest" }); w.pass(9000);
out({ seen, rest: on(), sharp: lights(w, v, w.last(), 1).filter((l) => l.power > .05).length, waiting: w.waiting() });""")
        a, b, c, d = r["seen"]
        self.assertTrue(a == 0 < b < c < d, r["seen"])
        self.assertEqual((r["rest"], r["sharp"], r["waiting"]), (d, 0, False), "at rest the string stays on, the fireflies are gone")

    def test_on_the_next_page_they_come_on_sooner_and_the_wind_is_softer(self):
        r = js(self, LIGHTS + r"""
const r = [];
for (const again of [false, true]) { const w = await start({ again }); let far = 0; w.pass(1100); const on = string(w, VIEW.wide, w.last()).filter((l) => l.power > .3).length;
  w.pass(2000); w.draws.forEach((p) => { far = Math.max(far, largest(p)); }); r.push({ on, far }); }
out(r);""")
        first, later = r
        self.assertGreaterEqual(later["on"], first["on"] + 3)
        self.assertLess(later["far"], first["far"] * .93)

    def test_no_firefly_shines_over_a_word(self):
        r = js(self, LIGHTS + r"""
const r = {};
for (const scene of ["wide", "phone"]) {
  const w = await start({ scene }), v = VIEW[scene], b = v.words[1]; w.pass(30000);
  w.pass(15000, (i) => w.say({ do: "move", x: b[0] + (b[2] - b[0]) * (.5 + .5 * Math.sin(i / 70)), y: b[1] + (b[3] - b[1]) * (.5 + .5 * Math.sin(i / 47)), dt: 1 / 60 }));
  const seen = w.draws.slice(100).map((p) => lights(w, v, p, 1).filter((l) => l.power > .05));
  r[scene] = { over: seen.flat().filter((l) => gap(v, l) < 4).length, mean: seen.reduce((n, l) => n + l.length, 0) / seen.length, jump: 0 };
}
out(r);""")
        for scene, least in (("wide", 25), ("phone", 14)):                 # (of 34 and the 15 in the leaves; of 22: most of a phone's hero is words)
            with self.subTest(scene=scene):
                self.assertEqual(r[scene]["over"], 0)
                self.assertGreater(r[scene]["mean"], least, "…and those behind the words come out where there is room")


class Rests(unittest.TestCase):
    def test_out_of_sight_nothing_is_drawn(self):
        r = js(self, r"""
const w = await start(); w.pass(6000); const n = w.draws.length, was = w.last();
w.say({ do: "run", on: false }); w.pass(5000); const hidden = w.draws.length - n, asks = w.waiting();
w.say({ do: "state", ask: 0 }); const running = w.told[w.told.length - 1].state.running, time = w.told[w.told.length - 1].state.time;
w.say({ do: "run", on: true }); w.pass(100); w.say({ do: "state", ask: 1 });
const a = moves(w.draws[n + 0] || w.last()).flat(), b = moves(was).flat();
out({ hidden, asks, running, again: w.draws.length - n, slept: w.told[w.told.length - 1].state.time - time, jump: Math.max(...a.map(([x, y], i) => Math.hypot(x - b[i][0], y - b[i][1]))) });""")
        self.assertEqual((r["hidden"], r["asks"], r["running"]), (0, False, False))
        self.assertGreater(r["again"], 1)
        self.assertLess(r["slept"], .2, "it goes on where it stopped")
        self.assertLess(r["jump"], 3)

    def test_told_to_rest_it_calms_down_and_stops(self):
        r = js(self, r"""
const w = await start(); w.pass(9000); w.say({ do: "leave" }); w.say({ do: "rest" }); w.pass(4900); const late = w.waiting(); w.pass(300);
const n = w.draws.length, waiting = w.waiting(), far = largest(w.last()); w.pass(3000); const more = w.draws.length - n;
w.say({ do: "run", on: true }); w.pass(6000);
out({ late, waiting, more, far, awake: w.draws.length - n, moves: largest(w.last()) });""")
        self.assertEqual((r["late"], r["waiting"], r["more"]), (True, False, 0))
        self.assertLess(r["far"], 4)
        self.assertGreater(r["awake"], 100)
        self.assertGreater(r["moves"], .5)

    def test_how_many_pictures_a_second(self):
        r = js(self, r"""
const r = {};
for (const hz of [60, 90, 120, 144, 240]) {
  const w = await start({ hz }); w.pass(4000); const a = w.draws.length; w.pass(2000); const calm = (w.draws.length - a) / 2, b = w.draws.length;
  w.pass(2000, () => w.say({ do: "move", x: 800, y: 200, dt: 1 / hz })); r[hz] = [calm, (w.draws.length - b) / 2];
}
out(r);""")
        for hz, (calm, played) in r.items():
            with self.subTest(hz=hz):
                self.assertTrue(28 <= calm <= 47, calm)
                self.assertTrue(44 <= played <= 73, played)


class GivesUp(unittest.TestCase):
    def test_too_slow(self):
        r = js(self, r"""
const slow = async (o) => { const w = await start(o); w.pass(40000, null, 60); return { told: w.told.filter((m) => !m.live), n: w.draws.length, waiting: w.waiting(), size: [w.canvas.width, w.canvas.height] }; };
const crawl = await start(); crawl.pass(40000, null, 1100);                                    // less than a picture a second
const jam = await start(); jam.pass(3000); jam.pass(900, null, 300); jam.pass(8000);           // one hiccup is not a slow device
out({ slow: await slow({}), known: await slow({ quality: .5 }), always: await slow({ always: true }), crawl: crawl.told.filter((m) => !m.live), jam: jam.told.filter((m) => !m.live) });""")
        self.assertEqual(r["slow"]["told"], [{"quality": .75}, {"quality": .5}, {"gone": "too slow"}])
        self.assertEqual(r["crawl"], r["slow"]["told"], "the slowest device of all gives up too")
        self.assertEqual((r["slow"]["waiting"], r["slow"]["size"]), (False, [720, 240]))
        self.assertLess(r["slow"]["n"], 400)
        self.assertEqual(r["known"]["told"], [{"gone": "too slow"}])            # what the tab has learnt is not learnt twice
        self.assertEqual((r["always"]["told"], r["always"]["waiting"]), ([], True))
        self.assertEqual(r["jam"], [])

    def test_a_graphics_card_that_is_only_the_processor(self):
        r = js(self, r"""
const r = {};
for (const name of ["Google SwiftShader", "WebKit llvmpipe (LLVM 17.0.6, 256 bits)", "WebKit ANGLE (Microsoft, Microsoft Basic Render Driver)", "WebKit Apple GPU", "ANGLE (AMD, AMD Radeon)"]) {
  const w = await start({ name }); r[name] = w.told.some((m) => m.live);
}
r.always = (await start({ name: "Google SwiftShader", always: true })).told.some((m) => m.live);
out(r);""")
        self.assertEqual(list(r.values()), [False, False, False, True, True, True], r)

    def test_told_to_end_it_lets_the_graphics_card_go(self):
        # (when it runs on the page itself: a worker takes all of it along)
        r = js(self, r"""
const w = await start(); w.pass(500); const n = w.draws.length, gl = w.canvas.gl;
w.say({ do: "end" }); w.say({ do: "run", on: true }); w.say({ do: "move", x: 5, y: 5, dt: .01 }); w.pass(500); w.say({ do: "end" });
const s = await start(); s.pass(40000, null, 60);
out({ more: w.draws.length - n, waiting: w.waiting(), freed: gl.freed, told: w.told.filter((m) => m.gone).length, slow: s.canvas.gl.freed });""")
        self.assertEqual(r, {"more": 0, "waiting": False, "freed": 1, "told": 0, "slow": 1})

    def test_a_file_or_the_graphics_card_is_missing(self):
        r = js(self, r"""
const r = {};
for (const [name, o] of Object.entries({ all: {}, avif: { broken: ["live-wide.avif"] }, opens: { broken: ["open live-wide.avif"] }, both: { broken: ["live-wide.avif", "live-wide.webp"] },
  json: { broken: ["live-wide.json"] }, card: { noCard: true } })) {
  const w = await start(o); w.pass(500); r[name] = { asked: w.asked, live: w.told.some((m) => m.live), gone: w.told.filter((m) => m.gone).map((m) => m.gone), draws: w.draws.length };
}
const w = await start(); w.pass(500); const n = w.draws.length; let kept = false;
w.listeners.webglcontextlost({ preventDefault() { kept = true; } }); w.pass(500);
r.lost = { gone: w.told.filter((m) => m.gone).map((m) => m.gone), kept, more: w.draws.length - n };
w.say({ do: "move", x: 5, y: 5, dt: .01 }); w.say({ do: "run", on: true }); w.say({ do: "fit", view: VIEW.wide }); w.pass(500);      // the page has not heard yet
r.late = w.draws.length - n;
out(r);""")
        v = "?v=" + re.search(r'var ART = "(\w+)";', SCRIPT.read_text(encoding="utf-8")).group(1)
        self.assertEqual(r["all"]["asked"], ["live-wide.avif" + v, "live-wide.json" + v])
        for case in ("avif", "opens"):
            self.assertEqual(r[case]["asked"], ["live-wide.avif" + v, "live-wide.json" + v, "live-wide.webp" + v])
            self.assertEqual((r[case]["live"], r[case]["gone"]), (True, []))
        for case in ("both", "json", "card"):
            with self.subTest(case=case):
                self.assertFalse(r[case]["live"])
                self.assertEqual((len(r[case]["gone"]), r[case]["draws"]), (1, 0))
        self.assertEqual(r["lost"], {"gone": ["the graphics card is busy elsewhere"], "kept": True, "more": 0})
        self.assertEqual(r["late"], 0)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = SCRIPT.read_text(encoding="utf-8")
        cls.page = cls.script[cls.script.index("- the page\n"):]

    def test_after_the_page_and_never_unasked(self):
        self.assertIn('if (document.readyState === "complete") later(); else window.addEventListener("load", later);', self.page)
        wanted = self.page[self.page.index("function wanted()"):self.page.index("/* how large the hero is")]
        for word in ('learnt === "still"', "LESS.matches", "FORCED.matches", '"data-motion") === "reduce"', '"data-contrast") === "high"',
                     'getPropertyValue("--scene")'):      # (Data saver: main.css then names no scene)
            self.assertIn(word, wanted)

    def test_it_holds_nothing_up(self):
        self.assertNotIn("preventDefault", self.page)
        self.assertEqual(len(re.findall(r'addEventListener\("(?:pointer\w+|scroll|keydown)"', self.page)),
                         len(re.findall(r'addEventListener\("(?:pointermove|pointerdown|scroll|keydown|pointerleave)"', self.page)))
        self.assertIn("var quiet = { passive: true };", self.page)
        self.assertIn('canvas.setAttribute("aria-hidden", "true");', self.page)

    def test_every_page_with_a_hero_brings_it_and_only_those(self):
        base = (ROOT / "src" / "_includes" / "layouts" / "base.njk").read_text(encoding="utf-8")
        self.assertIn('{% if "data-gv-hero" in (content or "") %}<script src="/assets/js/hero-vine.js?v={{ build.version }}" defer></script>{% endif %}', base)
        self.assertEqual(base.count("hero-vine.js?v="), 1)


if __name__ == "__main__":
    unittest.main()
