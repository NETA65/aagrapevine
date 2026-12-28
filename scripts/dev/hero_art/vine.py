"""vine.py — builds and renders one scene of the vine in Blender 4.5 (Cycles). build.py runs it:

    blender --background --factory-startup --python vine.py -- <scene> <scale> <samples> [<part> <left,top,right,bottom>]

scene = wide, wide-far, phone or phone-far (scenes.py); scale = render px per CSS px. Writes work/<scene>.npy:
linear light, transparent where there is no plant. With a part (for the live vine, live.py) only that one is seen, though
the others still throw their shade on it, and only this box of the picture is rendered: work/<scene>-<part>.npy, and
work/<scene>-grapes.json with the place of every grape. It uses the graphics card if Cycles finds one, else the
processor (much slower).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
sys.path.insert(0, str(HERE))         # Blender's own Python does not look here by itself
import materials  # noqa: E402
import scenes  # noqa: E402
from geometry import Vine  # noqa: E402

CAMERA_DISTANCE = 60


def set_camera(canvas, aperture, focus):
    """A long lens straight in front of the vine; aperture in Blender units, focus = depth of the sharp plane."""
    data = bpy.data.cameras.new("camera")
    camera = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = (0, -CAMERA_DISTANCE, 0)
    camera.rotation_euler = (np.pi / 2, 0, 0)
    data.sensor_fit, data.sensor_width = "HORIZONTAL", 36
    data.lens = 36 * CAMERA_DISTANCE / (canvas.width / 100)
    data.clip_end = 400
    data.dof.use_dof = True
    data.dof.focus_distance = CAMERA_DISTANCE + focus
    data.dof.aperture_fstop = data.lens / 1000 / aperture
    bpy.context.scene.camera = camera


def use_graphics_card(cycles):
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            preferences.compute_device_type = kind
        except TypeError:                                # not in this build of Blender
            continue
        preferences.get_devices()
        cards = [d for d in preferences.devices if d.type == kind]
        if cards:
            for device in preferences.devices:
                device.use = device in cards
            cycles.device = "GPU"
            return cards[0].name
    return "processor"


def render(canvas, scale, samples, target, box=None):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    print("RENDER on", use_graphics_card(cycles))
    cycles.samples, cycles.seed = samples, 0
    cycles.use_adaptive_sampling, cycles.adaptive_threshold = True, .012
    cycles.use_denoising, cycles.denoiser = True, "OPENIMAGEDENOISE"
    cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cycles.max_bounces, cycles.transparent_max_bounces = 10, 24
    cycles.sample_clamp_indirect, cycles.sample_clamp_direct = 4, 12
    cycles.caustics_reflective = cycles.caustics_refractive = False
    cycles.filter_width = 1.35
    output = scene.render
    output.resolution_x, output.resolution_y = round(canvas.width * scale), round(canvas.height * scale)
    output.resolution_percentage = 100
    output.film_transparent = True
    if box:                                              # only this part of the canvas: left, top, right, bottom in px
        output.use_border = output.use_crop_to_border = True
        output.border_min_x, output.border_max_x = box[0] / canvas.width, box[2] / canvas.width
        output.border_min_y, output.border_max_y = 1 - box[3] / canvas.height, 1 - box[1] / canvas.height
    output.image_settings.file_format = "OPEN_EXR"
    output.image_settings.color_depth, output.image_settings.color_mode = "16", "RGBA"
    picture = target.with_suffix(".exr")
    output.filepath = str(picture)
    bpy.ops.render.render(write_still=True)

    image = bpy.data.images.load(str(picture))
    width, height = image.size
    pixels = np.empty(width * height * 4, np.float32)
    image.pixels.foreach_get(pixels)
    np.save(target, pixels.reshape(height, width, 4)[::-1].astype(np.float16))
    picture.unlink()


def main():
    name, scale, samples, *layer = sys.argv[sys.argv.index("--") + 1:]
    canvas, aperture, build = scenes.SCENES[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    maps = [np.load(WORK / f"leaf{i}.npy") for i in range(4)]
    stems = {"petiole": ((.17, .22, .06), (.28, .11, .07)), "stalk": ((.20, .25, .07), (.26, .20, .08)),
             "tendril": ((.22, .34, .08), (.32, .32, .10)), "shoot": ((.20, .17, .06), (.18, .25, .07))}
    looks = {key: materials.stem_material(key, *colours) for key, colours in stems.items()}
    looks |= {"bark": materials.bark_material(), "berry": materials.berry_material()}
    leaves = [materials.leaf_material(i, m) for i, m in enumerate(maps)]
    vine = Vine((canvas.width, canvas.height), looks, maps, leaves)
    build(vine)
    set_camera(canvas, aperture, focus=-.5)
    if layer:                                            # one moving part: the others throw their shade but are not seen
        layer, box = layer[0], [float(v) for v in layer[1].split(",")] if len(layer) > 1 else None
        # "front-main" = the leaves in front, less what the main bunch hides. The cane never moves: it hides the ends of
        # their stalks, which it holds, in every picture of them
        shown, _, cut = layer.partition("-")
        for thing in bpy.context.scene.objects:
            if thing.type == "MESH" and (thing["layer"] == cut or (shown == "front" and "wood" in thing)):
                thing.is_holdout = True
            elif thing.type == "MESH" and thing["layer"] != shown:
                thing.visible_camera = False
        (WORK / f"{name}-grapes.json").write_text(json.dumps(vine.grapes))
        return render(canvas, float(scale), int(samples), WORK / f"{name}-{layer}.npy", box)
    render(canvas, float(scale), int(samples), WORK / f"{name}.npy")
    print("DONE", name)


main()
