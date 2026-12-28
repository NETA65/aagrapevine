"""composition.py — the numbers that the 3D scenes (Blender) and the finishing (NumPy) share.

Everything is measured in CSS pixels on two canvases:
  wide   1880 x 720, screens from 1024 px. The page puts x = ANCHOR, the left edge of the main bunch, right after
         the words.
  phone   520 x 680, narrower screens. It hangs at the right edge, its bunch beside the first words. The upper 60 px are
          above the page, but for the site's app on a phone whose clock and camera take the top of the screen.
"""
from collections import namedtuple

Canvas = namedtuple("Canvas", "width height scale")
WIDE = Canvas(1880, 720, 1.5)
PHONE = Canvas(520, 680, 2.5)
LOOSE = Canvas(92, 104, 2)          # the single leaf that comes loose now and then in the live wide vine
ANCHOR = 480          # the CSS says --art-w * .2553 (= 480 / 1880)

# The garden lights of the wide picture: one string that comes from the upper right, sags a little and gets lost on the
# left. (None in the phone picture: words and buttons stand all over the place where they would hang.)
# x, y, radius of the blurred disc, brightness
Bulb = namedtuple("Bulb", "x y radius power")
WIDE_BULBS = [
    Bulb(352, 386, 8, .50), Bulb(450, 393, 13, 1.10), Bulb(574, 398, 15, 1.60), Bulb(726, 400, 11, .70),
    Bulb(866, 398, 23, 2.10), Bulb(1050, 390, 15, .85), Bulb(1210, 377, 26, 1.70), Bulb(1430, 352, 17, .90),
    Bulb(1622, 325, 28, 2.00), Bulb(1846, 285, 20, .80),
]

# The leaf maps (leafmaps.py draws them, geometry.py bends them into leaves), in map units 0-1: size of the map in px,
# where the stalk joins, length of the middle lobe
LEAF_SIZE = 1024
JOINT_X, JOINT_Y, LOBE = 0.5, 0.33, 0.60
