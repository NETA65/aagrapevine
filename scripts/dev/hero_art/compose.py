"""compose.py — finishes the pictures: dusk sky, far vineyard, garden lights, the vine, colours, files.

build.py runs it. work/<name>.npy + work/<name>-far.npy (the renders)  ->  vine-<name>.avif + vine-<name>.webp

Light is added up in linear values; only the last steps work on sRGB. The pictures are transparent at the left and
at the bottom, where they melt into the evening sky that the CSS draws.
"""
from pathlib import Path

import numpy as np
from PIL import Image

from composition import PHONE, WIDE, WIDE_BULBS

WORK = Path(__file__).resolve().parent / "work"
NIGHT, EVENING, NETA_BLUE = "#081429", "#0a2c52", "#0b62a0"
AMBER = np.array([1.0, .52, .12])
# A film-grain table for the AVIF encoder: very fine, brightness only, weaker in bright parts. The browser's decoder
# draws this grain itself, so it costs no bytes, and the dark sky shows no steps ("banding").
GRAIN = """filmgrn1
E 0 9223372036854775807 1 7391 1
\tp 0 6 0 8 0 1 128 192 256 128 192 256
\tsY 3 0 6 110 5 255 1
\tsCb 0
\tsCr 0
\tcY
\tcCb 0
\tcCr 0
"""


def linear(hex_colour):
    c = np.array([int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-7, None) ** (1 / 2.4) - .055)


def ramp(low, high, value):
    """0 at low, 1 at high, smooth in between"""
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


class Picture:
    """A canvas in CSS px, drawn at canvas.scale. x and y are the CSS-px position of every pixel."""

    def __init__(self, canvas):
        self.size = round(canvas.width * canvas.scale), round(canvas.height * canvas.scale)
        across, down = [(np.arange(n) + .5) / canvas.scale for n in self.size]
        self.x, self.y = np.meshgrid(across, down)
        self.light = np.zeros((*self.x.shape, 3))

    def glow(self, x, y, width, height):
        return np.exp(-(((self.x - x) / width) ** 2 + ((self.y - y) / height) ** 2))[..., None]

    def load(self, name):
        """a render, fitted to this picture: (light, coverage)"""
        raw = np.load(WORK / f"{name}.npy").astype(np.float32)
        layers = [Image.fromarray(raw[..., k]).resize(self.size, Image.BICUBIC) for k in range(4)]
        fitted = np.clip(np.stack([np.asarray(layer) for layer in layers], -1), 0, None)
        return fitted[..., :3], np.clip(fitted[..., 3:], 0, 1)

    def cover(self, light, coverage):
        self.light = self.light * (1 - coverage) + light

    def bulb(self, x, y, radius, power):
        """A garden light far out of focus: a bright core that feathers out, and a halo in the evening air."""
        d = np.hypot(self.x - x, self.y - y) / radius
        core = np.exp(-(d / .55) ** 2)
        disc = 1 - ramp(.45, 1.35, d)
        halo = .055 * np.exp(-(d / 1.9) ** 2) + .007 * np.exp(-(d / 4.2) ** 2)
        colour = np.array([1.0, .52, .13]) + core[..., None] * np.array([0, .22, .26])
        self.light *= 1 - (disc * min(.85, .8 * power))[..., None]
        self.light += power * (disc * .24 + core * .74)[..., None] * colour + power * halo[..., None] * AMBER


def grade(light, exposure, colour):
    """Exposure, a little more colour, and a soft shoulder, so highlights never clip."""
    light = light * exposure
    grey = (light @ np.array([.2126, .7152, .0722]))[..., None]
    light = np.clip(grey + (light - grey) * colour, 0, None)
    return light * (1 + light / 5) / (1 + light)


def wide():
    p = Picture(WIDE)
    p.light += linear(NIGHT) + (linear(EVENING) - linear(NIGHT)) * ramp(60, 1200, p.x + .5 * p.y - 40)[..., None]
    blue = linear(NETA_BLUE) - linear(NIGHT)
    p.light += blue * (.80 * p.glow(960, 330, 620, 190) + .42 * p.glow(1640, 300, 460, 230))
    p.light += AMBER * (.010 * p.glow(980, 424, 620, 50) + .008 * p.glow(1640, 380, 420, 70))

    light, coverage = p.load("wide-far")
    there = (.15 + .85 * ramp(180, 880, p.x))[..., None] * .92
    p.cover((light * [.08, .15, .40] + coverage * [.0018, .0110, .036]) * there, coverage * there)
    for bulb in WIDE_BULBS:
        p.bulb(*bulb)
    light, coverage = p.load("wide")
    p.cover(light * 1.12, coverage)

    menu = .60 + .40 * ramp(16, 104, p.y)                     # calmer behind the menu
    fade = ramp(10, 400, p.x + (p.y - 300) * .18) * (1 - ramp(640, 720, p.y))
    return grade(p.light, 1.18, 1.05) * menu[..., None], fade


def phone():
    p = Picture(PHONE)
    p.light += linear(NIGHT) + (linear(EVENING) - linear(NIGHT)) * ramp(60, 640, p.x + .5 * p.y - 40)[..., None]
    p.light += (linear(NETA_BLUE) - linear(NIGHT)) * .72 * p.glow(440, 320, 270, 160)
    p.light += AMBER * .010 * p.glow(470, 378, 200, 44)

    light, coverage = p.load("phone-far")
    there = (.2 + .8 * ramp(60, 330, p.x))[..., None] * .92
    p.cover((light * [.08, .15, .40] + coverage * [.0018, .0110, .036]) * there, coverage * there)
    light, coverage = p.load("phone")
    p.cover(light * 1.12, coverage)

    menu = .62 + .38 * ramp(60, 146, p.y)
    fade = ramp(0, 200, p.x + (p.y - 360) * .10) * (1 - ramp(530, 680, p.y))
    return grade(p.light, 1.18, 1.05) * menu[..., None], fade


# file quality: AVIF, WebP
PICTURES = {"wide": (wide, 74, 76), "phone": (phone, 58, 76)}


def save(name, folder):
    draw, avif, webp = PICTURES[name]
    light, alpha = draw()
    noise = np.random.default_rng(1).normal(0, .9 / 255, alpha.shape)[..., None]          # hides steps in the dark sky
    pixels = np.dstack([np.clip(srgb(light) + noise, 0, 1), alpha])
    image = Image.fromarray((pixels * 255 + .5).astype(np.uint8), "RGBA")
    image.save(WORK / f"{name}.png")                                                       # to look at, loss-free
    target = Path(folder) / f"vine-{name}.avif"
    table = WORK / "grain.tbl"
    table.write_bytes(GRAIN.encode())
    image.save(target, quality=avif, speed=3, subsampling="4:2:0", advanced={"film-grain-table": str(table)})
    image.save(target.with_suffix(".webp"), quality=webp, method=6, alpha_quality=80)
    print(name, image.size, *(f"{f.suffix[1:]} {f.stat().st_size / 1024:.1f} KB" for f in
                              (target, target.with_suffix(".webp"))))
