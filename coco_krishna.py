#!/usr/bin/env python3
"""
coco_krishna.py - one night, a stone temple, Krishna ji and Coco the cat.

A Blender Python script. Coco brings his devotion to a temple of grey
stone. Krishna ji wakes, colour flows out of his heart into every block,
he plays the flute, they dance, and in the morning all is stone again,
except for one small thing. All of it is made of blocks, in code.
Every shot keeps a calm place on top where song text can go later.

With Blender installed
    blender -b -P coco_krishna.py                    render all frames
    blender -b -P coco_krishna.py -- --still 9.5     one picture
    or open it in the Scripting tab and press Run, then play the timeline

Without Blender, from any Python that the bpy package supports
    pip install bpy numpy
    python coco_krishna.py

Options:  --still SECONDS   --percent SIZE   --quick   --save (.blend)
Then      python add_code_panel.py       joins the frames into the reel
"""
import argparse
import math
import os
import sys
import time
import warnings

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

warnings.filterwarnings("ignore", category=DeprecationWarning)

# ------------------------------------------------------------- settings
BPM = 102                         # speed of the song; every cut is on a beat
BEAT = 60 / BPM
FPS, WIDTH, HEIGHT = 24, 1080, 1200
SAMPLES = 4
TAU = math.tau
SHOTS = (("river", 4), ("enter", 6), ("wake", 6), ("bloom", 4),
         ("flute", 6), ("lotus", 4), ("makhan", 8), ("smile", 4),
         ("raas", 4), ("hug", 6), ("gift", 8), ("dawn", 8))   # in beats
CUTS = [sum(n for _, n in SHOTS[:k]) * BEAT for k in range(len(SHOTS) + 1)]
SECONDS = 40.0                    # exactly 68 beats, 17 bars
RIVER, TEMPLE, GROVE, POND = (Vector((x, 0, 0))
                              for x in (0, 3000, 6000, 9000))

# ------------------------------------------------------------- colours
C = {}


def colour(name, rgb, glow=0.0, jitter=.10):
    """Screen colour 0..255, own light, and how much each block differs."""
    C[name] = len(C) + 1
    PALETTE.append([(v / 255) ** 2.2 for v in rgb] + [glow, jitter])


PALETTE = [[0, 0, 0, 0, 0]]
MATERIAL = {}                     # (living, shiny): made when the film starts
for args in (
        # Krishna ji
        ("skin", (92, 150, 228), 0, .03), ("skin2", (66, 116, 200), 0, .03),
        ("hair", (26, 20, 34), 0, .2), ("white", (250, 248, 244), .1, .02),
        ("eye", (52, 28, 22), 0, 0), ("lip", (226, 84, 104), 0, .03),
        ("gold", (244, 186, 62), .10, .12), ("gold2", (206, 140, 36), 0, .1),
        ("silk", (252, 196, 44), .04, .08), ("silk2", (236, 166, 26), 0, .08),
        ("ruby", (214, 24, 58), .1, .1), ("emerald", (20, 160, 96), .1, .1),
        ("sky", (92, 200, 240), .2, .05), ("bamboo", (196, 122, 56), 0, .12),
        ("plume", (44, 158, 74), 0, .22), ("plume2", (120, 196, 66), 0, .2),
        ("bronze", (196, 128, 44), 0, .1), ("teal", (20, 176, 186), .1, .1),
        ("royal", (30, 48, 172), .1, .1),
        # flowers and trees
        ("rose", (250, 96, 150), .05, .10), ("rose2", (255, 176, 204), 0, .06),
        ("marigold", (255, 142, 24), .06, .14), ("lily", (252, 240, 246), 0,
                                                 .04),
        ("leaf", (40, 124, 70), 0, .24), ("leaf2", (28, 96, 62), 0, .24),
        ("grass", (58, 132, 74), 0, .16), ("grass2", (44, 112, 70), 0, .16),
        ("trunk", (92, 62, 48), 0, .16), ("pad", (30, 110, 74), 0, .1),
        # buildings
        ("stone", (206, 176, 160), 0, .12), ("stone2", (170, 138, 134), 0,
                                             .14),
        ("wall", (126, 56, 92), 0, .16), ("wall2", (104, 42, 82), 0, .16),
        ("marble", (236, 226, 220), 0, .05), ("blue", (34, 74, 160), 0, .10),
        ("aqua", (28, 142, 150), 0, .10), ("velvet", (190, 22, 56), 0, .14),
        ("clay", (164, 86, 50), 0, .1), ("night", (36, 40, 112), 0, .10),
        # lights
        ("flame", (255, 190, 92), 6, 0), ("lamp", (255, 190, 104), 5, 0),
        ("window", (255, 170, 78), 1.7, .1), ("moon", (255, 244, 220), .92, .04),
        ("moon2", (226, 212, 194), .74, .04), ("star", (255, 255, 255), 7, 0),
        ("star2", (170, 200, 255), 7, 0), ("star3", (255, 214, 160), 7, 0),
        # Coco
        ("fur", (240, 158, 76), 0, .10), ("stripe", (194, 112, 50), 0, .10),
        ("honey", (252, 200, 126), 0, .08),
        ("cream", (252, 216, 154), 0, .12), ("pink", (240, 134, 138), 0, .04),
        ("amber", (255, 182, 30), .35, .03), ("black", (20, 14, 14), 0, 0),
        ("shine", (255, 255, 255), 1.5, 0), ("line", (62, 26, 12), 0, .03),
        ("red", (214, 30, 44), 0, .10), ("red2", (164, 18, 34), 0, .10)):
    colour(*args)
PALETTE = np.array(PALETTE)


# ---------------------------------------------------- blocks into meshes
class Nodes:
    """Short words for building a material in code."""

    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()

    def new(self, kind, *links, **values):
        n = self.tree.nodes.new("ShaderNode" + kind)
        for key, v in values.items():
            if hasattr(n, key):
                setattr(n, key, v)
            else:
                n.inputs[key.replace("_", " ")].default_value = v
        for k, v in enumerate(links):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.tree.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def math(self, what, *links):
        return self.new("Math", *links, operation=what).outputs[0]


def block_material(name, shiny=0.0, living=False):
    """All blocks share this: tiny pixels, own light, and living stone.

    A living object has a number called stone. At 1 it is grey rock, at 0
    it has its colours, and in between the colour spreads block by block.
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    tint = n.new("Attribute", attribute_name="tint").outputs["Color"]
    glow = n.new("Attribute", attribute_name="glow").outputs["Fac"]
    base = tint
    if living:
        order = n.new("Attribute", attribute_name="order").outputs["Fac"]
        stone = n.new("Attribute", attribute_type="OBJECT",
                      attribute_name="stone").outputs["Fac"]
        line = n.math("SUBTRACT", 1.0, stone)
        grey = n.math("GREATER_THAN", order, line)
        level = n.new("RGBToBW", tint).outputs[0]
        level = n.math("ADD", n.math("MULTIPLY", n.math("POWER", level, .5),
                                     .34), .10)
        rock = n.new("VectorMath", (.86, .90, 1.0), None, None,
                     operation="SCALE")
        n.tree.links.new(level, rock.inputs["Scale"])
        both = n.new("Mix", grey, data_type="RGBA")
        n.tree.links.new(tint, both.inputs[6])
        n.tree.links.new(rock.outputs[0], both.inputs[7])
        base = both.outputs[2]
        glow = n.math("MULTIPLY", glow, n.math("SUBTRACT", 1.0, grey))
        seam = n.math("COMPARE", order, line, .024)     # where it changes
        busy = n.math("COMPARE", stone, .5, .496)
        seam = n.math("MULTIPLY", n.math("MULTIPLY", seam, busy), 2.4)
    pixel = n.new("Attribute", attribute_name="pixel").outputs["Vector"]
    cell = n.new("VectorMath", pixel, operation="FLOOR").outputs[0]
    grain = n.new("TexWhiteNoise", cell, noise_dimensions="3D")
    grain = n.new("MapRange", grain.outputs["Value"], 0.0, 1.0, .86, 1.10)
    skin = n.new("VectorMath", base, operation="SCALE")
    n.tree.links.new(grain.outputs[0], skin.inputs["Scale"])
    body = n.new("BsdfDiffuse", skin.outputs[0]).outputs[0]
    if shiny:
        gloss = n.new("BsdfAnisotropic", (1, 1, 1, 1), .14).outputs[0]
        edge = n.new("LayerWeight", .28).outputs["Fresnel"]
        edge = n.math("ADD", n.math("MULTIPLY", edge, shiny), .04)
        body = n.new("MixShader", edge, body, gloss).outputs[0]
    light = n.new("Emission", tint, glow).outputs[0]
    if living:
        spark = n.new("Emission", (1.0, .62, .22, 1), seam).outputs[0]
        light = n.new("AddShader", light, spark).outputs[0]
    n.new("OutputMaterial", n.new("AddShader", body, light).outputs[0])
    m.cycles.emission_sampling = "NONE"           # lamps light the rooms
    return m


SIDES = ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))


def build(name, v, size=1.0, pivot=(0, 0, 0), pixels=8, parent=None,
          wake=None, shiny=False, link=True):
    """Turn a box of numbers into a mesh that has only its outer faces.

    wake(points) says when each face gets its colour back, from 0 to 1.
    """
    rng = np.random.default_rng(len(name) + v.size % 97)
    full = np.pad(v, 1)
    points, tints, glows, grid = [], [], [], []
    for axis, s in SIDES:
        open_ = (full != 0) & (np.roll(full, -s, axis) == 0)
        at = np.argwhere(open_)
        if not len(at):
            continue
        kind = full[tuple(at.T)]
        a, b = [k for k in range(3) if k != axis]
        quad = np.zeros((4, 3))
        quad[:, axis] = s > 0
        order = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if (s > 0) == (axis == 1):                # keep normals outside
            order.reverse()
        for k, (p, q) in enumerate(order):
            quad[k, a], quad[k, b] = p, q
        points.append((at[:, None] - 1 + quad[None]).reshape(-1, 3))
        look = PALETTE[kind]
        seed = (at @ (73856093, 19349663, 83492791)) % 9973 / 9973
        light = 1 + look[:, 4] * (2 * seed - 1)
        tints.append(look[:, :3] * light[:, None])
        glows.append(look[:, 3])
        cell = np.zeros((len(at), 4, 3))
        cell[..., 0] = quad[None, :, a] * pixels * .999
        cell[..., 1] = quad[None, :, b] * pixels * .999
        cell[..., 2] = rng.integers(0, 4000, len(at))[:, None] + .5
        grid.append(cell.reshape(-1, 3))
    co = (np.concatenate(points) - pivot) * size
    faces = len(co) // 4
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
    mesh.loops.add(len(co))
    mesh.loops.foreach_set("vertex_index", np.arange(len(co), dtype=np.int32))
    mesh.polygons.add(faces)
    mesh.polygons.foreach_set("loop_start",
                              np.arange(0, len(co), 4, dtype=np.int32))
    tint = np.ones((faces, 4), np.float32)
    tint[:, :3] = np.concatenate(tints)
    mesh.attributes.new("tint", "FLOAT_COLOR", "FACE").data.foreach_set(
        "color", tint.ravel())
    mesh.attributes.new("glow", "FLOAT", "FACE").data.foreach_set(
        "value", np.concatenate(glows).astype(np.float32))
    mesh.attributes.new("pixel", "FLOAT_VECTOR", "CORNER").data.foreach_set(
        "vector", np.concatenate(grid).astype(np.float32).ravel())
    middle = co.reshape(-1, 4, 3).mean(axis=1)
    late = np.full(faces, .5) if wake is None else wake(middle)
    late = np.clip(late + rng.uniform(-.06, .06, faces), .012, .985)
    mesh.attributes.new("order", "FLOAT", "FACE").data.foreach_set(
        "value", late.astype(np.float32))
    mesh.update()
    mesh.validate()
    mesh.materials.append(MATERIAL[wake is not None, shiny])
    return add_object(name, mesh, parent) if link else mesh


def add_object(name, data=None, parent=None, at=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.parent = parent
    o["stone"] = 0.0
    if at is not None:
        o.location = at
    return o


# --------------------------------------------------------------- puppets
class Vox:
    """A small box of voxels to carve from: x right, y up, z backwards."""

    def __init__(self, w, h, d):
        self.v = np.zeros((w, h, d), np.uint8)

    def box(self, x0, y0, z0, x1, y1, z1, m):
        self.v[max(0, x0):x1, max(0, y0):y1, max(0, z0):z1] = C[m] if m else 0
        return self

    def soft(self, x0, y0, z0, x1, y1, z1, m, cut=1):
        """A box with trimmed edges, so that it looks plump."""
        g = np.indices(self.v.shape)
        n, inside = 0, True
        for a, p, q in zip(g, (x0, y0, z0), (x1, y1, z1)):
            inside = inside & (a >= p) & (a < q)
            n = n + np.maximum(0, cut - np.minimum(a - p, q - 1 - a))
        self.v[inside & (n <= cut)] = C[m]
        return self

    def fluff(self, amount, seed):
        """Tufts of hair on the surface: Persian fur, block by block."""
        rng, v = np.random.default_rng(seed), self.v
        new, hair = v.copy(), [C["fur"], C["stripe"], C["cream"], C["honey"]]
        for axis in range(3):
            for s in (-1, 1):
                near = np.roll(v, s, axis)
                ok = (v == 0) & (new == 0) & np.isin(near, hair) \
                    & (rng.random(v.shape) < amount)
                new[ok] = near[ok]
        self.v = new
        return self

    def build(self, name, pivot, size=1.0, parent=None, start=None, pace=.02,
              **more):
        """Hand it to Blender, where y is depth and z is up.

        start and pace tell when its stone wakes, counted from the pivot.
        """
        wake = None if start is None else (
            lambda p: start + pace * np.linalg.norm(p, axis=1))
        return build(name, self.v.transpose(0, 2, 1), size,
                     (pivot[0], pivot[2], pivot[1]), 1, parent, wake, **more)


def make_head(mood):
    """Round Persian head with small ears, big cheeks and a strict look."""
    h = Vox(30, 26, 17)
    h.soft(6, 2, 4, 24, 15, 15, "fur", 2)
    h.soft(4, 1, 6, 26, 9, 13, "fur", 2)
    for s in (0, 1):                              # ears
        for y, a, b in ((13, 1, 5), (14, 0, 5), (15, -1, 4), (16, -1, 2),
                        (17, -2, 0)):             # small, and pointing out
            x0, x1 = (5 + a, 5 + b) if s == 0 else (25 - b, 25 - a)
            h.box(x0, y, 8, x1, y + 1, 11, "fur")
            if y in (14, 15):
                h.box(x0 + 1, y, 8, x1 - 1, y + 1, 9, "pink")
    for x, y in ((10, 12), (12, 11), (14, 12), (15, 12), (17, 11), (19, 12)):
        h.box(x, y, 4, x + 1, 15, 9, "stripe")    # the dark M on his brow
    for y in (3, 5, 7):
        h.box(4, y, 7, 7, y + 1, 11, "stripe")
        h.box(23, y, 7, 26, y + 1, 11, "stripe")
    h.fluff(.15, 3)
    h.v[6:24, :14, :4] = 0
    h.v[8:22, 7:12, 4] = C["fur"]
    h.soft(10, 2, 2, 20, 7, 5, "honey", 1)
    h.box(12, 9, 4, 13, 12, 5, "stripe").box(17, 9, 4, 18, 12, 5, "stripe")
    h.box(14, 6, 1, 16, 7, 3, "pink")
    if mood == "happy":                           # an open smile
        h.box(12, 4, 2, 18, 5, 3, "line")
        h.box(13, 2, 2, 17, 4, 3, "line")
        h.box(14, 2, 2, 16, 3, 3, "pink")
        h.box(11, 5, 2, 12, 6, 3, "line").box(18, 5, 2, 19, 6, 3, "line")
    elif mood == "wow":                           # a small, round mouth
        h.box(13, 2, 2, 17, 5, 3, "line")
        h.box(14, 3, 2, 16, 4, 3, "pink")
    else:
        h.box(12, 4, 2, 14, 5, 3, "line")
        h.box(16, 4, 2, 18, 5, 3, "line")
        h.box(14, 5, 2, 16, 6, 3, "line")
    for s in (0, 1):                              # eyes of 4 x 4 pixels
        x = 8 if s == 0 else 18
        if mood == "happy":                       # ^ ^
            h.box(x - 1, 7, 3, x + 5, 12, 4, 0).box(x, 7, 4, x + 4, 11, 5,
                                                    "fur")
            h.box(x - 1, 8, 4, x + 1, 10, 5, "black")
            h.box(x + 3, 8, 4, x + 5, 10, 5, "black")
            h.box(x, 9, 4, x + 4, 11, 5, "black")
            h.box(x + 1, 8, 4, x + 3, 10, 5, "fur")
        elif mood == "blink":
            h.box(x, 8, 4, x + 4, 9, 5, "line")
        else:
            h.box(x, 7, 4, x + 4, 11, 5, "amber")
            h.box(x + 1, 7, 4, x + 3, 11, 5, "black")
            h.box(x + 1, 10, 4, x + 2, 11, 5, "shine")
            if mood == "calm":                    # the famous Coco brow
                h.box(x, 11, 4, x + 4, 12, 5, "line")
                h.box(x + (3 if s == 0 else 0), 10, 4,
                      x + (4 if s == 0 else 1), 11, 5, "line")
    for y, n in ((3, 5), (5, 6)):                 # whiskers
        for x0, x1 in ((7 - n, 6), (24, 23 + n)):
            h.box(x0, y, 5, x1, y + 1, 6, "cream")
    return h


class Coco:
    """Coco as a little puppet that can sit, dance and walk."""

    MOODS = ("calm", "blink", "wow", "happy")

    def __init__(self, feather):
        self.root = add_object("Coco")
        body = Vox(26, 26, 24)
        body.soft(4, 0, 6, 22, 11, 22, "fur", 3)
        body.soft(7, 5, 5, 19, 21, 18, "fur", 3)
        for y in (4, 8, 12, 16):                  # stripes on his back
            band = body.v[:, y:y + 2, 9:]
            band[band == C["fur"]] = C["stripe"]
        body.soft(6, 5, 3, 20, 20, 10, "honey", 3)
        for x in (1, 18):                         # hind paws
            body.soft(x, 0, 4, x + 7, 7, 14, "fur", 2)
            body.box(x + 1, 0, 4, x + 6, 2, 6, "honey")
        self.sitting = [body.fluff(.30, 7).build("Coco body", (13, 0, 13), 1,
                                                 self.root)]
        leg = Vox(8, 11, 8).soft(1, 1, 1, 7, 11, 7, "fur", 1)
        leg = leg.box(1, 1, 1, 7, 3, 7, "honey").fluff(.12, 2)
        self.paws = [leg.build("Coco paw", (4, 10.5, 4), 1, self.root)
                     for _ in range(2)]
        for s, o in zip((-1, 1), self.paws):
            o.location = (3.7 * s, -7.5, 11)
        body = Vox(20, 18, 28).soft(3, 3, 2, 17, 16, 26, "fur", 2)
        for z in range(9, 25, 4):                 # the body for walking
            body.box(3, 8, z, 17, 16, z + 2, "stripe")
            body.box(6, 5, z, 14, 13, z + 2, "fur")
        body.soft(2, 1, 0, 18, 16, 9, "fur", 2)
        body.soft(4, 1, 0, 16, 13, 5, "honey", 1)
        self.long = body.fluff(.30, 1).build("Coco long", (10, 0, 14), 1,
                                             self.root)
        self.legs = [leg.build("Coco leg", (4, 10.5, 4), 1, self.root)
                     for _ in range(4)]
        self.neck = add_object("Coco neck", parent=self.root)
        self.heads = {m: make_head(m).build(f"Coco {m}", (15, 3, 10), 1,
                                            self.neck) for m in self.MOODS}
        scarf = make_scarf()
        self.scarf = scarf.build("Coco scarf", (12, 9.5, 10.5), 1.06,
                                 self.root)
        self.gift = add_object("Coco feather", feather, self.neck)
        self.gift.location = (5.5, -1, 13)
        self.gift.rotation_quaternion = spin(0, 6, 16)
        self.tail, last = [], self.root
        for k, m in enumerate(("fur", "stripe", "fur", "stripe", "cream")):
            t = Vox(11, 11, 10).soft(2, 2, 0, 9, 9, 10, m, 1).fluff(.34, k)
            t = t.build("Coco tail", (5.5, 5.5, 1), .94, last)
            self.tail.append(t)
            last = t

    def pose(self, at, turn, size, mood, t, paws=(0, 0), head=(0, 0, 0),
             wag=16, curl=21, walk=None, scarf=True, gift=False):
        """Set everything about him for one moment.

        walk is None while he sits; otherwise it counts his steps.
        """
        self.root.location, self.root.rotation_quaternion = at, turn
        self.root.scale = (size,) * 3
        show(self.gift, .62 * gift)
        show(self.scarf, 1.0 * scarf)
        for m, o in self.heads.items():
            show(o, m == mood)
        for o in (*self.sitting, *self.paws):
            show(o, walk is None)
        for o in (self.long, *self.legs):
            show(o, walk is not None)
        self.neck.rotation_quaternion = spin(*head)
        for s, leg, up in zip((1, -1), self.paws, paws):
            leg.rotation_quaternion = spin(0, -up, .32 * up * s)
        if walk is None:
            self.neck.location, self.scarf.location = (0, -2.4, 18.6), \
                (0, -1.4, 17.4)
            first, lift = (0, 8, 4), 14
        else:
            w = walk * TAU
            bob = abs(math.sin(w)) * 1.4
            self.neck.location, self.scarf.location = (0, -10, 17 + bob), \
                (0, -8, 16.5 + bob)
            self.long.location = (0, 0, 7 + bob)
            for leg, (x, y, p) in zip(self.legs, (
                    (-4.4, -8, 0), (4.4, -8, .5), (-4.4, 9, .5),
                    (4.4, 9, 0))):
                a = w + p * TAU
                leg.location = (x, y, 10 + 1.8 * max(0, math.cos(a)))
                leg.rotation_quaternion = spin(0, -30 * math.sin(a))
            first, lift = (0, 11, 19 + bob), 46
        swing = wag * math.sin(t * 3.2)
        for k, o in enumerate(self.tail):
            o.location = first if k == 0 else (0, 7.4, 0)
            o.rotation_quaternion = spin(swing * (.5 if k == 0 else .55),
                                         curl if k else lift)

    def parts(self):
        return [self.root, self.neck, self.scarf, self.gift, self.long,
                *self.sitting, *self.legs, *self.heads.values(), *self.paws,
                *self.tail]


def make_scarf():
    scarf = Vox(24, 15, 22).soft(2, 8, 2, 22, 12, 20, "red", 3)
    for x in range(3, 22, 5):
        band = scarf.v[x:x + 2, 8:12]
        band[band > 0] = C["red2"]
    return scarf.box(5, 0, 1, 10, 9, 3, "red").box(5, 3, 1, 10, 5, 3, "red2")


def make_makhan(neck):
    """A clay pot on a rope, and all the butter that is in it."""
    rope = Vox(3, 90, 3).box(1, 0, 1, 2, 90, 2, "bamboo")
    for y in range(4, 90, 9):                     # flowers on the rope
        rope.box(0, y, 0, 3, y + 2, 3, "marigold" if y % 2 else "rose")
    rope = rope.build("Makhan rope", (1.5, 90, 1.5), .07)
    pot = Vox(24, 22, 24)
    x, z = np.meshgrid(np.arange(24) - 11.5, np.arange(24) - 11.5,
                       indexing="ij")
    far = np.hypot(x, z)
    for y, r in enumerate((6, 8, 9.6, 10.7, 11.4, 11.8, 11.8, 11.6, 11, 10.2,
                           9, 7.6, 6.4, 6.2, 7.4, 8.2, 8.2)):
        pot.v[:, y][far < r] = C["clay"]
        if y in (4, 9):                           # two painted rings
            pot.v[:, y][far < r] = C["lily"]
        if y in (6, 7):                           # and dots between them
            a = np.arctan2(z, x) * 14 / TAU
            pot.v[:, y][(far < r) & (a % 1 < .5)] = C["gold"]
        if y > 13:
            pot.v[:, y][far < 6] = C["white"]
    pot.soft(6, 15, 6, 18, 20, 18, "white", 3)    # it is very full
    pot = pot.build("Makhan pot", (12, 16, 12), .07, rope)
    blob = Vox(16, 13, 16).soft(1, 1, 1, 15, 9, 15, "white", 4)
    blob = blob.soft(4, 6, 4, 11, 13, 11, "white", 3)
    blob = blob.build("Makhan", (8, 5, 8), .07)
    hat = Vox(24, 15, 16).soft(3, 5, 1, 21, 10, 15, "white", 3)
    hat.soft(6, 8, 4, 16, 14, 12, "white", 3)
    for x, y in ((4, 2), (7, 4), (16, 3), (19, 1)):          # drops run down
        hat.box(x, y, 1, x + 2, 7, 3, "white")
    hat = hat.build("Makhan hat", (12, 5, 9.5), 1, neck)
    beard = Vox(14, 5, 3).box(1, 2, 0, 6, 4, 3, "white")
    beard.box(8, 2, 0, 13, 4, 3, "white").box(0, 1, 1, 3, 3, 3, "white")
    beard = beard.box(11, 1, 1, 14, 3, 3, "white").build(
        "Makhan beard", (7, 2, 1), 1, neck)
    one = Vox(1, 1, 1).box(0, 0, 0, 1, 1, 1, "white")
    return [rope, pot, blob, hat, beard,
            *[one.build("Makhan bit", (.5, .5, .5)) for _ in range(60)]]


def make_feather():
    """A peacock feather: green barbs around a deep blue eye."""
    f = Vox(17, 40, 2)
    for y in range(3, 32):                        # barbs, pointing upwards
        w = min(6, 1 + y // 4)
        for k in range(1, w + 1):
            m = "plume" if (y + k) % 3 else "plume2"
            if (y - k) % 5 or k < w - 1:
                f.box(8 - k, y, 1, 9 - k, y + 1, 2, m)
                f.box(8 + k, y, 1, 9 + k, y + 1, 2, m)
    g = np.indices((17, 40))
    for r, m, z in ((8.3, "plume2", 1), (7.2, "bronze", 1), (5.7, "gold", 1),
                    (4.6, "teal", 0), (3.0, "royal", 0)):
        d = np.hypot(g[0] - 8, (g[1] - 30.5 + .3 * (6 - r)) * .86)
        f.v[..., z][d < r] = C[m]
        f.v[..., 1][d < r] = C[m]
    f.box(8, 0, 1, 9, 24, 2, "cream")
    return f


# ----------------------------------------------------------- Krishna ji
def make_face(mood):
    """A gentle blue face, long eyes, tilak, and black curls."""
    h = Vox(30, 32, 26)
    h.soft(4, 8, 6, 26, 30, 23, "hair", 3)
    for x, y, z in ((3, 6, 9), (2, 11, 11), (3, 1, 11), (23, 6, 9),
                    (24, 11, 11), (23, 1, 11)):   # curls on the shoulders
        h.soft(x, y, z, x + 5, y + 7, z + 7, "hair", 1)
    h.soft(6, 0, 18, 24, 12, 24, "hair", 2)
    h.soft(6, 8, 3, 24, 28, 20, "skin", 3)
    h.v[7:23, 9:26, 3] = C["skin"]
    for x, y in ((7, 9), (7, 10), (8, 9), (22, 9), (22, 10), (21, 9)):
        h.v[x, y, 3] = 0
    h.box(6, 26, 3, 24, 28, 5, "hair")
    h.box(14, 15, 2, 16, 18, 3, "skin2")          # nose
    for s in (0, 1):
        def eye(a, y0, b, y1, m):
            a, b = (a, b) if s == 0 else (30 - b, 30 - a)
            h.box(a, y0, 3, b, y1, 4, m)
        if mood == "rest":                        # eyes lowered in peace
            eye(8, 18, 12, 19, "hair")
            eye(7, 19, 8, 20, "hair")
            eye(12, 19, 13, 20, "hair")
            eye(8, 19, 12, 21, "skin2")
        else:
            eye(8, 17, 13, 21, "white")
            eye(9, 17, 12, 21, "eye")
            eye(10, 19, 11, 21, "shine")
            eye(7, 21, 13, 22, "hair")
            eye(6, 20, 8, 21, "hair")
        eye(8, 24, 13, 25, "hair")                # brows
        eye(7, 23, 8, 24, "hair")
        eye(5, 12, 6, 17, "gold")                 # ear rings
        eye(8, 13, 10, 14, "lip" if mood == "smile" else "skin2")
        eye(4, 10, 6, 13, "gold")
        eye(13, 20, 14, 26, "gold")               # tilak
    h.box(13, 19, 3, 17, 20, 4, "gold").box(14, 20, 3, 16, 24, 4, "ruby")
    if mood == "smile":
        h.box(12, 11, 3, 18, 13, 4, "lip").box(11, 12, 3, 12, 14, 4, "lip")
        h.box(18, 12, 3, 19, 14, 4, "lip").box(13, 12, 3, 17, 13, 4, "white")
    else:
        h.box(13, 11, 3, 17, 12, 4, "lip")
        h.box(12, 12, 3, 13, 13, 4, "lip").box(17, 12, 3, 18, 13, 4, "lip")
    return h


class Krishna:
    """Krishna ji: crown, feather, yellow silk, garland and flute."""

    MOODS = ("rest", "open", "smile")
    UPPER, FORE = 11.0, 12.5

    def __init__(self, feather):
        self.all = []
        self.root = add_object("Krishna")
        self.hips = add_object("Krishna hips", parent=self.root)

        def add(vox, name, pivot, parent, start, pace=.012, at=(0, 0, 0)):
            o = vox.build("Krishna " + name, pivot, 1, parent, start, pace)
            o.location = at
            self.all.append(o)
            return o

        v = Vox(24, 12, 16).soft(2, 0, 2, 22, 11, 14, "silk", 2)
        for x in range(3, 22, 3):
            v.v[x][v.v[x] > 0] = C["silk2"]
        v.soft(1, 8, 1, 23, 12, 15, "ruby", 2)    # belt with a jewel
        v.box(3, 9, 1, 21, 10, 2, "gold").box(10, 8, 0, 14, 12, 2, "gold")
        v.box(11, 9, 0, 13, 11, 1, "emerald")
        add(v, "waist", (12, 6, 8), self.hips, .20)
        v = Vox(9, 22, 2).box(1, 3, 0, 8, 22, 2, "silk")
        v.box(0, 0, 0, 9, 3, 2, "ruby").box(0, 3, 0, 9, 4, 2, "gold")
        v.box(4, 4, 0, 5, 20, 1, "silk2")
        self.sash = add(v, "sash", (4.5, 21, 1), self.hips, .34, .016,
                        (0, -7.6, 2))
        self.legs = []
        for s in (-1, 1):                         # silk to the calf, anklets
            v = Vox(13, 28, 15).soft(1, 7, 1, 12, 28, 13, "silk", 2)
            for x in (3, 6, 9):
                w = v.v[x, 7:]
                w[w == C["silk"]] = C["silk2"]
            v.soft(0, 6, 0, 13, 10, 14, "ruby", 2)
            v.soft(0, 6, 0, 13, 7, 14, "gold", 2)
            v.box(3, 0, 4, 10, 6, 12, "skin").box(2, 3, 3, 11, 5, 13, "gold")
            v.soft(3, 0, 0, 10, 3, 12, "skin", 1)
            self.legs.append(add(v, "leg", (6.5, 27, 7), self.hips, .40, .015,
                                 (5 * s, 0, -2)))
        self.chest = add_object("Krishna chest", parent=self.hips)
        self.chest.location = (0, 0, 5)
        v = Vox(26, 24, 14).soft(5, 0, 2, 21, 21, 12, "skin", 2)
        v.soft(3, 11, 2, 23, 21, 12, "skin", 2)
        v.soft(2, 15, 2, 24, 21, 12, "skin", 2)
        v.box(10, 20, 4, 16, 24, 10, "skin")
        for k in range(21):                       # the yellow cloth
            x = 5 + k * 3 // 4
            v.box(x, 20 - k, 1, x + 4, 21 - k, 2, "silk")
            v.box(x, 20 - k, 12, x + 4, 21 - k, 13, "silk")
        v.box(7, 17, 1, 19, 19, 2, "gold").box(9, 15, 1, 17, 17, 2, "gold")
        v.box(12, 13, 0, 14, 16, 2, "ruby").box(5, 19, 2, 21, 20, 3, "gold")
        add(v, "torso", (13, 0, 7), self.chest, .02, .008)
        v = Vox(26, 40, 4)                        # the forest garland
        beads = ("rose", "lily", "emerald", "marigold", "lily", "ruby")
        for k in range(33):
            a = math.pi * k / 32
            x, y = 13 - 8.6 * math.cos(a), 38 - 36 * math.sin(a) ** .85
            x, y = int(round(x)) - 1, int(max(0, y - 1))
            v.box(x, y, 0, x + 3, y + 3, 3, beads[k % 6])
        self.mala = add(v, "garland", (13, 38, 3), self.chest, .10, .010,
                        (0, -5.4, 20))
        self.arms = []
        for s in (-1, 1):
            v = Vox(9, 14, 9).soft(1, 1, 1, 8, 14, 8, "skin", 2)
            v.soft(0, 6, 0, 9, 9, 9, "gold", 2).box(4, 6, 0, 5, 9, 1, "ruby")
            up = add(v, "arm", (4.5, 12, 4.5), self.chest, .16, .010)
            v = Vox(9, 17, 9).soft(1, 4, 1, 8, 17, 8, "skin", 2)
            v.soft(0, 6, 0, 9, 9, 9, "gold", 2)
            v.soft(1, 0, 2, 8, 6, 7, "skin", 1)
            for x in (2, 4, 6):                   # fingers
                v.box(x, 0, 1, x + 1, 4, 2, "skin2")
            low = add(v, "forearm", (4.5, 15, 4.5), self.chest, .26, .012)
            self.arms.append((up, low))
        self.neck = add_object("Krishna neck", parent=self.chest)
        self.neck.location = (0, -.5, 22)
        self.heads = {m: add(make_face(m), m, (15, 8, 13), self.neck, .28,
                             .012) for m in self.MOODS}
        v = Vox(32, 24, 28)                       # crown in three steps
        v.soft(3, 0, 2, 29, 5, 25, "gold", 3)
        v.soft(5, 5, 4, 27, 9, 23, "gold2", 3)
        v.soft(7, 8, 6, 25, 13, 21, "gold", 3)
        v.soft(11, 12, 9, 21, 17, 18, "gold2", 2)
        v.soft(14, 17, 12, 18, 21, 16, "ruby", 1)
        for k, x in enumerate(range(4, 27, 4)):
            v.box(x, 5, 2, x + 2, 7, 4, "gold")
            v.box(x, 2, 1, x + 2, 4, 2, ("ruby", "emerald", "sky")[k % 3])
        v.box(14, 1, 0, 18, 6, 3, "gold").box(15, 2, 0, 17, 5, 1, "sky")
        v.v[8:24, 0:4, 6:21] = 0
        add(v, "crown", (16, 0, 13.5), self.neck, .52, .014, (0, -1, 17.4))
        self.plume = add_object("Krishna feather", feather, self.neck,
                                (5, -8, 26))
        self.plume.rotation_quaternion = spin(0, -6, 18)
        self.all.append(self.plume)
        v = Vox(44, 3, 3).box(0, 0, 0, 44, 3, 3, "bamboo")
        for x in (1, 14, 30, 41):
            v.box(x, 0, 0, x + 2, 3, 3, "gold" if x in (1, 41) else "ruby")
        for x in range(17, 40, 4):
            v.box(x + 1, 2, 1, x + 2, 3, 2, "black")
        self.flute = add(v, "flute", (6, 1.5, 1.5), self.chest, .60, .008)
        self.scarf = make_scarf().build("Krishna scarf", (12, 9.5, 10.5), 1.08,
                                        self.chest)
        self.scarf.location = (0, -1.6, 21.6)

    def reach(self, side, hand, out=(0, 0, 0)):
        """Bend one arm so that its hand arrives where it should."""
        up, low = self.arms[(side + 1) // 2]
        a = Vector((10.5 * side, 0, 18.5))
        b = Vector(hand)
        d = b - a
        far = min(d.length, self.UPPER + self.FORE - .4)
        b = a + d.normalized() * far
        x = (self.UPPER ** 2 - self.FORE ** 2 + far ** 2) / (2 * far)
        bend = Vector((side * .8, .35, -.7)) + Vector(out)
        bend -= bend.dot(d.normalized()) * d.normalized()
        elbow = a + d.normalized() * x + bend.normalized() * math.sqrt(
            max(0, self.UPPER ** 2 - x * x))
        up.location, low.location = a, elbow
        up.rotation_quaternion = (elbow - a).to_track_quat("-Z", "Y")
        low.rotation_quaternion = (b - elbow).to_track_quat("-Z", "Y")

    def pose(self, at, turn, size, mood, t, arms="flute", head=(0, 0, 0),
             stone=0.0, cross=1.0, scarf=False, sway=1.0, hands=None):
        """Set everything about him for one moment."""
        self.root.location, self.root.rotation_quaternion = at, turn
        self.root.scale = (size,) * 3
        s = sway * math.sin(t * TAU / BEAT / 4)
        self.hips.location = (1.2 * s, 0, 29)
        self.hips.rotation_quaternion = spin(0, 0, 3 * cross + 2 * s)
        self.chest.rotation_quaternion = spin(3 * s, 0, -5 * cross - 4 * s)
        self.neck.rotation_quaternion = spin(head[0], head[1],
                                             head[2] + 3 * cross + 3 * s)
        self.sash.rotation_quaternion = spin(0, 2, 3 * s)
        self.mala.rotation_quaternion = spin(0, 0, 2 * cross + 3 * s)
        left, right = self.legs
        left.location, right.location = (-5, 0, -2), (5, -3.5 * cross, -2)
        left.rotation_quaternion = spin(6, 0, -3 * cross - 2 * s)
        right.rotation_quaternion = spin(-10 * cross, 4 * cross,
                                         19 * cross - 2 * s)
        for m, o in self.heads.items():
            show(o, m == mood)
        show(self.scarf, 1.0 * scarf)
        show(self.flute, arms != "open")
        if arms == "flute":                       # both hands on the flute
            self.flute.location = (1.5, -14.6, 26.2)
            self.flute.rotation_quaternion = spin(186, 0, 6)
            self.reach(-1, (-20, -15, 23.6), (-.4, 0, 0))
            self.reach(1, (-8, -16.5, 23.4), (.6, 0, 0))
        elif arms == "low":                       # flute at his side
            self.flute.location = (-15, -8, 8)
            self.flute.rotation_quaternion = spin(0, 0, 68)
            self.reach(-1, (-15, -7, 5))
            self.reach(1, (15, -6, 4))
        if hands:
            self.reach(-1, hands[0])
            self.reach(1, hands[1])
        for o in self.all:
            o["stone"] = float(stone)

    def parts(self):
        return [self.root, self.hips, self.chest, self.neck, self.scarf,
                *self.all]


# --------------------------------------------------------------- helpers
def show(o, size):
    """Objects are hidden by making them too small to see."""
    o.scale = (max(1e-4, float(size)),) * 3


def place(o):
    """Where a part of a puppet is in the world, and how it is turned."""
    m = Matrix.LocRotScale(o.location, o.rotation_quaternion, o.scale)
    while o.parent:
        o = o.parent
        m = Matrix.LocRotScale(o.location, o.rotation_quaternion, o.scale) @ m
    return m.decompose()


def spin(yaw=0.0, pitch=0.0, roll=0.0):
    """Turn around the up axis, then nod, then tilt (degrees)."""
    q = Quaternion((0, 0, 1), math.radians(yaw))
    q = q @ Quaternion((1, 0, 0), math.radians(pitch))
    return q @ Quaternion((0, 1, 0), math.radians(roll))


def ease(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- places
def wave(p, seed, size):
    """Smooth random hills over points p, about -1..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(p.shape[:-1])
    for _ in range(12):
        f = rng.normal(size=p.shape[-1])
        f *= size * rng.uniform(.6, 2.0) / np.linalg.norm(f)
        out += np.sin(p @ f + rng.uniform(0, TAU)) / 12 ** .5
    return out


def copies(mesh, places, parent=None, seed=3):
    """Many objects that share one mesh; places holds (x, y, z, size)."""
    rng = np.random.default_rng(seed)
    out = []
    for x, y, z, s in places:
        o = add_object(mesh.name, mesh, parent, (x, y, z))
        o.rotation_quaternion = spin(rng.uniform(0, 360))
        o.scale = (s,) * 3
        out.append(o)
    return out


def make_stars(centre, seed, count=900):
    """Far little cubes, sprinkled over the upper half of the sky."""
    rng = np.random.default_rng(seed)
    root = add_object("Stars", at=centre)
    for name, part in (("star", .6), ("star2", .22), ("star3", .18)):
        n = int(count * part)
        d = rng.normal(size=(n, 3))
        d[:, 2] = np.abs(d[:, 2]) - .1
        d /= np.linalg.norm(d, axis=1)[:, None]
        at = d * rng.uniform(700, 900, (n, 1))
        size = rng.choice((1.3, 1.9, 2.8, 4.0), n, p=(.48, .33, .15, .04))
        cube = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5)
                         for z in (-.5, .5)])
        quads = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
                          (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        co = (at[:, None] + cube[None] * size[:, None, None]).reshape(-1, 3)
        f = (np.arange(n)[:, None, None] * 8 + quads[None]).reshape(-1, 4)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(co.tolist(), [], f.tolist())
        rgb = (*PALETTE[C[name], :3], 1)
        mesh.attributes.new("tint", "FLOAT_COLOR", "FACE").data.foreach_set(
            "color", np.tile(rgb, len(f)).astype(np.float32))
        mesh.attributes.new("glow", "FLOAT", "FACE").data.foreach_set(
            "value", np.repeat(rng.uniform(1, 6, n), 6).astype(np.float32))
        mesh.materials.append(MATERIAL[False, False])
        add_object(name, mesh, root)
    return root


def make_moon(at, r=22, size=1.0):
    """A big, round, blocky full moon."""
    g = np.indices((2 * r + 1, 1, 2 * r + 1)).astype(float) - r
    p = np.stack([g[0], g[2]], -1) / r
    v = np.where(wave(p, 4, 4) > .5, C["moon2"], C["moon"])
    v = np.where(np.hypot(g[0], g[2]) <= r + .3, v, 0).astype(np.uint8)
    build("Moon", v, size, (r + .5, .5, r + .5), 2).location = at


def make_water(name, at, size=400):
    """A still, dark river that mirrors the lights."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    where = n.new("NewGeometry").outputs["Position"]
    where = n.new("VectorMath", where, (.5, 1.6, 1), operation="MULTIPLY")
    ripple = n.new("TexNoise", where.outputs[0], Scale=.55, Detail=2.0)
    bump = n.new("Bump", Strength=.10, Distance=.3)
    n.tree.links.new(ripple.outputs[0], bump.inputs["Height"])
    deep = n.new("BsdfDiffuse", (.004, .012, .05, 1)).outputs[0]
    gloss = n.new("BsdfAnisotropic", (.8, .9, 1, 1), .06)
    n.tree.links.new(bump.outputs[0], gloss.inputs["Normal"])
    edge = n.new("LayerWeight", .30).outputs["Fresnel"]
    edge = n.math("ADD", n.math("MULTIPLY", edge, .75), .12)
    n.new("OutputMaterial", n.new("MixShader", edge, deep,
                                  gloss.outputs[0]).outputs[0])
    s = size / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [],
                     [(0, 1, 2, 3)])
    mesh.materials.append(m)
    return add_object(name, mesh, at=at)


def make_lotus(petals, r, tall, heart=.42):
    """Rings of petals, white at the heart and rose at the tips."""
    n = 2 * r + 5
    g = np.indices((n, n, tall + 4)).astype(float)
    x, y, z = g[0] - n / 2 + .5, g[1] - n / 2 + .5, g[2]
    d, a = np.hypot(x, y), np.arctan2(y, x)
    v = np.zeros(d.shape, np.uint8)
    for ring, (size, up, turn_) in enumerate(((1.0, .45, 0), (.80, .75, .5),
                                              (.60, 1.0, 0))):
        wing = np.abs(np.cos((a * petals / 2) + turn_ * math.pi))
        edge = r * size * (.62 + .38 * wing ** .7)
        bowl = tall * up * (np.minimum(d / (r * size), 1.1)) ** 2.4
        petal = (d < edge) & (np.abs(z - bowl) < 1.1)
        tip = d / edge
        kind = np.where(tip > .84, C["rose"], np.where(tip > .60, C["rose2"],
                                                       C["lily"]))
        v[petal] = kind[petal]
    v[(d < r * .52) & (z < tall * heart)] = C["gold"]
    v[(d < r * .46) & (z < tall * heart + 1) & (z >= tall * heart)] = C["silk2"]
    return v, tall * heart + 1


def make_diya():
    """A clay lamp on a leaf, with one small flame."""
    v = np.zeros((13, 13, 12), np.uint8)
    x, y = np.indices((13, 13)) - 6
    d = np.hypot(x, y)
    v[d < 6.4, 0] = C["pad"]
    v[(d < 4.4), 1] = C["clay"]
    v[(d < 5.0) & (d > 3.0), 2] = C["clay"]
    v[(d < 3.2), 2] = C["gold"]
    v[6, 6, 3:9] = C["flame"]
    v[5:8, 6, 4:6] = v[6, 5:8, 4:6] = C["flame"]
    return build("Diya", v, .1, (6.5, 6.5, 0), 1, link=False)


def spire(v, cx, cy, z0, w, h, kinds=("stone", "stone2")):
    """One curved temple tower with ribs, rings and a golden top."""
    x, y = np.indices(v.shape[:2])
    x, y = np.abs(x - cx), np.abs(y - cy)
    for z in range(h):
        k = z / h
        half = w * (1 - k ** 1.9) ** .72 + .6
        half += .7 if z % 5 == 0 else 0
        near = np.maximum(x, y) + .34 * np.minimum(x, y)
        rib = ((x // 2 + y // 2) % 2 == 0)
        inside = near < half
        v[..., z0 + z][inside] = C[kinds[0]]
        v[..., z0 + z][inside & ~rib] = C[kinds[1]]
    for z, r in ((0, 2.6), (1, 3.4), (2, 2.6), (3, 1.3), (4, 1.3), (5, .7),
                 (6, .7)):
        v[..., z0 + h - 1 + z][np.hypot(x, y) < r] = C["gold"]


def make_temple():
    """The temple across the river, with lit doors."""
    v = np.zeros((92, 46, 84), np.uint8)
    for k in range(5):                            # steps down to the water
        v[4 + 2 * k:88 - 2 * k, 2 * k:46, k] = C["stone" if k % 2 else
                                                 "stone2"]
    v[14:78, 12:44, 5:22] = C["stone"]
    v[14:78, 12:44, [9, 15, 20]] = C["stone2"]
    v[12:80, 11:45, 21:23] = C["stone2"]
    v[38:54, 8:44, 5:26] = C["stone"]
    v[36:56, 7:45, 26:28] = C["stone2"]
    for x in (20, 30, 62, 72):                    # windows
        v[x - 2:x + 2, 12, 8:15] = C["window"]
        v[x - 1:x + 1, 12, 15] = C["window"]
    v[42:50, 8:10, 5:17] = C["window"]
    v[43:49, 8:10, 17:19] = C["window"]
    for x in (38, 41, 50, 53):                    # pillars of the porch
        v[x:x + 1, 7, 5:26] = C["marble"]
    spire(v, 46, 28, 27, 13, 42)
    for x, y, w, h in ((24, 26, 8, 25), (68, 26, 8, 25), (16, 18, 4, 14),
                       (76, 18, 4, 14), (46, 13, 6, 13)):
        spire(v, x, y, 22 if y != 13 else 27, w, h)
    return v


def tree(seed, r=7, trunk=11):
    """A round, dark tree with a few warm lanterns."""
    rng = np.random.default_rng(seed)
    n, h = 2 * r + 9, trunk + 2 * r + 2
    v = np.zeros((n, n, h), np.uint8)
    c = n // 2
    for z in range(trunk + 3):
        w = 2 if z < 2 else 1
        v[c - w:c + w, c - w:c + w, z] = C["trunk"]
    g = np.indices(v.shape).astype(float)
    for _ in range(9):
        a, d = rng.uniform(0, TAU), rng.uniform(.2, .62) * r
        x, y = c + math.cos(a) * d, c + math.sin(a) * d
        z, q = trunk + r * rng.uniform(.5, 1.2), r * rng.uniform(.45, .68)
        near = np.sqrt((g[0] - x) ** 2 + (g[1] - y) ** 2
                       + ((g[2] - z) * 1.25) ** 2)
        leaf = (near < q) & (rng.random(v.shape) < .90) & (v == 0)
        v[leaf] = np.where(rng.random(v.shape) < .5, C["leaf"],
                           C["leaf2"])[leaf]
    for _ in range(3):                            # lanterns on strings
        a = rng.uniform(0, TAU)
        x, y = int(c + math.cos(a) * r * .7), int(c + math.sin(a) * r * .7)
        z = trunk - int(rng.integers(0, 3))
        v[x, y, z + 1:trunk + 3] = C["trunk"]
        v[x, y, z] = C["lamp"]
    return build("Tree", v, 1, (c, c, 0), 4, link=False)


def flower(kind):
    """A daisy on a stem, sixteen voxels tall."""
    v = np.zeros((9, 9, 12), np.uint8)
    v[4, 4, :10] = C["leaf"]
    v[5, 4, 4] = v[6, 4, 5] = v[3, 4, 2] = v[2, 4, 3] = C["plume2"]
    for x, y in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        for q in (2, 3):
            v[4 + x * q, 4 + y * q, 10] = C[kind]
        v[4 + x, 4 + y, 10] = C[kind]
    for x, y in ((2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2),
                 (-1, 2), (-1, -2)):
        v[4 + x, 4 + y, 10] = C[kind]
    v[3:6, 3:6, 11] = C["silk"]
    return build("Flower", v, .1, (4.5, 4.5, 0), 1, link=False)


def make_peacock(feather):
    """A peacock with an open fan, looking at the dance."""
    b = Vox(12, 26, 20).soft(2, 6, 4, 10, 14, 18, "royal", 2)
    b.soft(4, 12, 3, 8, 22, 7, "royal", 1).soft(3, 20, 1, 9, 25, 7, "teal", 1)
    b.box(5, 21, 0, 7, 22, 1, "silk").box(4, 22, 1, 5, 23, 2, "white")
    b.box(7, 22, 1, 8, 23, 2, "white")
    for x in (4, 7):
        b.box(x, 0, 9, x + 1, 7, 10, "gold2")
    root = b.build("Peacock", (6, 0, 10), .07)
    for ring, (n, size) in enumerate(((13, 1.0), (10, .72))):
        for k in range(n):
            o = add_object("Fan", feather, root)
            o.location = (0, .35 - .1 * ring, .75)
            o.rotation_quaternion = spin(0, 8, -82 + 164 * k / (n - 1))
            o.scale = (.075 * size,) * 3
    return root


def build_river():
    make_water("River", RIVER)
    o = build("Temple", make_temple(), 1.0, (46, 0, 0), 4)
    o.location = RIVER + Vector((0, 112, -1))
    make_moon(RIVER + Vector((108, 420, 182)), 24, 2.2)
    diya = make_diya()
    rng = np.random.default_rng(5)
    spots = []
    while len(spots) < 120:
        x, y = rng.uniform(-42, 42), rng.uniform(4, 88)
        if abs(x) < 5 + y * .6 and all(
                (x - a) ** 2 + (y - b) ** 2 > 7 for a, b, *_ in spots) \
                and not (0 < x < 5 and y < 12):
            spots.append((x, y, .02, rng.uniform(1.2, 1.7)))
    lights = [add_object(f"Lights {k}", at=RIVER) for k in range(3)]
    for k, root in enumerate(lights):
        copies(diya, spots[k::3], root, k)
    v = np.full((9, 7, 3), C["stone"], np.uint8)  # where Coco sits
    v[::2, :, 2] = C["stone2"]
    build("Ghat", v, .5, (4.5, 3.5, 3)).location = RIVER + Vector((2.1, 8.4,
                                                                  .62))
    copies(diya, [(3.7, 7.3, .62, 1.3), (.6, 9.4, .62, 1.3)],
           add_object("Ghat lights", at=RIVER))
    return lights


def build_temple(feather):
    """The room of the murti. Everything in it can turn to stone."""
    parts = []

    def add(name, v, size, pivot, at, pixels=8, **more):
        at = Vector(at)
        o = build(name, v, size, pivot, pixels, None, lambda p: np.clip(
            np.linalg.norm(p + np.array(at) - (0, -1, 5), axis=1) / 27, 0, 1)
            * .9 + .05, **more)
        o.location = TEMPLE + at
        parts.append(o)
        return o

    x, y = np.indices((24, 26))                   # a floor like a carpet
    ring = np.maximum(np.abs(x - 11.5), np.abs(y - 15.5))
    kind = np.select([ring < 2, ring < 3, (ring < 6) & ((x + y) % 2 == 0),
                      ring < 6, ring < 7, (x // 2 + y // 2) % 2 == 0],
                     [C["silk2"], C["velvet"], C["marble"], C["blue"],
                      C["aqua"], C["marble"]], C["blue"])
    add("Floor", kind[..., None].astype(np.uint8), 1.2, (12, 18, 1),
        (0, 0, 0), shiny=True)
    v = np.zeros((44, 3, 40), np.uint8)           # the wall with its arch
    x, z = np.indices((44, 40))
    row = (x + 2 * ((z // 2) % 2)) // 4
    v[:, 1:, :] = np.where((row + z // 2) % 2, C["wall"], C["wall2"])[:, None]
    d = np.hypot(x - 21.5, z - 12.5)
    arch = (d < 11.9) & (d > 9.8) & (z > 12) | (
        (np.abs(np.abs(x - 21.5) - 10.8) < 1.2) & (z <= 12))
    v[:, 0][arch] = C["gold"]
    v[:, 0][(d < 11.2) & (d > 10.5) & (z > 12) & (x % 3 == 0)] = C["ruby"]
    niche = (d < 9.8) & (z > 12) | (np.abs(x - 21.5) < 9.8) & (z <= 12)
    v[:, 1][niche] = np.where((x % 6 == 3) & (z % 6 == 3), C["gold2"], C["night"])[niche]
    add("Wall", v, .5, (22, 0, 0), (0, 4.6, 0))
    for k in range(15):                           # a halo of feathers
        a = math.radians(-98 + 196 * k / 14)
        o = add_object("Halo", feather)
        o.location = TEMPLE + Vector((2.9 * math.sin(a), 4.35,
                                      6.3 + 2.9 * math.cos(a)))
        o.rotation_quaternion = spin(0, 0, math.degrees(a))
        o.scale = (.062,) * 3
        parts.append(o)
    for k, (px, py) in enumerate(((-9.8, 2.6), (9.8, 2.6), (-9.6, -5),
                                  (9.6, -5), (-9, -12.5), (9, -12.5))):
        v = np.zeros((9, 9, 44), np.uint8)
        x, y = np.indices((9, 9)) - 4
        for z in range(44):
            r = 4.4 if z < 3 or z > 40 else 3.4 if z % 9 == 0 else 2.7
            v[np.maximum(abs(x), abs(y)) + .4 * np.minimum(abs(x), abs(y))
              < r, z] = C["gold" if r == 3.4 else "marble"]
        add("Pillar", v, .42, (4.5, 4.5, 0), (px, py, 0), 4)
    for s in (-1, 1):                             # red curtains
        v = np.zeros((14, 5, 72), np.uint8)
        for x in range(14):
            for z in range(72):
                y = 2 + int(round(1.6 * math.sin(x * 1.1 + z * .02)))
                if x < 14 - max(0, 24 - abs(z - 26)) * .28:
                    v[x, y, z] = C["velvet"]
        v[..., 24:27][v[..., 24:27] > 0] = C["gold"]
        v = v if s < 0 else v[::-1]
        add("Curtain", v, .25, (7, 2, 0), (7.6 * s, 3.4, 0), 2)
    v = np.zeros((150, 4, 22), np.uint8)          # marigolds over the door
    for x in range(0, 148, 3):
        z = 19 - int(9 * abs(math.sin(x / 150 * math.pi * 3)) ** .8)
        v[x:x + 3, :3, z:z + 3] = C[("marigold", "silk", "marigold",
                                     "lily")[x // 3 % 4]]
        if x % 25 < 3:
            v[x:x + 2, 1:3, z - 6:z] = C["leaf"]
    add("Garland", v, .125, (75, 2, 22), (0, -4.8, 17.2), 1)
    v, top = make_lotus(12, 26, 11, .55)
    add("Lotus seat", v, .12, (28.5, 28.5, 0), (0, 0, 0), 2)
    for s in (-1, 1):                             # two brass bells
        b = np.zeros((15, 15, 60), np.uint8)
        x, y = np.indices((15, 15)) - 7
        d = np.hypot(x, y)
        for z, r in enumerate((7, 7, 6, 5.4, 5, 4.8, 4.6, 4.4, 4, 3, 1.6)):
            b[d < r, z + 2] = C["gold"]
        b[d < 1.6, 0:2] = C["gold2"]
        b[7, 7, 12:] = C["gold2"]
        add("Bell", b, .11, (7.5, 7.5, 60), (4.4 * s, -3, 17.5), 1)
    diya = make_diya()
    for o in copies(diya, [(x, -3.6 - .14 * abs(x), 0, 1.5) for x in
                           (-6.4, -4.8, -3.2, 3.2, 4.8, 6.4)]
                    + [(s * 7.2, y, 0, 1.6) for s in (-1, 1)
                       for y in (-7, -9.4, -11.8)]):
        o.location += TEMPLE
    return parts, top * .12


def build_grove(feather):
    """Vrindavan by night: a dance floor, trees, flowers and peacocks."""
    n = 100
    x, y = np.indices((n, n)) - n / 2 + .5
    d, a = np.hypot(x, y), np.arctan2(y, x)
    p = np.stack([x, y], -1)
    v = np.zeros((n, n, 4), np.uint8)
    v[..., :3] = C["grass2"]
    v[..., 3] = np.where((d > 26) & (wave(p, 3, .12) > .2), C["grass"], 0)
    v[..., 2] = np.where((x + y) % 2 == 0, C["grass"], C["grass2"])
    petal = np.abs(np.cos(a * 4))
    kind = np.select([d < 2.2, d < 4.4 + 2.2 * petal, d < 8.2, d < 9.2,
                      d < 10.4 + 1.6 * petal, d < 13.2],
                     [C["silk2"], C["rose"], C["marble"], C["gold2"],
                      C["aqua"], C["blue"]], C["marble"])
    v[..., 2] = np.where(d < 14.3, 0, v[..., 2])
    build("Meadow", v, 1, (n / 2, n / 2, 3)).location = GROVE
    disc = np.where(d < 14.3, kind, 0)[34:66, 34:66, None].astype(np.uint8)
    build("Dance floor", disc, 1, (16, 16, 1), shiny=True).location = GROVE
    rng = np.random.default_rng(9)
    kinds = [tree(k, 6 + k % 3, 9 + 2 * (k % 3)) for k in range(4)]
    spots = []
    while len(spots) < 34:
        a, r = rng.uniform(0, TAU), rng.uniform(25, 47)
        x, y = r * math.cos(a), r * math.sin(a)
        if all(math.hypot(x - q[0], y - q[1]) > 8 for q in spots) and not (
                abs(x) < 13 and y < 0 or -7 < x < 9 + .1 * y and y > 0):
            spots.append((x, y, 0, rng.uniform(.62, .84)))
    for k, m in enumerate(kinds):
        for o in copies(m, spots[k::4], None, k):
            o.location += GROVE
    for k, name in enumerate(("rose", "marigold", "lily", "rose2", "sky")):
        places = []
        for _ in range(44):
            a, r = rng.uniform(0, TAU), 15.2 + 17 * rng.random() ** 1.5
            x, y = r * math.cos(a), r * math.sin(a)
            if y > -10 or abs(x) > 11:            # not before the lens
                places.append((x, y, 0, rng.uniform(1.0, 1.6)))
        for o in copies(flower(name), places, None, k):
            o.location += GROVE
    for x, y, yaw in ((-9.8, 9.5, 30), (10, 8.5, -35)):
        o = make_peacock(feather)
        o.location = GROVE + Vector((x, y, 0))
        o.rotation_quaternion = spin(yaw)
        o.scale = (1.5,) * 3
    make_moon(GROVE + Vector((40, 400, 150)), 24, 2.4)


def build_pond():
    """One lotus as large as a stage, and many small ones."""
    make_water("Pond", POND)
    v, top = make_lotus(14, 44, 17, .62)
    build("Great lotus", v, .15, (46.5, 46.5, 0), 2).location = POND
    small, _ = make_lotus(9, 14, 9)
    mesh = build("Small lotus", small, .1, (16.5, 16.5, 0), 1, link=False)
    pad = np.zeros((25, 25, 1), np.uint8)
    x, y = np.indices((25, 25)) - 12
    pad[(np.hypot(x, y) < 12.3) & ~((np.abs(y) < x * .3) & (x > 0)), 0] = \
        C["pad"]
    pad = build("Lily pad", pad, .14, (12.5, 12.5, 0), 2, link=False)
    rng = np.random.default_rng(2)
    a, b = [], []
    for k in range(60):
        q, r = rng.uniform(0, TAU), rng.uniform(9, 46)
        spot = (r * math.cos(q), r * math.sin(q), .03)
        (a if k % 3 == 0 else b).append((*spot, rng.uniform(.8, 1.6)))
    for o in copies(mesh, a) + copies(pad, b):
        o.location += POND
    for o in copies(make_diya(), [(*[c * rng.uniform(8, 30) for c in (
            math.cos(q), math.sin(q))], .03, 1.6) for q in
            rng.uniform(0, TAU, 26)]):
        o.location += POND
    make_moon(POND + Vector((-6, 380, 116)), 26, 3.0)
    return top * .15


# ------------------------------------------------------------------ film
class Film:
    """Holds all the actors; each shot below moves them for time t."""

    def __init__(self):
        feather = make_feather().build("Feather", (8.5, 0, 1), 1.0, None,
                                       .62, .008, link=False)
        self.lights = build_river()
        self.room, self.seat = build_temple(feather)
        build_grove(feather)
        self.lotus = build_pond()
        for k, place in enumerate((RIVER, TEMPLE, GROVE, POND)):
            make_stars(place, k)
        self.krishna, self.coco = Krishna(feather), Coco(feather)
        self.presents = [add_object("Flying feather", feather),
                         add_object("Flying scarf", self.coco.scarf.data)]
        self.makhan = make_makhan(self.coco.neck)
        self.make_crowd()
        rng = np.random.default_rng(8)
        self.rnd = rng.random((400, 5)).tolist()
        self.bits = []                            # petals and sparks
        for k in range(110):
            m = ("rose", "marigold", "lily", "rose2", "silk", "sky")[k % 6]
            self.bits.append(build("Petal", np.full((1, 1, 1), C[m],
                                                    np.uint8), 1,
                                   (.5, .5, .5), 1))
        self.blooms = []                          # they open in the temple
        kinds = [flower(m) for m in ("rose", "marigold", "lily", "rose2")]
        for k in range(46):
            o = add_object("Bloom", kinds[k % 4])
            a, r = TAU * self.rnd[k][0], 2.6 + 6 * self.rnd[k][1]
            o.location = TEMPLE + Vector((r * math.cos(a), -6.4 + .8 * r
                                          * math.sin(a), 0))
            self.blooms.append((o, r))
        self.camera = add_object("Camera", bpy.data.cameras.new("Camera"))
        self.camera.data.sensor_fit = "VERTICAL"
        self.camera.data.clip_start, self.camera.data.clip_end = .01, 1200
        bpy.context.scene.camera = self.camera
        self.sun = self.make_light("SUN", angle=.03)
        self.key = self.make_light("POINT", shadow_soft_size=.8)
        self.fill = self.make_light("POINT", shadow_soft_size=1.2)
        for x, y, z in ((-5, -5, 1.2), (5, -5, 1.2)):
            o = self.make_light("POINT", shadow_soft_size=.5, energy=130,
                                color=(1, .55, .22))
            o.location = TEMPLE + Vector((x, y, z))
        self.air = make_air()
        self.veil = make_veil(self.camera)
        self.last = {}

    def make_light(self, kind, **values):
        o = add_object(kind.title(), bpy.data.lights.new(kind, kind))
        for k, v in values.items():
            setattr(o.data, k, v)
        o.visible_glossy = False                  # no lamp in the mirror
        return o

    def make_crowd(self):
        """For the raas: rings of copies that all dance like the first two."""
        self.crowd = []
        for name, root in (("Krishna", self.krishna), ("Coco", self.coco)):
            group = bpy.data.collections.new(name + " dancers")
            for o in root.parts():
                group.objects.link(o)
            if name == "Coco":                    # parts that never move
                for o in root.root.children:
                    if o.name not in group.objects:
                        group.objects.link(o)
            group.instance_offset = GROVE
            for ring, count in ((0, 6), (1, 11)):
                for k in range(count):
                    o = add_object(name + " dancer")
                    o.instance_type = "COLLECTION"
                    o.instance_collection = group
                    self.crowd.append((o, ring, (k + .5 * (name == "Coco"))
                                       / count))

    # ------------------------------------------------- for every shot
    def look(self, eye, target, fov=40.0, roll=0.0):
        eye, target = Vector(eye), Vector(target)
        q = (target - eye).to_track_quat("-Z", "Y")
        self.camera.location = eye
        self.camera.rotation_quaternion = q @ Quaternion(
            (0, 0, 1), math.radians(roll))
        self.camera.data.angle = math.radians(fov)

    def shine(self, sun, power, rgb, key=None, fill=None):
        """Moonlight from a place in the sky, and two lamps (at, W, colour)."""
        self.sun.rotation_quaternion = Vector(sun).to_track_quat("Z", "Y")
        self.sun.data.energy, self.sun.data.color = power, rgb
        for o, lamp in ((self.key, key), (self.fill, fill)):
            at, watts, tone = lamp or (RIVER + Vector((0, 0, -900)), 0,
                                       (1, 1, 1))
            o.location, o.data.energy, o.data.color = at, watts, tone

    def petals(self, k, at, size, turn_):
        o = self.bits[k]
        o.location = at
        o.scale = (max(1e-4, size), max(1e-4, size), max(1e-4, size * .45))
        o.rotation_quaternion = spin(turn_ * (1 + k % 3), turn_ * .8, k * 40)

    def shower(self, middle, size, t, count, fall=1.0, big=.10):
        """Petals that float down slowly through a box around middle."""
        for k in range(count):
            r = self.rnd[k]
            z = (r[2] - .25 * fall * t * (.6 + r[3])) % 1.0
            self.petals(k, Vector(middle) + Vector((
                (r[0] - .5) * size[0] + .4 * math.sin(t * 1.5 + k),
                (r[1] - .5) * size[1], (z - .5) * size[2])),
                big * (.6 + .8 * r[4]), 90 * t + 360 * r[0])

    def burst(self, at, age, count, reach, life=1.6, big=.12, first=0):
        """Petals that fly out from one point."""
        if not 0 <= age < life:
            return
        for k in range(first, first + count):
            r = self.rnd[k]
            a, far = r[0] * TAU, reach * (.25 + .75 * r[1]) \
                * (1 - math.exp(-3.2 * age))
            up = math.asin(2 * r[2] - 1)
            self.petals(k, Vector(at) + far * Vector((
                math.cos(a) * math.cos(up), math.sin(a) * math.cos(up),
                math.sin(up))) - Vector((0, 0, 1.6 * age * age)),
                big * (.6 + .8 * r[4]) * min(1, 6 * (1 - age / life)),
                400 * age * r[3])

    # ----------------------------------------------------- the twelve shots
    def shot_river(self, t, k):
        """A full moon, a sleeping temple, a river of small lights."""
        for n, o in enumerate(self.lights):
            o.location = RIVER + Vector((.25 * math.sin(t * .8 + n), -.5 * t,
                                         .05 * math.sin(t * 1.7 + 2 * n)))
        self.shine((.35, .62, .62), 1.1, (.62, .74, 1),
                   (RIVER + Vector((3.2, 5.0, 2.6)), 90, (1, .66, .34)),
                   (RIVER + Vector((-40, 58, 34)), 90000, (.62, .70, 1)))
        self.krishna.pose(TEMPLE + Vector((0, 0, self.seat)), spin(), .085,
                          "rest", 0, stone=1)
        self.coco.pose(RIVER + Vector((2.1, 8.4, .62)), spin(-22 - 126 * ease(.30, .58, k)),
                       .062, "blink" if .12 < k < .17 else "calm", t,
                       head=(-14 * ease(.55, .75, k), 0, 0), wag=20)
        rise = ease(0, 1, k)
        eye = RIVER + Vector((-1.6 + 1.4 * rise, -4.5 + 3.5 * rise,
                              .8 + 2.2 * rise))
        self.look(eye, RIVER + Vector((.8, 60, 15.5 + 1.5 * rise)), 46,
                  -4 + 4 * rise)
        return dict(sky=NIGHT, dark=1 - ease(0, .5, t))

    def shot_enter(self, t, k):
        """Coco walks in. Everything is grey, even he on the lotus."""
        self.krishna.pose(TEMPLE + Vector((0, 0, self.seat)), spin(), .085,
                          "rest", 0, sway=0, stone=1)
        far = -16.5 + 9.0 * min(1, k / .72) ** .9
        going = k < .72
        self.coco.pose(TEMPLE + Vector((-2.1, far, 0)), spin(186), .066,
                       "calm", t, head=(-10, 0 if going else
                                        -18 * ease(.72, .9, k), 0),
                       walk=(far + 16.5) / 1.9 if going else None)
        self.shine((-.40, -.66, .60), 1.5, (.66, .77, 1),
                   (TEMPLE + Vector((-5, -13, 10)), 900, (.66, .75, 1)))
        eye = TEMPLE + Vector((.6 - .2 * k, -24.5 + 4.6 * k, 2.8 + .5 * k))
        self.look(eye, TEMPLE + Vector((
            -.4, 0, 6.0 + 1.0 * ease(0, .5, k))), 43)
        return dict(sky=NIGHT, stone=1)

    def shot_wake(self, t, k):
        """One look, and colour runs from his heart into every stone."""
        wake = ease(.08, .74, k)
        mood = "rest" if k < .70 else "smile"
        self.krishna.pose(TEMPLE + Vector((0, 0, self.seat)), spin(), .085,
                          mood, t, head=(5, -5 + 11 * ease(.64, .80, k), 3),
                          sway=.7 * ease(.5, .9, k), stone=1 - wake)
        self.coco.pose(TEMPLE + Vector((-2.6, -5.6, 0)), spin(150), .066,
                       "wow", t, head=(-14, -20, 0))
        warm = ease(.12, .65, k)
        self.shine((-.40, -.66, .60), 1.5 + .7 * warm,
                   (.66 + .34 * warm, .77 + .15 * warm, 1 - .16 * warm),
                   (TEMPLE + Vector((-3.5, -10.5, 8.5)), 900 + 900 * warm,
                    (.66 + .34 * warm, .75 + .11 * warm, 1 - .26 * warm)),
                   (TEMPLE + Vector((0, 2.6, 8.4)), 260 * warm,
                    (1, .70, .36)))
        heart = TEMPLE + Vector((0, -1.2, 5.0))
        self.burst(heart, t - .08 * 6 * BEAT, 80, 6, 2.8, .10)
        if k > .6666:                             # a cut on the fourth beat
            u = (k - .6666) / .3334
            eye = TEMPLE + Vector((3.0 - 1.6 * u, -9.4 - .5 * u, 6.2))
            self.look(eye, TEMPLE + Vector((.15, 0, 8.6)), 48, 3 - 3 * u)
        else:
            u = k / .6666
            eye = TEMPLE + Vector((-4.6 + 3.4 * u, -16.5 + 1.0 * u,
                                   1.4 + 2.2 * u))
            self.look(eye, TEMPLE + Vector((
                -.2, 0, 5.8 + .8 * ease(0, .45, u))), 45, -4 + 4 * u)
        return dict(sky=NIGHT, stone=1 - wake)

    def shot_bloom(self, t, k):
        """Flowers open under Coco's paws, and he starts to dance."""
        beat = abs(math.sin(math.pi * t / BEAT))
        self.krishna.pose(TEMPLE + Vector((0, 0, self.seat)), spin(), .085,
                          "smile", t, head=(5, 7, 2))
        side = math.sin(math.pi * t / BEAT)
        self.coco.pose(TEMPLE + Vector((-1.5 + .5 * side, -7.4,
                                        .6 * beat)),
                       spin(8 - 14 * side, 0, 7 * side), .070, "happy",
                       t * 2, (95 + 40 * side, 95 - 40 * side),
                       (0, 4, -9 * side), 26)
        for o, r in self.blooms:
            show(o, .95 * ease(0, .5, t - .07 * r))
        self.shine((-.40, -.66, .60), 2.2, (1, .92, .84),
                   (TEMPLE + Vector((-2, -17, 9)), 1350, (1, .86, .74)),
                   (TEMPLE + Vector((0, 2.6, 8.4)), 260, (1, .70, .36)))
        self.shower(TEMPLE + Vector((0, -5, 5)), (13, 9, 11), t, 70)
        eye = TEMPLE + Vector((1.4 - 2.0 * k, -18.6 + .8 * k, 3.0 + .4 * k))
        self.look(eye, TEMPLE + Vector((-.3, 0, 6.0)), 44)
        return dict(sky=NIGHT)

    def shot_flute(self, t, k):
        """Vrindavan by moonlight. He plays, Coco spins around him."""
        self.krishna.pose(GROVE, spin(8 * math.sin(t)), .085, "rest", t,
                          head=(5, -2, 3), sway=1.6)
        a = -2.5 + 3.6 * k
        hop = abs(math.sin(math.pi * t / BEAT))
        at = GROVE + Vector((3.7 * math.cos(a), 3.7 * math.sin(a) - .8,
                             .45 * hop))
        self.coco.pose(at, spin(360 * t / BEAT / 4 - 20), .070, "happy", t * 2,
                       (100, 100), (0, 0, 8 * math.sin(math.pi * t / BEAT)),
                       30)
        self.shine((.45, .55, .62), 1.5, (.60, .72, 1),
                   (GROVE + Vector((-4, -12, 7)), 2700, (1, .86, .72)),
                   (GROVE + Vector((6, 6, 8)), 1100, (.50, .62, 1)))
        self.shower(GROVE + Vector((0, -1, 4.5)), (17, 13, 10), t, 80, .7)
        a = math.radians(-104 + 26 * k)
        eye = GROVE + Vector((14.5 * math.cos(a), 14.5 * math.sin(a), 2.3))
        self.look(eye, GROVE + Vector((0, 0, 5.5)), 48)
        return dict(sky=NIGHT)

    def shot_lotus(self, t, k):
        """A lotus as large as a stage, right before the moon."""
        base = POND + Vector((0, 0, self.lotus))
        self.krishna.pose(base + Vector((.9, .3, 0)), spin(-12), .085, "rest",
                          t, head=(5, -2, 3), sway=1.3)
        s = math.sin(math.pi * t / BEAT)
        self.coco.pose(base + Vector((-2.0, -1.2, .3 * abs(s))), spin(16),
                       .070, "happy", t * 2, (70 + 40 * s, 70 - 40 * s),
                       (12, 0, -8 * s), 24)
        self.shine((.30, .60, .55), 1.2, (.62, .74, 1),
                   (POND + Vector((-5, -12, 8)), 2700, (1, .86, .76)),
                   (POND + Vector((5, 7, 9)), 1000, (.60, .70, 1)))
        self.shower(POND + Vector((0, -1, 5)), (17, 10, 12), t, 80, .6)
        eye = POND + Vector((2.5 - 4 * k, -17.5 + 1.2 * k, 2.6 + .9 * k))
        self.look(eye, POND + Vector((-.3, 0, 6.6)), 46, 3 - 4 * k)
        return dict(sky=NIGHT)

    def shot_makhan(self, t, k):
        """Two butter thieves: one has a flute, one has a hungry stomach."""
        beat = t / BEAT
        rope, pot, blob, hat, beard, *drops = self.makhan

        def tap(on, high, stay=.08):
            return high * ease(on - .5, on, beat) \
                * (1 - ease(on + stay, on + stay + .5, beat))

        up = max(tap(2, .72), tap(3, .78), tap(4, 1, .5))
        laugh = ease(5, 5.4, beat)
        s = math.sin(math.pi * beat)
        self.krishna.pose(GROVE + Vector((-1.25, 0, 0)), spin(8), .085,
                          "smile", t, "low",
                          (16, 10 * laugh - 10 * up, 4 + 5 * laugh * s),
                          cross=.3, sway=.6,
                          hands=((-15, -7, 5), (17, -10, 13 + 15 * up)))
        self.krishna.flute.location = (17, -11.5, 13 + 15 * up)
        self.krishna.flute.rotation_quaternion = spin(0, 0, 22 - 72 * up)
        spot = GROVE + Vector((2.05, -1.0, 0))
        hop = (1 - ease(3.9, 4.1, beat)) * abs(s)
        dance = ease(6.2, 6.5, beat)
        mood = "wow" if beat < 4.9 else "blink" if beat < 5.5 else \
            "calm" if beat < 6.25 else "happy"
        self.coco.pose(spot + Vector((0, 0, .55 * hop + .25 * dance * abs(s))),
                       spin(-8), .072, mood, t * 1.5,
                       (105 * hop + (60 + 30 * s) * dance,
                        105 * hop + (60 - 30 * s) * dance),
                       (-24 * (1 - ease(4.8, 5, beat)), 0, 7 * s * dance), 22)
        swing = 3 * math.sin(2 * t)
        for hit in (2, 3, 4):
            if beat > hit:
                swing -= 11 * math.sin(math.pi * (beat - hit)) \
                    * math.exp(hit - beat)
        show(rope, 1)
        show(pot, 1)
        rope.location = spot + Vector((0, 0, 13.6))
        rope.rotation_quaternion = spin(0, 0, swing)
        pot.location = (0, 0, -90 * .07)
        pot.rotation_quaternion = spin(0, 0, 158 * ease(4, 4.45, beat))
        mouth = spot + Vector((.35, 0, 7.0))
        fall = beat - 4
        if .12 < fall < 1:                        # the big one lands on beat 5
            show(blob, 1 + .3 * fall)
            blob.location = mouth.lerp(spot + Vector((0, -.1, 2.7)),
                                       fall ** 1.8)
            blob.rotation_quaternion = spin(80 * fall, 0, 60 * fall)
        for n, o in enumerate(drops):
            r = self.rnd[n]
            if n < 30:                            # small ones, all the way
                age = (beat - 4.05 - 1.5 * r[0]) * BEAT
                at = mouth + Vector(((r[1] - .5) * (.5 + 2.4 * age),
                                     (r[2] - .5) * (.5 + 2.4 * age),
                                     -.3 - 10 * age * age))
            else:                                 # and those that splash
                age = (beat - 5) * BEAT
                a = TAU * r[1]
                at = spot + Vector((3.4 * age * math.cos(a) * (.4 + r[0]),
                                    3.4 * age * math.sin(a) * (.4 + r[0]),
                                    2.6 + 4 * age * r[3] - 9 * age * age))
            if age > 0 and at.z > GROVE.z + .05:
                o.location = at
                o.rotation_quaternion = spin(300 * age * r[3], 200 * age)
                show(o, .09 + .13 * r[4])
        if beat >= 5:
            squash = 1 + .35 * math.exp(-5 * (beat - 5)) \
                * math.sin(9 * (beat - 5))
            hat.location, beard.location = (0, 0, 12.2), (0, -8.2, 2.3)
            hat.scale = (squash, squash, 2 - squash)
            hat.rotation_quaternion = beard.rotation_quaternion = spin()
            show(beard, 1)
        self.shine((.45, .55, .62), 1.6, (.60, .72, 1),
                   (GROVE + Vector((-3, -13, 8)), 2700, (1, .87, .74)),
                   (GROVE + Vector((5, 5, 8)), 900, (.50, .62, 1)))
        eye = GROVE + Vector((1.6 - 1.4 * k, -16.2 + 1.8 * k, 3.4 + .5 * k))
        self.look(eye, GROVE + Vector((.4, 0, 5.4 - .1 * k)), 45, -2 + 3 * k)
        return dict(sky=NIGHT)

    def shot_smile(self, t, k):
        """Coco on his shoulder, and then he smiles."""
        glad = k > .4999                            # exactly on a beat
        self.krishna.pose(GROVE, spin(4), .085, "smile" if glad else "open",
                          t, "low", (-13, 2, -4), cross=.3, sway=.6)
        s = math.sin(math.pi * t / BEAT)
        lean = 1.2 * .6 * math.sin(t * TAU / BEAT / 4) * .085
        self.coco.pose(GROVE + Vector((1.86 + lean, -.2, 4.40)),
                       spin(12, 0, -4 - 3 * s), .052,
                       "happy" if glad else "calm", t,
                       (0, 105 if glad else 0), (20, 0, 5 * s), 22)
        self.shine((.45, .55, .62), 1.5, (.60, .72, 1),
                   (GROVE + Vector((-2.5, -10, 7.5)), 1800, (1, .87, .74)),
                   (GROVE + Vector((5, 5, 8)), 800, (.50, .62, 1)))
        self.burst(GROVE + Vector((1.3, 1.6, 5.6)), t - .5 * 4 * BEAT, 110,
                   5.5, 2.2, .13)
        eye = GROVE + Vector((-1.5 + 1.6 * k, -11 + .9 * k, 5.2))
        self.look(eye, GROVE + Vector((.6, 0, 6.8)), 43, -3 + 4 * k)
        return dict(sky=NIGHT)

    def shot_raas(self, t, k):
        """Seen from the moon: for every Coco there is one Krishna."""
        s = math.sin(math.pi * t / BEAT)
        self.krishna.pose(GROVE + Vector((-1.2, 0, 0)), spin(20 * s - 90),
                          .085, "smile", t, "open", (0, 0, 4 * s),
                          cross=.3, sway=1.5,
                          hands=((-22, -6, 24 + 5 * s), (22, -6, 24 - 5 * s)))
        self.coco.pose(GROVE + Vector((1.5, 0, .3 * abs(s))),
                       spin(90 + 30 * s), .072, "happy", t * 2,
                       (100 + 30 * s, 100 - 30 * s), (0, 0, 6 * s), 26)
        for o, ring, u in self.crowd:
            a = TAU * u + (1 - 2 * ring) * .55 * t
            r = (6.6, 11.4)[ring]
            o.location = GROVE + Vector((r * math.cos(a), r * math.sin(a), 0))
            o.rotation_quaternion = spin(math.degrees(a))
            o.scale = (1.0,) * 3
        self.shine((.30, .35, .80), 2.2, (.66, .76, 1),
                   (GROVE + Vector((-3, -8, 24)), 9000, (1, .84, .66)))
        self.shower(GROVE + Vector((0, 0, 9)), (24, 24, 14), t, 80, .5, .16)
        eye = GROVE + Vector((2, -7.5 + 2.5 * k, 42 - 5 * k))
        self.look(eye, GROVE + Vector((0, 2.4, 0)), 44, -14 + 30 * k)
        return dict(sky=NIGHT)

    def shot_hug(self, t, k):
        """Coco runs, jumps, and lands in his arms."""
        run, land = .40, .56
        s = .085
        hold = GROVE + Vector((0, -1.35, 2.62))
        near = ease(.46, land, k)
        wide = 1 - near
        self.krishna.pose(GROVE, spin(), s, "smile", t, "open",
                          (0, 5 + 7 * near, 3 * near), cross=0, sway=.5,
                          hands=((-19 * wide - 8 * near, -15, 14 * wide - near),
                                 (19 * wide + 8 * near, -15, 14 * wide - near)))
        if k < run:                               # full speed
            y = -13.5 + 9.5 * (k / run)
            self.coco.pose(GROVE + Vector((0, y, .1)), spin(180), .066,
                           "happy", t * 2, walk=y / 2.2, wag=24)
        else:
            u = min(1, (k - run) / (land - run))
            at = (GROVE + Vector((0, -4.0, .1))).lerp(hold, u)
            at.z += 1.5 * math.sin(math.pi * u)
            snug = ease(land, land + .12, k)
            self.coco.pose(at + Vector((0, 0, .06 * math.sin(4 * t) * snug)),
                           spin(180 - 165 * ease(.5, 1, u)),
                           .066 - .010 * u,
                           "happy", t, (90 * (1 - snug), 90 * (1 - snug)),
                           (0, 0, -13 * snug), 20)
        self.shine((.45, .55, .62), 1.6, (.60, .72, 1),
                   (GROVE + Vector((-3, -13, 7)), 2700, (1, .86, .72)),
                   (GROVE + Vector((5, 5, 8)), 900, (.50, .62, 1)))
        self.burst(hold + Vector((0, 0, 1)), t - land * 6 * BEAT, 110, 7, 2.0,
                   .14)
        u = ease(.30, .80, k)
        eye = GROVE + Vector((5.6 - 4.6 * u, -17 + 4.6 * u, 1.9 + 2.3 * u))
        self.look(eye, GROVE + Vector((.1 - .6 * (1 - u), -1.8 * (1 - u),
                                       5.4 + .6 * u)), 45, 2 - 2 * u)
        return dict(sky=NIGHT)

    def fly(self, o, start, end, u, side, turns):
        """Carry something in a bow from one place to another."""
        (a, qa, sa), (b, qb, sb) = start, end
        v = ease(0, 1, u)
        o.location = a.lerp(b, v) + Vector(side) * math.sin(math.pi * v)
        o.rotation_quaternion = spin(360 * turns * v) @ qa.slerp(qb, v)
        o.scale = sa.lerp(sb, v)

    def shot_gift(self, t, k):
        """A feather for Coco, and the red scarf for his friend."""
        beat = t / BEAT
        got, gave = beat >= 4, beat >= 5.999      # both land on a beat
        near = ease(6, 7, beat)
        self.krishna.pose(GROVE, spin(6), .085, "smile" if beat > 1 else
                          "open", t, "open",
                          (12 * ease(0, .8, beat), 4, 3 + 8 * near), cross=0,
                          sway=.4, scarf=gave,
                          hands=((-17, -13, 22 - 15 * ease(4, 5, beat)
                                  + math.sin(3 * t)), (19, -12, 3)))
        s = math.sin(math.pi * t / BEAT)
        watch = ease(.8, 1.4, beat) * (1 - ease(3.6, 4, beat))
        joy = ease(4, 4.3, beat) * (1 - ease(4.6, 4.9, beat))
        self.coco.pose(GROVE + Vector((2.0 - .12 * near, -1.1,
                                       3.05 + .10 * joy * abs(s))),
                       spin(-6 - 8 * near), .058,
                       "blink" if .5 < beat < .75 else "happy" if got else
                       "wow", t, (100 * joy, 100 * joy),
                       (-22 * watch, 8 * watch, (4 * s) * joy - 9 * near), 20,
                       scarf=beat < 4.8, gift=got)
        feather, scarf = self.presents
        if .8 < beat < 4:
            show(self.coco.gift, .62)             # to measure its place
            self.fly(feather, place(self.krishna.plume),
                     place(self.coco.gift), (beat - .8) / 3.2,
                     (1.3, -1.4, .5), 1)
            show(self.coco.gift, 0)
        if 4.8 <= beat < 5.999:
            show(self.coco.scarf, 1)
            show(self.krishna.scarf, 1)
            self.fly(scarf, place(self.coco.scarf),
                     place(self.krishna.scarf), (beat - 4.8) / 1.2,
                     (.2, -2.2, -.5), 1)
            show(self.coco.scarf, 0)
            show(self.krishna.scarf, 0)
        self.shine((.45, .55, .62), 1.6, (.60, .72, 1),
                   (GROVE + Vector((-2.5, -12, 7.5)), 2300, (1, .87, .74)),
                   (GROVE + Vector((5, 5, 8)), 900, (.50, .62, 1)))
        self.burst(GROVE + Vector((2.6, -1.2, 5.4)), t - 4 * BEAT, 55, 3.4,
                   1.8, .09)
        self.burst(GROVE + Vector((0, -1.8, 4.3)), t - 6 * BEAT, 55, 3.4,
                   1.8, .09, 55)
        eye = GROVE + Vector((-.6 + 1.6 * k, -13.6 + 1.0 * k, 4.8 + .3 * k))
        self.look(eye, GROVE + Vector((.75, 0, 6.7)), 44, 1.5 - 1.5 * k)
        return dict(sky=NIGHT, veil=ease(.95, 1.0, k))

    def shot_dawn(self, t, k):
        """Morning. Stone again, but look at the scarf and the feather."""
        self.krishna.pose(TEMPLE + Vector((0, 0, self.seat)), spin(), .085,
                          "smile", 0, head=(4, 5, 2), sway=0, stone=1,
                          scarf=True)
        turned = ease(.50, .625, k)            # he looks at you on beat 5
        mood = "blink" if .74 < k < .775 or .40 < k < .43 else \
            "wow" if k < .5 else "calm"
        self.coco.pose(TEMPLE + Vector((-2.2, -7.0, 0)),
                       spin(158 - 142 * turned), .070, mood, t,
                       head=(-10 * (1 - turned), -16 * (1 - turned), 0),
                       wag=18, scarf=False, gift=True)
        self.shine((-.66, -.62, .42), 6.4, (1, .55, .24),
                   (TEMPLE + Vector((5, -15, 7)), 700, (.95, .74, .74)))
        self.shower(TEMPLE + Vector((0, -5, 5)), (15, 8, 11), t, 34, .35,
                    .07)
        eye = TEMPLE + Vector((2.0 - 2.0 * k, -20.5 + 2.6 * k, 2.8))
        self.look(eye, TEMPLE + Vector((-.4, 0, 6.2 - .2 * k)), 43)
        return dict(sky=MORNING, stone=1, veil=1 - ease(0, .10, k),
                    dark=ease(.83, .93, k))

    # ------------------------------------------------- storing the film
    def hide(self):
        away = Vector((0, 0, -3000))
        for o in (*self.bits, *self.presents, *self.makhan):
            o.location, o.scale = away, (1e-4,) * 3
        for o, *_ in self.crowd:
            o.location, o.scale = GROVE + away, (1e-4,) * 3
        for o, _ in self.blooms:
            show(o, 0)

    def store(self, what, path, n):
        """Write a key only when a value has really changed."""
        inner = path.startswith("[")
        now = what[path[2:-2]] if inner else getattr(what, path)
        now = now if isinstance(now, (int, float)) else tuple(now)
        old = self.last.get((what.as_pointer(), path))
        if old and old[1] == now:
            return
        if old and old[0] < n - 1:                # hold until just before
            for value, frame in ((old[1], n - 1), (now, n)):
                if inner:
                    what[path[2:-2]] = value
                else:
                    setattr(what, path, value)
                what.keyframe_insert(path, frame=frame)
        else:
            what.keyframe_insert(path, frame=n)
        self.last[what.as_pointer(), path] = n, now

    def animate(self):
        """Ask the shots for every frame and store the answers as keys."""
        moving = [self.camera, self.sun, self.key, self.fill, *self.lights,
                  *self.bits, *self.presents, *self.makhan,
                  *[o for o, *_ in self.crowd],
                  *[o for o, _ in self.blooms], *self.krishna.parts(),
                  *self.coco.parts()]
        for n in range(round(FPS * SECONDS)):
            t = n / FPS
            part = max(k for k in range(len(SHOTS)) if CUTS[k] <= t + 1e-6)
            local, long_ = t - CUTS[part], SHOTS[part][1] * BEAT
            self.hide()
            state = getattr(self, "shot_" + SHOTS[part][0])(local,
                                                            local / long_)
            for o in self.room:
                o["stone"] = float(state.get("stone", 0))
                self.store(o, '["stone"]', n)
            for o in self.krishna.all:
                self.store(o, '["stone"]', n)
            for socket, rgb in zip(self.air, state["sky"]):
                socket.default_value = (*rgb, 1)
                self.store(socket, "default_value", n)
            shade, power = self.veil
            dark, veil = state.get("dark", 0), state.get("veil", 0)
            shade.inputs[0].default_value = max(veil, dark)
            power.inputs[1].default_value = 1.6 if veil > dark else 0
            self.store(shade.inputs[0], "default_value", n)
            self.store(power.inputs[1], "default_value", n)
            for o in (self.sun, self.key, self.fill):
                self.store(o.data, "energy", n)
                self.store(o.data, "color", n)
            for o in moving:
                for path in ("location", "rotation_quaternion", "scale"):
                    self.store(o, path, n)
            self.store(self.camera.data, "lens", n)


# Colours of the sky: at the horizon, and high above (as light, not screen).
NIGHT = ((.060, .040, .150), (.006, .010, .050))
MORNING = ((.95, .52, .34), (.22, .34, .66))


def make_air():
    """The sky: one colour at the horizon that melts into another above."""
    world = bpy.data.worlds.new("Air")
    bpy.context.scene.world = world
    world.use_nodes = True
    n = Nodes(world.node_tree)
    way = n.new("NewGeometry").outputs["Incoming"]
    z = n.new("SeparateXYZ", way).outputs["Z"]
    high = n.new("MapRange", z, .02, -.62, 0.0, 1.0).outputs[0]
    low, top = n.new("RGB"), n.new("RGB")
    both = n.new("Mix", high, data_type="RGBA")
    n.tree.links.new(low.outputs[0], both.inputs[6])
    n.tree.links.new(top.outputs[0], both.inputs[7])
    n.new("OutputWorld", n.new("Background", both.outputs[2]).outputs[0])
    return low.outputs[0], top.outputs[0]


def make_veil(camera):
    """A sheet right before the lens: white flash, or fade to black."""
    m = bpy.data.materials.new("Veil")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    clear = n.new("ShaderNodeBsdfTransparent")
    glow = n.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (1, .97, .88, 1)
    power = n.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[0].default_value = 1
    blend = n.new("ShaderNodeMixShader")
    out = n.new("ShaderNodeOutputMaterial")
    link(power.outputs[0], glow.inputs["Strength"])
    link(clear.outputs[0], blend.inputs[1])
    link(glow.outputs[0], blend.inputs[2])
    link(blend.outputs[0], out.inputs["Surface"])
    mesh = bpy.data.meshes.new("Veil")
    mesh.from_pydata([(-.1, -.1, -.05), (.1, -.1, -.05), (.1, .1, -.05),
                      (-.1, .1, -.05)], [], [(0, 1, 2, 3)])
    mesh.materials.append(m)
    o = add_object("Veil", mesh, camera)
    for ray in ("diffuse", "glossy", "shadow", "transmission"):
        setattr(o, f"visible_{ray}", False)
    return blend, power


def add_bloom(scene):
    """Bright blocks glow softly into the picture around them."""
    tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT",
                              socket_type="NodeSocketColor")
    scene.compositing_node_group = tree
    layers = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    for name, value in (("Type", "Bloom"), ("Quality", "Low"),
                        ("Threshold", 1.1), ("Strength", .40),
                        ("Size", .55)):
        if name in glare.inputs:
            glare.inputs[name].default_value = value
    out = tree.nodes.new("NodeGroupOutput")
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], out.inputs[0])


def main():
    rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else \
        [] if "blender" in os.path.basename(sys.argv[0]).lower() \
        else sys.argv[1:]
    ap = argparse.ArgumentParser(description="Coco and Krishna ji.")
    ap.add_argument("--still", type=float, nargs="+", metavar="SECONDS")
    ap.add_argument("--quick", action="store_true", help="half size")
    ap.add_argument("--percent", type=int, default=100, help="picture size")
    ap.add_argument("--save", action="store_true", help="keep a .blend file")
    args = ap.parse_args(rest)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for living in (False, True):
        for shiny in (False, True):
            MATERIAL[living, shiny] = block_material(
                "Living blocks" if living else "Blocks", .5 * shiny, living)
    print("Building a temple, a river and a forest...", flush=True)
    film = Film()
    print("Teaching Coco to dance...", flush=True)
    film.animate()

    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 0, round(FPS * SECONDS) - 1
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 50 if args.quick \
        else args.percent
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_light_tree = False
    scene.cycles.use_denoising = True
    scene.cycles.denoising_quality = "FAST"
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.transparent_max_bounces = 6
    scene.render.use_persistent_data = True
    scene.render.motion_blur_shutter = .35
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 20
    add_bloom(scene)

    here = os.path.dirname(os.path.abspath(__file__)) \
        if "__file__" in globals() else bpy.app.tempdir
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(
            here, "coco_krishna.blend"))
    if not (bpy.app.background or args.still):
        return                                    # just look at it in Blender
    frames = [(round(t * FPS), f"still_{t:g}s.png") for t in args.still] \
        if args.still else [(n, os.path.join("frames", f"f_{n:04d}.png"))
                            for n in range(scene.frame_end + 1)]
    begin, made = time.time(), 0
    for k, (n, name) in enumerate(frames):
        scene.render.filepath = os.path.join(here, name)
        if not args.still and os.path.exists(scene.render.filepath):
            continue                              # so it can be continued
        scene.frame_set(min(n, scene.frame_end))
        t = n / FPS                               # never blur across a cut
        scene.render.use_motion_blur = all(abs(t - c) > 1.2 / FPS
                                           for c in CUTS)
        clear = film.veil[0].inputs[0].default_value <= 0
        bpy.data.objects["Veil"].hide_render = clear     # saves some time
        bpy.ops.render.render(write_still=True)
        made += 1
        left = (time.time() - begin) / made * (len(frames) - k - 1) / 60
        print(f"PICTURE {k + 1}/{len(frames)}  {name}  "
              f"about {left:.0f} min left", flush=True)


if __name__ == "__main__":
    main()
