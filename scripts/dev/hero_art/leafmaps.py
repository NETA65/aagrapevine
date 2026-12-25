"""leafmaps.py — draws the four grape-leaf maps from scratch: outline, veins, relief.

build.py runs it (24 seconds) and keeps the result: work/leaf0.npy ... leaf3.npy  (1024 x 1024 x 4, float32)

Channels: 0 = shape (alpha), 1 = main and side veins, 2 = fine vein net, 3 = height.
The leaf points DOWN; its stalk joins at (JOINT_X, JOINT_Y); its middle lobe is LOBE long (composition.py).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from composition import JOINT_X, JOINT_Y, LEAF_SIZE as SIZE, LOBE

WORK = Path(__file__).parent / "work"
VEIN_SS = 2                                    # veins are drawn at twice the size, then reduced
NOTCH = [0.03, 0.09, 0.14, 0.06]               # how deep the cuts between the lobes are, one per leaf map
ANGLES = 8192                                  # the outline is a radius for each of these directions


def blur(array, radius):
    image = Image.fromarray(np.clip(array * 255, 0, 255).astype(np.uint8))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), float) / 255


def smooth_ring(values, sigma):
    """Gaussian blur along a closed ring of values."""
    kernel = np.exp(-0.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2)
    ring = np.concatenate([values[-3 * sigma:], values, values[:3 * sigma]])
    return np.convolve(ring, kernel / kernel.sum(), "same")[3 * sigma:-3 * sigma]


def make_lobes(jitter):
    """Five to seven lobes: direction (0 = the tip), length, half width."""
    lobes = [(jitter(.03), 1.0, .37 + jitter(.02))]
    for side in (-1, 1):
        lobes += [(side * (0.86 + jitter(.04)), .86 + jitter(.035), .315 + jitter(.02)),
                  (side * (1.78 + jitter(.05)), .64 + jitter(.03), .27 + jitter(.02)),
                  (side * (2.42 + jitter(.05)), .47 + jitter(.03), .21 + jitter(.015))]
    return lobes


def outline(lobes, notch, rng):
    """Radius of the leaf edge for every direction: union of the lobes, a filled middle, then the teeth."""
    theta = np.linspace(-math.pi, math.pi, ANGLES, endpoint=False)
    rays = np.linspace(0, 1.25, 900)[:, None]
    x, y = rays * np.sin(theta)[None], rays * np.cos(theta)[None]
    edge = np.zeros(ANGLES)
    for angle, length, width in lobes:
        along = x * math.sin(angle) + y * math.cos(angle)
        across = x * math.cos(angle) - y * math.sin(angle)
        t = np.clip(along / length, 0, 1)
        profile = np.where(t < .5, .42 + .58 * np.sin(np.clip(t / .5, 0, 1) * math.pi / 2),
                           np.clip((1 - t) / .5, 0, 1) ** .72)
        inside = (np.abs(across) < width * (1 - notch * 2.2) * profile) & (along > -.02) & (along < length)
        last = np.where(inside.any(0), rays[:, 0][len(rays) - 1 - np.argmax(inside[::-1], 0)], 0)
        edge = np.maximum(edge, last)
    middle = np.interp(np.abs(theta), [0, 1.3, 2.2, 2.75, 2.95, math.pi],
                       [.60 - notch * 1.6, .56 - notch * 1.6, .46 - notch, .36, .20, .07])
    stalk_cut = np.interp(np.abs(theta), [2.62, 2.85, 3.02, math.pi], [1, .82, .38, .10])
    edge = smooth_ring(np.maximum(edge, middle) * stalk_cut, 26)

    # teeth: evenly spaced along the edge, large and small ones, leaning towards the tips of the lobes
    step = np.hypot(np.diff(edge, append=edge[:1]), edge * (2 * math.pi / ANGLES))
    run = np.cumsum(step)
    run /= run[-1]
    count = 46
    widths = np.clip(rng.normal(1, .3, count), .5, 1.7)
    widths[::3] *= 1.35
    starts = np.concatenate([[0], np.cumsum(widths)])
    starts /= starts[-1]
    k = np.clip(np.searchsorted(starts, run, "right") - 1, 0, count - 1)
    phase = (run - starts[k]) / (starts[k + 1] - starts[k])
    lean = .5 + .16 * np.sign(np.sin(theta * 3.6))
    tooth = np.clip(np.where(phase < lean, phase / lean, (1 - phase) / (1 - lean)), 0, 1) ** .85
    height = .062 * widths[k] * np.interp(np.abs(theta), [0, 2.4, 2.9, math.pi], [1, .9, .3, 0])
    return theta, smooth_ring(edge + height * (tooth - .35), 5)


def draw_veins(lobes, theta, edge, rng, jitter):
    """Main veins, side veins and the third order, as two images (thick and thin)."""
    side_px = SIZE * VEIN_SS
    thick, thin = Image.new("L", (side_px, side_px)), Image.new("L", (side_px, side_px))
    pens = {"thick": ImageDraw.Draw(thick), "thin": ImageDraw.Draw(thin)}

    def to_px(p):
        return (p[0] * LOBE + JOINT_X) * side_px, (p[1] * LOBE + JOINT_Y) * side_px

    def radius(angle):
        return float(np.interp(angle, theta, edge, period=2 * math.pi))

    def is_inside(p):
        return math.hypot(*p) < radius(math.atan2(p[0], p[1])) * .985

    def stroke(pen, points, start, end, value):
        for j in range(len(points) - 1):
            w = (start + (end - start) * j / max(1, len(points) - 2)) * VEIN_SS
            (x0, y0), (x1, y1) = to_px(points[j]), to_px(points[j + 1])
            pens[pen].line([x0, y0, x1, y1], fill=value, width=max(1, round(w)))
            pens[pen].ellipse([x1 - w / 2, y1 - w / 2, x1 + w / 2, y1 + w / 2], fill=value)

    steps, mains = 26, []
    for angle, length, _ in lobes:
        bend, reach = jitter(.10), radius(angle) * .985
        turns = [(j / steps, angle + bend * (j / steps) * (1 - j / steps) * 1.6) for j in range(steps + 1)]
        points = np.array([(math.sin(a) * reach * t, math.cos(a) * reach * t) for t, a in turns])
        mains.append(points)
        stroke("thick", points, 8.5 * length ** 1.3, 2.0, 255)

    def nearest(i, p):
        return np.min(np.hypot(*(mains[i] - p).T))

    for index, (_, length, _) in enumerate(lobes):
        angle, count = lobes[index][0], 8 if length > .8 else 6 if length > .55 else 4
        for side in (-1, 1):
            for q in range(count):
                t = (.16 + .78 * (q + (.35 if side > 0 else 0)) / count) + jitter(.012)
                p = mains[index][min(int(t * steps), steps - 1)]
                heading, points = angle + side * (.86 + jitter(.06)), [tuple(p)]
                for step in range(60):
                    heading -= side * .012
                    p = p + .016 * np.array([math.sin(heading), math.cos(heading)])
                    if not is_inside(p):
                        break
                    other = min(nearest(i, p) for i in range(len(mains)) if i != index)
                    if other < .035 or (step > 4 and other < nearest(index, p) * .8):
                        break
                    points.append(tuple(p))
                if len(points) <= 3:
                    continue
                stroke("thick", points, 3.6 * (1 - .4 * t), 1.2, 210)
                for z in range(3, len(points) - 2, 4):
                    for side2 in (-1, 1):
                        heading2 = heading + side2 * 1.05 + jitter(.12)
                        p2, fine = np.array(points[z]), [points[z]]
                        for _ in range(9 + int(rng.integers(0, 6))):
                            heading2 -= side2 * .03
                            p2 = p2 + .012 * np.array([math.sin(heading2), math.cos(heading2)])
                            if not is_inside(p2):
                                break
                            fine.append(tuple(p2))
                        if len(fine) > 2:
                            stroke("thin", fine, 1.5, 1.0, 200)
    return [np.asarray(im.resize((SIZE, SIZE), Image.LANCZOS), float) / 255 for im in (thick, thin)]


def cell_net(rng, count=5200, reach=34):
    """The finest net between the veins: the borders of random cells (difference of the two nearest points)."""
    points = rng.random((count, 2)) * SIZE
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    first = np.full((SIZE, SIZE), 1e9, np.float32)
    second = first.copy()
    for px, py in points:
        box = (slice(max(0, int(py - reach)), min(SIZE, int(py + reach))),
               slice(max(0, int(px - reach)), min(SIZE, int(px + reach))))
        distance = np.hypot(xx[box] - px, yy[box] - py)
        second[box] = np.where(distance < first[box], first[box], np.minimum(second[box], distance))
        first[box] = np.minimum(first[box], distance)
    return np.clip(1 - (second - first) / 2.2, 0, 1)


def make_leaf(index):
    rng = np.random.default_rng(100 + index)

    def jitter(sigma):
        return rng.normal(0, sigma)

    lobes = make_lobes(jitter)
    theta, edge = outline(lobes, NOTCH[index], rng)
    grid = (np.arange(SIZE) + .5) / SIZE
    u, v = np.meshgrid(grid, grid)
    x, y = (u - JOINT_X) / LOBE, (v - JOINT_Y) / LOBE
    border = np.interp(np.arctan2(x, y), theta, edge, period=2 * math.pi)
    alpha = np.clip((border - np.hypot(x, y)) * LOBE * SIZE / 1.6 + .5, 0, 1)

    veins, small = draw_veins(lobes, theta, edge, rng, jitter)
    net = np.clip(np.maximum(small * .9, cell_net(rng) * .5), 0, 1)
    quilt = 1 - np.clip(blur(np.maximum(veins, small * .5), 12) * 2.6, 0, 1)
    height = .55 * quilt - .30 * np.clip(blur(veins, 9) * 2.2, 0, 1) - .10 * blur(net, 1.2) - .25 * blur(veins, 1.5)
    np.save(WORK / f"leaf{index}.npy", np.stack([alpha, blur(veins, .7), blur(net, .6), height], -1).astype(np.float32))
