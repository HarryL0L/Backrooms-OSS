"""The other players' hazmat suit (HazmatModel), built high to low.

A baggy one-piece yellow PVC suit with an attached hood whose elastic seals
round a full-face respirator (two side filter canisters, a tinted panoramic
lens, a speech/exhalation module); a front zip under a storm flap; cuffs
taped over black rubber gauntlet gloves and legs taped over black rubber
boots; a black webbing belt with a pouch; a chest torch; an original
warning patch (drawn here: no standard symbol artwork) and light wear.

Pipeline (all in this script, Blender as a Python module):
  1. Low-poly cage, authored in Godot axes on HazmatModel's skeleton (same
     bone positions, its rest pose: arms hanging): one connected shell for
     torso, hood, arms and legs (quad rings, edge loops at every joint;
     the arms grow out of holes in the torso's sides, the legs out of the
     split crotch ring), plus the mask, gloves, tape bands, belt, pouch
     and torch as their own low meshes. The boots are Poly Haven's
     rubber_boots scan, decimated.
  2. High poly: the cage subdivided (Catmull-Clark) and sculpted by script:
     compression folds bunching at the elbows, knees, crotch, armpits,
     shoulders and boot tops (wavy, partly wrapping rings, deepest inside
     the bend, diamond buckling at the sides), gathers above and below the
     belt, hanging drape folds, radial gathers round the hood's elastic,
     taped seams; the zip storm flap and patch as real raised geometry.
     Gloves are voxel-remeshed unions with knuckle wrinkles; the mask is
     subdivided hard-surface parts; the boots are the full scan.
  3. Bake (Cycles, selected to active, per part group so parts never
     steal each other's rays): tangent normal, ambient occlusion,
     curvature (pointiness) and a material ID; the boots' scan colour and
     roughness.
  4. Maps composited into one 1024 atlas: ambientCG Plastic 016 A (the
     PVC), Plastic 012 A (rubber), Fabric 030 (tape, webbing), the boots'
     scan recoloured black, AO and cavity multiplied in, grime and scuffs
     at the knees, seat and boots from AO, curvature and height.
     hazmat_alb.jpg: rgb albedo. hazmat_nrm.jpg: rg = OpenGL normal xy,
     b = roughness (like the props). Vertex colour r = torch lens glow,
     g = lens/visor gloss (shaders/hazmat_suit.gdshader).
  5. Skinned to the same bone names (weights by script, smooth blends at
     every joint) and exported as one mesh, one material.

Run (Blender 5.0 as a Python module, about 2.5 minutes on a laptop CPU):
  /tmp/claude-0/bpyenv/bin/python -I tools/blender/hazmat_suit.py <download dir> [out dir] [stage]
<download dir> holds Poly Haven's rubber_boots 2K glTF
(https://api.polyhaven.com/files/rubber_boots: rubber_boots/rubber_boots_2k.gltf,
rubber_boots.bin, textures/*_2k.jpg) and ambientCG's Plastic016A,
Plastic012A and Fabric030 1K-JPG downloads unzipped in folders of their ids
(https://ambientcg.com/get?file=<id>_1K-JPG.zip). Out dir: assets/hazmat.
Stage (for working on it): "preview" renders the low and high models only.
All of it is CC0 (assets/hazmat/LICENSE.md).
"""
import math
import os
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/hazmat"
STAGE = sys.argv[3] if len(sys.argv) > 3 else "all"
ATLAS = 1024
T0 = time.time()


def log(*a):
    print("[%6.1fs]" % (time.time() - T0), *a, flush=True)


def B(p):
    """Godot axes (x, y up, z front) to Blender's (x, -z, y)."""
    return Vector((p[0], -p[2], p[1]))


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ================================================================ skeleton ===
# HazmatModel.BONES: name, parent, global rest position (Godot axes).
BONES = [
    ("hips", None, (0, 0.93, 0)), ("spine", "hips", (0, 1.05, 0)), ("chest", "spine", (0, 1.25, 0)),
    ("neck", "chest", (0, 1.44, 0)), ("head", "neck", (0, 1.52, 0)),
    ("uarm_l", "chest", (-0.2, 1.4, 0)), ("farm_l", "uarm_l", (-0.22, 1.12, 0)), ("hand_l", "farm_l", (-0.23, 0.87, 0)),
    ("uarm_r", "chest", (0.2, 1.4, 0)), ("farm_r", "uarm_r", (0.22, 1.12, 0)), ("hand_r", "farm_r", (0.23, 0.87, 0)),
    ("thigh_l", "hips", (-0.1, 0.87, 0)), ("shin_l", "thigh_l", (-0.1, 0.47, 0)), ("foot_l", "shin_l", (-0.1, 0.09, 0)),
    ("thigh_r", "hips", (0.1, 0.87, 0)), ("shin_r", "thigh_r", (0.1, 0.47, 0)), ("foot_r", "shin_r", (0.1, 0.09, 0)),
]
BPOS = {b[0]: np.array(b[2], np.float64) for b in BONES}


def sfx(side):
    """Bone name suffix of the +X (side 1) or -X (side -1) limb."""
    return "_r" if side > 0 else "_l"


# =========================================================== mesh builder ===
class MB:
    """Vertices (Godot axes) with per-vertex data, quads/tris, and per-face
    tags. Data per vertex: part (str), fold coordinates fu, fv (see
    folds()), skin weights {bone: w}."""

    def __init__(self):
        self.v = []
        self.part = []
        self.fc = []          # fold coordinates (a, b, c)
        self.w = []
        self.col = []         # vertex colour (lens glow, gloss, unused)
        self.f = []
        self.ftag = []        # bake group of each face
        self.fparts = []      # part of each face (a limb wins over the torso)
        self.seams = set()    # UV seam edges (vertex index pairs)

    def add(self, p, part, fc=(0.0, 0.0, 0.0), w=None, col=(0.0, 0.0, 0.0)):
        self.v.append(np.array(p, np.float64))
        self.part.append(part)
        self.fc.append(fc)
        self.w.append(w or {})
        self.col.append(col)
        return len(self.v) - 1

    def face(self, idx, tag, part=None):
        self.f.append(list(idx))
        self.ftag.append(tag)
        if part is None:
            ps = sorted(set(self.part[i] for i in idx))
            if len(ps) > 1 and "torso" in ps:
                ps.remove("torso")
            part = ps[0]
        self.fparts.append(part)

    def merge(self, o):
        off = len(self.v)
        self.v += o.v
        self.part += o.part
        self.fc += o.fc
        self.w += o.w
        self.col += o.col
        for a, b in o.seams:
            self.seams.add((a + off, b + off))
        for f, t, fp in zip(o.f, o.ftag, o.fparts):
            self.f.append([i + off for i in f])
            self.ftag.append(t)
            self.fparts.append(fp)
        return off


def bridge(mb, a, b, tag, closed=True):
    """Quads between two vertex loops of equal length (same direction)."""
    n = len(a)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mb.face([a[i], a[j], b[j], b[i]], tag)


def cap_fan(mb, loop, centre_idx, tag, flip=False):
    n = len(loop)
    for i in range(n):
        j = (i + 1) % n
        mb.face([loop[i], loop[j], centre_idx] if not flip else [loop[j], loop[i], centre_idx], tag)


# ============================================================ skin weights ===
def wnorm(d):
    d = {k: v for k, v in d.items() if v > 1e-4}
    s = sum(d.values())
    items = sorted(d.items(), key=lambda kv: -kv[1])[:4]
    s = sum(v for _, v in items)
    return {k: v / s for k, v in items}


def w_torso(y):
    """Torso weights by height (as the code-built suit had them)."""
    keys = [(0.80, {"hips": 1}), (0.93, {"hips": 1}), (0.99, {"hips": 0.6, "spine": 0.4}), (1.06, {"spine": 1}),
            (1.16, {"spine": 0.5, "chest": 0.5}), (1.25, {"chest": 1}), (1.45, {"chest": 1}),
            (1.50, {"chest": 0.4, "neck": 0.6}), (1.55, {"neck": 0.5, "head": 0.5}), (1.60, {"head": 1})]
    if y <= keys[0][0]:
        return dict(keys[0][1])
    for (y0, a), (y1, b) in zip(keys, keys[1:]):
        if y <= y1:
            t = sstep(y0, y1, y)
            d = {}
            for k, v in a.items():
                d[k] = d.get(k, 0) + v * (1 - t)
            for k, v in b.items():
                d[k] = d.get(k, 0) + v * t
            return wnorm(d)
    return dict(keys[-1][1])


def w_leg(y, side):
    s = sfx(side)
    if y >= 0.80:
        return {"hips": 1.0}
    keys = [(0.80, {"hips": 1}), (0.70, {"hips": 0.3, "thigh" + s: 0.7}), (0.62, {"thigh" + s: 1}),
            (0.53, {"thigh" + s: 1}), (0.47, {"thigh" + s: 0.5, "shin" + s: 0.5}), (0.41, {"shin" + s: 1}),
            (0.15, {"shin" + s: 1}), (0.06, {"foot" + s: 1})]
    for (y0, a), (y1, b) in zip(keys, keys[1:]):
        if y >= y1:
            t = sstep(y0, y1, y)
            d = {}
            for k, v in a.items():
                d[k] = d.get(k, 0) + v * (1 - t)
            for k, v in b.items():
                d[k] = d.get(k, 0) + v * t
            return wnorm(d)
    return {"foot" + s: 1.0}


def w_arm(y, side):
    s = sfx(side)
    keys = [(1.47, {"chest": 1}), (1.36, {"chest": 0.45, "uarm" + s: 0.55}), (1.27, {"uarm" + s: 1}),
            (1.17, {"uarm" + s: 1}), (1.12, {"uarm" + s: 0.5, "farm" + s: 0.5}), (1.07, {"farm" + s: 1}),
            (0.92, {"farm" + s: 1}), (0.87, {"farm" + s: 0.5, "hand" + s: 0.5}), (0.83, {"hand" + s: 1})]
    if y >= keys[0][0]:
        return {"chest": 1.0}
    for (y0, a), (y1, b) in zip(keys, keys[1:]):
        if y >= y1:
            t = sstep(y0, y1, y)
            d = {}
            for k, v in a.items():
                d[k] = d.get(k, 0) + v * (1 - t)
            for k, v in b.items():
                d[k] = d.get(k, 0) + v * t
            return wnorm(d)
    return {"hand" + s: 1.0}


# ================================================================ the body ===
NT = 32                       # torso and hood ring
NL = 20                       # legs and arms
# Torso rings: y, rx, rz front, rz back, z centre, squareness (2 = ellipse).
TORSO = [
    (0.855, 0.183, 0.128, 0.142, 0.000, 2.3),     # split into the legs
    (0.925, 0.190, 0.136, 0.146, 0.000, 2.3),
    (0.985, 0.176, 0.126, 0.130, 0.002, 2.2),     # belt line
    (1.040, 0.184, 0.140, 0.132, 0.006, 2.2),     # blousing over the belt
    (1.110, 0.188, 0.148, 0.136, 0.006, 2.2),
    (1.185, 0.184, 0.150, 0.140, 0.004, 2.3),
    (1.262, 0.176, 0.148, 0.140, 0.002, 2.4),     # armholes from here up
    (1.322, 0.176, 0.142, 0.136, 0.000, 2.5),
    (1.378, 0.174, 0.130, 0.128, -0.002, 2.5),
    (1.425, 0.164, 0.116, 0.116, -0.004, 2.4),
    (1.462, 0.140, 0.100, 0.102, -0.006, 2.2),    # shoulder line
]
HOLE_ROW0 = 6                 # first torso ring of the armholes (4 rows)
HOOD = [
    (1.500, 0.108, 0.098, 0.100, -0.004, 2.0),    # neck (the hood's skirt)
    (1.530, 0.120, 0.114, 0.116, 0.002, 2.0),     # face opening from here (4 rows)
    (1.585, 0.128, 0.124, 0.124, 0.008, 2.0),
    (1.640, 0.130, 0.128, 0.128, 0.006, 2.0),
    (1.695, 0.128, 0.124, 0.130, 0.002, 2.0),
    (1.750, 0.116, 0.106, 0.124, -0.006, 2.0),
    (1.782, 0.094, 0.080, 0.106, -0.012, 2.0),
    (1.803, 0.064, 0.050, 0.076, -0.018, 2.0),
    (1.815, 0.032, 0.024, 0.040, -0.021, 2.0),
]
HOOD_TOP = 1.820
FACE_ROW0 = 1                 # first hood ring of the face opening (4 rows)


def ring_point(r, k, n=NT):
    y, rx, rzf, rzb, cz, sq = r
    a = 2 * math.pi * k / n
    c, s = math.cos(a), math.sin(a)
    e = 2.0 / sq
    x = rx * math.copysign(abs(c) ** e, c)
    z = cz + (rzf if s > 0 else rzb) * math.copysign(abs(s) ** e, s)
    return np.array([x, y, z])


# Mask seal outline (where the hood's elastic sits): centre, half sizes.
FACE_C = np.array([0.0, 1.632, 0.0])
FACE_A = 0.080                # half-width
FACE_BT = 0.108               # up (over the brow)
FACE_BB = 0.096               # down (under the chin)


def face_outline(phi, grow=0.0):
    """A point on the mask's outer seal outline at angle phi (0 = +X, pi/2 =
    up), wrapping round the face: the sides are further back."""
    c, s = math.cos(phi), math.sin(phi)
    x = (FACE_A + grow) * c
    y = FACE_C[1] + (FACE_BT if s > 0 else FACE_BB) * s + grow * s
    z = 0.050 + 0.040 * abs(s) ** 0.9 - 0.006 * (1 - abs(s)) + (0.012 if s < 0 else 0.004) * abs(s)
    return np.array([x, y, z + grow * 0.2])


def build_body():
    mb = MB()
    rings = []                # torso + hood ring vertex indices
    allr = TORSO + HOOD
    for ri, r in enumerate(allr):
        y = r[0]
        ids = []
        for k in range(NT):
            p = ring_point(r, k)
            part = "torso" if ri < len(TORSO) else "hood"
            ids.append(mb.add(p, part, (y, math.atan2(p[2], p[0]), 0.0), w_torso(y)))
        rings.append(ids)
    top = mb.add((0, HOOD_TOP, -0.02), "hood", (HOOD_TOP, 0.0, 0.0), w_torso(HOOD_TOP))
    # The bottom ring dips to the crotch at the front and back centre.
    b0 = rings[0]
    for k in range(NT):
        a = 2 * math.pi * k / NT
        mb.v[b0[k]][1] -= 0.035 * abs(math.sin(a)) ** 3
    # Holes: right armhole (+X, around k=0), left (k=16), face (k=8 on the hood).
    def in_hole(ri, k):
        if HOLE_ROW0 <= ri < HOLE_ROW0 + 4:
            if ((k + 3) % NT) < 6 or ((k - 13) % NT) < 6:
                return True
        hr = ri - len(TORSO)
        if FACE_ROW0 <= hr < FACE_ROW0 + 4 and 5 <= k < 11:
            return True
        return False
    for ri in range(len(allr) - 1):
        for k in range(NT):
            if in_hole(ri, k):
                continue
            k1 = (k + 1) % NT
            tag = "body" if ri < len(TORSO) - 1 else "hood"
            mb.face([rings[ri][k], rings[ri][k1], rings[ri + 1][k1], rings[ri + 1][k]], tag)
    cap_fan(mb, rings[-1], top, "hood")
    # UV seam: up the middle of the back, torso and hood
    for ri in range(len(allr) - 1):
        mb.seams.add((rings[ri][24], rings[ri + 1][24]))
    mb.seams.add((rings[-1][24], top))

    def hole_loop(r0, kc):
        """Boundary of the 4-row x 6-column hole at ring r0, columns
        kc-3..kc+3, as a loop: bottom edge, front... (k increasing along
        the bottom, then up, back along the top, down)."""
        lp = []
        for j in range(6):
            lp.append(rings[r0][(kc - 3 + j) % NT])
        for i in range(4):
            lp.append(rings[r0 + i][(kc + 3) % NT])
        for j in range(6):
            lp.append(rings[r0 + 4][(kc + 3 - j) % NT])
        for i in range(4):
            lp.append(rings[r0 + 4 - i][(kc - 3) % NT])
        return lp

    # ---------------------------------------------------------------- legs
    crotch = [mb.add((0, 0.772, 0.070), "torso", (0.772, 0, 0), {"hips": 1}),
              mb.add((0, 0.758, 0.0), "torso", (0.758, 0, 0), {"hips": 1}),
              mb.add((0, 0.770, -0.074), "torso", (0.770, 0, 0), {"hips": 1})]
    for side in (1, -1):
        if side > 0:
            lp = [b0[(24 + j) % NT] for j in range(17)] + crotch      # back .. +X .. front, crotch front..back
        else:
            lp = [b0[8 + j] for j in range(17)] + crotch[::-1]        # front .. -X .. back, crotch back..front
        build_leg(mb, lp, side)
    # ---------------------------------------------------------------- arms
    for side in (1, -1):
        kc = 0 if side > 0 else 16
        lp = hole_loop(HOLE_ROW0, kc)
        build_arm(mb, lp, side)
    # ---------------------------------------------------------- face hole
    fl = hole_loop_face(rings)
    build_face_hem(mb, fl)
    return mb


def hole_loop_face(rings):
    r0 = len(TORSO) + FACE_ROW0
    lp = []
    for j in range(6):
        lp.append(rings[r0][5 + j])
    for i in range(4):
        lp.append(rings[r0 + i][11])
    for j in range(6):
        lp.append(rings[r0 + 4][11 - j])
    for i in range(4):
        lp.append(rings[r0 + 4 - i][5])
    return lp


def angle_around(p, c, u, v):
    d = p - c
    return math.atan2(float(np.dot(d, v)), float(np.dot(d, u)))


def build_face_hem(mb, lp):
    """The hood's face opening sits on the mask's seal outline, then rolls
    over in an elastic hem tucked against the mask."""
    phis = []
    for i in lp:
        p = mb.v[i]
        phis.append(math.atan2(p[1] - FACE_C[1], p[0]))
    for i, ph in zip(lp, phis):
        q = face_outline(ph, 0.016)
        mb.v[i] = np.array([q[0], q[1], q[2] + 0.002])
        mb.fc[i] = (q[1], ph, 1.0)
    e1, e2 = [], []
    for i, ph in zip(lp, phis):
        q = face_outline(ph, 0.008)
        e1.append(mb.add((q[0], q[1], q[2] + 0.011), "hood", (q[1], ph, 2.0), w_torso(1.7)))
    for i, ph in zip(lp, phis):
        q = face_outline(ph, -0.001)
        e2.append(mb.add((q[0], q[1], q[2] + 0.004), "hood", (q[1], ph, 3.0), w_torso(1.7)))
    bridge(mb, lp, e1, "hood")
    bridge(mb, e1, e2, "hood")
    mb.face_hem = (lp, e1, e2)


def reorder_by_angle(mb, lp, c, u, v):
    """The loop's vertices with their angles around c in the (u, v) plane,
    rotated to start nearest angle 0 and running towards +v."""
    ang = [angle_around(mb.v[i], c, u, v) for i in lp]
    # direction: make angles increase along the loop
    inc = sum(((ang[(i + 1) % len(lp)] - ang[i] + math.pi) % (2 * math.pi) - math.pi) for i in range(len(lp)))
    if inc < 0:
        lp = lp[::-1]
        ang = ang[::-1]
    i0 = min(range(len(lp)), key=lambda i: abs(ang[i]))
    lp = lp[i0:] + lp[:i0]
    ang = ang[i0:] + ang[:i0]
    # unwrap to increasing 0..2pi
    out = [ang[0]]
    for a in ang[1:]:
        while a < out[-1]:
            a += 2 * math.pi
        out.append(a)
    return lp, out


def tube_rings(mb, first, first_ang, rings, part, tag, side, wfun, fold0=0.0, seam_ang=math.pi):
    """Continues a loop (with its angles) into rings: each ring is (centre,
    u, v, ru, rv, blend) where blend 0 keeps the first loop's angles and 1
    spaces them evenly. Returns the ring vertex lists."""
    n = len(first)
    even = [first_ang[0] + 2 * math.pi * i / n for i in range(n)]
    # the UV seam runs down the column nearest seam_ang (the limb's inside)
    sc = min(range(n), key=lambda i: abs(math.remainder(even[i] - seam_ang, 2 * math.pi)))
    prev = first
    out = [first]
    tlen = fold0
    pc = None
    for (c, u, v, ru, rv, bl) in rings:
        c = np.array(c, np.float64)
        if pc is not None:
            tlen += float(np.linalg.norm(c - pc))
        pc = c
        ids = []
        for i in range(n):
            a = first_ang[i] * (1 - bl) + even[i] * bl
            p = c + np.array(u) * math.cos(a) * ru + np.array(v) * math.sin(a) * rv
            ids.append(mb.add(p, part, (tlen, a, 0.0), wfun(p)))
        bridge(mb, prev, ids, tag)
        mb.seams.add((prev[sc], ids[sc]))
        prev = ids
        out.append(ids)
    return out


def nz(a):
    a = np.array(a, np.float64)
    return a / np.linalg.norm(a)


# Leg rings: y, centre x offset (outwards), centre z, rx, rz.
LEG = [
    (0.725, 0.006, 0.004, 0.106, 0.112),
    (0.650, 0.004, 0.006, 0.104, 0.106),
    (0.580, 0.002, 0.008, 0.099, 0.100),
    (0.525, 0.0, 0.010, 0.094, 0.095),
    (0.475, 0.0, 0.012, 0.090, 0.092),     # knee
    (0.425, 0.0, 0.010, 0.088, 0.090),
    (0.365, 0.0, 0.004, 0.086, 0.088),
    (0.315, 0.0, 0.002, 0.083, 0.086),     # bunching over the boot
    (0.275, 0.0, -0.004, 0.076, 0.086),
    (0.248, 0.0, -0.010, 0.060, 0.080),    # gathered under the tape
    (0.222, 0.0, -0.012, 0.058, 0.078),
]


def build_leg(mb, lp, side):
    cx = 0.1 * side
    c0 = np.array([cx, 0.8, 0.0])
    u = np.array([side, 0, 0.0])          # outwards
    v = np.array([0, 0, 1.0])             # front
    lp, ang = reorder_by_angle(mb, lp, c0, u, v)
    mb.junctions = getattr(mb, "junctions", []) + [list(lp)]
    rings = []
    for i, (y, ox, cz, rx, rz) in enumerate(LEG):
        bl = min(1.0, (i + 1) / 3.0)
        rings.append(((cx + ox * side, y, cz), u, v, rx, rz, bl))
    out = tube_rings(mb, lp, ang, rings, "leg" + sfx(side), "body", side, lambda p: w_leg(p[1], side))
    flip_if_needed(mb, out, side)
    mb.leg_end = getattr(mb, "leg_end", {})
    mb.leg_end[side] = out[-1]


# Arm: after the hole loop, two shoulder rings turning from the torso's side
# to hanging down, then rings down the arm to the cuff (gathered under the
# tape over the glove's gauntlet).
def arm_axis_point(y, side):
    """Sleeve centre at height y: the bone line pushed out a little (more at
    the shoulder) so the baggy sleeve clears the torso."""
    sh, el, wr = BPOS["uarm" + sfx(side)], BPOS["farm" + sfx(side)], BPOS["hand" + sfx(side)]
    if y >= el[1]:
        t = (sh[1] - y) / (sh[1] - el[1])
        p = sh + (el - sh) * t
    else:
        t = (el[1] - y) / (el[1] - wr[1])
        p = el + (wr - el) * t
    push = 0.010 * sstep(0.95, 1.30, y) + 0.004
    return np.array([p[0] + side * push, y, p[2]])


ARM = [   # y, ru (out-in), rv (front-back), blend
    (1.218, 0.074, 0.078, 0.9),
    (1.165, 0.072, 0.076, 1.0),
    (1.120, 0.073, 0.076, 1.0),     # elbow
    (1.075, 0.070, 0.073, 1.0),
    (1.025, 0.067, 0.070, 1.0),
    (0.985, 0.064, 0.066, 1.0),     # bunching over the glove
    (0.955, 0.058, 0.060, 1.0),
    (0.935, 0.050, 0.052, 1.0),     # gathered under the tape
    (0.918, 0.048, 0.050, 1.0),
]


def build_arm(mb, lp, side):
    # Hole centre and plane (the torso's side): u up, v front.
    pts = np.array([mb.v[i] for i in lp])
    hc = pts.mean(0)
    lp, ang = reorder_by_angle(mb, lp, hc, np.array([0, 1.0, 0]), np.array([0, 0, 1.0]))
    mb.junctions = getattr(mb, "junctions", []) + [list(lp)]
    # Hole angle psi (0 = up, pi/2 = front) -> sleeve angle a (0 = out,
    # pi/2 = front): the same numbers with u = up/out.
    rings = []
    # Shoulder ring A: tilted 45 degrees, out and down from the hole.
    ca = np.array([side * 0.208, 1.370, -0.004])
    ua = nz([side * 0.9, 1.0, 0])
    rings.append((ca, ua, (0, 0, 1.0), 0.082, 0.086, 0.35))
    # Ring B: nearly horizontal, round the top of the upper arm.
    cb = arm_axis_point(1.298, side) + np.array([0, 0, -0.002])
    ub = nz([side * 1.0, 0.45, 0])
    rings.append((cb, ub, (0, 0, 1.0), 0.077, 0.081, 0.7))
    for (y, ru, rv, bl) in ARM:
        c = arm_axis_point(y, side)
        rings.append((c, (side * 1.0, 0, 0), (0, 0, 1.0), ru, rv, bl))
    out = tube_rings(mb, lp, ang, rings, "arm" + sfx(side), "body", side, lambda p: w_arm(p[1], side))
    flip_if_needed(mb, out, side)
    mb.arm_end = getattr(mb, "arm_end", {})
    mb.arm_end[side] = out[-1]


def flip_if_needed(mb, out, side):
    pass        # winding is made consistent afterwards (recalc normals)



# ============================================================ loft helper ===
def loft(mb, rings, part, tag, wfun, cap0=None, cap1=None, closed=True, col=(0.0, 0.0, 0.0), seam_col=None):
    """Quads between successive rings of points (lists of equal length);
    cap0/cap1: a centre point to close the first/last ring with a fan.
    seam_col: the column whose edges are UV seams."""
    ids = []
    for r in rings:
        ids.append([mb.add(p, part, w=wfun(p), col=col) for p in r])
    for a, b in zip(ids, ids[1:]):
        bridge(mb, a, b, tag, closed)
    if cap0 is not None:
        c = mb.add(cap0, part, w=wfun(cap0), col=col)
        cap_fan(mb, ids[0], c, tag, flip=True)
    if cap1 is not None:
        c = mb.add(cap1, part, w=wfun(cap1), col=col)
        cap_fan(mb, ids[-1], c, tag)
    if seam_col is not None:
        for a, b in zip(ids, ids[1:]):
            mb.seams.add((a[seam_col], b[seam_col]))
    return ids


def frame_of(d):
    """Two unit vectors perpendicular to d."""
    d = nz(d)
    up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    u = nz(np.cross(up, d))
    v = np.cross(d, u)
    return u, v


def circle(c, d, r, n, rv=None, start=0.0):
    u, v = frame_of(d)
    rv = r if rv is None else rv
    return [np.asarray(c) + u * math.cos(start + 2 * math.pi * i / n) * r + v * math.sin(start + 2 * math.pi * i / n) * rv
            for i in range(n)]


def W(bone):
    return lambda p: {bone: 1.0}


# =================================================================== mask ===
LENS_CY = 1.648


def lens_outline(t, grow=0.0):
    c, s = math.cos(t), math.sin(t)
    e = 2 / 2.6
    x = (0.064 + grow) * math.copysign(abs(c) ** e, c)
    y = LENS_CY + ((0.060 if s > 0 else 0.066) + grow) * math.copysign(abs(s) ** e, s)
    return x, y


def lens_z(x, y):
    return 0.025 + math.sqrt(max(0.112 ** 2 - x * x, 0.0)) - 2.0 * (y - LENS_CY) ** 2


def lens_pt(t, grow=0.0, lift=0.0):
    x, y = lens_outline(t, grow)
    return np.array([x, y, lens_z(x, y) + lift])


FILTERS = [(s, np.array([s * 0.066, 1.566, 0.092]), nz([s * 0.78, -0.22, 0.6])) for s in (1, -1)]


def build_mask(hi=False):
    """Full-face respirator: rubber facepiece, panoramic lens in a clamped
    frame, speech/exhalation module, two filter canisters."""
    mb = MB()
    n = 96 if hi else 32
    ts = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]     # start under the chin
    wh = W("head")
    # facepiece: from the seal outline (under the hood's hem) to the frame
    # a flange tucked behind the hood's elastic hem (no gap shows round it)
    rings = [[face_outline(t, 0.010) - np.array([0.0, 0.0, 0.006]) for t in ts]]
    steps = (0.0, 0.25, 0.5, 0.75, 1.0) if hi else (0.0, 0.4, 0.75, 1.0)
    for tt in steps:
        r = []
        for t in ts:
            o = face_outline(t, -0.004)
            i = lens_pt(t, 0.0105, -0.001)
            p = o + (i - o) * tt
            p[2] += 0.011 * math.sin(math.pi * tt) * (1 - 0.5 * abs(math.cos(t)))
            r.append(p)
        rings.append(r)
    loft(mb, rings, "mask", "mask", wh, seam_col=0)
    # lens, under the frame's lip to a centre point
    gl = (0.003, -0.008, -0.02, -0.035, -0.048) if hi else (0.003, -0.016, -0.036)
    rings = [[lens_pt(t, g) for t in ts] for g in gl]
    x, y = 0.0, LENS_CY - 0.003
    loft(mb, rings, "lens", "mask", wh, cap1=np.array([x, y, lens_z(x, y)]), col=(0.0, 1.0, 0.0), seam_col=None)
    # frame: inner lip, flat top, outer slope down onto the facepiece
    prof_ = [(-0.0035, 0.0012), (-0.001, 0.0052), (0.0075, 0.0058), (0.0115, 0.0002)]
    if hi:
        prof_ = [(-0.0035, 0.0010), (-0.0028, 0.0035), (-0.0012, 0.0053), (0.0008, 0.0060), (0.0065, 0.0060),
                 (0.0088, 0.0052), (0.0108, 0.0025), (0.0118, 0.0000)]
    rings = [[lens_pt(t, g, h) for t in ts] for g, h in prof_]
    loft(mb, rings, "frame", "mask", wh, seam_col=0)
    # speech / exhalation module under the lens
    mc = np.array([0.0, 1.548, 0.112])
    nm = 48 if hi else 12
    secs = [(0.000, 0.028, 0.024), (0.022, 0.027, 0.023), (0.040, 0.022, 0.019), (0.048, 0.018, 0.015)]
    if hi:
        secs = [(0.000, 0.028, 0.024), (0.012, 0.0282, 0.0242), (0.024, 0.0275, 0.0235), (0.034, 0.025, 0.021),
                (0.041, 0.0225, 0.019), (0.0455, 0.0205, 0.017), (0.048, 0.0185, 0.0155)]
    d = nz([0, -0.25, 1.0])
    rings = []
    for (o, rx, ry) in secs:
        r = []
        for i in range(nm):
            a = -math.pi / 2 + 2 * math.pi * i / nm
            c, s_ = math.cos(a), math.sin(a)
            e = 2 / 3.0
            px = rx * math.copysign(abs(c) ** e, c)
            py = ry * math.copysign(abs(s_) ** e, s_)
            r.append(mc + np.array([px, py, 0]) + d * o)
        rings.append(r)
    loft(mb, rings, "module", "mask", wh, cap1=mc + d * (secs[-1][0] + 0.001), seam_col=0)
    # filter canisters on threaded mounts
    for side, p0, fd in FILTERS:
        nf = 64 if hi else 16
        mount = [(0.000, 0.021), (0.012, 0.021)] if not hi else [(0.0, 0.0215), (0.004, 0.0222), (0.008, 0.0215), (0.012, 0.0222)]
        loft(mb, [circle(p0 + fd * o, fd, r, 10 if not hi else 40) for o, r in mount], "filter", "mask", wh)
        body = [(0.010, 0.030), (0.012, 0.0405), (0.050, 0.0415), (0.055, 0.0365), (0.0555, 0.033)]
        if hi:
            body = [(0.010, 0.030), (0.0108, 0.037), (0.0125, 0.0405), (0.016, 0.0412), (0.046, 0.0415),
                    (0.050, 0.0405), (0.0535, 0.038), (0.0552, 0.0355), (0.0558, 0.033)]
        rings = [circle(p0 + fd * o, fd, r, nf, start=0.3) for o, r in body]
        loft(mb, rings, "filter", "mask", wh, cap1=p0 + fd * 0.0558, seam_col=0)
    return mb


# ================================================================== gloves ===
def glove_parts(side, hi=False):
    """Rings (centre, x radius, z radius) of the gauntlet and palm, and the
    finger and thumb paths, for the glove on the +X (1) or -X hand."""
    s = side
    wx = 0.23 * s
    pal = [(0.976, 0.0, 0.044, 0.047), (0.948, 0.0, 0.0425, 0.045), (0.918, 0.0, 0.039, 0.0415), (0.892, 0.0, 0.0335, 0.0385),
           (0.866, -0.002, 0.026, 0.0405), (0.832, -0.003, 0.0215, 0.0465), (0.800, -0.002, 0.0195, 0.0475),
           (0.782, -0.001, 0.016, 0.0445)]
    fingers = []
    for (z, r, ln) in ((0.031, 0.0112, 0.074), (0.0105, 0.0117, 0.082), (-0.0105, 0.0112, 0.077), (-0.030, 0.0100, 0.062)):
        base = np.array([wx - 0.001 * s, 0.796, z])
        pts = [base]
        ang = 0.0
        p = base.copy()
        segl = [0.0, ln * 0.42, ln * 0.33, ln * 0.25]
        curls = [0.0, 0.22, 0.42, 0.55]
        for k in range(1, 4):
            ang += curls[k]
            dvec = np.array([-s * math.sin(ang), -math.cos(ang), 0.0])
            p = p + dvec * segl[k]
            pts.append(p.copy())
        fingers.append((pts, r))
    tb = np.array([wx - 0.004 * s, 0.858, 0.034])
    thumb = [tb, tb + np.array([-0.010 * s, -0.026, 0.016]), tb + np.array([-0.018 * s, -0.048, 0.018]),
             tb + np.array([-0.024 * s, -0.066, 0.014])]
    return wx, pal, fingers, (thumb, 0.0128)


def tube_along(mb, pts, r, n, part, tag, wfun, tip=True, rscale=None, seam=True, closed_base=False):
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        rr = r * (rscale[i] if rscale else 1.0)
        rings.append(circle(p, d, rr, n))
    end = pts[-1] + nz(pts[-1] - pts[-2]) * r * 0.9 if tip else None
    return loft(mb, rings, part, tag, wfun, cap0=pts[0] if closed_base else None, cap1=end, seam_col=0 if seam else None)


def build_glove(side, hi=False):
    mb = MB()
    wx, pal, fingers, thumb = glove_parts(side, hi)
    hb = "hand" + sfx(side)
    fb = "farm" + sfx(side)

    def wg(p):
        t = sstep(0.90, 0.95, p[1])
        return wnorm({hb: 1 - t * 0.5, fb: t * 0.5})
    n = 40 if hi else 10
    rings = []
    for (y, ox, rx, rz) in pal:
        c = np.array([wx + ox * side, y, 0.0])
        rings.append([c + np.array([math.cos(2 * math.pi * i / n) * rx, 0, math.sin(2 * math.pi * i / n) * rz]) for i in range(n)])
    if hi:
        # more rings between (for smooth voxel union)
        dense = []
        for a, b in zip(rings, rings[1:]):
            for t in (0.0, 0.33, 0.66):
                dense.append([pa + (pb - pa) * t for pa, pb in zip(a, b)])
        dense.append(rings[-1])
        rings = dense
    last = pal[-1]
    loft(mb, rings, "glove", "glove" + sfx(side), wg, cap1=np.array([wx + last[1] * side, last[0] - 0.006, 0.0]),
         cap0=np.mean(rings[0], 0) if hi else None,
         seam_col=n // 2 if side > 0 else 0)
    nf = 24 if hi else 6
    for pts, r in fingers + [thumb]:
        if hi:
            fine = []
            for a, b in zip(pts, pts[1:]):
                for t in (0.0, 0.25, 0.5, 0.75):
                    fine.append(a + (b - a) * t)
            fine.append(pts[-1])
            pts = fine
        sc = [1.0] * (len(pts) - 1) + [0.9]
        tube_along(mb, pts, r, nf, "glove", "glove" + sfx(side), lambda p: {hb: 1.0}, rscale=sc, closed_base=hi)
    return mb


# ============================================================ accessories ===
def ray_ring(bvh, y, centre, n, out, start=-math.pi / 2):
    """Points on the high body round a horizontal ring at height y about
    centre (x, z), pushed out by `out` (Godot axes)."""
    pts = []
    for i in range(n):
        a = start + 2 * math.pi * i / n
        d = np.array([math.cos(a), 0, math.sin(a)])
        o = np.array([centre[0], y, centre[1]]) + d * 0.6
        hit = bvh.ray_cast(B(o), B(-d), 1.0)
        if hit[0] is None:
            pts.append(np.array([centre[0], y, centre[1]]) + d * 0.15)
            continue
        hp = np.array([hit[0].x, hit[0].z, -hit[0].y])
        pts.append(hp + d * out)
    return pts


def band(mb, bvh, ys_outs, centre, n, part, tag, wfun, seam=True, col=(0.0, 0.0, 0.0), start=-math.pi / 2):
    """A band round the body or a limb: rings at (y, out) sampled from the
    high body; out < 0 means 'the same as the ring before, tucked in'."""
    rings = []
    for (y, out) in ys_outs:
        rings.append(ray_ring(bvh, y, centre, n, out, start))
    return loft(mb, rings, part, tag, wfun, seam_col=0 if seam else None, col=col)


class Caster:
    """Ray casts (Godot axes) against some objects' meshes."""

    def __init__(self, obs):
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get()
        self.trees = [BVHTree.FromObject(o, dg) for o in obs]

    def cast(self, o, d, dist=2.0):
        best = None
        for t in self.trees:
            h = t.ray_cast(B(o), B(d), dist)
            if h[0] is not None and (best is None or h[3] < best[3]):
                best = h
        if best is None:
            return None, None
        p = best[0]
        n = best[1]
        return np.array([p.x, p.z, -p.y]), np.array([n.x, n.z, -n.y])

    def radial(self, c, a, y, far=0.4):
        """Outermost surface point round centre (x, z) at angle a and height y."""
        d = np.array([math.cos(a), 0.0, math.sin(a)])
        o = np.array([c[0], y, c[1]]) + d * far
        p, n = self.cast(o, -d, far)
        return p, d

    def radial_out(self, c, a, y, rmax):
        """Outermost surface point within rmax of centre (x, z), marching
        out from the centre (so other limbs further out are ignored)."""
        d = np.array([math.cos(a), 0.0, math.sin(a)])
        o = np.array([c[0], y, c[1]])
        t, last = 0.0, None
        for _ in range(12):
            p, n = self.cast(o + d * t, d, rmax - t)
            if p is None:
                break
            last = p
            t = float((p - o) @ d) + 1e-4
        return last, d


def strap_rings(cast, centre_fn, ys, n, outs, start=-math.pi / 2, probe=None, floor=None, rmax=None):
    """Rings of a band (tape, belt) round a limb or the body: for each angle
    the outermost surface over the band's height (probe heights) plus
    `out` for each ring (y, out). floor(a, y): a minimum radius."""
    probe = probe or ys
    rings = []
    rads = []
    for i in range(n):
        a = start + 2 * math.pi * i / n
        best = 0.0
        for y in probe:
            c = centre_fn(y)
            p, d = cast.radial(c, a, y) if rmax is None else cast.radial_out(c, a, y, rmax)
            if p is not None:
                best = max(best, math.hypot(p[0] - c[0], p[2] - c[1]))
        rads.append(best)
    for y, out in zip(ys, outs):
        c = centre_fn(y)
        r = []
        for i in range(n):
            a = start + 2 * math.pi * i / n
            rad = rads[i] + out
            if floor is not None:
                rad = max(rad, floor(a, y))
            r.append(np.array([c[0] + math.cos(a) * rad, y, c[1] + math.sin(a) * rad]))
        rings.append(r)
    return rings


def build_tapes(cast, hi=False):
    """Duct tape round the cuffs (over the gloves) and the legs (over the
    boots): rings sampled off the high suit, the bottom edge tucked onto
    the glove / boot."""
    mb = MB()
    n = 64 if hi else 20
    for side in (1, -1):
        ys = [0.912, 0.9145, 0.917, 0.942, 0.9455, 0.948]
        outs = [-0.0105, -0.0035, 0.0028, 0.0030, 0.0008, -0.004]
        if not hi:
            ys = [0.912, 0.917, 0.9445, 0.948]
            outs = [-0.006, 0.0045, 0.0045, -0.002]
        rings = strap_rings(cast, lambda y: arm_axis(y, side), ys, n, outs, probe=[0.917, 0.925, 0.935, 0.945], rmax=0.11)
        loft(mb, rings, "tape", "acc", lambda p, s_=side: w_arm(p[1], s_), seam_col=n // 2)
        ys = [0.218, 0.2205, 0.224, 0.266, 0.2695, 0.272]
        outs = [-0.012, -0.004, 0.0028, 0.0030, 0.0008, -0.004]
        if not hi:
            ys = [0.214, 0.222, 0.2685, 0.272]
            outs = [-0.006, 0.0045, 0.0045, -0.002]
        rings = strap_rings(cast, lambda y: leg_axis(y, side), ys, n, outs, probe=[0.224, 0.235, 0.25, 0.262, 0.27], rmax=0.13)
        loft(mb, rings, "tape", "acc", lambda p, s_=side: w_leg(p[1], s_), seam_col=n // 2)
    return mb


BELT_Y0, BELT_Y1 = 0.977, 1.023


def build_belt(cast, hi=False):
    """Black webbing belt with a side-release buckle at the front and a
    pouch on the -X hip."""
    mb = MB()
    n = 128 if hi else 32
    if hi:
        ys = [BELT_Y0, BELT_Y0 + 0.001, BELT_Y0 + 0.0028, BELT_Y1 - 0.0028, BELT_Y1 - 0.001, BELT_Y1]
        outs = [0.0008, 0.0035, 0.0052, 0.0052, 0.0035, 0.0008]
    else:
        ys = [BELT_Y0, BELT_Y0 + 0.0025, BELT_Y1 - 0.0025, BELT_Y1]
        outs = [0.0008, 0.0052, 0.0052, 0.0008]
    rings = strap_rings(cast, lambda y: (0.0, 0.003), ys, n, outs, probe=[0.99, 1.0, 1.01])
    loft(mb, rings, "belt", "acc", lambda p: w_torso(p[1]), seam_col=n * 3 // 4 if False else 0)
    # buckle: a rounded block at the front
    front, _ = cast.radial((0.0, 0.003), math.pi / 2, 1.0)
    bc = front + np.array([0.0, 0.0, 0.0065])
    nb = 48 if hi else 12
    secs = [(-0.004, 0.0255, 0.0205), (0.0035, 0.0265, 0.0215), (0.0055, 0.0245, 0.0195)]
    if hi:
        secs = [(-0.004, 0.0255, 0.0205), (0.002, 0.0265, 0.0215), (0.0042, 0.026, 0.021), (0.0055, 0.0248, 0.0198), (0.006, 0.023, 0.018)]
    rings = []
    for (o, rx, ry) in secs:
        r = []
        for i in range(nb):
            a = -math.pi / 2 + 2 * math.pi * i / nb
            c, s_ = math.cos(a), math.sin(a)
            e = 2 / 4.0
            r.append(bc + np.array([rx * math.copysign(abs(c) ** e, c), ry * math.copysign(abs(s_) ** e, s_), o]))
        rings.append(r)
    loft(mb, rings, "buckle", "acc", lambda p: w_torso(p[1]), cap1=bc + np.array([0, 0, secs[-1][0] + 0.0005]))
    # pouch on the hip
    a0 = math.radians(152)
    pts = []
    pc, _ = cast.radial((0.0, 0.003), a0, 0.97)
    nrm = nz([math.cos(a0), 0.0, math.sin(a0)])
    tan = nz(np.cross([0, 1.0, 0], nrm))
    npz = 40 if hi else 10
    secs = [(1.024, 0.044, 0.016), (1.012, 0.050, 0.022), (0.985, 0.052, 0.025), (0.935, 0.052, 0.025),
            (0.912, 0.049, 0.021), (0.903, 0.042, 0.014)]
    rings = []
    for (y, hw, hd) in secs:
        base, _ = cast.radial((0.0, 0.003), a0, y)
        c = base + nrm * (hd + 0.006)
        r = []
        for i in range(npz):
            a = -math.pi / 2 + 2 * math.pi * i / npz
            cc, ss = math.cos(a), math.sin(a)
            e = 2 / 3.2
            r.append(c + tan * hw * math.copysign(abs(cc) ** e, cc) + nrm * hd * math.copysign(abs(ss) ** e, ss))
        rings.append(r)
    if hi:
        dense = []
        for ra, rb in zip(rings, rings[1:]):
            for t in (0.0, 0.25, 0.5, 0.75):
                dense.append([pa + (pb - pa) * t for pa, pb in zip(ra, rb)])
        dense.append(rings[-1])
        rings = dense
    top_c = np.mean(rings[0], 0)
    bot_c = np.mean(rings[-1], 0)
    loft(mb, rings, "pouch", "acc", lambda p: w_torso(p[1]), cap0=top_c + np.array([0, 0.002, 0]), cap1=bot_c - np.array([0, 0.002, 0]))
    mb.pouch = (a0, nrm, tan)
    return mb


def build_torch(cast, hi=False):
    """A small clip-on torch on the chest (the beam other players see)."""
    mb = MB()
    o = np.array([0.105, 1.30, 0.5])
    p, nrm = cast.cast(o, np.array([0, 0, -1.0]))
    d = nz(nrm * 0.35 + np.array([0, 0, 1.0]))
    base = p + d * 0.004
    nt = 40 if hi else 10
    secs = [(0.0, 0.012), (0.004, 0.0165), (0.050, 0.0165), (0.056, 0.0185), (0.068, 0.0185), (0.069, 0.0168)]
    if hi:
        secs = [(0.0, 0.012), (0.0035, 0.016), (0.006, 0.0165), (0.048, 0.0165), (0.052, 0.0175), (0.056, 0.0185),
                (0.0665, 0.0185), (0.0685, 0.0178), (0.069, 0.0168)]
    rings = [circle(base + d * o_, d, r, nt) for o_, r in secs]
    loft(mb, rings, "torch", "acc", W("chest"), cap0=base, seam_col=0)
    lens = [circle(base + d * 0.069, d, 0.0168, nt), circle(base + d * 0.0675, d, 0.0128, nt)]
    loft(mb, lens, "torch", "acc", W("chest"), cap1=base + d * 0.0682, col=(1.0, 0.0, 0.0))
    mb.torch = (base, d)
    build_torch.last = (base, d)
    return mb


# ================================================================== boots ===
def load_boots():
    """Poly Haven rubber_boots (dirty pair): the +X boot is the scan's left,
    the -X boot its right; scaled to the suit's feet (sole at y 0, heel at
    z -0.085, toe pointing +Z, a little wider). Returns {side: object}."""
    path = os.path.join(SRC, "rubber_boots", "rubber_boots_2k.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    out = {}
    for o in new:
        if o.type != "MESH" or "dirt" not in o.name:
            if o.type == "MESH":
                bpy.data.objects.remove(o)
            continue
        side = 1 if o.name.endswith("_l") else -1
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        co = co_of(o.data)
        cx = (co[:, 0].min() + co[:, 0].max()) / 2
        ymax = co[:, 1].max()
        co[:, 0] = (co[:, 0] - cx) * 1.12 * 1.05 + 0.1 * side
        co[:, 1] = (co[:, 1] - ymax) * 1.05 + 0.085          # heel back at Godot z -0.085
        co[:, 2] = co[:, 2] * 1.05
        # the shaft's top slimmer and a little forward, so it stays inside
        # the trouser leg (taped round it) even where the folds dip in
        t = smoothstep(0.24, 0.38, co[:, 2])
        top = co[:, 2] > 0.3
        sc = co[top, :2].mean(0)
        k = 1 - 0.10 * t
        co[:, 0] = sc[0] + (co[:, 0] - sc[0]) * k
        co[:, 1] = sc[1] + (co[:, 1] - sc[1]) * k - 0.006 * t
        set_co(o.data, co)
        o.name = "boot_hi" + sfx(side)
        out[side] = o
    return out


def boot_low(hi_ob, side, target=640):
    lo = mesh_copy(hi_ob, "boot_lo" + sfx(side))
    m = lo.modifiers.new("dec", "DECIMATE")
    m.ratio = target / max(1, sum(len(p.vertices) - 2 for p in lo.data.polygons))
    m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(lo.evaluated_get(dg))
    lo.modifiers.clear()
    lo.data = me
    mb = MB()
    co = g_of(co_of(me))
    s = sfx(side)
    for p in co:
        # stiff rubber: the shaft goes with the shin, the foot with the foot
        t = sstep(0.075, 0.16, p[1]) * (1 - sstep(0.05, 0.11, p[2]) * (1 - sstep(0.14, 0.2, p[1])))
        mb.add(p, "boot", w=wnorm({"shin" + s: t, "foot" + s: 1 - t}))
    for poly in me.polygons:
        mb.face(list(poly.vertices), "boot" + sfx(side))
    bpy.data.objects.remove(lo)
    return mb

def glove_low(hi_ob, side, target=560):
    """The game glove: the high glove decimated (so the low follows the high
    exactly and the bake has nothing to make up), wrist blended into the
    forearm."""
    lo = mesh_copy(hi_ob, "glove_lo" + sfx(side))
    m = lo.modifiers.new("dec", "DECIMATE")
    m.ratio = target / max(1, sum(len(p.vertices) - 2 for p in lo.data.polygons))
    m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(lo.evaluated_get(dg))
    lo.modifiers.clear()
    lo.data = me
    mb = MB()
    hb, fb = "hand" + sfx(side), "farm" + sfx(side)
    for p in g_of(co_of(me)):
        t = sstep(0.90, 0.95, p[1])
        mb.add(p, "glove", w=wnorm({hb: 1 - t * 0.5, fb: t * 0.5}))
    seen = set()
    for poly in me.polygons:
        k = tuple(sorted(poly.vertices))
        if poly.area < 1e-10 or k in seen:
            continue            # collapsed slivers at the finger tips
        seen.add(k)
        mb.face(list(poly.vertices), "glove" + sfx(side))
    bpy.data.objects.remove(lo)
    return mb

# ============================================================ to Blender ===
def to_object(mb, name, smooth=True):
    me = bpy.data.meshes.new(name)
    verts = [tuple(B(p)) for p in mb.v]
    me.from_pydata(verts, [], mb.f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    # fold coordinates and part ids as attributes (point domain)
    fa = me.attributes.new("fold", "FLOAT_VECTOR", "POINT")
    fa.data.foreach_set("vector", np.array([list(c) for c in mb.fc], np.float32).ravel())
    parts = sorted(set(mb.part))
    pa = me.attributes.new("part", "INT", "POINT")
    pa.data.foreach_set("value", np.array([PART_ID.setdefault(p, len(PART_ID)) for p in mb.part], np.int32))
    fp = me.attributes.new("fpart", "INT", "FACE")
    fp.data.foreach_set("value", np.array([PART_ID.setdefault(mb.fparts[i], len(PART_ID))
                                           for i, f in enumerate(mb.f)], np.int32))
    ta = me.attributes.new("tag", "INT", "FACE")
    ta.data.foreach_set("value", np.array([TAG_ID.setdefault(t, len(TAG_ID)) for t in mb.ftag], np.int32))
    ob["weights"] = 0
    WEIGHTS[name] = mb.w
    COLS[name] = mb.col
    return ob


PART_ID = {}
TAG_ID = {}
WEIGHTS = {}
COLS = {}


def fix_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()



# =============================================================== high poly ===
def mesh_copy(ob, name, levels=0):
    """A new object from ob's evaluated mesh, Catmull-Clark subdivided."""
    c = bpy.data.objects.new(name, ob.data.copy())
    bpy.context.scene.collection.objects.link(c)
    if levels:
        m = c.modifiers.new("sub", "SUBSURF")
        m.levels = m.render_levels = levels
        m.uv_smooth = "PRESERVE_BOUNDARIES"
        m.boundary_smooth = "ALL"
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(c.evaluated_get(dg))
        c.modifiers.clear()
        old = c.data
        c.data = me
        bpy.data.meshes.remove(old)
    return c


def co_of(me):
    a = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def nrm_of(me):
    a = np.zeros(len(me.vertices) * 3)
    me.vertex_normals.foreach_get("vector", a)
    return a.reshape(-1, 3)


def set_co(me, co):
    me.vertices.foreach_set("co", np.asarray(co, np.float64).ravel())
    me.update()


def g_of(co):
    """Blender coordinates to Godot's."""
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)


def b_of(g):
    return np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1)


def vert_parts(me):
    """Each vertex's part from its faces' (the lowest id: the torso at a
    junction)."""
    fp = np.zeros(len(me.polygons), np.int32)
    me.attributes["fpart"].data.foreach_get("value", fp)
    ls = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get("loop_start", ls)
    lt = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get("loop_total", lt)
    lv = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    fpl = np.repeat(fp, lt)
    vp = np.full(len(me.vertices), 999, np.int32)
    np.minimum.at(vp, lv, fpl)
    return vp


def edges_of(me):
    e = np.zeros(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def laplace(val, e, n, iters=1, k=0.5):
    """Smooths a per-vertex field over the mesh edges."""
    val = val.copy()
    deg = np.zeros(n)
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    deg = np.maximum(deg, 1)
    for _ in range(iters):
        acc = np.zeros_like(val)
        np.add.at(acc, e[:, 0], val[e[:, 1]])
        np.add.at(acc, e[:, 1], val[e[:, 0]])
        avg = acc / (deg if val.ndim == 1 else deg[:, None])
        val = val + (avg - val) * k
    return val


def snoise(g, seed, scale, octaves=3):
    """Smooth pseudo noise (-1..1): random plane waves, scale = wavelength (m)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros(len(g))
    amp, tot, lam = 1.0, 0.0, scale
    for o in range(octaves):
        for _ in range(4):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            acc += amp * np.sin(g @ d * (2 * np.pi / lam) + rng.uniform(0, 2 * np.pi))
            tot += amp
        amp *= 0.55
        lam *= 0.5
    return acc / tot * 2.0


def prof(u):
    """Fold cross-section along phase u: broad rounded ridges, narrow creased
    valleys (folded PVC), zero mean."""
    c = np.cos(u * 0.5)
    return np.sqrt(c * c + 0.03) - 0.655


def comp_folds(y, a, yc, W, lam, amp, a_in, seed, wrap=0.35, diamond=0.5, up=1.0, down=1.0, pn=0.0):
    """Compression folds round a limb at a joint: wavy rings, deepest on the
    inside of the bend (a_in), some ending part way round, diamond
    buckling on the sides."""
    rng = np.random.default_rng(seed)
    wob = np.zeros_like(y)
    for m in (1, 2, 3):
        wob += rng.uniform(0.3, 0.6) * lam / m * np.sin(m * a + rng.uniform(0, 6.3))
    u = (y - yc + wob) / lam * 2 * np.pi + pn
    d = (y - yc)
    env = np.exp(-(d / W) ** 2) * np.where(d > 0, up, down)
    inner = (1 + np.cos(a - a_in)) * 0.5
    ang = wrap + (1 - wrap) * inner ** 1.5
    brk = 0.65 + 0.35 * np.sin(2 * a + u * 0.37 + rng.uniform(0, 6.3))
    h = prof(u) * ang * brk
    if diamond:
        k = rng.choice([3, 4])
        dia = 0.5 * (prof(u + k * a) + prof(u - k * a))
        side = np.sin(a - a_in) ** 2
        h = h * (1 - diamond * side) + dia * diamond * side * 0.9
    return amp * env * h


def drape(a, y, n, amp, seed, y0, y1, fade=0.04, twist=0.8):
    """Long hanging folds along a limb or the torso."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.3) + twist * np.sin(y * rng.uniform(3, 6) + rng.uniform(0, 6.3))
    ph2 = rng.uniform(0, 6.3)
    u = n * a + ph + 0.6 * np.sin(a * 2 + ph2)
    env = smoothstep(y0, y0 + fade, y) * (1 - smoothstep(y1 - fade, y1, y))
    mod = 0.6 + 0.4 * np.sin(a * 3 + y * 5 + ph2)
    return amp * env * mod * prof(u)


def leg_axis(y, side):
    ys = [r[0] for r in LEG][::-1]
    ox = np.interp(y, ys, [r[1] for r in LEG][::-1])
    cz = np.interp(y, ys, [r[2] for r in LEG][::-1])
    return side * (0.1 + ox), cz


def arm_axis(y, side):
    pts = np.array([arm_axis_point(yy, side) for yy in np.linspace(0.85, 1.42, 40)])
    return np.interp(y, pts[:, 1], pts[:, 0]), np.interp(y, pts[:, 1], pts[:, 2])


def dist_to_loops(g, loops_pts):
    """Distance from each point to the nearest of some polylines (closed)."""
    from mathutils.kdtree import KDTree
    pts = []
    for lp in loops_pts:
        lp = np.asarray(lp)
        for i in range(len(lp)):
            a, b = lp[i], lp[(i + 1) % len(lp)]
            for t in np.linspace(0, 1, 12, endpoint=False):
                pts.append(a + (b - a) * t)
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    return np.array([kd.find(p)[2] for p in g])


def seam(d, half=0.009, height=0.0007):
    """A taped seam: a raised flat strip centred on d = 0."""
    return height * (1 - smoothstep(half - 0.003, half + 0.0015, np.abs(d)))


def body_folds(g, vp, dj, dhem):
    """Displacement (m, along the normal) of every high-poly body vertex."""
    n = len(g)
    h = np.zeros(n)
    x, y, z = g[:, 0], g[:, 1], g[:, 2]
    jfade = smoothstep(0.004, 0.035, dj)          # 0 at the armholes / crotch
    # ---------------------------------------------------------------- legs
    for side in (1, -1):
        m = vp == PART_ID["leg" + sfx(side)]
        if not m.any():
            continue
        yy = y[m]
        cx, cz = leg_axis(yy, side)
        dx, dz = (x[m] - cx) * side, z[m] - cz
        a = np.arctan2(dz, dx)                     # 0 out, pi/2 front, pi in, -pi/2 back
        r = np.hypot(dx, dz)
        sd = 11 if side > 0 else 23
        hh = np.zeros(m.sum())
        # knee: bunching at the back, bagging at the front
        pn = 1.4 * snoise(g[m], sd + 9, 0.14, 2)
        hh += comp_folds(yy, a, 0.47, 0.085, 0.046, 0.0125, -np.pi / 2, sd, wrap=0.45, diamond=0.55, pn=pn)
        hh += comp_folds(yy, a, 0.555, 0.05, 0.06, 0.006, np.pi / 2, sd + 1, wrap=0.2, diamond=0.0, pn=pn)
        # stacked over the boot top (the leg is taped round the boot)
        acc = comp_folds(yy, a, 0.31, 0.06, 0.034, 0.0115, np.pi / 2, sd + 2, wrap=0.8, diamond=0.45, up=0.8, down=1.2, pn=pn)
        hh += acc * smoothstep(0.268, 0.285, yy)
        # long hanging folds down the thigh and shin
        hh += drape(a, yy, 3, 0.0085, sd + 3, 0.34, 0.72, 0.08)
        hh += drape(a, yy, 5, 0.0035, sd + 4, 0.30, 0.76, 0.06)
        # crotch: diagonal pull folds on the inside of the thigh
        s_arc = (np.mod(a + 2 * np.pi, 2 * np.pi) - np.pi) * r      # 0 on the inseam
        diag = np.sin((s_arc * 0.8 + (yy - 0.75) * 1.0) / 0.035 * 2 * np.pi * 0.5)
        hh += 0.0085 * diag * np.exp(-((yy - 0.69) / 0.07) ** 2) * np.exp(-(s_arc / 0.08) ** 2)
        # seams: inseam and outer side seam
        hh += seam(s_arc) * smoothstep(0.28, 0.31, yy)
        s_out = a * r
        hh += seam(s_out) * smoothstep(0.28, 0.31, yy)
        h[m] = hh * jfade[m] + (seam(s_arc) + seam(s_out))[...] * 0.0 * jfade[m]
    # ---------------------------------------------------------------- arms
    for side in (1, -1):
        m = vp == PART_ID["arm" + sfx(side)]
        if not m.any():
            continue
        yy = y[m]
        cx, cz = arm_axis(yy, side)
        dx, dz = (x[m] - cx) * side, z[m] - cz
        a = np.arctan2(dz, dx)
        r = np.hypot(dx, dz)
        sd = 31 if side > 0 else 47
        hh = np.zeros(m.sum())
        pn = 1.3 * snoise(g[m], sd + 9, 0.12, 2)
        hh += comp_folds(yy, a, 1.115, 0.07, 0.038, 0.0105, np.pi / 2, sd, wrap=0.4, diamond=0.35, pn=pn)
        acc = comp_folds(yy, a, 0.99, 0.045, 0.03, 0.0095, np.pi / 2, sd + 1, wrap=0.85, diamond=0.45, up=0.9, down=1.2, pn=pn)
        hh += acc * smoothstep(0.952, 0.965, yy)
        # under the arm, where the sleeve meets the body
        hh += comp_folds(yy, a, 1.27, 0.05, 0.038, 0.009, np.pi, sd + 2, wrap=0.0, diamond=0.3, pn=pn)
        hh += drape(a, yy, 2, 0.0065, sd + 3, 1.0, 1.30, 0.06)
        s_in = (np.mod(a + 2 * np.pi, 2 * np.pi) - np.pi) * r
        hh += seam(s_in, 0.008) * smoothstep(0.95, 0.97, yy)
        h[m] = hh * jfade[m]
    # --------------------------------------------------------------- torso
    m = vp == PART_ID["torso"]
    yy, xx, zz = y[m], x[m], z[m]
    th = np.arctan2(zz, xx)
    rr = np.hypot(xx, zz)
    hh = np.zeros(m.sum())
    rng = np.random.default_rng(5)
    # gathers above and below the belt (0.977 .. 1.023)
    u = 18 * th + 1.6 * np.sin(3 * th + 1.0) + 0.9 * np.sin(7 * th + 2.0) + 3.0 * (yy - 1.0) + 1.2 * snoise(g[m], 7, 0.1, 2)
    above = 0.0095 * np.exp(-np.maximum(yy - 1.024, 0) / 0.05) * smoothstep(1.018, 1.028, yy)
    below = 0.0075 * np.exp(-np.maximum(0.976 - yy, 0) / 0.04) * (1 - smoothstep(0.972, 0.982, yy))
    hh += (above + below) * prof(u) * (0.7 + 0.3 * np.sin(5 * th + 0.4))
    # the suit sagging over the belt at the back
    back = np.exp(-((th + np.pi / 2) / 0.9) ** 2)
    uu = (yy - 1.035 - 0.012 * np.cos(2 * th) + 0.01 * snoise(g[m], 8, 0.08, 2)) / 0.055 * 2 * np.pi
    hh += 0.0085 * back * prof(uu) * smoothstep(1.03, 1.045, yy) * (1 - smoothstep(1.075, 1.11, yy)) * (0.65 + 0.35 * np.sin(4 * th + 0.7))
    # hanging folds on the chest and back, between the arms and the belt
    frontk = smoothstep(-0.2, 0.4, np.sin(th))
    hh += drape(th, yy, 5, 0.0055, 61, 1.05, 1.34, 0.08, twist=0.7) * frontk
    # at the back: a V of long diagonal folds from the shoulder blades
    for sgn in (1, -1):
        sa = (th + np.pi / 2) * 0.15 * sgn          # arc from the back centre
        uu2 = (sa * 0.9 - (yy - 1.1) * 0.7) / 0.09 * 2 * np.pi
        hh += 0.0045 * prof(uu2) * (1 - frontk) * smoothstep(0.0, 0.05, sa) * np.exp(-((yy - 1.22) / 0.12) ** 2)
    # armpits: folds fanning down from under each arm
    for sd, th0 in ((1, 0.0), (-1, np.pi)):
        dth = np.mod(th - th0 + np.pi, 2 * np.pi) - np.pi
        s_ = dth * 0.165 * (1 if sd > 0 else -1)          # + towards the front
        dy = yy - 1.258
        dist = np.hypot(s_, dy)
        beta = np.arctan2(dy, s_)
        fan = prof(beta * 7 + 0.8 * np.sin(beta * 3 + sd)) * smoothstep(0.012, 0.04, dist) * np.exp(-dist / 0.07)
        hh += 0.0085 * fan * smoothstep(0.02, -0.005, dy) * np.exp(-(s_ / 0.09) ** 2)
        # side seam down from the armpit to the hip
        hh += seam(s_ if True else 0) * smoothstep(0.86, 0.9, yy) * (1 - smoothstep(1.25, 1.262, yy))
    # crotch: pull folds fanning up from the crotch at the front, and the seat
    for zc, a_dir, amp in ((0.07, 1, 0.0105), (-0.075, -1, 0.0085)):
        dx_, dy_ = xx, yy - 0.77
        front = smoothstep(-0.02, 0.04, zz * a_dir)
        dist = np.hypot(dx_, dy_)
        beta = np.arctan2(dy_, np.abs(dx_))
        hh += amp * front * prof(beta * 9 + np.sin(beta * 2) * 1.2) * smoothstep(0.03, 0.07, dist) * np.exp(-dist / 0.09)
    # centre seams below the zip (front) and up the back to the belt
    hh += seam(xx) * smoothstep(0.03, 0.05, zz) * (1 - smoothstep(0.86, 0.88, yy))
    hh += seam(xx) * smoothstep(0.03, 0.05, -zz) * (1 - smoothstep(0.96, 0.975, yy))
    # shoulder seams over the top
    hh += seam(zz + 0.005) * smoothstep(1.42, 1.45, yy) * smoothstep(0.08, 0.1, np.abs(xx))
    h[m] = hh * smoothstep(0.004, 0.03, dj[m]) + 0.0 * hh
    # ---------------------------------------------------------------- hood
    m = vp == PART_ID["hood"]
    yy, xx, zz = y[m], x[m], z[m]
    hh = np.zeros(m.sum())
    # radial gathers round the elastic face opening
    ph = np.arctan2(yy - FACE_C[1], xx)
    dh = dhem[m]
    front = smoothstep(-0.05, 0.03, zz)
    g18 = prof(18 * ph + 1.3 * np.sin(5 * ph) + 0.7 * np.sin(11 * ph + 1))
    hh += 0.0075 * g18 * front * np.exp(-dh / 0.03) * smoothstep(0.0, 0.008, dh)
    # puckers in the hem itself
    hh += 0.0016 * prof(34 * ph + np.sin(9 * ph)) * (1 - smoothstep(0.0, 0.01, dh)) * front
    # bunching round the neck (the hood's skirt)
    thh = np.arctan2(zz, xx)
    hh += comp_folds(yy, thh, 1.505, 0.04, 0.036, 0.0095, -np.pi / 2, 71, wrap=0.6, diamond=0.5, pn=1.2 * snoise(g[m], 72, 0.1, 2))
    # big soft dents over the head
    hh += 0.006 * snoise(g[m], 73, 0.16, 2) * smoothstep(1.55, 1.62, yy)
    # centre seam over the top and down the back
    hh += seam(xx, 0.008) * smoothstep(-0.02, 0.02, -zz) * smoothstep(1.56, 1.6, yy)
    h[m] = hh
    # ------------------------------------------- bagginess everywhere
    h += 0.0055 * snoise(g, 3, 0.22, 3) * smoothstep(0.004, 0.03, dj)
    return h


def make_high_body(lo, mb, levels=3):
    hi = mesh_copy(lo, "body_hi", levels)
    me = hi.data
    co = co_of(me)
    nr = nrm_of(me)
    g = g_of(co)
    vp = vert_parts(me)
    e = edges_of(me)
    jl = [[mb.v[i] for i in lp] for lp in mb.junctions]
    dj = dist_to_loops(g, jl)
    dhem = dist_to_loops(g, [[mb.v[i] for i in mb.face_hem[0]]])
    h = body_folds(g, vp, dj, dhem)
    h = laplace(h, e, len(co), 2, 0.5)
    gn = g_of(nr)
    g2 = g + gn * h[:, None]
    set_co(me, b_of(g2))
    log("body high", len(me.vertices), "verts", len(me.polygons), "faces")
    return hi

# =============================================================== preview ===
def preview(obs, path, views=(("front", (0, -3.4, 1.0), (0, 0, 0.95)),), res=(600, 800), samples=12):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.36, 0.38, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    sc.world = world
    if "sun" not in bpy.data.objects:
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        l.data.energy = 5.0
        l.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
        sc.collection.objects.link(l)
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o not in obs
    cam = bpy.data.objects.get("pcam")
    if cam is None:
        cam = bpy.data.objects.new("pcam", bpy.data.cameras.new("pcam"))
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 50
    imgs = []
    for nm, loc, tgt in views:
        cam.location = loc
        d = Vector(tgt) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = path + "_" + nm + ".png"
        bpy.ops.render.render(write_still=True)
        imgs.append(sc.render.filepath)
    ims = [Image.open(p) for p in imgs]
    sheet = Image.new("RGB", (res[0] * len(ims), res[1]))
    for i, im in enumerate(ims):
        sheet.paste(im.convert("RGB"), (i * res[0], 0))
    sheet.save(path + ".png")
    for p in imgs:
        os.remove(p)
    log("preview", path + ".png")


VIEWS = (("front", (0.0, -3.3, 1.05), (0, 0, 0.95)), ("three", (2.1, -2.5, 1.15), (0, 0, 0.95)),
         ("side", (3.3, 0.0, 1.05), (0, 0, 0.95)), ("back", (-0.8, 3.2, 1.15), (0, 0, 0.95)))


# ======================================================== high-poly parts ===
def remesh(ob, voxel):
    m = ob.modifiers.new("vox", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    m.adaptivity = 0.0
    m.use_smooth_shade = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)


def smooth_mesh(ob, iters, k=0.5):
    me = ob.data
    co = co_of(me)
    e = edges_of(me)
    set_co(me, laplace(co, e, len(co), iters, k))


def glove_high(side):
    mb = build_glove(side, True)
    ob = to_object(mb, "glove_hi" + sfx(side))
    remesh(ob, 0.0011)
    smooth_mesh(ob, 3, 0.5)
    me = ob.data
    g = g_of(co_of(me))
    nr = g_of(nrm_of(me))
    wx, pal, fingers, thumb = glove_parts(side)
    h = np.zeros(len(g))
    # knuckle creases (on the back of each finger) and the tips' soft wrinkles
    for pts, r in fingers + [thumb]:
        for j in (1, 2):
            c = pts[j]
            d = nz(pts[j + 1] - pts[j - 1])
            along = (g - c) @ d
            rad = np.linalg.norm((g - c) - np.outer(along, d), axis=1)
            near = (rad < r * 1.8) & (np.abs(along) < 0.012)
            for o in (-0.0035, 0.0, 0.0035):
                h -= 0.0007 * np.exp(-((along - o) / 0.0011) ** 2) * near
    # gauntlet: rubber bunching above the wrist, a rolled lip at the top
    y = g[:, 1]
    a = np.arctan2(g[:, 2], (g[:, 0] - wx) * side)
    gaunt = (y > 0.87)
    h += comp_folds(y, a, 0.905, 0.02, 0.012, 0.0022, np.pi, 81 + side, wrap=0.7, diamond=0.4) * gaunt
    h += 0.0012 * np.exp(-((y - 0.973) / 0.002) ** 2)
    h += 0.0004 * snoise(g, 90 + side, 0.02, 2)
    e = edges_of(me)
    h = laplace(h, e, len(g), 1, 0.5)
    set_co(me, b_of(g + nr * h[:, None]))
    set_idc(ob, lambda gg: (ID["rubber"], 0.0, dirt_of(gg) * 0.6))
    log("glove high", len(me.vertices))
    return ob


def mask_high():
    mb = build_mask(True)
    ob = to_object(mb, "mask_hi")
    fix_component_normals(ob, mb)
    sub = mesh_copy(ob, "mask_hi_s", 1)
    bpy.data.objects.remove(ob)
    sub.name = "mask_hi"
    me = sub.data
    g = g_of(co_of(me))
    nr = g_of(nrm_of(me))
    vp = vert_parts(me)
    h = np.zeros(len(g))
    # filter canisters: moulded ribs round the side, rings on the face
    fm = vp == PART_ID["filter"]
    for side, p0, fd in FILTERS:
        d = g - p0
        o = d @ fd
        rv = d - np.outer(o, fd)
        r = np.linalg.norm(rv, axis=1)
        u, v = frame_of(fd)
        a = np.arctan2(rv @ v, rv @ u)
        rib = fm & (o > 0.017) & (o < 0.045) & (r > 0.039)
        h += 0.0007 * np.clip(np.cos(a * 30) * 1.6, -1, 1) * rib * smoothstep(0.017, 0.02, o) * (1 - smoothstep(0.042, 0.045, o))
        face = fm & (o > 0.0552) & (r < 0.033)
        h -= 0.0005 * (np.cos(r / 0.004 * 2 * np.pi) > 0.6) * face * (r > 0.006)
    # module: horizontal grille bars on its face
    mmask = vp == PART_ID["module"]
    yy = g[:, 1]
    front = mmask & (g[:, 2] > 0.150)
    h += 0.0006 * (np.cos((yy - 1.548) / 0.0042 * 2 * np.pi) > 0.2) * front * (np.abs(g[:, 0]) < 0.014)
    set_co(me, b_of(g + nr * h[:, None]))

    def idc(gg):
        return (ID["mask_rubber"], 0.0, 0.0)
    cols = np.zeros((len(g), 3))
    pid = {PART_ID[k]: k for k in ("mask", "lens", "frame", "module", "filter")}
    for i in range(len(g)):
        k = pid.get(vp[i], "mask")
        if k == "mask":
            cols[i] = (ID["mask_rubber"], 0, 0)
        elif k == "lens":
            cols[i] = (ID["lens"], 0, 0)
        elif k in ("frame", "module"):
            cols[i] = (ID["plastic"], 0, 0)
        else:
            cols[i] = (ID["filter"], 0, 0)
    # the filters' coloured label band and the threaded mounts
    for side, p0, fd in FILTERS:
        d = g - p0
        o = d @ fd
        r = np.linalg.norm(d - np.outer(o, fd), axis=1)
        band = fm & (o > 0.024) & (o < 0.036) & (r > 0.039)
        cols[band] = (ID["band"], 0, 0)
        cols[fm & (o < 0.0125)] = (ID["plastic"], 0, 0)
    write_idc(me, cols)
    parts = [sub]
    # screws clamping the lens frame
    for t in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        x, y = lens_outline(t, 0.004)
        if t == -math.pi / 2:
            continue
        c = np.array([x, y, lens_z(x, y) + 0.0058])
        nrm = nz([x * 2.0, 0.0, 1.0]) if t != math.pi / 2 else nz([0, 0.6, 1.0])
        sm = MB()
        loft(sm, [circle(c, nrm, 0.0034, 24), circle(c + nrm * 0.0012, nrm, 0.0032, 24), circle(c + nrm * 0.0016, nrm, 0.0022, 24)],
             "screw", "mask", W("head"), cap1=c + nrm * 0.0019)
        so = to_object(sm, "screw")
        fix_normals(so)
        set_idc(so, lambda gg: (ID["metal"], 0.0, 0.0))
        parts.append(so)
    return parts


def set_idc(ob, fn):
    g = g_of(co_of(ob.data))
    cols = np.array([fn(p) for p in g], np.float64) if len(g) < 20000 else np.array(fn_vec(fn, g))
    write_idc(ob.data, cols)


def fn_vec(fn, g):
    return [fn(p) for p in g]


def write_idc(me, cols):
    if "idc" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["idc"])
    ca = me.color_attributes.new("idc", "FLOAT_COLOR", "POINT")
    c4 = np.ones((len(cols), 4))
    c4[:, :3] = cols
    c4[:, 0] = c4[:, 0] / 16.0
    ca.data.foreach_set("color", c4.ravel())


def dirt_of(p):
    """Where dirt collects (0..1): low down, worst at the boots."""
    return float(np.exp(-max(p[1], 0.0) / 0.16))


ID = {"suit": 1, "rubber": 2, "boot": 3, "tape": 4, "webbing": 5, "plastic": 6, "lens": 7, "filter": 8,
      "band": 9, "metal": 10, "patch": 11, "torch_lens": 12, "mask_rubber": 13}


def surface_grid(cast, x0, x1, y0, y1, nx, ny, lift, zdir=1.0):
    """Points and normals on the body, on a grid seen from the front (+Z)."""
    P = np.zeros((ny, nx, 3))
    N = np.zeros((ny, nx, 3))
    for j in range(ny):
        y = y0 + (y1 - y0) * j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            p, n = cast.cast(np.array([x, y, 0.5 * zdir]), np.array([0, 0, -zdir]))
            if p is None:
                p, n = np.array([x, y, 0.1]), np.array([0, 0, 1.0])
            if n[2] * zdir < 0:
                n = -n
            P[j, i] = p + n * lift
            N[j, i] = n
    return P, N


def grid_object(P, name, uv=False):
    ny, nx = P.shape[:2]
    mb = MB()
    ids = [[mb.add(P[j, i], name) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            mb.face([ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i]], name)
    ob = to_object(mb, name)
    if uv:
        me = ob.data
        ul = me.uv_layers.new(name="UVMap")
        uvs = np.array([[i / (nx - 1), j / (ny - 1)] for j in range(ny) for i in range(nx)])
        lv = np.zeros(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", lv)
        ul.data.foreach_set("uv", uvs[lv].ravel())
    fix_up(ob, np.array([0, 0, 1.0]))
    return ob


def fix_up(ob, d):
    """Flips all faces if most normals point against Godot direction d."""
    me = ob.data
    n = np.zeros(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", n)
    n = g_of(n.reshape(-1, 3))
    if (n @ d).mean() < 0:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()


def zip_flap(cast):
    """The storm flap over the front zip, crotch to chin: a 3.5 mm thick
    strip lying on the suit, its free edge rounded, two rows of stitching."""
    x0, x1 = -0.018, 0.044
    nx, ny = 64, 330
    P, N = surface_grid(cast, x0, x1, 0.868, 1.512, nx, ny, 0.0)
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(0.868, 1.512, ny)
    lift = np.zeros((ny, nx))
    for i, x in enumerate(xs):
        e_free = (x1 - x)
        e_fix = (x - x0)
        lift[:, i] = 0.0034 * np.sqrt(np.clip(e_free / 0.004, 0, 1)) * smoothstep(0.0, 0.012, e_fix)
    # ends taper into the suit
    lift *= smoothstep(0.868, 0.885, ys)[:, None] * (1 - smoothstep(1.49, 1.512, ys))[:, None]
    # stitching: dashes 3 mm long along both edges
    for xc in (x1 - 0.0055, x0 + 0.010):
        i = int(round((xc - x0) / (x1 - x0) * (nx - 1)))
        dash = (np.mod(ys, 0.0045) < 0.003)
        for di, k in ((0, 1.0), (-1, 0.5), (1, 0.5)):
            lift[:, i + di] -= 0.00045 * dash * k * (lift[:, i + di] > 0.001)
    P = P + N * (lift[:, :, None] + 0.0004)
    ob = grid_object(P, "flap")
    set_idc(ob, lambda gg: (ID["suit"], 0.0, 0.0))
    return ob


def patch_art(size=(384, 288)):
    """An original warning patch (no standard symbol artwork): a black-edged
    amber field, a black diamond holding a falling drop over a broken
    line, and a band of block 'text' bars. Drawn here, for the bake."""
    w, h = size
    im = Image.new("RGB", (w, h), (226, 180, 30))
    d = ImageDraw.Draw(im)
    k = (18, 18, 16)
    d.rectangle([0, 0, w - 1, h - 1], outline=k, width=int(h * 0.06))
    # diamond on the left
    cx, cy, r = int(w * 0.30), int(h * 0.5), int(h * 0.36)
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=k)
    r2 = int(r * 0.78)
    d.polygon([(cx, cy - r2), (cx + r2, cy), (cx, cy + r2), (cx - r2, cy)], fill=(238, 232, 214))
    # a drop falling onto a broken line
    dr = int(r * 0.22)
    d.ellipse([cx - dr, cy - dr * 0.2, cx + dr, cy + dr * 1.8], fill=k)
    d.polygon([(cx, cy - int(r * 0.55)), (cx - dr + 2, cy + dr * 0.5), (cx + dr - 2, cy + dr * 0.5)], fill=k)
    ly = cy + int(r * 0.48)
    for x0_, x1_ in ((cx - int(r * 0.5), cx - int(r * 0.12)), (cx + int(r * 0.12), cx + int(r * 0.5))):
        d.rectangle([x0_, ly - 3, x1_, ly + 3], fill=k)
    # block text bars on the right
    for i_, ln in enumerate((0.85, 0.6, 0.72)):
        y0 = int(h * (0.28 + i_ * 0.17))
        d.rectangle([int(w * 0.56), y0, int(w * (0.56 + 0.34 * ln)), y0 + int(h * 0.075)], fill=k)
    return im


def chest_patch(cast):
    x0, x1, y0, y1 = -0.137, -0.065, 1.282, 1.336
    nx, ny = 56, 44
    P, N = surface_grid(cast, x0, x1, y0, y1, nx, ny, 0.0)
    xs = np.linspace(0, 1, nx)
    ys = np.linspace(0, 1, ny)
    ex = np.minimum(xs, 1 - xs)[None, :] * (x1 - x0)
    ey = np.minimum(ys, 1 - ys)[:, None] * (y1 - y0)
    e = np.minimum(ex, ey)
    lift = 0.0011 * smoothstep(0.0, 0.0018, e) + 0.0003
    stitch = (np.abs(e - 0.0028) < 0.0007)
    lift -= 0.0003 * stitch
    P = P + N * lift[:, :, None]
    ob = grid_object(P, "patch", uv=True)
    set_idc(ob, lambda gg: (ID["patch"], 0.0, 0.0))
    return ob


def zip_pull(cast):
    """The zip's pull tab, just showing at the top of the flap."""
    p, n = cast.cast(np.array([0.010, 1.497, 0.5]), np.array([0, 0, -1.0]))
    mb = MB()
    c = p + n * 0.0045
    down = nz(np.cross(n, [1.0, 0, 0]))
    if down[1] > 0:
        down = -down
    side = nz(np.cross(down, n))
    ring = []
    for (o, hw) in ((0.0, 0.0045), (0.006, 0.004), (0.016, 0.0035), (0.019, 0.003)):
        cc = c + down * o
        ring.append([cc + side * hw * sx + n * 0.0009 * sz for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    loft(mb, ring, "pull", "torso", W("chest"), cap0=c - down * 0.001, cap1=c + down * 0.0195)
    ob = to_object(mb, "pull")
    fix_normals(ob)
    set_idc(ob, lambda gg: (ID["metal"], 0.0, 0.0))
    return ob


def acc_high(cast_torso, casts):
    obs = []
    t = to_object(build_tapes(casts, True), "tapes_hi")
    smooth_mesh(t, 1, 0.3)
    obs.append(t)
    b = build_belt(cast_torso, True)
    bo = to_object(b, "belt_hi")
    obs.append(bo)
    tr = to_object(build_torch(cast_torso, True), "torch_hi")
    obs.append(tr)
    for o in obs:
        fix_normals(o)
        me = o.data
        g = g_of(co_of(me))
        vp = vert_parts(me)
        inv = {v: k for k, v in PART_ID.items()}
        cols = np.zeros((len(g), 3))
        nrm = g_of(nrm_of(me))
        h = np.zeros(len(g))
        for i in range(len(g)):
            k = inv.get(int(vp[i]), "tape")
            if k == "tape":
                cols[i] = (ID["tape"], 0.0, dirt_of(g[i]) * 0.5)
            elif k in ("belt", "pouch"):
                cols[i] = (ID["webbing"], 0.0, 0.0)
            elif k == "buckle":
                cols[i] = (ID["plastic"], 0.0, 0.0)
            elif k == "torch":
                cols[i] = (ID["plastic"], 0.0, 0.0)
        # tape: wrinkles where it was wound on, its edges a little lifted
        tm = np.array([inv.get(int(v)) == "tape" for v in vp])
        h += 0.00045 * snoise(g, 101, 0.012, 2) * tm
        # pouch: the flap's edge and soft creases
        pm = np.array([inv.get(int(v)) == "pouch" for v in vp])
        if pm.any():
            yy = g[:, 1]
            h += pm * 0.0014 * smoothstep(0.957, 0.961, yy)
            h += pm * 0.0010 * snoise(g, 102, 0.03, 2)
        set_co(me, b_of(g + nrm * h[:, None]))
        write_idc(me, cols)
        # the torch's lens
        if o is tr:
            base, d = build_torch.last
            cols2 = cols.copy()
            o_ = (g - base) @ d
            r = np.linalg.norm((g - base) - np.outer(o_, d), axis=1)
            cols2[(o_ > 0.0675) & (r < 0.0135)] = (ID["torch_lens"], 0, 0)
            write_idc(me, cols2)
    return obs


def body_idc(hi, vp, g):
    """The body's ID/aux colours: suit, seams (g = 1), dirt (b)."""
    inv = {v: k for k, v in PART_ID.items()}
    x, y, z = g[:, 0], g[:, 1], g[:, 2]
    dirt = np.exp(-np.maximum(y, 0) / 0.16) * 0.9
    knee = np.exp(-((y - 0.47) / 0.07) ** 2) * smoothstep(0.0, 0.06, z) * np.array([inv.get(int(v), "")[:3] == "leg" for v in vp])
    seat = np.exp(-((y - 0.84) / 0.06) ** 2) * smoothstep(0.02, -0.06, z) * 0.15
    cuff = np.exp(-((y - 0.96) / 0.05) ** 2) * np.array([inv.get(int(v), "")[:3] == "arm" for v in vp]) * 0.25
    cols = np.zeros((len(g), 3))
    cols[:, 0] = ID["suit"]
    cols[:, 2] = np.clip(dirt + knee + seat + cuff, 0, 1)
    return cols


# ============================================================== assembly ===
def split_by_parts(ob, keep_ids, name):
    c = mesh_copy(ob, name)
    me = c.data
    fp = np.zeros(len(me.polygons), np.int32)
    me.attributes["fpart"].data.foreach_get("value", fp)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    dele = [f for f in bm.faces if fp[f.index] not in keep_ids]
    bmesh.ops.delete(bm, geom=dele, context="FACES")
    bm.to_mesh(me)
    bm.free()
    return c


def shrinkwrap_to(lo, target):
    """Moves the low cage's vertices onto the smooth subdivided surface (so
    low and high agree, the high only adding folds)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    t = BVHTree.FromObject(target, dg)
    me = lo.data
    co = co_of(me)
    for i in range(len(co)):
        hit = t.find_nearest(Vector(co[i]))
        if hit[0] is not None:
            co[i] = hit[0][:]
    set_co(me, co)


def fix_component_normals(ob, mb=None):
    fix_normals(ob)


def orient_parts(mb):
    """Makes the open parts face outwards: flips any face whose normal points
    at its part's inside point."""
    head = np.array([0.0, 1.62, 0.0])
    for fi, f in enumerate(mb.f):
        part = mb.fparts[fi]
        pts = np.array([mb.v[i] for i in f])
        c = pts.mean(0)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.linalg.norm(n) < 1e-12 and len(pts) > 3:
            n = np.cross(pts[2] - pts[0], pts[3] - pts[0])
        if part in ("mask", "lens", "frame", "module"):
            ref = head
        elif part == "belt":
            ref = np.array([0.0, c[1], 0.003])
        elif part == "tape":
            if c[1] > 0.6:
                ax = arm_axis(c[1], 1 if c[0] > 0 else -1)
            else:
                ax = leg_axis(c[1], 1 if c[0] > 0 else -1)
            ref = np.array([ax[0], c[1], ax[1]])
        else:
            continue
        if np.dot(n, c - ref) < 0:
            mb.f[fi] = f[::-1]


def orient_by_centroid(mb, parts):
    """Closed-ish parts: faces point away from their connected piece's centre."""
    # union-find over faces sharing vertices
    parent = list(range(len(mb.v)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for fi, f in enumerate(mb.f):
        if mb.fparts[fi] in parts:
            for i in f[1:]:
                ra, rb = find(f[0]), find(i)
                if ra != rb:
                    parent[ra] = rb
    groups = {}
    for fi, f in enumerate(mb.f):
        if mb.fparts[fi] in parts:
            groups.setdefault(find(f[0]), []).append(fi)
    for g, fis in groups.items():
        vs = sorted(set(i for fi in fis for i in mb.f[fi]))
        cen = np.mean([mb.v[i] for i in vs], 0)
        score = 0.0
        for fi in fis:
            pts = np.array([mb.v[i] for i in mb.f[fi]])
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            score += np.dot(n, pts.mean(0) - cen)
        if score < 0:
            for fi in fis:
                mb.f[fi] = mb.f[fi][::-1]


def group_of(part, tag):
    if part in ("torso", "hood"):
        return "torso"
    if part[:3] in ("arm", "leg"):
        return part
    return tag


def make_armature(name="rig"):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    child = {}
    for nm, par, pos in BONES:
        if par:
            child.setdefault(par, nm)
    for nm, par, pos in BONES:
        eb = arm.edit_bones.new(nm)
        eb.head = B(pos)
        if nm in child:
            t = B(BPOS[child[nm]])
            if (t - eb.head).length < 0.02:
                t = eb.head + Vector((0, 0, 0.08))
        else:
            t = eb.head + (Vector((0, -0.08, 0)) if nm.startswith("foot") else Vector((0, 0, 0.08)))
        eb.tail = t
    for nm, par, pos in BONES:
        if par:
            arm.edit_bones[nm].parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


# ===================================================================== UVs ===
def unwrap(ob, mb):
    """Seams from the builders (body, mask, bands) and angle-based unwrap;
    smart projection for the gloves, boots, pouch, buckle and torch; the
    mask's islands given more texels; packed into the atlas."""
    me = ob.data
    smart_tags = {TAG_ID[t] for t in TAG_ID if t.startswith(("glove", "boot"))}
    smart_parts = {PART_ID[p] for p in ("pouch", "buckle", "torch", "screw") if p in PART_ID}
    tags = np.zeros(len(me.polygons), np.int32)
    me.attributes["tag"].data.foreach_get("value", tags)
    fps = np.zeros(len(me.polygons), np.int32)
    me.attributes["fpart"].data.foreach_get("value", fps)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    seams = mb.seams
    for e in bm.edges:
        a, b = e.verts[0].index, e.verts[1].index
        e.seam = (a, b) in seams or (b, a) in seams
    # part boundaries are seams too
    for e in bm.edges:
        fs = e.link_faces
        if len(fs) == 2 and (fps[fs[0].index] != fps[fs[1].index]):
            e.seam = True
    smart = [f for f in bm.faces if tags[f.index] in smart_tags or fps[f.index] in smart_parts]
    for f in bm.faces:
        f.select = f in set(smart)
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    for f in bm.faces:
        f.select = not f.select
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    for f in bm.faces:
        f.select = True
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.average_islands_scale()
    # texel weights: the mask and gloves more, hidden insides less
    uvl = bm.loops.layers.uv.active
    boost = {}
    for t, k in (("mask", 1.7), ("glove_r", 1.15), ("glove_l", 1.15), ("acc", 1.1)):
        if t in TAG_ID:
            boost[TAG_ID[t]] = k
    hood = PART_ID.get("hood")
    groups = {}
    for f in bm.faces:
        k = boost.get(tags[f.index], 1.0)
        if fps[f.index] == hood:
            k = 1.25
        if k != 1.0:
            groups.setdefault(k, []).append(f)
    for k, fs in groups.items():
        # scale each face's UVs about its island-ish centre (per connected UV island)
        for isl in uv_islands(fs, uvl):
            cen = sum((l[uvl].uv for f in isl for l in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in isl)
            for f in isl:
                for l in f.loops:
                    l[uvl].uv = cen + (l[uvl].uv - cen) * k
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.0045, shape_method="CONCAVE", scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def uv_islands(faces, uvl):
    fs = set(faces)
    seen = set()
    out = []
    key = lambda l: (l.vert.index, round(l[uvl].uv.x, 5), round(l[uvl].uv.y, 5))
    by_uv = {}
    for f in fs:
        for l in f.loops:
            by_uv.setdefault(key(l), []).append(f)
    for f in fs:
        if f in seen:
            continue
        stack = [f]
        isl = []
        seen.add(f)
        while stack:
            c = stack.pop()
            isl.append(c)
            for l in c.loops:
                for nb in by_uv.get(key(l), []):
                    if nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        out.append(isl)
    return out


# ==================================================================== bake ===
def emit_material(name, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "idc"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tex = None
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
    m["nodes"] = 1
    return m


def set_emit_pass(m, kind):
    nt = m.node_tree
    em = nt.nodes["Emission"]
    for l in list(em.inputs["Color"].links):
        nt.links.remove(l)
    if kind == "idc":
        nt.links.new(nt.nodes["Attribute"].outputs["Color"], em.inputs["Color"])
    elif kind == "curv":
        nt.links.new(nt.nodes["Geometry"].outputs["Pointiness"], em.inputs["Color"])
    elif kind == "art":
        tex = nt.nodes.get("Image Texture")
        if tex is not None:
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        else:
            em.inputs["Color"].default_value = (0, 0, 0, 1)


def shade_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def per_group_low(final, group_faces, name, normals):
    c = mesh_copy(final, name)
    me = c.data
    keep = np.zeros(len(me.polygons), bool)
    keep[group_faces] = True
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context="FACES")
    bm.to_mesh(me)
    bm.free()
    on = np.zeros(len(me.vertices) * 3)
    me.attributes["on"].data.foreach_get("vector", on)
    me.normals_split_custom_set_from_vertices([tuple(v) for v in on.reshape(-1, 3)])
    for k in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(c, k, False)
    return c


def bake_all(final, groups, size=ATLAS):
    """groups: {name: (face indices of the final low mesh, [high objects])}.
    Returns {pass: array (size, size, 4)} composited by group."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    world = bpy.data.worlds.new("bakew")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.light_settings.distance = 0.14
    sc.world = world
    sc.render.bake.margin = 6
    sc.render.bake.margin_type = "EXTEND"
    # all highs carry an emission material (for idc/curv/art) and a shading one
    highs = sorted({h for _, hs in groups.values() for h in hs}, key=lambda o: o.name)
    for h in highs:
        h.hide_render = False
        h["shade"] = h.data.materials[0].name if len(h.data.materials) and h.data.materials[0] else ""
        art = h.get("art_image")
        em = emit_material("emit_" + h.name, bpy.data.images[art] if art else None)
        h["emit"] = em.name
        if not len(h.data.materials):
            h.data.materials.append(shade_material("shade_" + h.name))
            h["shade"] = h.data.materials[0].name
    final.hide_render = True
    for o in sc.objects:
        if o.type == "MESH" and o not in highs:
            o.hide_render = True
    passes = ["normal", "ao", "idc", "curv", "art", "diffuse", "rough"]
    out = {k: np.zeros((size, size, 4)) for k in passes}
    labels = group_labels(final, groups, size)
    on = nrm_of(final.data)
    if "on" not in final.data.attributes:
        a = final.data.attributes.new("on", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", on.ravel())
    for gi, (gname, (faces, hs)) in enumerate(groups.items()):
        lo = per_group_low(final, faces, "bake_" + gname, on)
        img = bpy.data.images.new("bk_" + gname, size, size, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        mat = bpy.data.materials.new("bkm_" + gname)
        mat.use_nodes = True
        tn = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tn.image = img
        mat.node_tree.nodes.active = tn
        lo.data.materials.clear()
        lo.data.materials.append(mat)
        boots = gname.startswith("boot")
        for ps in passes:
            if ps in ("diffuse", "rough") and not boots:
                continue
            for h in highs:
                key = "emit" if ps in ("idc", "curv", "art") else "shade"
                h.data.materials[0] = bpy.data.materials[h[key]]
                if key == "emit":
                    set_emit_pass(bpy.data.materials[h["emit"]], ps)
            bpy.ops.object.select_all(action="DESELECT")
            for h in hs:
                h.select_set(True)
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo
            sc.cycles.samples = 40 if ps == "ao" else 4
            kw = dict(use_selected_to_active=True, cage_extrusion=0.016 if not gname.startswith(("mask", "glove")) else 0.008,
                      max_ray_distance=0.045 if not gname.startswith(("mask", "glove")) else 0.02,
                      margin=6, use_clear=True, target="IMAGE_TEXTURES")
            t0 = time.time()
            if ps == "normal":
                bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", **kw)
            elif ps == "ao":
                bpy.ops.object.bake(type="AO", **kw)
            elif ps in ("idc", "curv", "art"):
                bpy.ops.object.bake(type="EMIT", **kw)
            elif ps == "diffuse":
                bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, **kw)
            elif ps == "rough":
                bpy.ops.object.bake(type="ROUGHNESS", **kw)
            px = np.zeros(size * size * 4, np.float32)
            img.pixels.foreach_get(px)
            px = px.reshape(size, size, 4)[::-1]
            m = labels == gi + 1
            out[ps][m] = px[m]
            log("  baked", gname, ps, "%.1fs" % (time.time() - t0))
        bpy.data.objects.remove(lo)
    for h in highs:
        h.data.materials[0] = bpy.data.materials[h["shade"]]
    return out, labels


def group_labels(final, groups, size):
    """Which group owns each texel: the low mesh's UV triangles rasterised,
    then grown into the gutters."""
    me = final.data
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    for gi, (gname, (faces, hs)) in enumerate(groups.items()):
        for fi in faces:
            p = me.polygons[fi]
            pts = [(uv[li][0] * size, (1 - uv[li][1]) * size) for li in p.loop_indices]
            d.polygon(pts, fill=gi + 1)
    lab = np.asarray(im).astype(np.int32)
    lab = grow_labels(lab, 10)
    return lab


def grow_labels(lab, n):
    lab = lab.copy()
    for _ in range(n):
        empty = lab == 0
        if not empty.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(lab, (dy, dx), axis=(0, 1))
            take = empty & (sh > 0)
            lab[take] = sh[take]
            empty = lab == 0
    return lab


def grow_px(a, mask, n):
    """Extends a map's pixels outside mask by n texels (bleed for mipmaps)."""
    a = a.copy()
    m = mask.copy()
    for _ in range(n):
        acc = np.zeros_like(a)
        cnt = np.zeros(a.shape[:2])
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sm = np.roll(m, (dy, dx), axis=(0, 1))
            sa = np.roll(a, (dy, dx), axis=(0, 1))
            acc[sm] += sa[sm]
            cnt[sm] += 1
        new = (~m) & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None]
        m = m | new
    return a


# ============================================================= materials ===
def acg(mid, kind, mode="RGB"):
    pth = os.path.join(SRC, mid, "%s_1K-JPG_%s.jpg" % (mid, kind))
    im = Image.open(pth).convert(mode)
    a = np.asarray(im, np.float64) / 255
    return a if mode != "L" else a[:, :, None]


def tile_to(a, tex_per_uv, size):
    """Source map tiled so that one tile spans 1/tex_per_uv of the atlas."""
    px = max(8, int(round(size / tex_per_uv)))
    c = a.shape[2]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8).squeeze() if c == 1 else (np.clip(a, 0, 1) * 255).astype(np.uint8))
    im = im.resize((px, px), Image.LANCZOS)
    t = np.asarray(im, np.float64) / 255
    if t.ndim == 2:
        t = t[:, :, None]
    reps = (size // px + 1, size // px + 1, 1)
    return np.tile(t, reps)[:size, :size]


def lin(a):
    return np.power(np.clip(a, 0, 1), 2.2)


def srgb(a):
    return np.power(np.clip(a, 0, 1), 1 / 2.2)


def blur(a, r):
    if a.ndim == 2:
        im = Image.fromarray((np.clip(a, 0, 1) * 65535).astype(np.uint16) if False else (np.clip(a, 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float64) / 255
    return np.dstack([blur(a[:, :, i], r) for i in range(a.shape[2])])


def vnoise(size, scale, seed, octaves=4):
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gs = max(2, int(scale * (2 ** o)))
        g = rng.random((gs + 1, gs + 1))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        acc += np.asarray(im, np.float64) / 255 * amp
        tot += amp
        amp *= 0.5
    return acc / tot


def compose_maps(bk, labels, m_per_uv, size=ATLAS):
    """Albedo (sRGB) and nrm (normal xy + roughness) from the bakes."""
    used = labels > 0
    nrm = bk["normal"][:, :, :3]
    ao = np.clip(bk["ao"][:, :, 0], 0, 1)
    ao = 0.65 * ao + 0.35 * blur(ao, 2)
    idm = np.rint(np.clip(bk["idc"][:, :, 0], 0, 1) * 16).astype(np.int32)
    aux_g = bk["idc"][:, :, 1]
    dirt = np.clip(bk["idc"][:, :, 2], 0, 1)
    curv_raw = bk["curv"][:, :, 0]
    # curvature normalised per group (pointiness depends on mesh density)
    curv = np.zeros((size, size))
    for gi in np.unique(labels):
        if gi == 0:
            continue
        m = labels == gi
        v = curv_raw[m]
        med = np.median(v)
        sp = max(np.percentile(np.abs(v - med), 90), 1e-4)
        curv[m] = np.clip((v - med) / sp, -1.5, 1.5)
    curv = blur(curv * 0.5 + 0.5, 0.7) * 2 - 1           # -1 concave .. +1 convex
    cav = np.clip(-curv, 0, 1)
    edge = np.clip(curv, 0, 1)
    # ambientCG sources, tiled at real scale (m_per_uv: metres per atlas width)
    tpu = lambda metres: m_per_uv / metres
    pv_c = tile_to(acg("Plastic016A", "Color"), tpu(0.6), size)
    pv_r = tile_to(acg("Plastic016A", "Roughness", "L"), tpu(0.6), size)[:, :, 0]
    pv_n = tile_to(acg("Plastic016A", "NormalGL"), tpu(0.6), size)
    rb_c = tile_to(acg("Plastic012A", "Color"), tpu(0.25), size)
    rb_r = tile_to(acg("Plastic012A", "Roughness", "L"), tpu(0.25), size)[:, :, 0]
    rb_n = tile_to(acg("Plastic012A", "NormalGL"), tpu(0.25), size)
    fb_c = tile_to(acg("Fabric030", "Color"), tpu(0.10), size)
    fb_r = tile_to(acg("Fabric030", "Roughness", "L"), tpu(0.10), size)[:, :, 0]
    fb_n = tile_to(acg("Fabric030", "NormalGL"), tpu(0.10), size)
    wb_n = tile_to(acg("Fabric030", "NormalGL"), tpu(0.05), size)
    wb_c = tile_to(acg("Fabric030", "Color"), tpu(0.05), size)
    lum = lambda c: c[:, :, 0] * 0.3 + c[:, :, 1] * 0.59 + c[:, :, 2] * 0.11
    alb = np.zeros((size, size, 3))
    rough = np.full((size, size), 0.5)
    det = np.zeros((size, size, 3))
    det[:, :, :2] = 0.5
    det[:, :, 2] = 1.0
    dk = np.zeros((size, size))                           # detail normal strength

    def put(mask, col_lin, r, dn, k):
        alb[mask] = col_lin[mask] if col_lin.ndim == 3 else col_lin
        rough[mask] = r[mask] if np.ndim(r) == 2 else r
        det[mask] = dn[mask]
        dk[mask] = k
    # suit PVC: yellow, the plastic's own mottling, glossy seam tape
    pv_l = lum(pv_c)
    var = (pv_l - pv_l.mean()) * 0.9 + 1.0
    yellow = lin(np.array([0.86, 0.71, 0.14]))
    suit = np.dstack([yellow[i] * var for i in range(3)])
    m = idm == ID["suit"]
    put(m, suit, np.clip(0.30 + 0.35 * (pv_r - pv_r.mean()) * 2 + 0.06, 0.22, 0.6), pv_n, 0.2)
    seam = m & (aux_g > 0.5)
    alb[seam] *= 0.92
    rough[seam] = 0.24
    # rubber: gloves and the mask's facepiece
    rb_l = lum(rb_c)
    rub = np.dstack([np.full((size, size), 0.034) * (0.75 + 0.5 * (rb_l - rb_l.mean()) * 4 + 0.25)] * 3)
    rub[:, :, 2] *= 1.05
    for key, rr in (("rubber", 0.42), ("mask_rubber", 0.5)):
        m = idm == ID[key]
        put(m, rub, np.clip(rr + (rb_r - rb_r.mean()) * 0.6, 0.25, 0.8), rb_n, 0.8)
    # boots: the scan's colour turned black, its mud kept
    m = idm == ID["boot"]
    sc_ = np.clip(bk["diffuse"][:, :, :3], 0, 1)                    # linear
    l_ = sc_.mean(2)
    mud = np.clip((sc_[:, :, 0] - sc_[:, :, 1] * 0.9) * 8 + (l_ - 0.08) * 3, 0, 1)
    black = np.dstack([0.022 + l_ * 0.25] * 3)
    bootc = black * (1 - mud[:, :, None]) + (sc_ * 0.8 + np.array([0.06, 0.05, 0.035]) * 0.4) * mud[:, :, None]
    put(m, bootc, np.clip(bk["rough"][:, :, 0], 0.2, 0.9), rb_n, 0.25)
    # tape: silver duct tape, its cloth scrim showing
    fb_l = lum(fb_c)
    tape = np.dstack([np.full((size, size), v) for v in lin(np.array([0.58, 0.59, 0.60]))]) * (0.85 + 0.3 * (fb_l - fb_l.mean()) * 3 + 0.15)[:, :, None]
    m = idm == ID["tape"]
    put(m, tape, np.clip(0.42 + (fb_r - fb_r.mean()) * 0.4, 0.3, 0.7), fb_n, 0.35)
    # webbing: black woven nylon
    wb_l = lum(wb_c)
    web = np.dstack([0.028 * (0.7 + (wb_l - wb_l.mean()) * 3 + 0.3)] * 3)
    m = idm == ID["webbing"]
    put(m, web, 0.78, wb_n, 1.0)
    # hard black plastic (frame, module, buckle, torch)
    m = idm == ID["plastic"]
    put(m, np.dstack([np.full((size, size), 0.03)] * 3) * (0.9 + 0.2 * rb_l[:, :, None]), np.clip(0.36 + (rb_r - rb_r.mean()) * 0.4, 0.2, 0.6), rb_n, 0.3)
    # lens: smoked polycarbonate (the shader adds its reflections)
    m = idm == ID["lens"]
    put(m, np.dstack([np.full((size, size), v) for v in (0.012, 0.016, 0.018)]), 0.06, pv_n, 0.0)
    # filters: dark grey-olive canisters, a brown (type A) band
    m = idm == ID["filter"]
    put(m, np.dstack([np.full((size, size), v) for v in lin(np.array([0.22, 0.23, 0.205]))]), np.clip(0.45 + (pv_r - pv_r.mean()), 0.3, 0.7), pv_n, 0.4)
    m = idm == ID["band"]
    put(m, np.dstack([np.full((size, size), v) for v in lin(np.array([0.45, 0.30, 0.17]))]), 0.5, pv_n, 0.2)
    m = idm == ID["metal"]
    put(m, np.dstack([np.full((size, size), v) for v in lin(np.array([0.62, 0.62, 0.64]))]), 0.32, pv_n, 0.1)
    # the patch: its artwork
    m = idm == ID["patch"]
    put(m, lin(np.clip(bk["art"][:, :, :3], 0, 1) ** (1 / 2.2)), 0.55, fb_n, 0.3)
    m = idm == ID["torch_lens"]
    put(m, np.dstack([np.full((size, size), v) for v in (0.9, 0.88, 0.8)]), 0.1, pv_n, 0.0)
    # ---- occlusion and cavities
    alb *= (0.26 + 0.74 * ao)[:, :, None]
    alb *= (1 - 0.22 * cav)[:, :, None]
    # ---- grime: in the creases low down, scuffs on the knees and boots
    n1 = vnoise(size, 6, 11)
    n2 = vnoise(size, 24, 12)
    n3 = vnoise(size, 60, 13, 2)
    grime_col = lin(np.array([0.33, 0.29, 0.22]))
    g_amt = dirt * (0.35 + 0.65 * np.clip((n1 - 0.35) * 2.2, 0, 1)) * (0.45 + 0.55 * np.clip(cav * 1.5 + (1 - ao) * 1.2, 0, 1))
    g_amt += 0.10 * np.clip(cav * 2 - 0.3, 0, 1) * ((idm == ID["suit"]) | (idm == ID["tape"]))       # a little everywhere in deep creases
    g_amt *= (idm != ID["lens"]) & (idm != ID["torch_lens"])
    g_amt = np.clip(g_amt * (0.6 + 0.6 * n2), 0, 0.85)
    sm = (idm == ID["suit"]) | (idm == ID["tape"]) | (idm == ID["webbing"])
    gk = np.where(sm, g_amt * 0.75, g_amt * 0.35)
    alb = alb * (1 - gk[:, :, None]) + grime_col * gk[:, :, None] * (0.6 + 0.4 * ao[:, :, None])
    rough = rough + gk * 0.35
    # scuffs: lighter, matte patches on raised suit (knees) and boot edges
    scuff = np.clip((n3 - 0.6) * 4, 0, 1) * np.clip(dirt * 2 - 0.3, 0, 1) * np.clip(edge * 2 + 0.2, 0, 1)
    sk = scuff * np.where(idm == ID["suit"], 0.25, np.where(idm == ID["boot"], 0.3, 0.0))
    alb = alb * (1 - sk[:, :, None]) + lin(np.array([0.55, 0.52, 0.45]))[None, None, :] * sk[:, :, None] * 0.6
    rough = rough + sk * 0.3
    # worn edges of the hard plastic
    pe = (idm == ID["plastic"]) | (idm == ID["filter"])
    alb[pe] *= (1 + 0.8 * edge[pe])[:, None]
    # ---- normals: baked + the material's detail (UDN blend)
    bn = nrm * 2 - 1
    dn = det * 2 - 1
    out_n = np.dstack([bn[:, :, 0] + dn[:, :, 0] * dk, bn[:, :, 1] + dn[:, :, 1] * dk, bn[:, :, 2]])
    out_n /= np.linalg.norm(out_n, axis=2, keepdims=True) + 1e-9
    out_n = out_n * 0.5 + 0.5
    rough = np.clip(rough, 0.04, 1.0)
    alb_s = srgb(alb)
    # bleed into the gutters
    alb_s = grow_px(alb_s, used, 12)
    nr = np.dstack([out_n[:, :, 0], out_n[:, :, 1], rough])
    nr = grow_px(nr, used, 12)
    return alb_s, nr


# ================================================================== export ===
def write_import_tex(path):
    params = {"compress/mode": 2, "compress/normal_map": 2, "mipmaps/generate": "true",
              "process/fix_alpha_border": "true", "process/size_limit": 0, "detect_3d/compress_to": 0}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in params.items():
            f.write(f"{k}={v}\n")


def export_glb(final, rig, mb, path):
    me = final.data
    # skin weights
    for nm, _, _ in BONES:
        final.vertex_groups.new(name=nm)
    vgs = {vg.name: vg for vg in final.vertex_groups}
    for i, w in enumerate(mb.w):
        for b, v in w.items():
            vgs[b].add([i], float(v), "REPLACE")
    # vertex colour: r = torch lens glow, g = lens gloss
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    c4 = np.ones((len(mb.col), 4))
    c4[:, :3] = np.array(mb.col)
    ca.data.foreach_set("color", c4.ravel())
    me.color_attributes.active_color = ca
    me.color_attributes.render_color_index = me.color_attributes.find("Col")
    for k in [a.name for a in me.attributes if a.name in ("fold", "part", "fpart", "tag", "on")]:
        me.attributes.remove(me.attributes[k])
    me.materials.clear()
    mat = bpy.data.materials.new("hazmat")
    me.materials.append(mat)
    final.parent = rig
    mod = final.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    bpy.ops.object.select_all(action="DESELECT")
    final.select_set(True)
    rig.select_set(True)
    final.hide_render = False
    bpy.context.view_layer.objects.active = final
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False,
                              export_texcoords=True, export_normals=True, export_tangents=True,
                              export_vertex_color="ACTIVE", export_skins=True, export_animations=False,
                              export_materials="EXPORT", export_image_format="NONE", export_yup=True)
    log("exported", path, os.path.getsize(path), "bytes")


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ==================================================================== main ===
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    # ---- body: cage, smooth surface, folded high
    body = build_body()
    lo = to_object(body, "body_lo")
    fix_normals(lo)
    for i, p in enumerate(lo.data.polygons):
        body.f[i] = list(p.vertices)
    smooth = mesh_copy(lo, "body_smooth", 3)
    hi = make_high_body(lo, body, 3)
    shrinkwrap_to(lo, smooth)
    body.v = [np.array([c[0], c[2], -c[1]]) for c in co_of(lo.data)]
    vp = vert_parts(hi.data)
    write_idc(hi.data, body_idc(hi, vp, g_of(co_of(hi.data))))
    # seams (taped) marked in g from the fold field's seam term
    hparts = {}
    for k in ("torso", "arm_r", "arm_l", "leg_r", "leg_l"):
        ids = [PART_ID[k]] + ([PART_ID["hood"]] if k == "torso" else [])
        hparts[k] = split_by_parts(hi, ids, "hi_" + k)
    cast_torso = Caster([hparts["torso"]])
    # ---- mask, gloves, boots
    mask = build_mask(False)
    mask_his = mask_high()
    glove_his = {s_: glove_high(s_) for s_ in (1, -1)}
    gloves = {s_: glove_low(glove_his[s_], s_) for s_ in (1, -1)}
    boot_his = load_boots()
    for s_, o in boot_his.items():
        set_idc(o, lambda gg: (ID["boot"], 0.0, 1.0))
    boots = {s_: boot_low(boot_his[s_], s_) for s_ in (1, -1)}
    # ---- straps and bits, sampled off the high suit
    casts = Caster([hparts["arm_r"], hparts["arm_l"], hparts["leg_r"], hparts["leg_l"], glove_his[1], glove_his[-1], boot_his[1], boot_his[-1]])
    tapes = build_tapes(casts)
    belt = build_belt(cast_torso)
    torch = build_torch(cast_torso)
    acc_his = acc_high(cast_torso, casts)
    flap = zip_flap(cast_torso)
    patch = chest_patch(cast_torso)
    art = patch_art()
    ap = os.path.join(OUT, "_patch_art.png")
    art.save(ap)
    img = bpy.data.images.load(ap)
    patch["art_image"] = img.name
    pull = zip_pull(cast_torso)
    # ---- the game mesh
    allm = MB()
    allm.merge(body)
    allm.merge(mask)
    for s_ in (1, -1):
        allm.merge(gloves[s_])
        allm.merge(boots[s_])
    allm.merge(tapes)
    allm.merge(belt)
    allm.merge(torch)
    orient_parts(allm)
    orient_by_centroid(allm, {"filter", "pouch", "buckle", "torch"})
    final = to_object(allm, "hazmat")
    log("game mesh", len(allm.v), "verts", tris_of(final.data), "tris")
    for nm, mbx in (("body", body), ("mask", mask), ("gloves", gloves[1]), ("boots", boots[1]), ("tapes", tapes), ("belt", belt), ("torch", torch)):
        log("   %-7s %5d tris%s" % (nm, sum(len(f) - 2 for f in mbx.f), " (each)" if nm in ("gloves", "boots") else ""))
    if STAGE == "preview":
        his = [hi, flap, patch, pull] + mask_his + list(glove_his.values()) + list(boot_his.values()) + acc_his
        preview([final], os.path.join(OUT, "pv_low"), VIEWS, (500, 700))
        preview(his, os.path.join(OUT, "pv_high"), VIEWS, (500, 700), 16)
        preview(his, os.path.join(OUT, "pv_high_close"), (
            ("face", (0.0, -0.8, 1.64), (0, 0, 1.63)), ("mask", (0.25, -0.75, 1.66), (0, 0, 1.62)), ("hand", (0.7, -0.6, 0.95), (0.23, 0, 0.88)),
            ("boot", (0.5, -0.8, 0.35), (0.1, 0, 0.2)), ("belt", (-0.5, -0.8, 1.05), (-0.05, 0, 1.0))), (500, 500), 16)
        return
    unwrap(final, allm)
    # ---- bake by group
    me = final.data
    tags = np.zeros(len(me.polygons), np.int32)
    me.attributes["tag"].data.foreach_get("value", tags)
    fps = np.zeros(len(me.polygons), np.int32)
    me.attributes["fpart"].data.foreach_get("value", fps)
    inv_t = {v: k for k, v in TAG_ID.items()}
    inv_p = {v: k for k, v in PART_ID.items()}
    gfaces = {}
    for fi in range(len(me.polygons)):
        gfaces.setdefault(group_of(inv_p[fps[fi]], inv_t[tags[fi]]), []).append(fi)
    hi_of = {"torso": [hparts["torso"], flap, patch, pull], "arm_r": [hparts["arm_r"]], "arm_l": [hparts["arm_l"]],
             "leg_r": [hparts["leg_r"]], "leg_l": [hparts["leg_l"]], "mask": mask_his,
             "glove_r": [glove_his[1]], "glove_l": [glove_his[-1]], "boot_r": [boot_his[1]], "boot_l": [boot_his[-1]],
             "acc": acc_his}
    for o in (hi, smooth):
        o.hide_render = True
    for p_ in hparts.values():
        write_idc(p_.data, body_idc(p_, vert_parts(p_.data), g_of(co_of(p_.data))))
    groups = {k: (gfaces[k], hi_of[k]) for k in hi_of if k in gfaces}
    log("bake groups", {k: len(v[0]) for k, v in groups.items()})
    bk, labels = bake_all(final, groups)
    # metres per atlas width (texel density) from the body's area
    m_per_uv = texel_scale(final, gfaces["torso"])
    alb, nr = compose_maps(bk, labels, m_per_uv)
    pa = os.path.join(OUT, "hazmat_alb.jpg")
    Image.fromarray((np.clip(alb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(pa, quality=90)
    pn = os.path.join(OUT, "hazmat_nrm.jpg")
    Image.fromarray((np.clip(nr, 0, 1) * 255 + 0.5).astype(np.uint8)).save(pn, quality=92)
    for pth in (pa, pn):
        write_import_tex(pth)
    os.remove(ap)
    log("maps", os.path.getsize(pa), os.path.getsize(pn), "metres per atlas", round(m_per_uv, 3))
    rig = make_armature()
    export_glb(final, rig, allm, os.path.join(OUT, "hazmat_suit.glb"))


def texel_scale(ob, faces):
    me = ob.data
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    a3 = 0.0
    a2 = 0.0
    for fi in faces:
        p = me.polygons[fi]
        a3 += p.area
        li = list(p.loop_indices)
        pts = uv[li]
        x, y = pts[:, 0], pts[:, 1]
        a2 += 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
    return math.sqrt(a3 / max(a2, 1e-9))


if __name__ == "__main__":
    main()
