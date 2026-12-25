"""scenes.py — the compositions: where every cane, leaf, bunch and light is. Change the picture here.

Positions are canvas px (composition.py), depths Blender units: 0 = the sharp plane, + = behind it, - = nearer.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

from composition import LOOSE, PHONE, WIDE, WIDE_BULBS

GOLD, HONEY, DUSK = (1.0, .62, .27), (1.0, .55, .16), (.50, .70, 1.0)


# ---------------------------------------------------------------- lights
def add_light(kind, position, power, colour, size):
    data = bpy.data.lights.new("light", kind)
    data.energy, data.color = power, colour
    if kind == "AREA":
        data.shape, data.size = "SQUARE", size
    else:
        data.shadow_soft_size = size
    light = bpy.data.objects.new("light", data)
    bpy.context.scene.collection.objects.link(light)
    light.location, light.visible_camera = position, False
    return light


def choose(light, skip=None, only=None):
    """skip = the parts of a bunch that this light does not shine on; only = the parts it shines on, nothing else."""
    if skip or only:
        group = bpy.data.collections.new("lit")
        for part in skip or only:
            group.objects.link(part)
        for member in group.collection_objects:
            member.light_linking.link_state = "EXCLUDE" if skip else "INCLUDE"
        light.light_linking.receiver_collection = group


def panel(position, target, size, power, colour, **which):
    """A soft square light that looks at target (Blender units: x right, y away, z up); which: see choose()."""
    light = add_light("AREA", position, power, colour, size)
    light.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    choose(light, **which)


def dusk_air(strength=.16):
    world = bpy.data.worlds.new("dusk")
    bpy.context.scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"].inputs
    background[0].default_value, background[1].default_value = (.10, .22, .55, 1), strength


def bulbs(vine, lights, power, **which):
    """The garden lights themselves are painted by compose.py; here they only shine on leaves and berries."""
    for bulb in lights:
        light = add_light("POINT", vine.at(bulb.x, bulb.y - 6, 3.8), power * bulb.power, (1.0, .56, .20), .25)
        choose(light, **which)


def in_front(leaf, cane):
    """Does this leaf hang in front of the cane? cane = its points (x, y, depth). The two sides move on their own."""
    x, _, depth = np.array(sorted(cane)).T
    return leaf[6] < np.interp(leaf[0], x, depth)


# ---------------------------------------------------------------- the wide picture
def wide(vine):
    dusk_air(.11)
    cane = [(2010, 70, -5.2), (1800, 24, -4.4), (1560, 8, -3.2), (1330, 18, -2.0), (1120, 30, -1.0), (930, 22, -.3),
            (770, 26, 0), (650, 46, .1), (566, 72, .2), (504, 80, .3)]
    vine.cane(cane, [.36, .30, .25, .21, .17, .13, .10, .05], 460, knots=(3.2, 5.6, 7.7, 9.6, 11.4, 13.0, 14.2))
    vine.cane([(506, 80, .3), (468, 70, .5), (430, 76, .7)], [.045, .032, .020], 40, 2, rough=.12, material="shoot",
              sides=12)
    vine.tendril([(431, 76, .7), (408, 80, .7), (388, 96, .65)], 1.45, 9, .017)

    #          x     y   height width depth berry
    vine.layer = "main"
    vine.bunch(562, 134, 286, 168, 0, 34, seed=11, lean=.02, ripe=.70, wing=1, stem=(576, 60, .1))
    # the second one ends above y = 300, so that no tip hangs out below the page's glass card
    vine.layer = "second"
    second = vine.bunch(806, 128, 160, 134, 2.6, 30, seed=23, lean=.06, ripe=.85, wing=1, tilt=-4, stem=(792, 34, .2))
    vine.layer = "third"
    vine.bunch(1470, 146, 262, 190, -5.0, 36, seed=31, lean=-.06, ripe=.65, wing=1, stem=(1456, 20, -2.4))
    vine.layer = "fourth"
    vine.bunch(1760, 160, 214, 170, -3.6, 35, seed=14, lean=.05, ripe=.65, wing=-1, stem=(1750, 24, -4.0))

    leaves = [  # x, y, size, roll, yaw, pitch, depth, tone
        (546, 76, 168, 86, 20, 4, .35, .04), (598, 66, 216, 5, 30, 30, -.85, 0),
        (660, 70, 286, -36, -28, 2, .30, .16), (500, 82, 122, 66, 16, 22, .90, .38),
        (452, 74, 84, 74, -22, 14, .75, .22), (574, 40, 220, 150, 20, 10, .90, .28),
        (700, 46, 215, 28, 44, 10, 1.2, .40), (690, 158, 150, -40, -28, 8, 1.0, .20),
        (797, 40, 290, -16, -26, 8, .50, .06), (882, 32, 236, 34, 28, 18, 1.0, .42),
        (852, 54, 206, -2, 10, 30, -.40, .02), (952, 44, 284, -14, 18, 0, .10, .10),
        (1024, 36, 244, 38, -28, 14, .80, .30), (1108, 38, 270, 8, 30, 26, -1.8, 0),
        (1180, 32, 300, -30, -20, 0, -.60, .08), (1268, 34, 270, 24, 28, 10, -.60, .36),
        (1344, 32, 300, 44, 12, -4, -2.4, .05), (1446, 28, 300, -30, -24, 6, -3.0, .06),
        (1532, 36, 300, 14, 24, 12, -2.6, .28), (1628, 36, 320, -20, 10, 8, -4.4, .04),
        (1736, 40, 320, 28, -20, 6, -4.0, .22), (1842, 44, 330, -10, 24, 0, -5.4, .05),
        (1940, 60, 330, 30, -14, 6, -5.0, .25)]
    for seed, leaf in enumerate(leaves):
        vine.layer = "front" if in_front(leaf, cane) else "back"
        vine.leaf(*leaf, seed=seed)

    # low golden light from behind, on both sides of the main bunch; blue evening sky from the front, upper left
    panel((5.2, 10, 5.6), (-2.4, 0, .3), 4.0, 6400, GOLD, skip=second)
    panel((-9.6, 4.6, 1.8), (-3.7, 0, -.2), 1.8, 2900, HONEY, skip=second)
    panel((-6.6, 3.0, -3.6), (-3.8, 0, -.3), 1.6, 420, HONEY, skip=second)
    panel((12, 8, 4.0), (5, -1, .5), 3.6, 3600, GOLD, skip=second)
    panel((18, 5, 4.0), (8.5, -4, .5), 3.6, 2600, GOLD, skip=second)
    panel((-12.6, -9, 11), (-2.8, 0, 0), 3.6, 2400, DUSK)
    # the second bunch sits back in the dusk: a weak rim on its right side only, and a little blue from the front
    panel((6.4, 7, 4.6), (-1.3, 2.6, 1.0), 2.4, 1100, GOLD, only=second)
    panel((-6, -12, 6), (-1.3, 2.6, 1.0), 4.0, 1000, DUSK, only=second)
    panel((2, -15, 13), (5, -2, 0), 6, 1700, DUSK)
    panel((6, -20, -1), (-1, 0, 0), 12, 120, (.55, .70, 1.0))
    bulbs(vine, WIDE_BULBS, 110, skip=second)


def far_leaf(vine, rng, x, y, size, depth, tone):
    """A leaf far behind the sharp plane, placed so that perspective brings it to (x, y) at this size."""
    grow = (60 + depth) / 60
    x, y = vine.width / 2 + (x - vine.width / 2) * grow, vine.height / 2 + (y - vine.height / 2) * grow
    vine.leaf(x, y, size * grow, rng.uniform(-70, 70), rng.uniform(-45, 45), rng.uniform(-20, 40), depth,
              float(np.clip(tone, 0, 1)), int(rng.integers(0, 9999)))


def wide_far(vine):
    """The rest of the vineyard, thrown out of focus: a canopy at the top, rows down the slope."""
    dusk_air()
    rng = np.random.default_rng(9)
    for _ in range(140):
        x = 1920 - 1420 * rng.random() ** 1.15
        far_leaf(vine, rng, x, rng.normal(-14, 46) - (1920 - x) * .02, rng.uniform(120, 210), rng.uniform(7, 24),
                 rng.normal(.08, .14))
    for _ in range(250):
        x = 1960 - 1900 * rng.random() ** 1.1
        top = 500 + (1900 - x) * .04 + 30 * math.sin(x * .013) + 18 * math.sin(x * .031 + 2)
        far_leaf(vine, rng, x, top + abs(rng.normal(0, 90)), rng.uniform(80, 150), rng.uniform(26, 44),
                 rng.normal(.06, .12))
    panel((10, 60, 7), (0, 20, -2), 6, 9000, (1.0, .58, .25))
    panel((-14, 50, 5), (-4, 20, -2), 5, 2000, (1, .7, .4))
    panel((-10, -20, 16), (0, 20, 0), 14, 6000, (.36, .60, 1.0))


# ---------------------------------------------------------------- the phone picture
def phone(vine):
    """The wide picture's main bunch, .62 as large, with the same light on it. It hangs beside the words: the text flows round
    it (main.css, "The art"), so nothing sharp may hang left of x = 366 below y = 145, the lower edge of the menu."""
    dusk_air(.11)
    size, low = .62, 60
    cane = [(640, low + 66, -1.6), (560, low + 36, -.7), (490, low + 26, -.1), (430, low + 34, .1), (384, low + 44, .3), (346, low + 46, .5)]
    vine.cane(cane, [.17, .14, .115, .09, .065, .04], 260, knots=(1.4, 2.5, 3.4), sides=32)
    vine.tendril([(347, low + 46, .5), (332, low + 50, .5), (320, low + 60, .45)], 1.3, 6, .012)
    vine.layer = "main"
    vine.bunch(424, low + 82, 286 * size, 168 * size, 0, 34 * size, seed=11, lean=.02, ripe=.70, wing=1, stem=(433, low + 36, .1))
    leaves = [  # x, y, size, roll, yaw, pitch, depth, tone
        (414, low + 46, 106, 86, 20, 4, .30, .04), (446, low + 40, 134, 5, 30, 30, -.70, 0),
        (490, low + 42, 172, -36, -28, 2, .25, .16), (384, low + 50, 84, 66, 16, 22, .70, .38),
        (356, low + 46, 66, 74, -22, 14, .60, .22), (432, low + 26, 140, 150, 20, 10, .75, .28),
        (516, low + 30, 140, 28, 44, 10, .95, .40), (508, low + 98, 100, -40, -28, 8, .85, .20),
        (546, low + 40, 150, 10, -20, 12, -.8, .06),
        # above the page
        (388, low + 6, 120, 160, -16, 8, .85, .10), (470, low - 14, 150, 172, 14, 6, .40, .05), (530, low - 20, 160, 200, -18, 10, .60, .24)]
    for seed, leaf in enumerate(leaves):
        vine.layer = "front" if in_front(leaf, cane) else "back"
        vine.leaf(*leaf, seed=seed)

    # the wide picture's lights round its main bunch, brought as much nearer as this one is smaller
    middle, wide_middle = vine.at(424, low + 170, 0), (-3.78, 0, .83)

    def near(position, target, width, power, colour):
        panel(*[[m + (v - w) * size for m, v, w in zip(middle, spot, wide_middle)] for spot in (position, target)],
              width * size, power * size ** 2, colour)
    near((5.2, 10, 5.6), (-2.4, 0, .3), 4.0, 6400, GOLD)
    near((-9.6, 4.6, 1.8), (-3.7, 0, -.2), 1.8, 2900, HONEY)
    near((-6.6, 3.0, -3.6), (-3.8, 0, -.3), 1.6, 420, HONEY)
    near((-12.6, -9, 11), (-2.8, 0, 0), 3.6, 2400, DUSK)
    near((2, -15, 13), (-1, -1, 0), 6, 1700, DUSK)
    near((6, -20, -1), (-3, 0, 0), 12, 200, (.55, .70, 1.0))


def phone_far(vine):
    dusk_air()
    rng = np.random.default_rng(12)
    for _ in range(90):
        x = 570 - 380 * rng.random() ** 1.2
        far_leaf(vine, rng, x, 48 + rng.normal(-26, 34), rng.uniform(90, 150), rng.uniform(7, 24), rng.normal(.08, .14))
    for _ in range(90):
        x = 580 - 600 * rng.random()
        far_leaf(vine, rng, x, 452 + (560 - x) * .06 + 16 * math.sin(x * .02) + abs(rng.normal(0, 90)),
                 rng.uniform(70, 120), rng.uniform(26, 44), rng.normal(.06, .12))
    panel((8, 60, 7), (0, 20, -2), 6, 9000, (1.0, .58, .25))
    panel((-10, -20, 16), (0, 20, 0), 14, 6000, (.36, .60, 1.0))


# ---------------------------------------------------------------- the leaf that falls
def loose_leaf(vine):
    """One small golden leaf with a stalk of its own, flat and upright, its middle vein on the middle of the canvas:
    hero-vine.js folds it along that vein and turns it."""
    dusk_air(.3)
    x = LOOSE.width / 2
    vine.wood.append(np.array([vine.at(x + 5, 4)]))
    vine.leaf(x, 35, 94, 0, 0, 0, 0, .86, seed=3, curl=.45)
    panel((3.2, 6, 4.0), (0, 0, 0), 3.0, 1500, GOLD)
    panel((-3, -9, 5), (0, 0, 0), 5.0, 1300, (1.0, .86, .66))


# name: canvas, lens opening (how strong the blur is), what to build
SCENES = {"wide": (WIDE, 1.8, wide), "wide-far": (WIDE, 2.3, wide_far),
          "phone": (PHONE, 1.7, phone), "phone-far": (PHONE, 2.3, phone_far), "loose-leaf": (LOOSE, .2, loose_leaf)}
