"""geometry.py — builds the parts of the vine as meshes: canes, leaves, grape bunches, tendrils.

Positions are given in canvas px (x to the right, y down) plus a depth d (Blender units, away from the camera);
100 px = 1 Blender unit on the plane d = 0.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from composition import JOINT_X, JOINT_Y, LEAF_SIZE as SIZE, LOBE


def spline(points, count):
    """A smooth curve through the points (Catmull-Rom)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    curve = []
    for t in np.linspace(0, len(p) - 3 - 1e-6, count):
        i, f = int(t), t % 1
        a, b, c, d = p[i:i + 4]
        curve.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2
                           + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(curve)


class Vine:
    """Collects the parts of one scene. canvas = (width, height); materials = dict of Blender materials."""

    def __init__(self, canvas, materials, leaf_maps, leaf_materials):
        self.width, self.height = canvas
        self.materials = materials
        self.leaf_maps, self.leaf_materials = leaf_maps, leaf_materials
        self.berries = [self._berry_mesh(k) for k in range(4)]
        self.wood = []                                   # points on canes and shoots; leaf stalks grow from here
        self.layer = "back"                              # the moving part that new pieces belong to (scenes.py)
        self.grapes = {}                                 # layer: its berries as the camera sees them (canvas px)

    def at(self, x, y, depth=0.0):
        return Vector(((x - self.width / 2) / 100, depth, (self.height / 2 - y) / 100))

    def seen(self, place, radius, camera=60):
        """A ball in the scene as the camera sees it: x, y, depth, radius in canvas px (depth: + = behind the sharp plane)."""
        near = camera / (camera + place[1])
        return [round(float(v), 1) for v in (self.width / 2 + place[0] * 100 * near, self.height / 2 - place[2] * 100 * near,
                                             place[1] * 100, radius * 100 * near)]

    def _add(self, name, mesh, material=None):
        if material:
            mesh.materials.append(material)
        thing = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(thing)
        thing["layer"] = self.layer
        return thing

    def _mesh(self, name, points, faces, uvs):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        corners = np.asarray(uvs, np.float32)[np.array(faces).ravel()]
        mesh.uv_layers.new().data.foreach_set("uv", corners.ravel())
        mesh.shade_smooth()
        return mesh

    # ------------------------------------------------------------ canes, shoots, stalks
    def tube(self, curve, radii, material, sides=12, rough=0.0, seed=0, knots=()):
        """A tube along the curve. rough > 0 gives old wood: strips, dents, and thicker knots at these lengths."""
        curve, radii = np.asarray(curve, float), np.array(radii, float)
        count = len(curve)
        tangent = np.gradient(curve, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        side = np.zeros_like(curve)
        s = np.cross(tangent[0], [0, 1, 0.13])
        for i in range(count):                           # carry the side vector along, so the tube does not twist
            s = s - tangent[i] * (s @ tangent[i])
            s /= np.linalg.norm(s)
            side[i] = s
        up = np.cross(tangent, side)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))])
        radii[[0, -1]] *= .02                            # closed, rounded ends
        radii[[1, -2]] *= .8

        turn = 2 * math.pi * np.arange(sides + 1) / sides
        swell = np.ones((count, sides + 1))
        if rough:
            for i in range(count):
                knot = math.prod(1 + .38 * math.exp(-((run[i] - k) / .16) ** 2) for k in knots)
                for j in range(sides + 1):
                    swell[i, j] = knot * self._bark_relief(turn[j], run[i], rough, seed)
        ring = np.cos(turn)[None, :, None] * side[:, None] + np.sin(turn)[None, :, None] * up[:, None]
        points = (curve[:, None] + (radii[:, None] * swell)[..., None] * ring).reshape(-1, 3)
        uvs = np.stack([np.tile(np.arange(sides + 1) / sides, count), np.repeat(run, sides + 1)], -1)
        w = sides + 1
        faces = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
                 for i in range(count - 1) for j in range(sides)]
        return self._add("tube", self._mesh("tube", points, faces, uvs), self.materials[material])

    @staticmethod
    def _bark_relief(angle, run, rough, seed):
        twisted = angle + run * .55

        def layer(frequency, a, along):
            return noise.noise(Vector((math.cos(a) * frequency, math.sin(a) * frequency, run * along + seed)))

        return 1 + rough * (.42 * layer(2.1, twisted, .55) + .30 * layer(6, twisted, .9) + .38 * layer(.8, angle, 1.7))

    def cane(self, points, radii, count, seed=3, knots=(), rough=.6, material="bark", sides=40):
        """points = (x, y, depth) in px; radii = thickness at equal steps along the cane"""
        curve = spline([self.at(*p) for p in points], count)
        thickness = np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(radii)), radii)
        self.tube(curve, thickness, material, sides, rough, seed, knots)["wood"] = True
        self.wood.append(curve)

    def tendril(self, points, turns, size, thickness=.020):
        """A thin shoot along the points that ends in a tidy spiral curl (size = its first radius in px)."""
        stem = spline([self.at(*p) for p in points], 60)
        t = np.linspace(0, 1, 170)[1:]
        heading = stem[-1] - stem[-2]
        start = math.atan2(heading[2], heading[0]) + math.pi / 2
        radius = size / 100 * (1 - .80 * t ** .85)
        angle = start - turns * 2 * math.pi * t
        centre = stem[-1] - size / 100 * np.array([math.cos(start), 0, math.sin(start)])
        curl = centre + np.stack([radius * np.cos(angle), -.16 * t, radius * np.sin(angle)], -1)
        curve = np.vstack([stem, curl])
        self.tube(curve, np.linspace(thickness, thickness * .42, len(curve)), "tendril", 9)

    # ------------------------------------------------------------ leaves
    def leaf(self, x, y, size, roll=0, yaw=0, pitch=0, depth=0.0, tone=.15, seed=0, curl=1.0):
        """Stalk joint at (x, y); size = px of the whole leaf map (the leaf is ~.85 of it); roll 0 = tip straight down,
        90 = tip to the left; tone 0 = green, 1 = gold. The stalk ends on the nearest wood above."""
        rng = np.random.default_rng(1000 + seed)
        kind = int(rng.integers(0, len(self.leaf_maps)))
        maps, n, scale = self.leaf_maps[kind], 72, size / 100
        grid = np.linspace(0, 1, n)
        u, v = np.meshgrid(grid, grid)
        X, Y = (u - JOINT_X) / LOBE, (v - JOINT_Y) / LOBE
        r, a, ph = np.hypot(X, Y), np.arctan2(X, Y), rng.random(6) * 6.28
        relief = maps[(v * (SIZE - 1)).astype(int), (u * (SIZE - 1)).astype(int), 3]
        z = (-.17 * r ** 2 * curl + .13 * np.abs(X) ** 1.25                          # arched, folded along the middle
             + .055 * curl * r ** 1.6 * np.sin(4 * a + ph[0])                        # waves towards the edge
             + .040 * curl * r ** 2 * np.sin(9 * a + ph[1]) + .022 * r * np.sin(17 * a + ph[2])
             - .24 * curl * rng.uniform(.4, 1.3) * np.clip(Y - .35, 0, 9) ** 2       # the tip hangs
             + .06 * rng.normal() * X * Y + .05 * relief)
        points = (np.stack([X, -Y, z], -1) * LOBE * scale).reshape(-1, 3)

        edges = (np.arange(n) * (SIZE - 1) / (n - 1)).astype(int)
        shape = maps[..., 0]
        faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)
                 for i in range(n - 1) for j in range(n - 1)
                 if shape[edges[i]:edges[i + 1] + 2, edges[j]:edges[j + 1] + 2].max() > .02]
        mesh = self._mesh("leaf", points, faces, np.stack([u, 1 - v], -1).reshape(-1, 2))
        leaf = self._add("leaf", mesh, self.leaf_materials[kind])
        leaf["tone"] = float(tone)
        joint = self.at(x, y, depth)
        upright = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()
        leaf.matrix_world = (Matrix.Translation(joint) @ Matrix.Rotation(math.radians(roll), 4, "Y")
                             @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                             @ Matrix.Rotation(math.radians(pitch), 4, "X") @ upright)
        if self.wood:
            wood = np.vstack(self.wood)
            wanted = np.array(self.at(x, y - 34, depth * .6))
            root = Vector(wood[np.argmin(np.linalg.norm((wood - wanted) * [1, .5, 1.2], axis=1))])
            middle = (root + joint) / 2 + Vector((rng.normal(0, .06), .12, .10 + .05 * (joint - root).length))
            stalk = spline([root, middle, joint], 18)
            self.tube(stalk, np.linspace(.040, .024, 18) * max(.7, scale / 2), "petiole", 10)

    # ------------------------------------------------------------ grapes
    def _berry_mesh(self, index):
        """A sphere with small dents, flattened at the tip."""
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=1)
        thing = bpy.context.object
        mesh, shift = thing.data, Vector((index * 9.1, 3, 1))
        for vertex in mesh.vertices:
            f = 1 + .045 * noise.noise(vertex.co * .9 + shift) + .012 * noise.noise(vertex.co * 2.6 + shift)
            if vertex.co.z < -.9:
                f -= .05 * ((-vertex.co.z - .9) / .1) ** 2
            vertex.co *= f
        mesh.shade_smooth()
        mesh.materials.append(self.materials["berry"])
        bpy.data.objects.remove(thing)
        return mesh

    @staticmethod
    def _pack(height, radius, count, size, rng, wing, lean):
        """Berry centres of one bunch: fill a shouldered, tapering, uneven body at random, then push the berries
        apart and pull them to the stem. wing = side of the small shoulder bunch (-1 left, 1 right, 0 none)."""
        ph = rng.random(8) * 6.28

        def width(t, turn):
            body = np.interp(t, [0, .06, .16, .30, .48, .66, .82, .94, 1.0],
                             [.42, .80, 1.0, .97, .84, .68, .50, .33, .12])
            return radius * body * (1 + .13 * np.sin(2 * turn + ph[0] + 3 * t) + .10 * np.sin(3 * turn + ph[1] - 5 * t)
                                    + .07 * np.sin(14 * t + ph[2]))

        def axis(t):
            return np.stack([lean * height * t ** 1.5 + .06 * np.sin(3 * t + ph[3]), .04 * np.sin(4 * t + ph[4]),
                             -height * t], -1)

        centres, sizes = [], []
        for _ in range(60000):
            if len(centres) == count:
                break
            t, turn = rng.random() ** .92, rng.random() * 6.283
            out = width(t, turn) * rng.random() ** .42
            p = axis(np.array(t)) + np.array([out * math.cos(turn), out * math.sin(turn) * .88, 0])
            s = size / 2 * np.clip(rng.normal(1, .085), .74, 1.17) * (.93 if t > .85 else 1)
            if centres and np.min(np.linalg.norm(np.array(centres) - p, axis=1) - (np.array(sizes) + s) * .80) < 0:
                continue
            centres.append(p)
            sizes.append(s)
        body, wing_axis = len(centres), []
        if wing:
            root = np.array([wing * radius * 1.10, -.14, -height * .17])
            for _ in range(max(7, int(count * .12))):
                u = rng.random()
                spread = rng.normal(0, 1, 3) * [radius * .26 * (1 - .5 * u), radius * .24, 0]
                centres.append(root + spread + [wing * .05 * u, 0, -height * .24 * u])
                sizes.append(size / 2 * np.clip(rng.normal(.93, .08), .75, 1.1))
                wing_axis.append(root + [wing * .05 * u, 0, 0])

        p, s = np.array(centres), np.array(sizes)
        for _ in range(150):
            gap = p[:, None] - p[None]
            distance = np.linalg.norm(gap, axis=2) + 1e-9
            np.fill_diagonal(distance, 9)
            overlap = np.clip((s[:, None] + s[None]) * .955 - distance, 0, None)
            p = p + (gap / distance[..., None] * overlap[..., None]).sum(1) * .38
            stem = axis(np.clip(-p[:, 2] / height, 0, 1))
            if wing_axis:
                stem[body:, :2] = np.array(wing_axis)[:, :2]
            pull = stem - p
            pull[:, 2] = .05 * size
            p = p + pull * .010
        return p, s, axis

    def bunch(self, x, y, height, width, depth=0.0, berry=26, seed=0, lean=0.0, ripe=.75, wing=1, tilt=0, stem=None):
        """A grape bunch that hangs from (x, y); height, width and berry size in px; ripe 0 = red, 1 = dark blue;
        stem = (x, y, depth) where its stalk grows from the cane. Returns its parts."""
        rng, place = np.random.default_rng(seed), np.random.default_rng(seed + 5)
        H, R, size = height / 100, width / 200, berry / 100
        count = int(1.02 * (H * R * R * 1.75) / (size ** 3 * .52))
        centres, sizes, axis = self._pack(H - size * .8, R, count, size, rng, wing, lean)
        frame = Matrix.Translation(self.at(x, y, depth)) @ Matrix.Rotation(math.radians(tilt), 4, "Y")
        parts, seen = [], self.grapes.setdefault(self.layer, [])
        for centre, s in zip(centres, sizes):
            t = np.clip(-centre[2] / H - .06, 0, 1)
            out = Vector(centre) - Vector(axis(t))
            out.z -= .30 * R
            out = (out.normalized() + Vector(place.normal(0, .22, 3))).normalized()
            thing = self._add("berry", self.berries[int(place.integers(0, len(self.berries)))])
            longer = place.uniform(1.04, 1.20)
            thing["ripe"] = float(np.clip(place.normal(ripe, .22), 0, 1))
            spin = Matrix.Rotation(place.random() * 6.28, 4, "Z")
            shape = Matrix.Diagonal((s * place.uniform(.97, 1.03), s, s * longer, 1))
            turned = out.to_track_quat("-Z", "Y").to_matrix().to_4x4()
            thing.matrix_world = frame @ Matrix.Translation(Vector(centre)) @ turned @ spin @ shape
            seen.append(self.seen(frame @ Vector(centre), s * (1 + longer) / 2))
            root, tip = frame @ Vector(axis(max(0, t - .05))), frame @ (Vector(centre) - out * s * longer * .97)
            stalk = self.tube(spline([root, (root + tip) / 2 + Vector((0, 0, .05)), tip], 8),
                              np.linspace(.020, .015, 8), "stalk", 7)
            parts += [thing, stalk]
        middle = np.array([frame @ Vector(axis(t)) for t in np.linspace(0, .9, 24)])
        if stem:
            top, first = self.at(*stem), Vector(middle[0])
            middle = np.vstack([spline([top, (top + first) / 2 + Vector((.05, .02, .02)), first], 14)[:-1], middle])
        parts.append(self.tube(middle, np.linspace(.050, .022, len(middle)) * berry / 26, "stalk", 10))
        reach = np.array([frame @ Vector(c) for c in centres])
        left = (reach[:, 0] - sizes).min() * 100 + self.width / 2
        right = (reach[:, 0] + sizes).max() * 100 + self.width / 2
        low = self.height / 2 - (reach[:, 2] - sizes * 1.15).min() * 100
        print(f"BUNCH seed {seed}: {count} berries, x {left:.0f}-{right:.0f}, down to y {low:.0f}")
        return parts
