"""materials.py — the surfaces of the vine (Blender node materials): leaf, berry, bark, green stems."""
import bpy
import numpy as np


class Graph:
    """Short way to write a node graph: every method adds one node and returns its output socket.
    A value may be a number, a colour or vector (tuple), or another node's output."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()

    def feed(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif socket.type == "RGBA" and len(value) == 3:
            socket.default_value = (*value, 1)
        else:
            socket.default_value = value

    def node(self, kind, inputs=None, output=0, **settings):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in settings.items():
            setattr(node, key, value)
        for key, value in (inputs or {}).items():
            self.feed(node.inputs[key], value)
        return node.outputs[output]

    def math(self, operation, a, b=0.0, clamp=False):
        return self.node("Math", {0: a, 1: b}, operation=operation, use_clamp=clamp)

    def mix(self, factor, a, b):
        return self.node("Mix", {0: factor, 6: a, 7: b}, output=2, data_type="RGBA")

    def step(self, value, low, high):
        """0 below low, 1 above high, smooth in between"""
        return self.node("MapRange", {0: value, 1: low, 2: high}, interpolation_type="SMOOTHSTEP")

    def noise(self, vector, scale, detail, **more):
        return self.node("TexNoise", {"Vector": vector, "Scale": scale, "Detail": detail, **more})

    def attribute(self, name):
        """a number stored on the object, e.g. leaf["tone"]"""
        return self.node("Attribute", output=2, attribute_type="OBJECT", attribute_name=name)

    def image(self, name, rgb, vector):
        height, width = rgb.shape[:2]
        image = bpy.data.images.new(name, width, height, float_buffer=True, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        pixels = np.ones((height, width, 4), np.float32)
        pixels[..., :3] = rgb
        image.pixels.foreach_set(pixels[::-1].ravel())
        image.pack()
        return self.node("TexImage", {"Vector": vector}, image=image)

    def finish(self, shader):
        self.tree.links.new(shader, self.tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        return self.material


def leaf_material(index, maps):
    """Two-sided leaf: satin above, pale below, and light that shines through. "tone": 0 = green, 1 = gold."""
    g = Graph(f"leaf{index}")
    uv = g.node("TexCoord", output=2)
    layers = g.node("SeparateColor", {0: g.image(f"leaf-map{index}", maps[..., :3], uv)}).node.outputs
    alpha, veins, net = layers[0], layers[1], layers[2]
    relief = g.image(f"leaf-relief{index}", np.repeat(maps[..., 3:4], 3, -1), uv)
    tone = g.attribute("tone")
    patches = g.noise(uv, 5.0, 5.0)

    top = g.mix(tone, (.022, .085, .026), (.13, .15, .03))
    top = g.mix(g.step(patches, .35, .75), top, g.mix(tone, (.040, .130, .036), (.20, .18, .035)))
    all_veins = g.math("ADD", g.math("MULTIPLY", veins, .9), g.math("MULTIPLY", net, .22), clamp=True)
    top = g.mix(all_veins, top, (.24, .36, .15))
    below = g.mix(all_veins, (.075, .16, .075), (.26, .36, .19))
    facing_away = g.node("NewGeometry").node.outputs["Backfacing"]
    colour = g.mix(facing_away, top, below)

    through = g.mix(tone, (.085, .300, .050), (.44, .37, .045))
    through = g.mix(g.step(patches, .3, .8), through, g.mix(tone, (.170, .420, .070), (.60, .36, .045)))
    through = g.mix(g.math("MULTIPLY", net, .55), through, g.mix(tone, (.06, .22, .03), (.34, .22, .03)))
    through = g.mix(g.math("MULTIPLY", veins, .85), through, (.08, .11, .03))

    bump = g.node("Bump", {"Strength": .55, "Distance": .05, "Height": relief})
    surface = g.node("BsdfPrincipled", {"Base Color": colour, "Roughness": .46, "Specular IOR Level": .38,
                                        "Normal": bump})
    glow = g.node("BsdfTranslucent", {"Color": through, "Normal": bump})
    leaf = g.node("MixShader", {0: .46, 1: surface, 2: glow})
    return g.finish(g.node("MixShader", {0: alpha, 1: g.node("BsdfTransparent"), 2: leaf}))


def berry_material():
    """Dark grape: translucent skin, a scar at the tip, and the bloom - pale waxy dust, rubbed off here and there."""
    g = Graph("berry")
    random = g.node("ObjectInfo").node.outputs["Random"]
    place = g.node("TexCoord", output=3)
    shift = g.node("CombineXYZ", {"X": g.math("MULTIPLY", random, 40), "Y": g.math("MULTIPLY", random, 17)})
    own = g.node("VectorMath", {0: place, 1: shift}, operation="ADD")
    ripe = g.attribute("ripe")

    skin = g.mix(ripe, (.22, .022, .075), (.058, .014, .100))
    skin = g.mix(g.step(g.noise(own, 2.2, 3.0), .35, .75), skin, g.mix(ripe, (.13, .012, .06), (.026, .010, .060)))
    axis = g.node("SeparateXYZ", {0: place}).node.outputs
    squares = [g.math("MULTIPLY", a, a) for a in axis[:2]]
    from_axis = g.math("SQRT", g.math("ADD", *squares))
    scar = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.step(from_axis, .05, .13)), g.math("LESS_THAN", axis[2], 0.0))
    skin = g.mix(scar, skin, (.035, .018, .012))

    patches = g.noise(own, 1.5, 6.0, Roughness=.62)
    specks = g.noise(own, 14.0, 3.0)
    grazing = g.node("LayerWeight", {"Blend": .45}, output=1)
    bloom = g.math("MULTIPLY", g.step(patches, .38, .62), g.math("ADD", .55, g.math("MULTIPLY", specks, .85)))
    bloom = g.math("MULTIPLY", bloom, g.math("ADD", .16, g.math("MULTIPLY", grazing, .42)), clamp=True)
    bloom = g.math("MULTIPLY", bloom, g.math("SUBTRACT", 1.0, scar))

    bump = g.node("Bump", {"Strength": .10, "Distance": .02, "Height": patches})
    flesh = g.node("BsdfPrincipled", {
        "Base Color": skin, "Subsurface Weight": .85, "Subsurface Radius": (1.0, .22, .38), "Subsurface Scale": .20,
        "Roughness": g.math("ADD", .20, g.math("MULTIPLY", bloom, .55)), "Specular IOR Level": .5, "Normal": bump})
    dust = g.node("BsdfDiffuse", {"Color": (.40, .47, .66), "Roughness": .6})
    return g.finish(g.node("MixShader", {0: bloom, 1: flesh, 2: dust}))


def bark_material():
    g = Graph("bark")
    uv = g.node("TexCoord", output=2)
    strips = g.noise(g.node("Mapping", {"Vector": uv, "Scale": (26, 1.1, 1)}), 1.0, 9.0, Roughness=.68, Distortion=.5)
    large = g.noise(g.node("Mapping", {"Vector": uv, "Scale": (4, .9, 1)}), 1.0, 4.0)
    colour = g.mix(g.step(strips, .34, .70), (.040, .022, .013), (.30, .19, .115))
    colour = g.mix(g.step(large, .45, .8), colour, (.40, .28, .18))
    bump = g.node("Bump", {"Strength": .9, "Distance": .05, "Height": strips})
    return g.finish(g.node("BsdfPrincipled", {"Base Color": colour, "Roughness": .82, "Specular IOR Level": .2,
                                              "Normal": bump}))


def stem_material(name, colour1, colour2):
    g = Graph(name)
    patches = g.noise(g.node("TexCoord", output=3), 2.5, 4.0)
    return g.finish(g.node("BsdfPrincipled", {
        "Base Color": g.mix(g.step(patches, .35, .65), colour1, colour2),
        "Roughness": .5, "Subsurface Weight": .3, "Subsurface Scale": .04}))
