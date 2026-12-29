"""Round 62 · the monthly posters as painted, in a real browser (tests/browser/__init__.py says how to run these):

  * Readable — in the masthead and the footer of every month's poster, in both languages, each line of words has 4.5:1
               (3:1 for large type) against what is really painted behind it: the sky, the scene, the ground.
  * Movement — the scene moves when the poster is ready and stands still 5 seconds later; with "reduce motion" (the
               device's, or the site's own setting) it never moves.
"""
from __future__ import annotations

import json
import re
import unittest
from io import BytesIO

from browser.test_site_in_browser import S, new_context, open_page, poster_months, setUpModule, tearDownModule  # noqa: F401

FITTED = "() => document.querySelector('[data-mp-poster][data-mp-fit]') !== null"
MOVING = """() => document.getAnimations().filter((a) => a.playState === "running" && a.effect.target.closest(".mp-poster")).length"""
LAST_MOMENT = """() => {
  const look = (e) => { const s = getComputedStyle(e), m = new DOMMatrix(s.transform); return [Number(s.opacity), m.a, m.b, m.e, m.f]; };
  const list = document.getAnimations().filter((a) => a.effect && a.effect.target.closest(".mp-poster")), jumps = [];
  for (const a of list) {
    const e = a.effect.target; a.pause(); a.currentTime = Number(a.effect.getComputedTiming().endTime) - 0.5;
    const last = look(e); a.cancel(); const still = look(e);
    if (last.some((v, i) => Math.abs(v - still[i]) > (i > 2 ? 1 : 0.02))) jumps.push(e.getAttribute("class") + " " + last.map((v) => v.toFixed(2)) + " / " + still.map((v) => v.toFixed(2)));
  }
  return { shapes: list.length, jumps };
}"""
# The poster at its real size at the window's top left; its words' boxes; then the words made invisible.
LINES = """() => {
  const p = document.querySelector("[data-mp-poster]"), box = document.createElement("div");
  box.style.cssText = "position:fixed;left:0;top:0;width:1080px;height:1350px;z-index:2147483647;overflow:hidden";
  p.style.position = "static"; p.style.transform = "none"; p.classList.add("mp-still"); box.append(p); document.body.append(box);
  const out = [];
  for (const block of p.querySelectorAll(".mp-head, .mp-foot")) {
    const walk = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const n = walk.currentNode, s = getComputedStyle(n.parentElement), range = document.createRange();
      if (!n.data.trim() || n.parentElement.closest("svg")) continue;
      range.selectNodeContents(n);
      for (const r of range.getClientRects()) if (r.width > 4) out.push({ words: n.data.trim(), color: s.color,
        large: parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700), x: r.x, y: r.y, w: r.width, h: r.height });
    }
  }
  const hide = document.createElement("style");
  hide.textContent = "[data-mp-poster] :is(.mp-head, .mp-foot) * { color: transparent !important }";
  document.head.append(hide);
  return out;
}"""


def light(color) -> float:
    r, g, b = (v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class Readable(unittest.TestCase):
    def check(self, prefix: str) -> None:
        from PIL import Image
        months = poster_months()
        self.assertGreaterEqual(len(months), 12)
        ctx = new_context(1200, 1400)
        problems = []
        try:
            for month in months:
                page = open_page(ctx, f"{prefix}monthly/{month}/")
                page.wait_for_function(FITTED, timeout=30_000)
                lines = page.evaluate(LINES)
                self.assertGreater(len(lines), 5, month)
                shot = Image.open(BytesIO(page.screenshot(clip={"x": 0, "y": 0, "width": 1080, "height": 1350}, animations="disabled"))).convert("RGB")
                for t in lines:
                    area = shot.crop((int(t["x"]), int(t["y"] + t["h"] * .15), int(t["x"] + t["w"]) + 1, int(t["y"] + t["h"] * .9) + 1))
                    small = area.resize((max(8, area.width // 3), max(4, area.height // 3)), Image.NEAREST)
                    ink = light([float(v) for v in re.findall(r"[\d.]+", t["color"])[:3]])
                    seen = [color for n, color in small.getcolors(1 << 20) for _ in range(n)]
                    ratios = sorted((max(ink, b) + .05) / (min(ink, b) + .05) for b in map(light, seen))
                    worst = ratios[len(ratios) // 50]                     # (a snowflake's dot does not count, a tree does)
                    if worst < (3 if t["large"] else 4.5):
                        problems.append(f"{prefix}{month}: “{t['words']}” {worst:.2f} : 1")
                page.close()
        finally:
            ctx.close()
        self.assertEqual(problems, [], "\n".join(problems))

    def test_english(self):
        self.check("")

    def test_spanish(self):
        self.check("es/")


class Movement(unittest.TestCase):
    def moving(self, prefs: dict | None = None, **options) -> tuple[int, int]:
        month = next(m for m in poster_months() if m.endswith("-01"))            # January's snow
        ctx = S["browser"].new_context(viewport={"width": 1200, "height": 1000}, service_workers="block", **options)
        try:
            if prefs:
                ctx.add_init_script("try { localStorage.setItem('gvlv-prefs', %s) } catch (e) {}" % json.dumps(json.dumps(prefs)))
            page = open_page(ctx, f"monthly/{month}/")
            page.wait_for_function(FITTED, timeout=30_000)
            page.wait_for_timeout(120)
            first = page.evaluate(MOVING)
            page.wait_for_timeout(5000)
            return first, page.evaluate(MOVING)
        finally:
            ctx.close()

    def test_a_moment_and_no_longer(self):
        first, later = self.moving(reduced_motion="no-preference")
        self.assertGreater(first, 3)
        self.assertEqual(later, 0)

    def test_every_shape_ends_where_it_is_drawn(self):
        """The last moment of each movement looks as the poster does without it: nothing jumps when it stops."""
        ctx = S["browser"].new_context(viewport={"width": 1200, "height": 1000}, service_workers="block", reduced_motion="no-preference")
        try:
            jumps, seen = [], 0
            for month in poster_months():
                page = open_page(ctx, f"monthly/{month}/")
                page.wait_for_function(FITTED, timeout=30_000)
                got = page.evaluate(LAST_MOMENT)
                seen += got["shapes"]
                jumps += [f"{month}: {j}" for j in got["jumps"]]
                page.close()
            self.assertGreater(seen, 60)
            self.assertEqual(jumps, [])
        finally:
            ctx.close()

    def test_never_with_reduced_motion(self):
        self.assertEqual(self.moving(reduced_motion="reduce"), (0, 0))
        self.assertEqual(self.moving(prefs={"motion": "reduce"}, reduced_motion="no-preference"), (0, 0))


if __name__ == "__main__":
    unittest.main()
