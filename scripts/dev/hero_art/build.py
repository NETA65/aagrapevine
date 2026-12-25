"""build.py — builds the hero's pictures from nothing, with one command: the two still ones, and the parts of the live vine.

    python build.py --blender "path/to/blender"     everything (or put the path in the environment variable BLENDER)
    python build.py --draft                         a quick, grainier look
    python build.py --only phone                    one of the two vines (wide or phone)
    python build.py --compose                       no new render: only sky, garden lights, colours and files
    python build.py --out some/folder               where the files go; default: src/assets/img/hero

Needs Blender 4.5 and Python 3.10+ with numpy and Pillow 11.3+ (older ones cannot write AVIF).
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import compose
import leafmaps
import live
from composition import LOOSE, PHONE, WIDE

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
SITE = HERE.parents[2] / "src" / "assets" / "img" / "hero"      # where the site keeps the files
SOURCE = HERE.parents[2] / "src"      # its stylesheet, script and layout ask for them by their version (live.NAMED)
# scene: render px per CSS px, samples per pixel (final, draft). The "-far" scenes are all blur, so small is enough.
RENDERS = {"wide": (WIDE.scale, 256, 48), "wide-far": (.5, 200, 64),
           "phone": (PHONE.scale, 256, 48), "phone-far": (.75, 160, 64), "loose-leaf": (LOOSE.scale, 256, 48)}


def render(blender, scene, draft, part=None):
    """a whole scene, or one part of it for the live vine (live.RENDERS)"""
    scale, final_samples, draft_samples = RENDERS[scene]
    layer = []
    if part:
        *box, scale = live.PARTS[scene][part.partition("-")[0]]
        layer = [part, ",".join(str(v) for v in box)]
    done = subprocess.run(
        [blender, "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / "vine.py"),
         "--", scene, str(scale), str(draft_samples if draft else final_samples), *layer],
        capture_output=True, text=True, errors="replace")
    if done.returncode:
        sys.exit(f"Blender failed on {scene}:\n{(done.stdout + done.stderr)[-3000:]}")
    for line in done.stdout.splitlines():
        if line.startswith(("RENDER", "BUNCH")):
            print("  " + line, flush=True)


def main():
    parser = argparse.ArgumentParser(description="Builds vine-wide, vine-phone, live-wide and live-phone.")
    parser.add_argument("--blender", default=os.environ.get("BLENDER") or shutil.which("blender"))
    parser.add_argument("--only", choices=("wide", "phone"))
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--compose", action="store_true")
    parser.add_argument("--out", default=SITE)
    options = parser.parse_args()
    pictures = [options.only] if options.only else ["wide", "phone"]
    WORK.mkdir(exist_ok=True)

    if not options.compose:
        if not options.blender or not shutil.which(options.blender):
            sys.exit("Blender not found: give its path with --blender or in the environment variable BLENDER.")
        for index in range(4):
            if not (WORK / f"leaf{index}.npy").is_file():
                print("drawing leaf", index, flush=True)
                leafmaps.make_leaf(index)
        for picture in pictures:
            for scene in (picture, f"{picture}-far", *(["loose-leaf"] if picture in live.LEAF else [])):
                print("rendering", scene, flush=True)
                render(options.blender, scene, options.draft)
            for part in live.RENDERS[picture]:
                print("rendering", picture, part, flush=True)
                render(options.blender, picture, options.draft, part)
    Path(options.out).mkdir(parents=True, exist_ok=True)
    for picture in pictures:
        compose.save(picture, options.out)
        live.save(picture, options.out)
    if Path(options.out).resolve() == SITE:
        live.stamp(SITE, SOURCE)


if __name__ == "__main__":
    main()
