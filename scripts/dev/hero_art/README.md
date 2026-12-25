# The hero picture: a grapevine at dusk

The vines at the top of every page are made from scratch by the scripts here. They use no photo and no texture file, so
there is nothing to license: the scripts grow a 3D vine, leaf by leaf and berry by berry, and Blender photographs it.

There are two vines, and each comes twice: as one still picture, and in parts for the live one, which
`src/assets/js/hero-vine.js` puts together again and moves.

| Files | Size | Where |
| --- | --- | --- |
| `vine-wide.avif`, `.webp` | 2820 × 1080 px, shown at 1880 × 720, on an event's own page at 1600 × 613 or 1280 × 490 | screens from 64rem (1024 px) |
| `vine-phone.avif`, `.webp` | 1300 × 1700 px, shown at 400 × 523 up to 760 × 994, smaller with larger text | narrower screens, and wider ones where larger text or relaxed spacing fills the line: at the right edge, its bunch beside the first words |
| `live-wide.avif`, `.webp`, `.json` | one sheet with every part of the wide vine, and the golden leaf that falls; the `.json` says where each part and every grape goes | takes the place of `vine-wide` once the page has loaded |
| `live-phone.avif`, `.webp`, `.json` | the same for the phone's vine, the leaf too | takes the place of `vine-phone` |

A visitor loads one still picture, then the live files of the same vine. With Data saver, on paper and with forced
colours none is loaded; whoever asked for less motion or high contrast keeps the still picture (`src/assets/css/main.css`,
"The art"; the head of `hero-vine.js`).

## Build

You need [Blender](https://www.blender.org) 4.5 and Python 3.10 or newer with `numpy` and `Pillow` 11.3 or newer.

```
python build.py --blender "path/to/blender"
```

Run it in this folder. It does everything and writes the ten files into `src/assets/img/hero/` (`--out some/folder` for
another place). It takes about five minutes with a graphics card, much longer without one. Instead of `--blender` you can
set the environment variable `BLENDER`. While you try things out:

```
python build.py --draft                quick and grainier
python build.py --only phone           one of the two vines (wide or phone)
python build.py --compose              no new render: only sky, garden lights, colours and files (seconds)
```

`work/` keeps the renders and, loss-free and to look at, `wide.png`, `phone.png`, `live-wide.png` and `live-phone.png`.
It is not in git, and you can delete it.
All seeds are fixed: a new build looks the same as the last one.

## The files

| File | What it does |
| --- | --- |
| `build.py` | the one command: runs the steps below in order |
| `composition.py` | sizes of the canvases, and the garden lights of the wide one: position, size, brightness |
| `scenes.py` | **the picture itself**: where every cane, leaf, bunch and lamp is. Start here to change it |
| `leafmaps.py` | draws four grape leaves: outline, veins, relief |
| `geometry.py` | grows canes, tendrils, bent leaves and bunches (berries that push each other into place) |
| `materials.py` | what leaves, berries, bark and stems are made of |
| `vine.py` | runs inside Blender: builds one scene, or one part of it, sets the camera, renders it |
| `compose.py` | the still pictures: adds the evening sky, the blurred rows behind and the garden lights; colours; writes AVIF and WebP |
| `live.py` | the live vine's files: cuts out the parts (`PARTS`), gives them the same colours, packs them on one sheet |

## If you change the picture

- The CSS puts the **left edge of the main bunch** right after the words. That edge is at x = 480 of 1880 (`ANCHOR` in
  `composition.py`, `.2553` in the CSS). The build prints where each bunch begins and ends: if the main bunch
  (seed 11) no longer begins near 480, move it back or change both numbers. Its lower end, y = 420 (`.2235` of the picture's
  width), is in the CSS too (`--grapes`, twice: an event page's hero is no lower than that) and in
  `tests/browser/test_r56_hero.py` (`LINES`): a longer bunch needs a new number there.
- Keep the left part of both pictures quiet and dark: words stand there.
- Wide picture: the second bunch (seed 23) ends above y = 300, behind the page's glass card. Lower, its tip hangs out
  below the card. It has lights of its own (`skip`, `only` in `scenes.py`), so that it stays darker than the main bunch.
- Wide picture: keep the garden lights above y = 400: low heroes end soon after that.
- Phone picture: the bunch hangs beside the first words, which flow round it. Its left edge (`.7212` of the width) and its
  lower end (y = 322) are in the CSS too: `--beside`, `--beside-h` and the outline in `.gv-hero-copy::before`. A larger
  bunch, or one further left, needs new numbers there. Buttons start right under it. The upper 60 px are seen only in the
  site's app on a phone whose clock and camera take the top of the screen. No garden lights there: words and buttons
  would stand on them.
- The live vine: a bunch that moves needs its box in `PARTS` (`live.py`) and the point that it hangs from in `SCENES`
  (`hero-vine.js`), both in px of the picture. A leaf belongs to the part "front" or "back" by the depth of its cane
  (`in_front` in `scenes.py`). Where one part covers another and both move, the one behind is rendered without what the
  other hides (`RENDERS` in `live.py`, for example `front-main`); the cane never moves and hides the ends of the stalks.
- The leaf that falls is a small scene of its own, `loose-leaf`: flat and upright, its middle vein on the middle of the
  canvas, for the script folds it there. Its autumn colour is given in `loose()` (`live.py`), where it falls from in
  `falls` (`hero-vine.js`).
- Commit all ten files of a build together, for the live vine takes the still one's place, and any difference between them
  shows as a jump. `hero-vine.js`, `main.css` and `base.njk` go with them: the build writes the version of the files into
  them (`NAMED` in `live.py`), and the pictures' addresses change with it. Without that, whoever had been on the site
  before would see the old picture in the new layout.
- No wine, no bottles, no glasses, no people. It is a vineyard, and that is all it is.
