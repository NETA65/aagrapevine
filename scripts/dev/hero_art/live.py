"""live.py — packs the moving parts of the vine for the live hero (src/assets/js/hero-vine.js).

build.py runs it. work/<scene>-<part>.npy (the renders of vine.py, one per part)  ->  live-<scene>.avif, .webp: one sheet
with every part on it, and live-<scene>.json: where each part is on the sheet and in the picture, and every grape's place.
The colours are those of the still picture (compose.py), so that the live one can take its place unseen.
"""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

from compose import AMBER, EVENING, NETA_BLUE, NIGHT, WORK, Picture, grade, linear, ramp, srgb
from composition import LOOSE, PHONE, WIDE, WIDE_BULBS, Canvas

GAP = 6                                                    # px between the parts on the sheet
# part: left, top, right, bottom in the picture (px), render px per picture px. Order = from the back to the front.
PARTS = {
    "wide": {"second": (746, 28, 930, 306, 1.5), "back": (370, 0, 1880, 246, 1.5), "main": (474, 50, 708, 430, 2),
             "third": (1396, 0, 1708, 440, 1), "fourth": (1660, 0, 1880, 400, 1), "front": (440, 0, 1880, 230, 1.5)},
    "phone": {"back": (300, 0, 520, 224, 2.5), "main": (360, 80, 520, 336, 2.5), "front": (300, 0, 520, 224, 2.5)},
}
# the leaf that comes loose now and then: a scene of its own, on the sheet of both
LEAF = {"wide": "loose", "phone": "loose"}
# what vine.py renders for them: "a-b" = part a, less what part b hides of it. Part "front" needs both of its pictures;
# the fourth bunch hangs in front of those leaves but for its top, which one of them covers.
RENDERS = {"wide": ("second", "back", "main", "third", "fourth-front", "front", "front-main"),
           "phone": ("back", "main", "front", "front-main")}
CANVAS = {"wide": WIDE, "phone": PHONE}
SKY = .25                                                  # the sky is all blur: a small picture is enough
STRENGTH = {"wide": 1.12, "phone": 1.12}                   # as in compose.py
MENU = {"wide": (.60, 16, 104), "phone": (.62, 60, 146)}
QUALITY = {"wide": (62, 74), "phone": (60, 74)}


def bleed(rgb, alpha):
    """Colour under the see-through part: that of the plant nearby, so that no dark seam shows and the file stays small."""
    if min(alpha.shape) < 2:
        return rgb
    height, width = [n + n % 2 for n in alpha.shape]
    full = np.zeros((height, width, 4), np.float32)
    full[:alpha.shape[0], :alpha.shape[1]] = np.dstack([rgb * alpha[..., None], alpha])
    half = full.reshape(height // 2, 2, width // 2, 2, 4).sum((1, 3))
    weight = half[..., 3]
    coarse = bleed(half[..., :3] / np.maximum(weight, 1e-6)[..., None], np.minimum(weight, 1))
    wide = coarse.repeat(2, 0).repeat(2, 1)[:alpha.shape[0], :alpha.shape[1]]
    share = np.clip(alpha / .02, 0, 1)[..., None]
    return rgb * share + wide * (1 - share)


def part(scene, name, owner=None, again=()):
    left, top, right, bottom, scale = PARTS[scene][name]
    file = next(f for f in RENDERS[scene] if f.partition("-")[0] == name)
    raw = np.clip(np.load(WORK / f"{scene}-{file}.npy").astype(np.float32), 0, None)
    if name == "front":                                    # where a leaf goes through a grape, only its visible side stays
        y, x = np.mgrid[0:raw.shape[0], 0:raw.shape[1]]
        cut = np.clip(np.load(WORK / f"{scene}-front-main.npy").astype(np.float32), 0, None)
        tip = raw + raw[..., 3:] * [.010, .024, .008, 0]   # among the grapes it is pitch-dark: a little green, for when they move
        behind = np.isin(owner(left + (x + .5) / scale, top + (y + .5) / scale), again) & (raw[..., 3] - cut[..., 3] > .02)
        raw = np.where(behind[..., None], tip, cut).astype(np.float32)
    alpha = np.clip(raw[..., 3], 0, 1)
    light = raw[..., :3] * STRENGTH[scene] / np.maximum(alpha, 1e-4)[..., None]
    low, start, end = MENU[scene]
    y = top + (np.arange(raw.shape[0]) + .5) / scale
    colour = np.clip(srgb(grade(light, 1.18, 1.05) * (low + (1 - low) * ramp(start, end, y))[:, None, None]), 0, 1)
    return np.dstack([bleed(colour, alpha), alpha]), (left, top, right - left, bottom - top)


def loose():
    """The leaf that falls, upright, its middle vein in the middle: hero-vine.js folds and turns it."""
    raw = np.clip(np.load(WORK / "loose-leaf.npy").astype(np.float32), 0, None)
    alpha = np.clip(raw[..., 3], 0, 1)
    light = raw[..., :3] * [1.62, 1.12, .8] / np.maximum(alpha, 1e-4)[..., None]                       # autumn has come to it
    return np.dstack([bleed(np.clip(srgb(grade(light, 1.18, 1.05)), 0, 1), alpha), alpha]), (0, 0, LOOSE.width, LOOSE.height)


def sky(scene):
    """The evening and the far rows behind the vine, without the garden lights: those are live."""
    full = CANVAS[scene]
    p = Picture(Canvas(full.width, full.height, SKY))
    blue = linear(NETA_BLUE) - linear(NIGHT)
    reach = 1200 if scene == "wide" else 640
    p.light += linear(NIGHT) + (linear(EVENING) - linear(NIGHT)) * ramp(60, reach, p.x + .5 * p.y - 40)[..., None]
    if scene == "wide":
        p.light += blue * (.80 * p.glow(960, 330, 620, 190) + .42 * p.glow(1640, 300, 460, 230))
        p.light += AMBER * (.010 * p.glow(980, 424, 620, 50) + .008 * p.glow(1640, 380, 420, 70))
        there = (.15 + .85 * ramp(180, 880, p.x))[..., None] * .92
        fade = ramp(10, 400, p.x + (p.y - 300) * .18) * (1 - ramp(640, 720, p.y))
    else:
        p.light += blue * .72 * p.glow(440, 320, 270, 160) + AMBER * .010 * p.glow(470, 378, 200, 44)
        there = (.2 + .8 * ramp(60, 330, p.x))[..., None] * .92
        fade = ramp(0, 200, p.x + (p.y - 360) * .10) * (1 - ramp(530, 680, p.y))
    light, coverage = p.load(f"{scene}-far")
    p.cover((light * [.08, .15, .40] + coverage * [.0018, .0110, .036]) * there, coverage * there)
    low, start, end = MENU[scene]
    menu = low + (1 - low) * ramp(start, end, p.y)
    return np.dstack([np.clip(srgb(grade(p.light, 1.18, 1.05) * menu[..., None]), 0, 1), fade]), (0, 0, full.width, full.height)


def models(grapes):
    """The grapes of a bunch, far ones first: x, y, depth, radius, and where on the picture to look for its skin (x, y,
    radius, brightness). For a grape in full view that is itself. One that hides behind others would show pieces of those
    when the bunch turns: it borrows the skin of the nearest grape in view, darker, as it hangs in their shade."""
    grapes = np.array(sorted(grapes, key=lambda g: -g[2]))
    x, y, z, r = grapes.T
    u, v = np.meshgrid(np.arange(x.min() - 30, x.max() + 30), np.arange(y.min() - 30, y.max() + 30))
    front, owner = np.full(u.shape, 1e9), np.full(u.shape, -1)
    for i in range(len(grapes)):                              # which grape is seen at every px
        inside = r[i] ** 2 - (u - x[i]) ** 2 - (v - y[i]) ** 2
        depth = np.where(inside > 0, z[i] - np.sqrt(np.maximum(inside, 0)), 1e9)
        owner[depth < front] = i
        front = np.minimum(front, depth)
    seen = np.array([(owner == i).sum() / (np.pi * r[i] ** 2) for i in range(len(grapes))])
    whole = np.flatnonzero(seen > .80)
    rows = []
    for i in range(len(grapes)):
        from_, shade = i, 1.0
        if seen[i] < .34:
            from_ = whole[np.argmin((x[whole] - x[i]) ** 2 + (y[whole] - y[i]) ** 2)]
            shade = np.interp((z[i] - z.mean()) / np.ptp(z), [-.5, -.15, .5], [1, .85, .5])
        rows.append([*(round(float(n), 1) for n in (x[i], y[i], z[i] - z.mean(), r[i], x[from_], y[from_], r[from_])), round(float(shade), 2)])
    print(f"  {len(grapes)} grapes, {len(whole)} in full view, {sum(row[7] < 1 for row in rows)} with a borrowed skin")
    return rows, lambda px, py: owner[np.clip(np.round(py - v[0, 0]).astype(int), 0, len(v) - 1),
                                      np.clip(np.round(px - u[0, 0]).astype(int), 0, len(u[0]) - 1)]


def over(scene, owner, grapes):
    """The grapes that hang in front of a leaf of the "front" part: they are drawn once more, after it, and so is every
    grape that hangs in front of one of those: it would be covered. (On the phone's a tip of the leaf is lost by it.)"""
    left, top, _, _, scale = PARTS[scene]["front"]
    whole, cut = [np.load(WORK / f"{scene}-{name}.npy")[..., 3].astype(np.float32) for name in ("front", "front-main")]
    y, x = np.nonzero(whole - cut > .5)
    hides = np.bincount(owner(left + x / scale, top + y / scale) + 1, minlength=999)      # px of the leaf behind each grape
    y, x = np.nonzero(cut > .5)
    hidden = np.bincount(owner(left + x / scale, top + y / scale) + 1, minlength=999)     # ... and in front of it
    again = {int(i) - 1 for i in np.flatnonzero((hides > 12 * scale ** 2) & (hides > hidden)) if i}
    for i in range(len(grapes)):                              # far ones first, so that one round finds them all
        if i in again:
            x, y, _, r = grapes[i][:4]
            again |= {j for j in range(i + 1, len(grapes)) if np.hypot(grapes[j][0] - x, grapes[j][1] - y) < r + grapes[j][3] - 1}
    return sorted(again)


# where the site names the files with their version: (files, source file, what stands before the version there, how often)
NAMED = [("live-*", "assets/js/hero-vine.js", r'var ART = "', 1),
         ("vine-phone.*", "assets/css/main.css", r"/vine-phone\.(?:avif|webp)\?v=", 3),
         ("vine-wide.*", "assets/css/main.css", r"/vine-wide\.(?:avif|webp)\?v=", 3),
         ("vine-phone.*", "_includes/layouts/base.njk", r"/vine-phone\.' \| url \}\}\", \"", 1),
         ("vine-wide.*", "_includes/layouts/base.njk", r"/vine-wide\.' \| url \}\}\", \"", 1)]


def version(folder, files):
    """What the files hold, in 8 characters. Their address on the site ends with it, so a browser that kept the old ones
    asks for the new ones."""
    all_of_them = hashlib.sha256()
    for file in sorted(Path(folder).glob(files)):
        all_of_them.update(file.name.encode() + file.read_bytes())
    return all_of_them.hexdigest()[:8]


def stamp(folder, source):
    for files, name, before, often in NAMED:
        path = Path(source) / name
        text, times = re.subn(f"({before})\\w+", rf"\g<1>{version(folder, files)}", path.read_text(encoding="utf-8"))
        if times != often:
            raise SystemExit(f"{path}: {files} is named {times} times, not {often}")
        path.write_text(text, encoding="utf-8", newline="\n")


def pack(sizes, width):
    """Rows of parts, tallest first: {name: (x, y)} and the height of the sheet."""
    x = y = row = 0
    places = {}
    for name, (w, h) in sorted(sizes.items(), key=lambda item: (-item[1][0] // 1000, -item[1][1])):
        if x and x + w > width:
            x, y, row = 0, y + row + GAP, 0
        places[name] = x, y
        x, row = x + w + GAP, max(row, h)
    return places, y + row


def save(scene, folder):
    grapes, owner = models(json.loads((WORK / f"{scene}-grapes.json").read_text())["main"])
    again = over(scene, owner, grapes)
    pieces = {"sky": sky(scene), **{name: part(scene, name, owner, again) for name in PARTS[scene]}}
    if scene in LEAF:
        pieces[LEAF[scene]] = loose()
    sizes = {name: (p.shape[1], p.shape[0]) for name, (p, _) in pieces.items()}
    width = max(w for w, _ in sizes.values())
    places, height = pack(sizes, width)
    sheet = np.zeros((height, width, 4), np.float32)
    for name, (pixels, _) in pieces.items():
        x, y = places[name]
        sheet[y:y + sizes[name][1], x:x + sizes[name][0]] = pixels
    image = Image.fromarray((np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
    image.save(WORK / f"live-{scene}.png")
    target = Path(folder) / f"live-{scene}.avif"
    avif, webp = QUALITY[scene]
    image.save(target, quality=avif, speed=3, subsampling="4:2:0")
    image.save(target.with_suffix(".webp"), quality=webp, method=6, alpha_quality=80)

    data = {"width": CANVAS[scene].width, "height": CANVAS[scene].height, "sheet": [width, height],
            "parts": {name: [*places[name], *sizes[name], *box] for name, (_, box) in pieces.items()},
            "grapes": grapes, "over": again}
    if scene == "wide":
        data["lamps"] = [list(bulb) for bulb in WIDE_BULBS]
    target.with_suffix(".json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("live", scene, image.size, len(data["over"]), "grapes in front of a leaf", *(f"{f.suffix[1:]} {f.stat().st_size / 1024:.1f} KB" for f in
                                       (target, target.with_suffix(".webp"), target.with_suffix(".json"))))
