"""The hand-held radar for first person: a rugged field detector and the
hazmat glove and sleeve holding it, built high to low.

The device (an original design, the "OSKAVA PLR-7 proximity locator"): an
injection-moulded dark olive case in two halves with a parting line, black
rubber corner bumpers and side grips, a recessed round screen in a raised
bezel (no separate glass: the game's screen shader fakes its reflection), a stubby rubber antenna and a rotary knob on top,
three rubber keys, a status LED, a lanyard eyelet on a bumper, a battery
door with a sliding latch on the back, Phillips screws, worn paint and
scuffs, stencilled markings (drawn here with a segment font, no font files).

The hand: the hazmat suit's gauntlet glove (tools/blender/hazmat_suit.py:
the same palm rings and finger sizes) posed round the device as a hand
holds it: the palm behind the case, each finger joint bending as far as it
can without entering the case (so the fingers wrap the right edge and touch
without clipping), the thumb's metacarpal inside a thenar mound that cups
round the left edge, its two phalanges coming over the edge from the
knuckle and resting, slim and tapered, on the front by the lower left of
the bezel, pointing up and in. The high is one smooth form: the parts'
voxel union drawn out onto their smooth blend (palm and mound broadly, the
thumb out of the mound, small webs at the fingers); the thumb and fingers
jointed (straight bones, rounded joints, a little narrower before each,
knuckle bumps on the back, short folds across the inside, fuller pads);
gauntlet bunching and a rolled lip. Contact is real and never deeper than
none: the pads are drawn flat onto the case and everything kept at least
CONTACT_GAP off it, measured against the device as a solid (Clear), on the
high and again on the low after its decimation (which is cut short of
what the sleeve hides). Then the
suit's sleeve gathered over the gauntlet under a band of duct tape, with
compression folds, running back along the forearm out of view.

Axes and units: Godot's (x right, y up, z out of the screen), metres, in
the frame of the radar's device node in scripts/player/radar.gd (screen
centre SCREEN_C, radius SCREEN_R). Both meshes share that frame.

Pipeline (Blender as a Python module):
  1. Low meshes from parametric builders (lofted rings, filled plates).
  2. High meshes: the same builders at high resolution with real rounds,
     the case halves voxel-remeshed and sculpted by script (parting line,
     screw counterbores, keypad seat), separate screw heads, knurled knob
     and bezel, ribbed grips and antenna; the glove and sleeve as in the
     suit's script.
  3. Bake (Cycles, selected to active, per part group): tangent normal,
     ambient occlusion, curvature, a material ID / dirt colour and the
     stencil artwork (projected front and back).
  4. Maps composited per atlas (1024): ambientCG Plastic 018 B (scratched
     plastic: case variation, scratches, scuffs), Plastic 012 A (rubber),
     Plastic 016 A (the suit's PVC) and Fabric 030 (tape), AO, cavity
     grime, edge wear (paint worn through to black plastic, rubber scuffed
     pale). Each atlas: *_alb.png (sRGB albedo), *_nrm.png (OpenGL tangent
     normal), *_orm.png (r occlusion, g roughness, b metallic; glTF's
     layout, so it is also the GLB's occlusion and metal/rough map).
  5. Exported: radar_device.glb (materials: radar_body = the atlas,
     radar_screen = the screen disc with UV 0..1 over the radar shader's
     square, so that UV*2-1 has length 1 at SCREEN_R) and radar_hand.glb
     (one material, radar_hand), with their textures for the previews.
     The game's copy goes to <out dir>/game (copied to assets/radar): the
     same GLBs without images, and per atlas *_alb.jpg and *_nrm.jpg
     (rg = normal, b = roughness) as the suit's (see game_maps()).

Run:
  /tmp/claude-0/bpyenv/bin/python -I tools/blender/radar_device.py <download dir> <out dir> [stage] [old shot]
<download dir> holds ambientCG's Plastic018B, Plastic012A, Plastic016A and
Fabric030 1K-JPG downloads unzipped in folders of their ids
(https://ambientcg.com/get?file=<id>_1K-JPG.zip). All CC0; see LICENSE.md
in the out dir.
Stage: "shape" renders clay previews of the low and high meshes, "hand"
of the posed glove only; "all"
(default) builds, bakes and exports; "render" renders the preview sheets
from the exported GLBs ([old shot]: a screenshot of the old radar for the
side-by-side).
"""
import math
import os
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hazmat_suit as hs  # noqa: E402  (the glove recipe, fold shapes, mesh and map helpers)

SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
STAGE = sys.argv[3] if len(sys.argv) > 3 else "all"
OLD_SHOT = sys.argv[4] if len(sys.argv) > 4 else ""
hs.SRC = SRC
ATLAS = 1024
T0 = time.time()
B = hs.B
nz = hs.nz


def log(*a):
    print("[%6.1fs]" % (time.time() - T0), *a, flush=True)


# ============================================================== layout ===
HX, HY, RC = 0.048, 0.072, 0.011          # case half size, corner radius (xy)
ZB, ZF = -0.0175, 0.0165                  # back and front faces
ZM = (ZB + ZF) / 2
ZPL = -0.003                              # parting line
RF, RB = 0.0032, 0.0042                   # front and back edge rounds
SC = np.array([0.0, 0.022])               # radar.gd SCREEN_C (xy)
SR, SZ = 0.036, 0.0151                    # SCREEN_R, SCREEN_C.z
BZ_RO, BZ_TOP = 0.0428, 0.0196            # bezel outer radius, top
GLASS_Z = 0.0166
KP_C, KP_H, KP_R, KP_T = np.array([0.0, -0.0475]), (0.0355, 0.0088), 0.0042, 0.0007
BTN_X, BTN_H, BTN_R, BTN_T = (-0.022, 0.0, 0.022), (0.0074, 0.0049), 0.0026, 0.0019
LED_C = np.array([0.0345, -0.0285])
KNOB_X, ANT_X = -0.025, 0.026
DOOR_C, DOOR_H, DOOR_R, DOOR_T = np.array([0.0, -0.0215]), (0.031, 0.0335), 0.005, 0.0009
GRIP_Y, GRIP_T = 0.045, 0.0011
SCREWS_F = [(sx * 0.0372, sy * 0.0612) for sx in (-1, 1) for sy in (-1, 1)]
SCREWS_B = SCREWS_F + [(sx * 0.0245, -0.0495) for sx in (-1, 1)]
LANYARD = (1, -1)                          # corner (sign x, sign y)
BUMP_EXT, BUMP_OUT, BUMP_LIP = 0.0125, 0.0016, 0.0036

ID = {"case": 1, "rubber": 2, "bezel": 3, "screw": 4, "led": 5, "door": 6, "knob": 7,
      "glove": 8, "suit": 9, "tape": 10, "collar": 11}


# ========================================================== mesh builder ===
class Mesh:
    """Vertices (Godot axes), polygons, each polygon's part, UV seam edges."""

    def __init__(self):
        self.v, self.f, self.fp = [], [], []
        self.seams = set()

    def add(self, p):
        self.v.append(np.asarray(p, np.float64))
        return len(self.v) - 1

    def addn(self, pts):
        return [self.add(p) for p in pts]

    def face(self, idx, part):
        self.f.append(list(idx))
        self.fp.append(part)

    def bridge(self, a, b, part, closed=True):
        n = len(a)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.face([a[i], a[j], b[j], b[i]], part)

    def fan(self, loop, c, part):
        n = len(loop)
        for i in range(n):
            self.face([loop[i], loop[(i + 1) % n], c], part)

    def loft(self, rings, part, closed=True, seam_cols=(), cap0=None, cap1=None):
        ids = [self.addn(r) for r in rings]
        for a, b in zip(ids, ids[1:]):
            self.bridge(a, b, part, closed)
        for c in seam_cols:
            for a, b in zip(ids, ids[1:]):
                self.seams.add((a[c], b[c]))
        if cap0 is not None:
            self.fan(ids[0], self.add(cap0), part)
        if cap1 is not None:
            self.fan(ids[-1], self.add(cap1), part)
        return ids

    def fill(self, loops, part):
        """Triangulates the flat region bounded by loops (outer first,
        then holes), each a list of vertex indices."""
        bm = bmesh.new()
        vs = {}
        for lp in loops:
            for i in lp:
                if i not in vs:
                    vs[i] = bm.verts.new(tuple(self.v[i]))
        es = []
        for lp in loops:
            for a, b in zip(lp, lp[1:] + lp[:1]):
                es.append(bm.edges.new((vs[a], vs[b])))
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
        back = {v: i for i, v in vs.items()}
        for f in res["geom"]:
            if isinstance(f, bmesh.types.BMFace):
                self.face([back[v] for v in f.verts], part)
        bm.free()

    def merge(self, o):
        k = len(self.v)
        self.v += o.v
        self.f += [[i + k for i in f] for f in o.f]
        self.fp += o.fp
        self.seams |= {(a + k, b + k) for a, b in o.seams}
        return self

    def orient(self, part, rule):
        """Flips the part's polygons if most of their area faces against
        rule: ("out", centre point) or ("dir", vector) or a function of the
        face centre giving the outward direction."""
        idx = [i for i, p in enumerate(self.fp) if p == part]
        tot = 0.0
        for i in idx:
            pts = np.array([self.v[j] for j in self.f[i]])
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            c = pts.mean(0)
            if rule[0] == "out":
                d = c - np.asarray(rule[1])
            elif rule[0] == "dir":
                d = np.asarray(rule[1])
            else:
                d = rule[1](c)
            tot += float(n @ d)
        if tot < 0:
            for i in idx:
                self.f[i] = self.f[i][::-1]

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def to_object(m, name, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(B(p)) for p in m.v], [], m.f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return ob


# ============================================================ shapes ===
def outline(hx, hy, r, nc=4, ne=2):
    """Rounded rectangle (xy), counter-clockwise from the bottom centre."""
    r = max(r, 1e-5)
    ex, ey = hx - r, hy - r
    pts = []

    def edge(p0, p1, n):
        p0, p1 = np.array(p0), np.array(p1)
        for i in range(n):
            pts.append(p0 + (p1 - p0) * i / n)

    def corner(c, a0):
        for i in range(nc):
            a = a0 + math.pi / 2 * i / nc
            pts.append(np.array(c) + r * np.array([math.cos(a), math.sin(a)]))
    edge((0, -hy), (ex, -hy), ne)
    corner((ex, -ey), -math.pi / 2)
    edge((hx, -ey), (hx, ey), 2 * ne)
    corner((ex, ey), 0.0)
    edge((ex, hy), (-ex, hy), 2 * ne)
    corner((-ex, ey), math.pi / 2)
    edge((-hx, ey), (-hx, -ey), 2 * ne)
    corner((-ex, -ey), math.pi)
    edge((-ex, -hy), (0, -hy), ne)
    return np.array(pts)


def rrect(c, h, r, nc, ne=1):
    return outline(h[0], h[1], r, nc, ne) + np.asarray(c)


def fillet(poly, radii, seg):
    """A 2D polyline with its interior corners rounded (radius per corner,
    seg segments per round)."""
    poly = [np.asarray(p, np.float64) for p in poly]
    out = [poly[0]]
    for i in range(1, len(poly) - 1):
        r = radii[i - 1]
        a, b, c = poly[i - 1], poly[i], poly[i + 1]
        if r <= 0 or seg <= 0:
            out.append(b)
            continue
        u, w = nz(a - b), nz(c - b)
        ang = math.acos(np.clip(u @ w, -1, 1))
        t = r / math.tan(ang / 2)
        t = min(t, np.linalg.norm(a - b) * 0.5, np.linalg.norm(c - b) * 0.5)
        p0, p1 = b + u * t, b + w * t
        for k in range(seg + 1):
            s = k / seg
            # quadratic Bezier close to a circular arc for these small rounds
            q = (1 - s) ** 2 * p0 + 2 * (1 - s) * s * b + s * s * p1
            out.append(q)
    out.append(poly[-1])
    return out


def ring_at(base2d, d, z, hx=HX, hy=HY, r=RC, nc=4, ne=2):
    o = outline(hx - d, hy - d, r - d, nc, ne)
    return [np.array([p[0], p[1], z]) for p in o]


def circle_pts(c, r, n, z, start=-math.pi / 2):
    return [np.array([c[0] + r * math.cos(start + 2 * math.pi * i / n), c[1] + r * math.sin(start + 2 * math.pi * i / n), z])
            for i in range(n)]


def lathe(m, axis_o, axis_d, prof, n, part, seam=True, cap_top=True, start=0.0, radial=None):
    """Surface of revolution: prof = [(r, h)] along axis_d from axis_o.
    radial(theta, h, r) -> r' lets the radius vary round (knurls)."""
    axis_o, axis_d = np.asarray(axis_o, np.float64), nz(axis_d)
    u, v = hs.frame_of(axis_d)
    rings = []
    for (r, h) in prof:
        ring = []
        for i in range(n):
            t = start + 2 * math.pi * i / n
            rr = radial(t, h, r) if radial else r
            ring.append(axis_o + axis_d * h + (u * math.cos(t) + v * math.sin(t)) * rr)
        rings.append(ring)
    cap = axis_o + axis_d * prof[-1][1] if cap_top and prof[-1][0] > 1e-6 else None
    return m.loft(rings, part, True, (0,) if seam else (), cap1=cap)


# =========================================================== the device ===
def shell_profile(hi):
    """(inset, z) round the case's side from the back face to the front
    face. The high one has the parting line as a small V groove."""
    seg = 7 if hi else 2
    pts = [(0.0075, ZB), (0.0, ZB), (0.0, ZF), (0.0075, ZF)]
    prof = fillet(pts, [RB, RF], seg)
    prof = [p for p in prof if not (p[0] > RB + 1e-4 and abs(p[1] - ZB) < 1e-6) and not (p[0] > RF + 1e-4 and abs(p[1] - ZF) < 1e-6)]
    if hi:
        out = []
        for p in prof:
            out.append(p)
        # the parting line: the halves' edges rounded into a groove
        side = [p for p in out if abs(p[0]) < 1e-7]
        z0, z1 = side[0][1], side[-1][1]
        groove = [(0.0, ZPL - 0.0011), (0.00018, ZPL - 0.00055), (0.00045, ZPL - 0.00012), (0.00045, ZPL + 0.00012),
                  (0.00018, ZPL + 0.00055), (0.0, ZPL + 0.0011)]
        res = [p for p in out if not (abs(p[0]) < 1e-7)]
        k = next(i for i, p in enumerate(out) if abs(p[0]) < 1e-7)
        mid = [(0.0, z) for z in np.linspace(z0, ZPL - 0.0011, 6)[:-1]] + groove + \
              [(0.0, z) for z in np.linspace(ZPL + 0.0011, z1, 8)[1:]]
        return out[:k] + [np.array(p) for p in mid] + out[k + len(side):]
    return prof


def build_shell(hi):
    m = Mesh()
    nc, ne = (24, 10) if hi else (4, 2)
    prof = shell_profile(hi)
    rings = [ring_at(None, d, z, nc=nc, ne=ne) for (d, z) in prof]
    n = len(rings[0])
    # UV islands: the side band split at the corners' middles into four
    q = nc // 2
    per = 2 * ne + nc
    cut = [ne + q + per * k for k in range(4)]      # middle of each corner
    ids = m.loft(rings, "side", True, cut if not hi else ())
    if not hi:
        part_of = {}
        for j in range(n):
            k = sum(1 for c in cut if j >= c) % 4
            part_of[j] = ("side_b", "side_r", "side_t", "side_l")[k]
        nb = len(rings) - 1
        base = len(m.f) - nb * n
        for bi in range(nb):
            for j in range(n):
                m.fp[base + bi * n + j] = part_of[j]
    # front plate with the bezel's hole, back plate
    front = ids[-1]
    hole = m.addn(circle_pts(SC, BZ_RO - 0.0008, 96 if hi else 40, ZF))
    m.fill([front, hole], "front")
    if hi:
        # close the hole for the remesh: a short well down to the screen
        bot = m.addn(circle_pts(SC, BZ_RO - 0.0008, 96, SZ - 0.0004))
        m.bridge(hole, bot, "front")
        m.fan(bot, m.add([SC[0], SC[1], SZ - 0.0004]), "front")
    m.fill([ids[0]], "back")
    for p in set(m.fp):
        m.orient(p, ("out", [0, 0, ZM]))
    if hi:
        m.orient("front", ("dir", [0, 0, 1]))
    return m


def build_bezel(hi):
    m = Mesh()
    n = 256 if hi else 40
    pts = [(BZ_RO, ZF - 0.0006), (BZ_RO, BZ_TOP), (SR + 0.0012, BZ_TOP), (SR + 0.0006, GLASS_Z + 0.0004), (SR, SZ)]
    prof = fillet(pts, [0.0012, 0.0007, 0.0003], 6)
    prof = [(p[0], p[1]) for p in prof]
    if not hi:
        prof = [(BZ_RO, ZF - 0.0006), (BZ_RO, BZ_TOP - 0.0011), (BZ_RO - 0.0011, BZ_TOP), (SR + 0.0013, BZ_TOP),
                (SR + 0.0005, GLASS_Z + 0.0002), (SR, SZ)]

    def knurl(t, h, r):
        # fine grip ribs round the outer wall, between the base and the top round
        if r > BZ_RO - 1e-4 and ZF + 0.0006 < h < BZ_TOP - 0.0011:
            return r + 0.00016 * (abs(math.sin(t * 60)) ** 0.5 - 0.6)
        return r
    rings = []
    for (r, z) in prof:
        rings.append([np.array([SC[0] + (knurl(2 * math.pi * i / n, z, r) if hi else r) * math.cos(-math.pi / 2 + 2 * math.pi * i / n),
                                SC[1] + (knurl(2 * math.pi * i / n, z, r) if hi else r) * math.sin(-math.pi / 2 + 2 * math.pi * i / n), z])
                      for i in range(n)])
    m.loft(rings, "bezel", True, (0,))
    m.orient("bezel", ("dir", [0, 0, 1]))
    return m


def build_screen(n=40):
    m = Mesh()
    lp = m.addn(circle_pts(SC, SR, n, SZ))
    m.fan(lp, m.add([SC[0], SC[1], SZ]), "screen")
    m.orient("screen", ("dir", [0, 0, 1]))
    return m


def corner_path(sx, sy, n_arc, n_ext):
    """Points and outward normals (xy) along the case outline round one
    corner and BUMP_EXT along each adjoining edge."""
    cx, cy = sx * (HX - RC), sy * (HY - RC)
    s_from = math.atan2(0.0, sx)
    s_to = math.atan2(sy, 0.0)
    da = (s_to - s_from + math.pi) % (2 * math.pi) - math.pi
    pts, nrm = [], []
    nn = np.array([math.cos(s_from), math.sin(s_from)])
    for k in range(n_ext, 0, -1):
        pts.append(np.array([cx, cy]) + nn * RC - np.array([0, sy]) * BUMP_EXT * k / n_ext)
        nrm.append(nn)
    for k in range(n_arc + 1):
        a = s_from + da * k / n_arc
        nn = np.array([math.cos(a), math.sin(a)])
        pts.append(np.array([cx, cy]) + nn * RC)
        nrm.append(nn)
    nn = np.array([math.cos(s_to), math.sin(s_to)])
    for k in range(1, n_ext + 1):
        pts.append(np.array([cx, cy]) + nn * RC - np.array([sx, 0]) * BUMP_EXT * k / n_ext)
        nrm.append(nn)
    return np.array(pts), np.array(nrm)


def bumper_profile(hi):
    """(outward offset from the case outline, z): the rubber wraps the side
    from a lip on the front face to a lip on the back face."""
    o, L = BUMP_OUT, BUMP_LIP
    pts = [(-L - 0.0002, ZF - 0.0003), (-L, ZF + 0.0011), (o, ZF + 0.0011), (o, ZB - 0.0011), (-L, ZB - 0.0011), (-L - 0.0002, ZB + 0.0003)]
    return fillet(pts, [0.0004, 0.0024, 0.0024, 0.0004], 6 if hi else 1)


def build_bumper(sx, sy, hi):
    m = Mesh()
    n_arc, n_ext = (20, 14) if hi else (4, 2)
    pts, nrm = corner_path(sx, sy, n_arc, n_ext)
    prof = bumper_profile(hi)
    rings = []
    nr = len(pts)
    for k in range(nr):
        end = k in (0, nr - 1)
        ring = []
        for (o, z) in prof:
            if end:          # a steep step down onto the case at each end
                o = o * 0.12 if o > 0 else o * 0.55
                z = min(max(z, ZB - 0.00025), ZF + 0.00025)
            p = pts[k] + nrm[k] * o
            ring.append(np.array([p[0], p[1], z]))
        rings.append(ring)
    m.loft([list(c) for c in zip(*rings)], "bumper", False)
    m.orient("bumper", ("out", [sx * (HX - RC), sy * (HY - RC), ZM]))
    return m


def build_grip(sx, hi):
    """Rubber overmould panel on a long side, ribbed (high)."""
    m = Mesh()
    z0, z1 = ZB + 0.0046, ZF - 0.0037
    ys = list(np.linspace(-GRIP_Y, GRIP_Y, 241)) if hi else [-GRIP_Y, -GRIP_Y + 0.0015, GRIP_Y - 0.0015, GRIP_Y]
    zs = fillet([(0, z0 - 0.0005), (GRIP_T, z0 + 0.0007), (GRIP_T, z1 - 0.0007), (0, z1 + 0.0005)], [0.0008, 0.0008], 4 if hi else 0)
    rings = []
    for y in ys:
        t = min(1.0, (GRIP_Y - abs(y)) / 0.0015)
        rib = 0.0
        if hi:
            rib = 0.00032 * (0.5 + 0.5 * math.cos(y / 0.0021 * 2 * math.pi)) ** 2 * (1 if abs(y) < GRIP_Y - 0.003 else 0)
        ring = []
        for (o, z) in zs:
            oo = o * t + (rib if o > 0.5 * GRIP_T else 0)
            ring.append(np.array([sx * (HX - 0.0002 + oo), y, z]))
        rings.append(ring)
    m.loft(rings, "grip", False)
    m.orient("grip", ("dir", [sx, 0, 0]))
    return m


def rr_block(m, c, h, r, z0, z1, part, nc, rnd, seg, top_dense=0):
    """Rounded-rectangle block standing on z0 with a rounded top edge."""
    prof = fillet([(0.0, z0 - 0.0003), (0.0, z1), (0.006, z1)], [rnd], seg)
    prof = [p for p in prof if p[0] < rnd + 1e-6]
    rings = []
    for (d, z) in prof:
        o = rrect(c, (h[0] - d, h[1] - d), max(r - d, 0.0004), nc, 2 if nc > 4 else 1)
        rings.append([np.array([p[0], p[1], z]) for p in o])
    ids = m.loft(rings, part, True, (0,))
    if top_dense:
        last = ids[-1]
        for k in range(1, top_dense + 1):
            d = rnd + (min(h) - rnd) * 0.92 * k / top_dense
            o = rrect(c, (h[0] - d, h[1] - d), max(r - d, 0.0003), nc, 2 if nc > 4 else 1)
            nxt = m.addn([np.array([p[0], p[1], z1]) for p in o])
            m.bridge(last, nxt, part)
            last = nxt
        m.fan(last, m.add([c[0], c[1], z1]), part)
    else:
        m.fill([ids[-1]], part)
    return ids


def build_keypad(hi):
    m = Mesh()
    nc = 10 if hi else 3
    rr_block(m, KP_C, KP_H, KP_R, ZF, ZF + KP_T, "keypad", nc, 0.0005, 4 if hi else 0)
    m.orient("keypad", ("dir", [0, 0, 1]))
    for i, bx in enumerate(BTN_X):
        p = "key%d" % i
        rr_block(m, (bx, KP_C[1]), BTN_H, BTN_R, ZF + KP_T, ZF + KP_T + BTN_T, p, 10 if hi else 3, 0.0009, 6 if hi else 1,
                 top_dense=10 if hi else 0)
        m.orient(p, ("dir", [0, 0, 1]))
    return m


def build_led(hi):
    m = Mesh()
    n = 48 if hi else 8
    prof = [(0.0026, ZF - 0.0003), (0.0026, ZF + 0.0006), (0.0018, ZF + 0.0008)]
    lathe(m, [LED_C[0], LED_C[1], 0.0], [0, 0, 1], [(r, z) for r, z in prof], n, "led_ring", cap_top=False)
    dome = [(0.0018, ZF + 0.0007), (0.0015, ZF + 0.0012), (0.0008, ZF + 0.00155)] if not hi else \
        [(0.0018 * math.cos(a), ZF + 0.0007 + 0.0009 * math.sin(a)) for a in np.linspace(0, 1.45, 10)]
    lathe(m, [LED_C[0], LED_C[1], 0.0], [0, 0, 1], dome, n, "led")
    m.orient("led_ring", ("dir", [0, 0, 1]))
    m.orient("led", ("dir", [0, 0, 1]))
    return m


def build_knob(hi):
    m = Mesh()
    n = 96 if hi else 14
    o = [KNOB_X, HY - 0.0004, ZM]
    collar = [(0.0078, 0.0), (0.0078, 0.0016), (0.0068, 0.0021)]
    lathe(m, o, [0, 1, 0], collar, n, "knob_collar", cap_top=False)
    body = [(0.0064, 0.0016), (0.0064, 0.0090), (0.0056, 0.0098), (0.0, 0.0099)]
    if hi:
        body = [(0.0064, 0.0016), (0.0064, 0.0086)] + [(0.0056 + 0.0008 * math.cos(a), 0.0090 + 0.0008 * math.sin(a))
                                                       for a in np.linspace(0.0, math.pi / 2, 7)] + \
               [(r, 0.0098 - 0.00012 * (r / 0.0056)) for r in np.linspace(0.0050, 0.0008, 6)]

    def knurl(t, h, r):
        if hi and r > 0.0063 and 0.0024 < h < 0.0083:
            return r + 0.00028 * (abs(math.cos(t * 18)) ** 0.6 - 0.55)
        return r
    lathe(m, o, [0, 1, 0], body, n, "knob", radial=knurl)
    m.orient("knob_collar", ("out", [KNOB_X, HY - 0.01, ZM]))
    m.orient("knob", ("out", [KNOB_X, HY - 0.01, ZM]))
    return m


def build_antenna(hi):
    m = Mesh()
    n = 64 if hi else 12
    o = [ANT_X, HY - 0.0004, ZM]
    collar = [(0.0078, 0.0), (0.0078, 0.0024), (0.0072, 0.0034), (0.0058, 0.0036)]
    if hi:
        collar = [(0.0078, 0.0), (0.0078, 0.0022)] + [(0.0072 + 0.0006 * math.cos(a), 0.0028 + 0.0006 * math.sin(a))
                                                      for a in np.linspace(0, math.pi / 2, 5)] + [(0.0058, 0.0034)]
    lathe(m, o, [0, 1, 0], collar, n, "ant_collar", cap_top=False)
    L = 0.040
    if hi:
        body = []
        for h in np.linspace(0.0030, L - 0.0045, 90):
            r = 0.0056 - (h / L) * 0.0012
            rib = 0.00045 * max(0.0, math.cos((h - 0.0065) / 0.0024 * 2 * math.pi)) ** 3 if h < 0.017 else 0.0
            body.append((r + rib, h))
        rt = body[-1][0]
        for a in np.linspace(0.05, math.pi / 2, 10):
            body.append((rt * math.cos(a), L - 0.0045 + rt * 0.95 * math.sin(a)))
    else:
        body = [(0.0056, 0.0030), (0.0054, 0.010), (0.0050, 0.022), (0.0046, L - 0.0045), (0.0038, L - 0.0018), (0.0021, L - 0.0003)]
    lathe(m, o, [0, 1, 0], body, n, "antenna")
    m.orient("ant_collar", ("out", [ANT_X, HY - 0.01, ZM]))
    m.orient("antenna", ("out", [ANT_X, HY - 0.01, ZM]))
    return m


def build_lanyard(hi):
    """An eyelet moulded on a corner bumper, standing out diagonally."""
    m = Mesh()
    sx, sy = LANYARD
    cx, cy = sx * (HX - RC), sy * (HY - RC)
    dd = nz(np.array([sx, sy, 0.0]))
    R, r = 0.0042, 0.0017
    base = np.array([cx, cy, ZM]) + dd * (RC + BUMP_OUT - 0.0004)
    c = base + dd * 0.0018
    nu, nv = (48, 16) if hi else (8, 6)
    rings = []
    for i in range(nu + 1):
        a = -math.pi * 0.62 + (math.pi * 1.24) * i / nu          # the loop's arc beyond the bumper
        axis_p = c + dd * R * math.cos(a) + np.array([0, 0, 1.0]) * R * math.sin(a)
        t = nz(-dd * math.sin(a) + np.array([0, 0, 1.0]) * math.cos(a))
        u = nz(np.cross(t, np.array([0, 0, 1.0])) if abs(t[2]) < 0.99 else np.cross(t, dd))
        u = nz(np.cross(dd, np.array([0, 0, 1.0])))                  # loop plane normal
        w = np.cross(t, u)
        rings.append([axis_p + (u * math.cos(2 * math.pi * k / nv) + w * math.sin(2 * math.pi * k / nv)) * r for k in range(nv)])
    m.loft(rings, "lanyard", True, (0,))
    # orient: outward from the loop's own axis

    def out(fc):
        rel = fc - c
        rel = rel - nz(np.cross(dd, [0, 0, 1.0])) * (rel @ nz(np.cross(dd, [0, 0, 1.0])))
        return fc - (c + nz(rel) * R)
    m.orient("lanyard", ("fn", out))
    return m


def build_door(hi):
    m = Mesh()
    nc = 12 if hi else 3
    z0, z1 = ZB + 0.0003, ZB - DOOR_T
    prof = fillet([(0.0, z0), (0.0, z1), (0.006, z1)], [0.0006], 5 if hi else 1)
    prof = [p for p in prof if p[0] < 0.0006 + 1e-6]
    rings = []
    for (d, z) in prof:
        o = rrect(DOOR_C, (DOOR_H[0] - d, DOOR_H[1] - d), DOOR_R - d, nc, 6 if hi else 1)
        rings.append([np.array([p[0], p[1], z]) for p in o])
    ids = m.loft(rings, "door", True, (0,))
    m.fill([ids[-1]], "door")
    m.orient("door", ("dir", [0, 0, -1]))
    # the latch: a small slider at the door's top edge
    lc = (DOOR_C[0], DOOR_C[1] + DOOR_H[1] - 0.0052)
    lt = Mesh()
    rr_block(lt, lc, (0.0072, 0.0029), 0.0012, 0.0, 0.0013, "latch", 6 if hi else 2, 0.0004, 4 if hi else 0)
    for i in range(len(lt.v)):
        p = lt.v[i]
        lt.v[i] = np.array([p[0], p[1], z1 + 0.0002 - p[2]])
    lt.orient("latch", ("dir", [0, 0, -1]))
    m.merge(lt)
    return m


def screw_head(c2, z, nrm, hi=True):
    """A pan-head Phillips screw sitting in a counterbore (high only)."""
    m = Mesh()
    nr, na = 14, 64
    rh = 0.00185
    rings = []
    for i in range(nr + 1):
        s = i / nr
        r = rh * (1 - s)
        h = 0.00055 * math.sqrt(max(0.0, 1 - s * s * 0.9)) if s > 0 else 0.0
        if i == 0:
            h = -0.0002
        ring = []
        for k in range(na):
            a = 2 * math.pi * k / na
            x, y = r * math.cos(a), r * math.sin(a)
            # the cross recess
            arm = min(abs(x), abs(y))
            along = max(abs(x), abs(y))
            dep = 0.0
            if along < 0.00105:
                dep = 0.00055 * (1 - hs.sstep(0.00018, 0.00030, arm)) * (1 - hs.sstep(0.00085, 0.00105, along))
            dep = max(dep, 0.0004 * (1 - hs.sstep(0.0002, 0.00042, math.hypot(x, y))))
            ring.append((x, y, h - dep))
        rings.append(ring)
    n = np.asarray(nrm, np.float64)
    u, v = hs.frame_of(n)
    pts = [[np.array([c2[0], c2[1], z]) + u * p[0] + v * p[1] + n * p[2] for p in ring] for ring in rings[:-1]]
    m.loft(pts, "screw", True, (), cap1=np.array([c2[0], c2[1], z]) + n * (rings[-1][0][2]))
    m.orient("screw", ("dir", n))
    return m



# ============================================================== artwork ===
# A 14-segment stencil alphabet (the gaps between segments are the
# stencil's bridges). Unit cell 0.6 x 1.
_SP = {"TL": (0, 1), "TM": (0.3, 1), "TR": (0.6, 1), "ML": (0, 0.5), "MM": (0.3, 0.5), "MR": (0.6, 0.5),
       "BL": (0, 0), "BM": (0.3, 0), "BR": (0.6, 0)}
_SEG = {"a": ("TL", "TR"), "b": ("TR", "MR"), "c": ("MR", "BR"), "d": ("BL", "BR"), "e": ("ML", "BL"), "f": ("TL", "ML"),
        "g": ("ML", "MM"), "G": ("MM", "MR"), "h": ("TL", "MM"), "i": ("TM", "MM"), "j": ("TR", "MM"), "k": ("MM", "BL"),
        "l": ("MM", "BM"), "m": ("MM", "BR"), "v": ("TL", "BM"), "w": ("TR", "BM")}
_GLYPH = {"0": "abcdef", "1": "bc", "2": "abgGed", "3": "abcdG", "4": "fgGbc", "5": "afgGcd", "6": "afedcgG", "7": "abc",
          "8": "abcdefgG", "9": "abcdfgG", "A": "abcefgG", "B": "abcdilG", "C": "adef", "D": "abcdil", "E": "adefg",
          "F": "aefg", "G": "acdefG", "H": "bcefgG", "I": "adil", "J": "bcde", "K": "efgjm", "L": "def", "M": "bcefhj",
          "N": "bcefhm", "O": "abcdef", "P": "abefgG", "Q": "abcdefm", "R": "abefgGm", "S": "afgGcd", "T": "ail",
          "U": "bcdef", "V": "vw", "W": "bcefkm", "X": "hjkm", "Y": "hjl", "Z": "adjk", "-": "gG", "/": "jk", " ": "", ".": ""}


def seg_text(dr, text, cx, cy, h, px_per_m, fill, stroke=0.16, gap=0.09, track=0.28, anchor="c", flip=False):
    """Draws text h metres tall centred at (cx, cy) metres (image y down
    from the top edge handled by the caller's mapping)."""
    w = 0.6 * h
    adv = w + track * h
    total = len(text) * adv - track * h
    x0 = cx - total / 2 if anchor == "c" else cx
    sw = max(1, int(round(stroke * h * px_per_m)))
    for ci, ch in enumerate(text.upper()):
        gx = x0 + ci * adv
        for sname in _GLYPH.get(ch, ""):
            a, b = _SEG[sname]
            p0, p1 = np.array(_SP[a], float), np.array(_SP[b], float)
            d = p1 - p0
            ln = np.linalg.norm(d)
            g = gap / ln
            q0, q1 = p0 + d * g, p1 - d * g
            pts = [(gx + q[0] * w, cy - h / 2 + q[1] * h) for q in (q0, q1)]
            dr(pts, fill, sw)
        if ch == ".":
            dr([(gx + 0.25 * w, cy - h / 2 + 0.02 * h), (gx + 0.35 * w, cy - h / 2 + 0.02 * h)], fill, sw)
    return total


class Canvas:
    """An RGB image over a rectangle of the device's face, in metres."""

    def __init__(self, x0, x1, y0, y1, ppm, mirror=False):
        self.x0, self.x1, self.y0, self.y1, self.ppm, self.mirror = x0, x1, y0, y1, ppm, mirror
        self.W, self.H = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
        self.im = Image.new("RGB", (self.W, self.H), (0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, y):
        if self.mirror:
            x = -x
        return ((x - self.x0) * self.ppm, (self.y1 - y) * self.ppm)

    def line(self, pts, fill, w):
        self.d.line([self.px(*p) for p in pts], fill=fill, width=w)
        for p in pts:
            q = self.px(*p)
            r = w / 2
            self.d.rectangle([q[0] - r * 0.3, q[1] - r * 0.3, q[0] + r * 0.3, q[1] + r * 0.3], fill=fill)

    def text(self, t, cx, cy, h, fill, **kw):
        if self.mirror:
            # mirrored canvas: lay the text out in face coordinates seen from behind
            return seg_text(lambda pts, f, w: self.line([(-p[0], p[1]) for p in pts], f, w), t, -cx, cy, h, self.ppm, fill, **kw)
        return seg_text(self.line, t, cx, cy, h, self.ppm, fill, **kw)

    def poly(self, pts, fill):
        self.d.polygon([self.px(*p) for p in pts], fill=fill)

    def rect(self, x0, y0, x1, y1, fill):
        a, b = self.px(x0, y1), self.px(x1, y0)
        self.d.rectangle([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=fill)

    def circle(self, c, r, fill=None, outline=None, width=1):
        q = self.px(*c)
        rr = r * self.ppm
        self.d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=fill, outline=outline, width=width)

    def arc(self, c, r, a0, a1, fill, width):
        q = self.px(*c)
        rr = r * self.ppm
        self.d.arc([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], a0, a1, fill=fill, width=width)


ART_X, ART_Y, ART_PPM = 0.052, 0.078, 12000


def front_art():
    """r = off-white stencil paint, g = amber paint."""
    c = Canvas(-ART_X, ART_X, -ART_Y, ART_Y, ART_PPM)
    W = (255, 0, 0)
    A = (0, 255, 0)
    c.text("OSKAVA", 0.0, -0.0285, 0.0034, W, stroke=0.2, track=0.42)
    c.text("PLR-7 PROXIMITY LOCATOR", 0.0, -0.0628, 0.00145, W, stroke=0.17, track=0.35)
    c.text("RX", LED_C[0], LED_C[1] - 0.0045, 0.0012, W, stroke=0.18)
    # key symbols: mode (triangle), range (rings), power
    ky = KP_C[1]
    s = 0.0021
    w = max(1, int(0.00042 * ART_PPM))
    c.line([(BTN_X[0] - s, ky - s * 0.75), (BTN_X[0] + s, ky - s * 0.75), (BTN_X[0], ky + s * 0.95), (BTN_X[0] - s, ky - s * 0.75)], W, w)
    c.circle((BTN_X[1], ky), s * 1.0, outline=W, width=w)
    c.circle((BTN_X[1], ky), s * 0.35, fill=W)
    c.arc((BTN_X[2], ky), s * 1.0, -60, 240, W, w)
    c.line([(BTN_X[2], ky + s * 0.2), (BTN_X[2], ky + s * 1.25)], W, w)
    # bezel top: tick marks round the window
    for k in range(24):
        a = 2 * math.pi * k / 24
        r0 = SR + 0.0017 + (0.0 if k % 6 == 0 else 0.0012)
        r1 = SR + 0.0040
        ww = max(1, int((0.00055 if k % 6 == 0 else 0.00032) * ART_PPM))
        c.line([(SC[0] + r0 * math.sin(a), SC[1] + r0 * math.cos(a)), (SC[0] + r1 * math.sin(a), SC[1] + r1 * math.cos(a))], W, ww)
    # amber band under the logo
    c.rect(-0.0145, -0.0326, 0.0145, -0.0318, A)
    return c.im


def back_art():
    c = Canvas(-ART_X, ART_X, -ART_Y, ART_Y, ART_PPM, mirror=True)
    W = (255, 0, 0)
    A = (0, 255, 0)
    c.text("OSKAVA", 0.0, 0.054, 0.0050, W, stroke=0.2, track=0.42)
    c.text("FIELD SYSTEMS", 0.0, 0.0465, 0.0016, W, stroke=0.18, track=0.4)
    c.text("PLR-7 PROXIMITY LOCATOR", 0.0, 0.0405, 0.0017, W, stroke=0.17, track=0.35)
    c.text("S/N 0412-7731", 0.0, 0.0350, 0.0015, W, stroke=0.17, track=0.35)
    c.rect(-0.020, 0.0213, 0.020, 0.0282, A)
    c.text("DO NOT IMMERSE", 0.0, 0.02475, 0.0026, (0, 0, 0), stroke=0.22, track=0.3)
    c.text("4X AA 1.5V", 0.0, -0.030, 0.0022, W, stroke=0.18, track=0.35)
    c.text("OPEN", 0.0, -0.0035, 0.0016, W, stroke=0.18, track=0.35)
    w = max(1, int(0.0004 * ART_PPM))
    ax = 0.0
    c.line([(ax, 0.0004), (ax, 0.0055)], W, w)
    c.poly([(ax - 0.0012, 0.0042), (ax + 0.0012, 0.0042), (ax, 0.0062)], W)
    for sx in (-1, 1):
        bx = sx * 0.012
        c.rect(bx - 0.0035, -0.0400, bx + 0.0035, -0.0392, W)
        c.rect(bx - 0.0035, -0.0485, bx - 0.0028, -0.0392, W)
        c.rect(bx + 0.0028, -0.0485, bx + 0.0035, -0.0392, W)
        c.rect(bx - 0.0035, -0.0485, bx + 0.0035, -0.0478, W)
        c.text("-", bx, -0.0438, 0.0012, W)
    return c.im


def radar_mock(size=1024):
    """The screen as the radar shader draws it (rings, cross, sweep, the
    player in the middle, three blips with their suit numbers)."""
    yy, xx = np.mgrid[0:size, 0:size]
    p = np.stack([(xx + 0.5) / size * 2 - 1, -((yy + 0.5) / size * 2 - 1)], -1)
    r = np.linalg.norm(p, axis=-1)
    green = np.array([0.25, 1.0, 0.45])
    col = np.zeros((size, size, 3)) + np.array([0.012, 0.04, 0.02])
    w = 2.4 / size

    def ring(rr, k, ww):
        return k * (1 - hs.smoothstep(0.0, w + ww, np.abs(r - rr)))
    col += green * ring(0.333, 0.22, 0.006)[..., None]
    col += green * ring(0.667, 0.22, 0.006)[..., None]
    col += green * ring(0.985, 0.35, 0.008)[..., None]
    col += green * (0.12 * (1 - hs.smoothstep(0.0, 0.008, np.minimum(np.abs(p[..., 0]), np.abs(p[..., 1])))))[..., None]
    sweep = 1.15
    a = np.arctan2(p[..., 0], p[..., 1])
    behind = np.mod(sweep - a, 2 * np.pi)
    col += green * (0.42 * np.exp(-behind * 2.6))[..., None]
    blips = [((0.42, 0.38), "07", 1.0), ((-0.55, 0.12), "12", 0.8), ((0.18, -0.62), "03", 0.65)]
    for (bx, by), _, st in blips:
        d = np.linalg.norm(p - np.array([bx, by]), axis=-1)
        hit = 0.55 + 0.45 * np.exp(-np.mod(sweep - math.atan2(bx, by), 2 * np.pi) * 1.5)
        col += np.array([1.0, 0.82, 0.25]) * (st * hit * (1 - hs.smoothstep(0.045, 0.085, d)))[..., None]
    col += 0.85 * (1 - hs.smoothstep(0.025, 0.045, r))[..., None]
    col *= (1 - 0.35 * r * r)[..., None]
    col[r > 1.0] = np.array([0.008, 0.012, 0.01])
    im = Image.fromarray((np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    # suit numbers, like the game's labels (amber, dark outline)
    lab = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lab)
    for (bx, by), t, _ in blips:
        cx = (bx + 0.10 + 1) / 2 * size + 30
        cy = (1 - (by + 0.08 + 1) / 2) * size

        def drw(pts, f, ww, ol=False):
            dl.line([(cx + (x - 0.0) * size, cy - y * size) for x, y in pts], fill=f, width=ww)
        for ow, colr in ((22, (0, 0, 0, 200)), (9, (255, 230, 128, 255))):
            seg_text(lambda pts, f, ww: dl.line([(cx + x * size, cy - y * size) for x, y in pts], fill=colr, width=ow),
                     t, 0.0, 0.0, 0.085, size, colr, stroke=0.1, gap=0.0, track=0.3)
    lab = lab.filter(ImageFilter.GaussianBlur(0.8))
    im = Image.alpha_composite(im.convert("RGBA"), lab).convert("RGB")
    return im


# ================================================================ sculpt ===
def remesh_sculpt_shell(ob):
    """Voxel remesh the high case and sculpt by script: screw counterbores
    front and back, a shallow seat round the keypad, mould sink near the
    bosses (very slight)."""
    hs.remesh(ob, 0.00022)
    hs.smooth_mesh(ob, 2, 0.4)
    me = ob.data
    g = hs.g_of(hs.co_of(me))
    nr = hs.g_of(hs.nrm_of(me))
    h = np.zeros(len(g))
    front = (nr[:, 2] > 0.7) & (g[:, 2] > ZF - 0.0008)
    back = (nr[:, 2] < -0.7) & (g[:, 2] < ZB + 0.0008)
    for (sx, sy) in SCREWS_F:
        d = np.hypot(g[:, 0] - sx, g[:, 1] - sy)
        h -= front * 0.0011 * (1 - hs.smoothstep(0.00215, 0.00275, d))
    for (sx, sy) in SCREWS_B[:4]:
        d = np.hypot(g[:, 0] - sx, g[:, 1] - sy)
        h -= back * 0.0011 * (1 - hs.smoothstep(0.00215, 0.00275, d))
    # a moulded recess the keypad sits in, and a raised label panel under the screen
    kd = rrect_sdf(g[:, :2], KP_C, (KP_H[0] + 0.0012, KP_H[1] + 0.0012), KP_R + 0.0012)
    h -= front * 0.00035 * (1 - hs.smoothstep(-0.0002, 0.0004, kd))
    ld = rrect_sdf(g[:, :2], np.array([0.0, -0.0285]), (0.025, 0.0042), 0.002)
    h += front * 0.00022 * (1 - hs.smoothstep(-0.0002, 0.0003, ld))
    # LED seat
    d = np.hypot(g[:, 0] - LED_C[0], g[:, 1] - LED_C[1])
    h -= front * 0.0004 * (1 - hs.smoothstep(0.0026, 0.0031, d))
    e = hs.edges_of(me)
    h = hs.laplace(h, e, len(g), 1, 0.35)
    hs.set_co(me, hs.b_of(g + nr * h[:, None]))
    log("case high", len(me.vertices), "verts")


def rrect_sdf(p, c, h, r):
    q = np.abs(p - np.asarray(c)) - (np.asarray(h) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.maximum(q[:, 0], q[:, 1]), 0) - r


def sculpt_door(ob):
    hs.remesh(ob, 0.0002)
    hs.smooth_mesh(ob, 1, 0.4)
    me = ob.data
    g = hs.g_of(hs.co_of(me))
    nr = hs.g_of(hs.nrm_of(me))
    h = np.zeros(len(g))
    face = (nr[:, 2] < -0.7) & (g[:, 2] < ZB - DOOR_T + 0.0004)
    # finger grip ridges on the latch, a shallow thumb scoop below it
    lc = np.array([DOOR_C[0], DOOR_C[1] + DOOR_H[1] - 0.0052])
    lat = (np.abs(g[:, 0] - lc[0]) < 0.0062) & (np.abs(g[:, 1] - lc[1]) < 0.0022) & (g[:, 2] < ZB - DOOR_T - 0.0009)
    h -= lat * 0.00022 * (0.5 + 0.5 * np.cos((g[:, 0] - lc[0]) / 0.0011 * 2 * np.pi)) ** 2
    e = hs.edges_of(me)
    h = hs.laplace(h, e, len(g), 1, 0.3)
    hs.set_co(me, hs.b_of(g + nr * h[:, None]))


# ======================================================= device assembly ===
def device_parts(hi):
    """{part group: Mesh} of the device (low or high)."""
    P = {}
    P["shell"] = build_shell(hi)
    P["bezel"] = build_bezel(hi)
    bump = Mesh()
    for sx in (-1, 1):
        for sy in (-1, 1):
            bump.merge(build_bumper(sx, sy, hi))
    bump.merge(build_lanyard(hi))
    for sx in (-1, 1):
        bump.merge(build_grip(sx, hi))
    P["rubber"] = bump
    P["keypad"] = build_keypad(hi)
    P["top"] = build_knob(hi).merge(build_antenna(hi))
    P["door"] = build_door(hi)
    P["led"] = build_led(hi)
    return P


# ================================================================== hand ===
def godot_pose():
    """radar.gd's raised pose (UP, ROT_UP, scale 0.85) as a 4x4 (camera
    space, Godot axes)."""
    rx, ry, rz = 0.4, 0.3, 0.06
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    R = Ry @ Rx @ Rz                # Godot's default YXZ order
    T = np.eye(4)
    T[:3, :3] = R * 0.85
    T[:3, 3] = (-0.15, -0.125, -0.32)
    return T


def forearm_dir():
    """Direction from the wrist to the elbow in the device's frame: with
    the device raised the left elbow is low by the body, in front of the
    shoulder (camera space (-0.25, -0.40, -0.17))."""
    T = godot_pose()
    wrist = T[:3, :3] @ np.array([-0.07, -0.10, -0.04]) + T[:3, 3]
    elbow = np.array([-0.25, -0.40, -0.17])
    d_cam = nz(elbow - wrist)
    return nz(np.linalg.inv(T[:3, :3]) @ d_cam)


class Clear:
    """Signed distance to the device as a solid. The low parts are open
    shells where they sit on each other, so each is closed (its rims
    filled) and their union voxel remeshed into one closed solid: the sign
    (inside or out) and the hand's solve. exact() is conservative: inside
    the solid is inside; outside, the distance is the lesser of the
    solid's and the raw low parts' own (exact at their corners, bumpers,
    screws, knob and antenna)."""

    def __init__(self, lowm):
        raw = bmesh.new()
        filled = bpy.data.meshes.new("device_filled")
        fb = bmesh.new()
        for k, m in lowm.items():
            me = bpy.data.meshes.new("p")
            me.from_pydata([tuple(B(p)) for p in m.v], [], m.f)
            raw.from_mesh(me)
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
            fb.from_mesh(me)
            bpy.data.meshes.remove(me)
        bmesh.ops.triangulate(raw, faces=raw.faces)
        self.raw = BVHTree.FromBMesh(raw)
        rv = np.array([v.co[:] for v in raw.verts])
        re = np.array([[e.verts[0].index, e.verts[1].index] for e in raw.edges])
        self.raw_pts = np.concatenate([rv, (rv[re[:, 0]] + rv[re[:, 1]]) / 2])
        raw.free()
        fb.to_mesh(filled)
        fb.free()
        so = bpy.data.objects.new("device_solid", filled)
        bpy.context.scene.collection.objects.link(so)
        hs.remesh(so, 0.0004)
        so.hide_render = True
        self.solid = so
        bpy.context.view_layer.update()
        self.t = BVHTree.FromObject(so, bpy.context.evaluated_depsgraph_get())
        # only the raw points on the outside (not the faces hidden inside
        # the solid, as under the bumpers or the battery door)
        keep = []
        for pb in self.raw_pts:
            v = Vector(pb)
            loc, n, _, d = self.t.find_nearest(v, 0.01)
            keep.append(loc is None or (v - loc).dot(n) >= 0 or d < 0.0004)
        self.raw_pts = self.raw_pts[np.array(keep)]

    def sd(self, p):
        loc, n, i, d = self.t.find_nearest(B(p), 0.2)
        if loc is None:
            return 0.2
        s = 1.0 if (Vector(B(p)) - loc).dot(n) >= 0 else -1.0
        return s * d

    def seg(self, a, b, r0, r1, k=7):
        best = 1.0
        for t in np.linspace(0.12, 1.0, k):
            p = a + (b - a) * t
            best = min(best, self.sd(p) - (r0 + (r1 - r0) * t))
        return best

    def exact(self, v, reach=0.03):
        """(signed distance, nearest point, outward direction) for a point
        in Blender's coordinates (a Vector)."""
        loc, n, _, d = self.t.find_nearest(v, reach)
        if loc is None:
            return (reach, None, None)
        if (v - loc).dot(n) < 0:
            return (-d, loc, n)
        loc2, n2, _, d2 = self.raw.find_nearest(v, reach)
        if loc2 is not None and d2 < d:
            dv = v - loc2
            return (d2, loc2, dv.normalized() if dv.length > 1e-9 else n)
        return (d, loc, n)

    def case_points(self):
        """Points on the case's surface (Blender coordinates): the solid's
        vertices, the raw parts' vertices and edge midpoints."""
        return np.concatenate([hs.co_of(self.solid.data), self.raw_pts])

    def exact_many(self, P):
        """Signed distances for points (N, 3) in Blender's coordinates:
        exact where the solid says they are near, else the solid's."""
        out = np.empty(len(P))
        for i, pb in enumerate(P):
            v = Vector(pb)
            loc, n, _, d = self.t.find_nearest(v, 0.2)
            sdv = 0.2 if loc is None else (d if (v - loc).dot(n) >= 0 else -d)
            if sdv < 0.004:
                sdv = self.exact(v)[0]
            out[i] = sdv
        return out


def rot(v, k, a):
    k = nz(k)
    return v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * (k @ v) * (1 - math.cos(a))


def wrap_chain(cl, p0, d0, kax, lens, r, lims, gap=0.00035, rtip=0.9):
    """Joint positions of a finger: each segment bends (about kax) as far
    toward the object as it can without entering it."""
    pts = [np.asarray(p0, np.float64)]
    d = nz(d0)
    ang = 0.0
    tot = sum(lens)
    acc = 0.0
    info = []
    for L, (amin, amax) in zip(lens, lims):
        r0 = r * (1 - (1 - rtip) * acc / tot)
        r1 = r * (1 - (1 - rtip) * (acc + L) / tot)
        best, bc = None, -1.0
        for a in np.arange(amax, amin - 1e-6, -math.radians(2.5)):
            dd = rot(d, kax, a)
            q = pts[-1] + dd * L
            c = cl.seg(pts[-1], q, r0, r1)
            if c >= gap:
                best = a
                bc = c
                break
            if c > bc:
                bc, best = c, a
        d = rot(d, kax, best)
        pts.append(pts[-1] + d * L)
        info.append((math.degrees(best), bc))
        acc += L
    return pts, info


# hazmat glove sizes (hazmat_suit.glove_parts): palm rings (along the palm from
# the finger bases, palmward offset, thickness half, width half), fingers
# (lateral offset, radius, length) index..little, thumb.
PAL = [(0.180, 0.0, 0.044, 0.047), (0.152, 0.0, 0.0425, 0.045), (0.122, 0.0, 0.039, 0.0415), (0.096, 0.0, 0.0335, 0.0385),
       (0.070, 0.002, 0.026, 0.0405), (0.036, 0.003, 0.0215, 0.0465), (0.004, 0.002, 0.0195, 0.0475), (-0.014, 0.001, 0.016, 0.0445)]
FING = [(0.031, 0.0112, 0.074), (0.0105, 0.0117, 0.082), (-0.0105, 0.0112, 0.077), (-0.030, 0.0100, 0.062)]
THUMB_R = 0.0115                 # at the knuckle: a little slimmer than the suit's own (0.0128), it is right by the eye
THUMB_L = (0.034, 0.027)         # the two phalanges that read as the thumb (gloved, the tip's rubber included)
THUMB_MC = 0.048                 # the metacarpal, from the wrist (CMC) to the knuckle, inside the thenar mound
THUMB_TAPER = 0.22               # tip radius = THUMB_R * (1 - taper)
THENAR = (0.0125, 0.0185, 0.0108)   # the mound's radius at the wrist, at its fullest, at its end by the knuckle

class Grip:
    """The hand's frame on the device: palm centre (at the finger bases)
    O, finger direction f, thumb side l, palm normal n (towards the case)."""

    def __init__(self, ox, oy, ang, tilt=0.0):
        self.f = nz(np.array([math.sin(ang), math.cos(ang), 0.0]))
        self.n = nz(np.array([0.0, 0.0, 1.0]) + self.f * tilt)
        self.f = nz(self.f - self.n * (self.f @ self.n))
        self.l = nz(np.cross(self.n, self.f))          # left hand: thumb side = n x f
        self.O = np.array([ox, oy, 0.0])

    def at(self, s, lat, pn, z_contact=True, half=0.02):
        """Point at s along the palm (towards the wrist positive), lateral,
        and palmward pn, with the palm's palmar side resting on the back."""
        p = self.O - self.f * s + self.l * lat
        z = ZB - DOOR_T - 0.0004 - half
        return np.array([p[0], p[1], z]) + self.n * pn + np.array([0, 0, 0])


FLIMS = [(math.radians(-10), math.radians(80)), (math.radians(-30), math.radians(95)), (math.radians(-20), math.radians(70))]
SPREAD = [math.radians(a) for a in (-4, 4, 12, 22)]


def thumb_r(t):
    """The thumb's radius at t (0 knuckle .. 1 tip)."""
    return THUMB_R * (1.0 - THUMB_TAPER * t)


def thenar_r(t):
    """The thenar mound's radius along the metacarpal (0 wrist .. 1 knuckle)."""
    r0, rm, r1 = THENAR
    return r0 + (rm - r0) * hs.sstep(0.0, 0.42, t) - (rm - r1) * hs.sstep(0.42, 1.0, t)


def thumb_base(g, base_n):
    """The thumb's root at the wrist (the CMC joint, the metacarpal's base),
    at the palm's thumb side, which cups forward round the case's left edge
    (base_n palmward, i.e. towards the front)."""
    return g.at(0.082, 0.030, base_n, half=0.021)


def thumb_front(tx, ty, alpha, lift=math.radians(8)):
    """The distal phalanx, from the tip back: the pad resting on the front
    face at (tx, ty), pointing up and in at alpha from the case's vertical,
    the joint (IP) lifting a little off the face. Returns (ip, tip)."""
    u = np.array([math.sin(alpha), math.cos(alpha), 0.0])
    z = np.array([0.0, 0.0, 1.0])
    p3 = np.array([tx, ty, ZF + thumb_r(1.0) + 0.0004])
    p2 = p3 - THUMB_L[1] * (u * math.cos(lift) - z * math.sin(lift))
    return p2, p3


def thumb_off_screen(pts):
    """How far (m, negative = over it) the thumb (knuckle, IP, tip) keeps off
    the bezel and screen where it lies over the front."""
    worst = 1.0
    tot = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a)
        for t in np.linspace(0.0, 1.0, 6):
            p = a + (b - a) * t
            if p[2] < ZF - 0.003:
                continue
            r = thumb_r((acc + L * t) / tot)
            worst = min(worst, math.hypot(p[0] - SC[0], p[1] - SC[1]) - r - (BZ_RO - 0.0005))
        acc += L
    # the round tip, beyond the last joint
    d = nz(pts[-1] - pts[-2])
    q = pts[-1] + d * thumb_r(1.0) * 0.95
    worst = min(worst, math.hypot(q[0] - SC[0], q[1] - SC[1]) - 0.002 - (BZ_RO - 0.0005))
    return worst


def bend(a, b, c):
    return math.degrees(math.acos(np.clip(nz(b - a) @ nz(c - b), -1.0, 1.0)))


def solve_thumb(cl, g, tp, coarse=False):
    """The thumb as a hand has it: the metacarpal inside the thenar mound
    from the wrist to the knuckle (MCP) by the case's left edge, then the
    two phalanges, the distal one resting on the front (thumb_front). tp =
    (tip x, tip y, alpha, the root's palmward offset, the IP's lift). The
    knuckle is the point on the circle the bones allow that keeps the
    proximal phalanx clearest of the case, bending least. Returns ([cmc,
    mcp, ip, tip], radius, [(bend degrees, clearance) at the MCP, the IP,
    the tip]) or None when the root can't reach."""
    tx, ty, alpha, base_n, lift = tp
    b0 = thumb_base(g, base_n)
    p2, p3 = thumb_front(tx, ty, alpha, lift)
    # the pad rests on what is there (the bezel's lip, a key), not in it
    for _ in range(2):
        c_ds = min(cl.seg(p2, p3, thumb_r(0.55), thumb_r(1.0), 9), cl.sd(p3 + nz(p3 - p2) * thumb_r(1.0) * 0.6) - thumb_r(1.0) * 0.8)
        if c_ds >= 0.0003:
            break
        p2, p3 = p2 + np.array([0, 0, 0.0004 - c_ds]), p3 + np.array([0, 0, 0.0004 - c_ds])
    L0, L1 = THUMB_MC, THUMB_L[0]
    dv = p2 - b0
    d = np.linalg.norm(dv)
    if d > L0 + L1 - 0.001 or d < abs(L0 - L1) + 0.004:
        return None
    ax = dv / d
    a = (L0 * L0 - L1 * L1 + d * d) / (2 * d)
    h = math.sqrt(max(L0 * L0 - a * a, 0.0))
    c = b0 + ax * a
    e1 = nz(np.cross(ax, [0.0, 0.0, 1.0]) if abs(ax[2]) < 0.95 else np.cross(ax, [1.0, 0.0, 0.0]))
    e2 = np.cross(ax, e1)
    tot = L1 + THUMB_L[1]
    rs = [thumb_r(0.0), thumb_r(L1 / tot), thumb_r(1.0)]
    best = None
    K = 24 if coarse else 48
    for k in range(K):
        w = 2 * math.pi * k / K
        p1 = c + h * (e1 * math.cos(w) + e2 * math.sin(w))
        bends = (bend(b0, p1, p2), bend(p1, p2, p3))
        if bends[0] > 58 or bends[1] > 28:
            continue
        c_px = cl.seg(p1, p2, rs[0], rs[1], 5)
        c_mc = cl.seg(b0, p1, THENAR[0] * 0.7, THENAR[2], 5)
        sc = min(c_px, 0.002) * 4000 + min(c_mc + 0.0025, 0.0) * 3000 - (bends[0] / 58) ** 2 - ((bends[1] - 18) / 10) ** 2
        if best is None or sc > best[0]:
            best = (sc, p1, bends)
    if best is None:
        return None
    _, p1, bends = best
    pts = [b0, p1, p2, p3]
    cs = [cl.seg(b0, p1, THENAR[0] * 0.7, THENAR[2]), cl.seg(p1, p2, rs[0], rs[1], 9), cl.seg(p2, p3, rs[1], rs[2], 9)]
    info = [(bends[0], cs[0]), (bends[1], cs[1]), (0.0, cs[2])]
    return (pts, THUMB_R, info)


def thumb_ok(th):
    """The phalanges clear of the case, the mound no more than lightly
    pressed against it (the bumper stays in sight), the thumb off the
    screen."""
    if th is None:
        return False
    cs = [c for _, c in th[2]]
    return cs[0] >= -0.0025 and min(cs[1:]) >= 0.00035 and thumb_off_screen(th[0][1:]) >= 0.0


def solve_fingers(cl, g, extra=0.0):
    """extra: all fingers turned further towards the little finger's side
    (the hand closing round the case's edge)."""
    fingers = []
    score = 0.0
    for i, (lat, r, ln) in enumerate(FING):
        base = g.at(-0.002 if i in (1, 2) else 0.001, lat, 0.0, half=0.0175)
        d0 = rot(g.f, g.n, -SPREAD[i] - extra * (1.0 - 0.25 * i))
        k = nz(np.cross(d0, g.n))
        pts, info = wrap_chain(cl, base, d0, k, [ln * 0.42, ln * 0.33, ln * 0.25], r, FLIMS)
        fingers.append((pts, r, info))
        score += sum(min(0.0, c) for _, c in info) * 50
    return fingers, score


def glove_mesh(g, fingers, thumb, fa, hi, only=None):
    """The glove (as hazmat_suit.build_glove) as parts: "palm" (palm and
    gauntlet rings; the gauntlet bends from the palm's line to the
    forearm's, fa), "f0".."f3" (finger tubes), "thenar" (the mound round
    the thumb's metacarpal) and "thumb" (the two phalanges, rising out of
    the mound). only: build just that part."""
    m = hs.MB()
    n = 40 if hi else 10
    want = lambda k: only is None or only == k
    if want("palm"):
        rings = []
        axis = gauntlet_axis(g, fa)
        for (s, ox, rx, rz) in PAL:
            if s <= 0.09:
                c = g.at(s, 0.0, ox, half=rx)
                un, ul = g.n, g.l
            else:
                c, t = axis(s - 0.09)
                ul = nz(g.l - t * (g.l @ t))
                un = np.cross(ul, t)
                if un @ g.n < 0:
                    un = -un
                c = c + un * ox
            rings.append([c + un * math.cos(2 * math.pi * k / n) * rx + ul * math.sin(2 * math.pi * k / n) * rz for k in range(n)])
        rings = rings[::-1]          # from the gauntlet's top to the palm's end
        if hi:
            dense = []
            for a, b in zip(rings, rings[1:]):
                for t in (0.0, 0.33, 0.66):
                    dense.append([pa + (pb - pa) * t for pa, pb in zip(a, b)])
            dense.append(rings[-1])
            rings = dense
        end = g.at(-0.020, 0.0, 0.001, half=0.016)
        hs.loft(m, rings, "glove", "glove_l", lambda p: {}, cap1=end, cap0=np.mean(rings[0], 0) if hi else None, seam_col=0)
    nf = 24 if hi else 6
    for fi, (pts, r, _) in enumerate(fingers):
        if want("f%d" % fi):
            path = joint_path(pts, (0.0035, 0.003)) if hi else list(pts)
            finger_tube(m, path, r, nf, hi, 0.1, joints=pts[1:3] if hi else None, narrow=0.05)
    b0, p1, p2, p3 = thumb[0]
    dm = nz(p1 - b0)
    if want("thenar"):
        # the mound: round the metacarpal, its fullest a little towards the
        # palm's middle and palmward, closed by round ends
        inw = nz(-g.l - dm * (-g.l @ dm))
        pal = nz(g.n - dm * (g.n @ dm))
        rings = []
        K = 14 if hi else 5
        e = b0 + (p1 - b0) * 0.86                   # it ends just short of the knuckle, in the thumb
        for i in range(K + 1):
            t = i / K
            c = b0 + (e - b0) * t + (inw * 0.004 + pal * 0.003) * math.sin(math.pi * t)
            rings.append(hs.circle(c, dm, thenar_r(t), n))
        hs.loft(m, rings, "glove", "glove_l", lambda p: {}, cap0=b0 - dm * THENAR[0] * 0.9,
                cap1=e + dm * THENAR[2] * 0.6, seam_col=0)
    if want("thumb"):
        q = b0 + (p1 - b0) * 0.55                   # from inside the mound
        pts = joint_path([q, p1, p2, p3], (0.006, 0.0038)) if hi else [q, p1, p2, p3]
        finger_tube(m, pts, THUMB_R, nf, hi, THUMB_TAPER, joints=[p1, p2] if hi else None, narrow=0.07)
    return m


def joint_path(pts, fillets):
    """A finger's axis through its joints: straight along the bones, each
    joint rounded over `fillets[k]` (m) either side, the way a gloved
    finger folds at a knuckle (not one even arc, not a sharp corner)."""
    P = [np.asarray(p, np.float64) for p in pts]
    out = [P[0]]
    for k in range(1, len(P) - 1):
        a, b, c = P[k - 1], P[k], P[k + 1]
        f = min(fillets[k - 1], 0.4 * np.linalg.norm(b - a), 0.4 * np.linalg.norm(c - b))
        q0, q2 = b + nz(a - b) * f, b + nz(c - b) * f
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            out.append(q0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + q2 * t * t)
    out.append(P[-1])
    fine = []
    for a, b in zip(out, out[1:]):
        L = np.linalg.norm(b - a)
        k = max(1, int(math.ceil(L / 0.003)))
        for t in range(k):
            fine.append(a + (b - a) * t / k)
    fine.append(out[-1])
    return fine


def finger_tube(m, pts, r, n, hi, taper=0.1, joints=None, narrow=0.0):
    """A finger: rings along its axis, tapering (by `taper` along its
    length) and a little narrower (`narrow`) just before each of `joints`,
    closed by a blunt round tip (the pad) instead of hazmat_suit.tube_along's
    cone."""
    rings = []
    k = len(pts)
    acc = np.concatenate([[0.0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])])
    sj = []
    for jp in (joints or []):
        sj.append(acc[int(np.argmin([np.linalg.norm(p - jp) for p in pts]))])
    for i, p in enumerate(pts):
        d = pts[min(i + 1, k - 1)] - pts[max(i - 1, 0)]
        rr = r * (1.0 - taper * acc[i] / acc[-1])
        for s_ in sj:
            rr *= 1.0 - narrow * math.exp(-((acc[i] - s_ + 0.003) / 0.0045) ** 2)
        rings.append(hs.circle(p, d, rr, n))
    d = nz(pts[-1] - pts[-2])
    rt = r * (1.0 - taper)
    steps = 6 if hi else 3
    for j in range(1, steps):
        t = (math.pi / 2) * j / steps
        rings.append(hs.circle(pts[-1] + d * rt * math.sin(t) * 0.85, d, rt * math.cos(t), n))
    hs.loft(m, rings, "glove", "glove_l", lambda p: {}, cap0=pts[0] if hi else None,
            cap1=pts[-1] + d * rt * 0.85, seam_col=0)


def gauntlet_axis(g, fa):
    """The forearm's axis from the wrist (s = 0 at 0.09 up the palm): it
    leaves along the palm's line and bends round to the forearm's."""
    w0 = g.at(0.09, 0.0, 0.0, half=0.032)
    d_palm = -g.f
    samples = [(0.0, w0, d_palm)]
    p = w0.copy()
    ds = 0.002
    for i in range(1, 260):
        s = i * ds
        t = hs.sstep(0.004, 0.075, s)
        d = nz(d_palm * (1 - t) + fa * t)
        p = p + d * ds
        samples.append((s, p.copy(), d))

    def at(s):
        k = min(int(max(s, 0.0) / ds), len(samples) - 1)
        return samples[k][1], samples[k][2]
    return at


def part_sdf(ob, reach=0.03, flip=False):
    """Signed distance (m, negative inside) to a closed part, for points in
    the device's frame; `reach` for points farther off. flip: the part's
    faces wind inwards."""
    dg = bpy.context.evaluated_depsgraph_get()
    t = BVHTree.FromObject(ob, dg)

    def f(P):
        out = np.full(len(P), reach)
        for i, pb in enumerate(hs.b_of(P)):
            v = Vector(pb)
            loc, nn, _, d = t.find_nearest(v, reach)
            if loc is not None:
                out[i] = d if ((v - loc).dot(nn) >= 0) != flip else -d
        return out
    return f


def smin(a, b, k):
    """Polynomial smooth minimum (a blend of radius about k)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def glove_sdf(g, fingers, thumb, fa):
    """The glove as one smooth form: the palm and the thenar mound blend
    broadly, the thumb rises out of the mound, the fingers join the palm
    with small webs (but not each other)."""
    obs, fs = [], {}
    for k in ["palm", "thenar", "thumb"] + ["f%d" % i for i in range(len(fingers))]:
        ob = hs.to_object(glove_mesh(g, fingers, thumb, fa, True, only=k), "sdf_" + k)
        hs.remesh(ob, 0.0012)        # a clean closed surface (the gauntlet's loft folds inside its bend)
        f = part_sdf(ob)
        # the loft's winding: a point well inside must read negative
        inside = {"palm": g.at(0.04, 0.0, 0.0, half=0.0215), "thenar": (thumb[0][0] + thumb[0][1]) / 2,
                  "thumb": thumb[0][2]}.get(k)
        if inside is None:
            pts = fingers[int(k[1])][0]
            inside = pts[1]
        if f(np.array([inside]))[0] > 0:
            f = part_sdf(ob, flip=True)
            log("glove part", k, "winds inwards")
        fs[k] = f
        obs.append(ob)

    def S(P):
        d = smin(fs["palm"](P), fs["thenar"](P), 0.012)
        d = smin(d, fs["thumb"](P), 0.006)
        fing = np.min([fs["f%d" % i](P) for i in range(len(fingers))], axis=0)
        return smin(d, fing, 0.0035)
    return S, obs


CONTACT_GAP = 0.0004      # the glove's least distance from the case (m)


def press_on_case(me, cl, gap=CONTACT_GAP, band=0.0012):
    """Rubber pressed onto the case: what went into it comes out onto its
    surface, and what was within `band` of it is drawn softly down onto it
    (a pad flattening where it rests), the patch's edge eased."""
    co = hs.co_of(me)
    nr = hs.nrm_of(me)
    e = hs.edges_of(me)
    sdv = cl.exact_many(co)
    near = np.where(sdv < gap + band)[0]
    disp = np.zeros_like(co)
    for i in near:
        v = Vector(co[i])
        d, loc, n = cl.exact(v)
        if loc is None:
            continue
        n = np.array(n)
        if d < gap:
            disp[i] = n * (gap - d)
        elif nr[i] @ n < -0.6:                       # only where the rubber faces the case
            x = (d - gap) / band                    # 0 .. 1
            disp[i] = -n * (d - gap) * (1.0 - x) ** 2
    disp = hs.laplace(disp, e, len(co), 2, 0.5)
    hs.set_co(me, co + disp)
    return push_out(me, cl, gap)


def push_out(me, cl, gap=CONTACT_GAP, iters=4):
    """Every vertex at least `gap` off the case (exact): those nearer are
    moved out along the case's normal. Returns how many moved."""
    moved = set()
    for _ in range(iters):
        co = hs.co_of(me)
        sdv = cl.exact_many(co)
        bad = np.where(sdv < gap)[0]
        if len(bad) == 0:
            break
        for i in bad:
            d, loc, n = cl.exact(Vector(co[i]))
            if loc is not None:
                co[i] = np.array(loc) + np.array(n) * gap * 1.02
                moved.add(int(i))
        hs.set_co(me, co)
    return len(moved)


def inside_by_rays(gt, v):
    """Whether a point is inside a closed mesh (its BVH): crossings counted
    along six rays, by majority (the nearest face's side misreads at
    edges)."""
    odd = 0
    for dv in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        D = Vector(dv)
        o, cnt = v.copy(), 0
        for _ in range(64):
            hit = gt.ray_cast(o, D, 1.0)
            if hit[0] is None:
                break
            cnt += 1
            o = hit[0] + D * 1e-6
        odd += cnt % 2
    return odd >= 4


def contact_report(ob, cl, label):
    """The worst penetration (m, positive = into the case) of a glove
    against the case: its vertices, its face centres and edge midpoints
    into the case, and the case's surface (the solid's vertices) into the
    glove. Logged; returns (worst depth, least clearance)."""
    me = ob.data
    co = hs.co_of(me)
    pts = [co]
    fc = np.zeros(len(me.polygons) * 3)
    me.polygons.foreach_get("center", fc)
    pts.append(fc.reshape(-1, 3))
    ev = hs.edges_of(me)
    pts.append((co[ev[:, 0]] + co[ev[:, 1]]) / 2)
    P = np.concatenate(pts)
    sdv = cl.exact_many(P)
    worst_in = -sdv.min()
    # the case into the glove
    dg = bpy.context.evaluated_depsgraph_get()
    gt = BVHTree.FromObject(ob, dg)
    sc = cl.case_points()
    worst_case, wc_at = -1.0, None
    for pb in sc:
        v = Vector(pb)
        loc, n, _, d = gt.find_nearest(v, 0.004)
        if loc is None:
            continue
        if (v - loc).dot(n) < 0 and d > worst_case and inside_by_rays(gt, v):
            worst_case, wc_at = d, pb
    worst = max(worst_in, worst_case if worst_case > 0 else -1.0)
    log("contact %s: glove into case %.3f mm, case into glove %s, least clearance %.3f mm" % (
        label, worst_in * 1000, "%.3f mm" % (worst_case * 1000) if worst_case > 0 else "none", sdv.min() * 1000),
        "at", np.round(hs.g_of(P[[int(np.argmin(sdv))]])[0], 4), "/", None if wc_at is None else np.round(hs.g_of(np.array([wc_at]))[0], 4))
    return worst, sdv.min()


def clear_glove(ob, cl, gap=CONTACT_GAP, passes=6):
    """The last word on contact: the glove's vertices, face centres and
    edge midpoints pushed off the case, and any of the case's surface (its
    corners, bumpers, screws) found inside the glove pushed out of it,
    until nothing is nearer than `gap`."""
    me = ob.data
    for it in range(passes):
        n_v = push_out(me, cl, gap)
        co = hs.co_of(me)
        polys = [list(p.vertices) for p in me.polygons]
        fc = np.array([co[vs].mean(0) for vs in polys])
        sdf = cl.exact_many(fc)
        moved = 0
        for fi in np.where(sdf < gap * 2)[0]:
            vs = polys[fi]
            ps = [fc[fi]] + [(co[a] + co[b]) / 2 for a, b in zip(vs, vs[1:] + vs[:1])]
            for q in ps:
                d, loc, n = cl.exact(Vector(q))
                if loc is not None and d < gap:
                    co[vs] += np.array(n) * (gap - d) * 1.05
                    moved += 1
                    break
        hs.set_co(me, co)
        bpy.context.view_layer.update()
        gt = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
        hits = 0
        for pb in cl.case_points():
            v = Vector(pb)
            loc, n, fi, d = gt.find_nearest(v, gap * 2)
            if loc is None:
                continue
            sdg = d if (v - loc).dot(n) >= 0 or not inside_by_rays(gt, v) else -d
            if sdg < gap:
                _, _, nb = cl.exact(loc)
                nb = np.array(nb) if nb is not None else np.array(n)
                for vi in me.polygons[fi].vertices:
                    co[vi] += nb * (gap - sdg) * 1.05
                hits += 1
        hs.set_co(me, co)
        log("glove contact pass", it, "vertices", n_v, "faces", moved, "case points", hits)
        if n_v == 0 and moved == 0 and hits == 0:
            break


def push_out_low(m, cl, gap=CONTACT_GAP):
    """The low glove after decimation (whose vertices can fall back into
    the case, and whose large faces a case corner can poke through)."""
    ob = to_object(m, "glove_lo_chk", smooth=False)
    clear_glove(ob, cl, gap)
    m.v = [np.array(p) for p in hs.g_of(hs.co_of(ob.data))]
    return ob


def glove_high(g, fingers, thumb, fa, cl):
    """hazmat_suit.glove_high on the posed glove, as one smooth form: the
    parts' voxel union drawn out onto their smooth blend (glove_sdf), then
    soft creases at the knuckles (deep on the inside of the bend, loose
    broken wrinkles over the back), gauntlet bunching, the rolled top lip,
    and pressed onto the case."""
    mb = glove_mesh(g, fingers, thumb, fa, True)
    ob = hs.to_object(mb, "glove_hi")
    hs.remesh(ob, 0.0011)
    hs.smooth_mesh(ob, 2, 0.5)
    S, sdf_obs = glove_sdf(g, fingers, thumb, fa)
    # Newton steps onto the blend's surface along its gradient (central
    # differences), only where the union and the blend differ
    eps = 0.0003
    e = hs.edges_of(ob.data)
    for it in range(4):
        me = ob.data
        gg = hs.g_of(hs.co_of(me))
        d = S(gg)
        act = np.abs(d) > 2e-5
        log("glove blend pass", it, "%d vertices off, max %.2f mm" % (act.sum(), np.abs(d).max() * 1000))
        if not act.any():
            break
        P = gg[act]
        grad = np.stack([(S(P + dv) - S(P - dv)) / (2 * eps) for dv in np.eye(3) * eps], 1)
        g2 = np.maximum(np.sum(grad * grad, 1), 0.25)
        step = np.zeros_like(gg)
        step[act] = -(d[act] / g2)[:, None] * grad
        ln = np.linalg.norm(step, axis=1, keepdims=True)
        step *= np.minimum(1.0, 0.004 / np.maximum(ln, 1e-12))
        step = hs.laplace(step, e, len(gg), 1, 0.5)
        hs.set_co(me, hs.b_of(gg + step))
    for o in sdf_obs:
        bpy.data.objects.remove(o)
    hs.remesh(ob, 0.0011)
    hs.smooth_mesh(ob, 3, 0.5)
    me = ob.data
    gg = hs.g_of(hs.co_of(me))
    nr = hs.g_of(hs.nrm_of(me))
    h = np.zeros(len(gg))
    # the joints: the bone's head showing as a knuckle on the back, short
    # folds across the inside where the rubber bunches, fine stretch
    # wrinkles over the knuckle, the pads fuller on the inside (the thumb
    # fully, the fingers lighter)
    chains = [(pts, r, 0.6) for pts, r, _ in fingers] + [(thumb[0], THUMB_R, 1.0)]
    for ci, (pts, r, kk) in enumerate(chains):
        for j in (1, 2):
            c = pts[j]
            d0, d1 = nz(pts[j] - pts[j - 1]), nz(pts[j + 1] - pts[j])
            d = nz(d0 + d1)
            flex = d1 - d0
            flex = flex - d * (flex @ d)
            if np.linalg.norm(flex) < 0.05:
                flex = g.n - d * (g.n @ d)
            flex = nz(flex)
            side = np.cross(d, flex)
            rel = gg - c
            along = rel @ d
            radial = rel - np.outer(along, d)
            rad = np.linalg.norm(radial, axis=1) + 1e-9
            near = (rad < r * 1.8) & (np.abs(along) < 0.014)
            phi = np.arctan2(radial @ side, radial @ flex)
            cosang = np.cos(phi)
            w_in = np.clip(cosang, 0, 1) ** 2
            w_back = np.clip(-cosang, 0, 1)
            sd = 7.0 * ci + 3.1 * j
            wob = 0.0006 * np.sin(2 * phi + sd) + 0.0003 * np.sin(5 * phi + 1.7 * sd)
            h += kk * 0.0011 * w_back ** 1.5 * np.exp(-((along + 0.0008) / 0.0034) ** 2) * near
            short = np.clip(0.35 + 0.9 * np.sin(2.5 * phi + 1.3 * sd), 0, 1)
            for o, a in ((-0.0026, 0.7), (-0.0004, 1.0), (0.0019, 0.8)):
                h -= kk * 0.0006 * a * w_in * short * np.exp(-((along - o - wob) / 0.0007) ** 2) * near
            brk = np.clip(0.55 + 0.6 * np.sin(3 * phi + 2.3 * sd), 0, 1)
            for o, a in ((-0.0022, 0.6), (0.0, 1.0), (0.0022, 0.6)):
                h -= kk * 0.00018 * a * w_back * brk * np.exp(-((along - o - wob * 1.4) / 0.0006) ** 2) * near
            # the pad of the bone beyond this joint
            a_, b_ = pts[j], pts[j + 1]
            ds = nz(b_ - a_)
            L = np.linalg.norm(b_ - a_)
            rel = gg - (a_ + b_) / 2
            al2 = rel @ ds
            rad2 = np.linalg.norm(rel - np.outer(al2, ds), axis=1)
            fl2 = nz(flex - ds * (flex @ ds))
            w2 = np.clip((rel @ fl2) / (rad2 + 1e-9), 0, 1) ** 2
            h += kk * 0.0006 * w2 * np.exp(-(al2 / (0.32 * L)) ** 2) * (rad2 < r * 1.6)
    axis = gauntlet_axis(g, fa)
    s_of, a_of = gauntlet_coords(gg, g, axis)
    gaunt = s_of > -0.02
    # the gauntlet bunching, under the sleeve (below it the wrist runs smooth into the palm)
    h += hs.comp_folds(s_of, a_of, 0.034, 0.02, 0.012, 0.0012, np.pi, 82, wrap=0.7, diamond=0.4) * gaunt
    h += 0.0012 * np.exp(-((s_of - 0.081) / 0.002) ** 2)
    h += 0.0004 * hs.snoise(gg, 91, 0.02, 2)
    e = hs.edges_of(me)
    h = hs.laplace(h, e, len(gg), 1, 0.5)
    hs.set_co(me, hs.b_of(gg + nr * h[:, None]))
    hs.remesh(ob, 0.0009)
    hs.smooth_mesh(ob, 1, 0.4)
    press_on_case(ob.data, cl)          # pads drawn flat onto it, what went in out
    hs.remesh(ob, 0.0009)               # no folds left at the patches' edges
    hs.smooth_mesh(ob, 1, 0.3)
    clear_glove(ob, cl)                 # last: nothing nearer the case than the gap
    me = ob.data
    contact_report(ob, cl, "high")
    log("glove high", len(me.vertices))
    return ob


def gauntlet_coords(gg, g, axis):
    """Distance along the forearm axis from the wrist (s) and angle round
    it (a: 0 at the back of the hand, pi at the palm side)."""
    ss = np.arange(-0.05, 0.42, 0.002)
    cs, ts = [], []
    for s in ss:
        if s < 0:
            c0, t0 = axis(0.0)
            cs.append(c0 + t0 * s)
            ts.append(t0)
        else:
            c, t = axis(s)
            cs.append(c)
            ts.append(t)
    cs, ts = np.array(cs), np.array(ts)
    # nearest axis sample per vertex (coarse, chunked)
    best = np.zeros(len(gg), np.int64)
    bd = np.full(len(gg), 1e9)
    for k in range(len(ss)):
        d = np.sum((gg - cs[k]) ** 2, 1)
        m = d < bd
        bd[m] = d[m]
        best[m] = k
    c, t = cs[best], ts[best]
    rel = gg - c
    s_of = ss[best] + np.sum(rel * t, 1)
    back = -g.n
    u = back[None, :] - t * (t @ back)[:, None]
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(t, u)
    a_of = np.arctan2(np.sum(rel * v, 1), np.sum(rel * u, 1))
    return s_of, a_of


def glove_low(hi_ob, target, keep=None):
    """Decimated to `target` triangles; keep(points) -> mask: the vertices
    worth triangles (what the sleeve hides is cut first)."""
    lo = hs.mesh_copy(hi_ob, "glove_lo")
    if keep is not None:
        bm = bmesh.new()
        bm.from_mesh(lo.data)
        bm.verts.ensure_lookup_table()
        k = keep(hs.g_of(np.array([v.co[:] for v in bm.verts])))
        bmesh.ops.delete(bm, geom=[v for v, kk in zip(bm.verts, k) if not kk], context="VERTS")
        bm.to_mesh(lo.data)
        bm.free()
    mdf = lo.modifiers.new("dec", "DECIMATE")
    mdf.ratio = target / max(1, sum(len(p.vertices) - 2 for p in lo.data.polygons))
    mdf.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(lo.evaluated_get(dg))
    m = Mesh()
    for p in hs.g_of(hs.co_of(me)):
        m.add(p)
    seen = set()
    for poly in me.polygons:
        k = tuple(sorted(poly.vertices))
        if poly.area < 1e-10 or k in seen:
            continue
        seen.add(k)
        m.face(list(poly.vertices), "glove")
    bpy.data.objects.remove(lo)
    return m


# sleeve radius (across, front-back) along the forearm from the wrist, from
# hazmat_suit.ARM (gathered under the tape over the gauntlet, the forearm,
# towards the elbow)
SLEEVE = [(0.024, 0.0475, 0.0495), (0.030, 0.049, 0.051), (0.043, 0.050, 0.052), (0.063, 0.058, 0.060), (0.093, 0.064, 0.066),
          (0.133, 0.067, 0.070), (0.183, 0.070, 0.073), (0.228, 0.073, 0.076), (0.30, 0.075, 0.078), (0.40, 0.076, 0.079)]
TAPE = [(0.020, -0.0105), (0.0225, -0.0035), (0.025, 0.0028), (0.050, 0.0030), (0.0535, 0.0008), (0.056, -0.004)]


def sleeve_r(s, k=1):
    xs = [r[0] for r in SLEEVE]
    return float(np.interp(s, xs, [r[k] for r in SLEEVE]))


def gaunt_r(s):
    """The gauntlet's radii at s (from PAL beyond the wrist)."""
    ss = [p[0] - 0.09 for p in PAL[::-1]]
    return float(np.interp(s, ss, [p[2] for p in PAL[::-1]])), float(np.interp(s, ss, [p[3] for p in PAL[::-1]]))


def sleeve_mesh(g, fa, hi):
    m = Mesh()
    axis = gauntlet_axis(g, fa)
    n = 160 if hi else 20
    ss = list(np.linspace(0.024, 0.40, 380)) if hi else [0.024, 0.032, 0.044, 0.06, 0.08, 0.10, 0.125, 0.155, 0.19, 0.24, 0.31, 0.40]
    rings = []
    for s in ss:
        c, t = axis(s)
        ul = nz(g.l - t * (g.l @ t))
        un = np.cross(ul, t)
        if un @ g.n < 0:
            un = -un
        ru, rv = sleeve_r(s, 1), sleeve_r(s, 2)
        rings.append([c + un * math.cos(2 * math.pi * k / n) * ru + ul * math.sin(2 * math.pi * k / n) * rv for k in range(n)])
    m.loft(rings, "sleeve", True, (n // 2,))
    m.orient("sleeve", ("fn", lambda fc: fc - axis(0.15)[0]))
    return m, ss


def sleeve_high(g, fa):
    m, ss = sleeve_mesh(g, fa, True)
    ob = to_object(m, "sleeve_hi")
    hs.fix_normals(ob)
    me = ob.data
    gg = hs.g_of(hs.co_of(me))
    nr = hs.g_of(hs.nrm_of(me))
    axis = gauntlet_axis(g, fa)
    s_of, a_of = gauntlet_coords(gg, g, axis)
    # bunching above the cuff, folds where the wrist bends, long drape folds
    h = hs.comp_folds(s_of, a_of, 0.080, 0.04, 0.026, 0.0045, np.pi, 31, wrap=0.55, diamond=0.45)
    h += hs.comp_folds(s_of, a_of, 0.17, 0.05, 0.034, 0.0032, np.pi * 0.8, 33, wrap=0.35, diamond=0.5)
    h += hs.drape(a_of, -s_of, 4, 0.0022, 35, -0.40, -0.06, fade=0.06, twist=0.5)
    h += 0.00012 * hs.snoise(gg, 37, 0.05, 2)
    # gathered under the tape: small radial pleats
    gat = (1 - hs.smoothstep(0.050, 0.064, s_of)) * hs.smoothstep(0.018, 0.026, s_of)
    h += gat * 0.0012 * np.sin(a_of * 9 + 0.6 * np.sin(a_of * 3))
    e = hs.edges_of(me)
    h = hs.laplace(h, e, len(gg), 4, 0.5)
    hs.set_co(me, hs.b_of(gg + nr * h[:, None]))
    return ob


def tape_mesh(g, fa, hi):
    m = Mesh()
    axis = gauntlet_axis(g, fa)
    n = 96 if hi else 16
    rows = TAPE if hi else [TAPE[0], TAPE[2], TAPE[4], TAPE[5]]
    rings = []
    for s, out in rows:
        c, t = axis(s)
        ul = nz(g.l - t * (g.l @ t))
        un = np.cross(ul, t)
        if un @ g.n < 0:
            un = -un
        ru, rv = sleeve_r(s, 1), sleeve_r(s, 2)
        if out < -0.005:          # the bottom edge tucked down onto the gauntlet
            gr = gaunt_r(s)
            ru, rv, out = gr[0] + 0.004, gr[1] + 0.004, 0.0
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            w = 1.0 + (0.012 * math.sin(a * 5 + 1.3) + 0.008 * math.sin(a * 11) if hi else 0.0)
            ring.append(c + (un * math.cos(a) * (ru + out * w) + ul * math.sin(a) * (rv + out * w)))
        rings.append(ring)
    m.loft(rings, "tape", True, (n // 2,))
    m.orient("tape", ("fn", lambda fc: fc - axis(0.04)[0]))
    return m


# =============================================================== preview ===
def look(cam, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def clay_preview(obs, path, views, res=(700, 700), samples=24, lens=85):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.52, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.world = w
    if "key" not in bpy.data.objects:
        l = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
        l.data.energy = 3.0
        l.rotation_euler = (math.radians(40), math.radians(15), math.radians(-30))
        sc.collection.objects.link(l)
    mat = bpy.data.materials.get("clay") or bpy.data.materials.new("clay")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o not in obs
            if o in obs:
                o.data.materials.clear()
                o.data.materials.append(mat)
    cam = bpy.data.objects.get("pcam") or bpy.data.objects.new("pcam", bpy.data.cameras.new("pcam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_start = 0.01
    ims = []
    for nm, loc, tgt in views:
        look(cam, B(loc), B(tgt))
        sc.render.filepath = path + "_" + nm + ".png"
        bpy.ops.render.render(write_still=True)
        ims.append(Image.open(sc.render.filepath).convert("RGB"))
        os.remove(sc.render.filepath)
    sheet = Image.new("RGB", (res[0] * len(ims), res[1]))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * res[0], 0))
    sheet.save(path + ".png")
    log("preview", path + ".png")


# ============================================================ IDs (bake) ===
PART_MAT = {"front": "case", "back": "case", "side": "case", "side_b": "case", "side_r": "case", "side_t": "case",
            "side_l": "case", "bezel": "bezel", "bumper": "rubber", "lanyard": "rubber", "grip": "rubber",
            "keypad": "rubber", "key0": "rubber", "key1": "rubber", "key2": "rubber", "knob": "knob",
            "knob_collar": "collar", "antenna": "rubber", "ant_collar": "collar", "door": "door", "latch": "knob",
            "led_ring": "bezel", "led": "led", "screw": "screw", "glove": "glove", "sleeve": "suit", "tape": "tape"}


def dev_dirt(p):
    """Where grime collects on the device: the lower end and the sides
    the hand holds most."""
    return float(np.clip(0.25 + 0.75 * math.exp(-(p[1] + HY) / 0.035) + 0.25 * max(0.0, -p[0] / HX), 0, 1))


def set_idc_parts(ob, m, aux_fn=None, dirt_fn=dev_dirt):
    vid = np.zeros(len(m.v))
    for f, part in zip(m.f, m.fp):
        for i in f:
            vid[i] = ID[PART_MAT[part]]
    cols = np.zeros((len(m.v), 3))
    cols[:, 0] = vid
    for i, p in enumerate(m.v):
        cols[i, 2] = dirt_fn(p)
        if aux_fn is not None:
            cols[i, 1] = aux_fn(p, vid[i])
    hs.write_idc(ob.data, cols)


def set_idc_fn(ob, fn):
    g = hs.g_of(hs.co_of(ob.data))
    hs.write_idc(ob.data, np.array([fn(p) for p in g]))


def knob_paint(p, idn):
    """The knob's white pointer line over its top and down its front."""
    if idn != ID["knob"]:
        return 0.0
    on_line = abs(p[0] - KNOB_X) < 0.00055 and p[2] > ZM + 0.0008
    return 1.0 if on_line and (p[1] > HY + 0.0094 or p[2] > ZM + 0.0061) else 0.0


def device_highs():
    """All high objects of the device, with their bake colour (idc)."""
    hp = device_parts(True)
    obs = []
    for k, m in hp.items():
        ob = to_object(m, "hi_" + k)
        if k == "shell":
            remesh_sculpt_shell(ob)
            set_idc_fn(ob, lambda p: (ID["case"], 0.0, dev_dirt(p)))
        elif k == "door":
            sculpt_door(ob)
            lc = np.array([DOOR_C[0], DOOR_C[1] + DOOR_H[1] - 0.0052])
            set_idc_fn(ob, lambda p: (ID["knob"] if (abs(p[0] - lc[0]) < 0.0078 and abs(p[1] - lc[1]) < 0.0034
                                                     and p[2] < ZB - DOOR_T - 0.0001) else ID["door"], 0.0, dev_dirt(p)))
        else:
            set_idc_parts(ob, m, knob_paint)
        obs.append(ob)
    screws = Mesh()
    for (sx, sy) in SCREWS_F:
        screws.merge(screw_head((sx, sy), ZF - 0.0011, (0, 0, 1)))
    for (sx, sy) in SCREWS_B[:4]:
        screws.merge(screw_head((sx, sy), ZB + 0.0011, (0, 0, -1)))
    for (sx, sy) in SCREWS_B[4:]:
        screws.merge(screw_head((sx, sy), ZB - DOOR_T + 0.0002, (0, 0, -1)))     # captive, standing on the door
    so = to_object(screws, "hi_screws")
    set_idc_parts(so, screws)
    obs.append(so)
    return obs


# =================================================================== UVs ===
def unwrap(ob, m, smart, weights, skip=(), smart_angle=52):
    """Seams at part boundaries and the builders' seam columns; angle based
    unwrap, smart projection for the small parts; islands scaled by
    weight (texel density) and packed. Faces of parts in skip are left
    alone (their own UVs)."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    bm.faces.ensure_lookup_table()
    fp = m.fp
    for e in bm.edges:
        a, b = e.verts[0].index, e.verts[1].index
        fs = e.link_faces
        e.seam = (a, b) in m.seams or (b, a) in m.seams or (len(fs) == 2 and fp[fs[0].index] != fp[fs[1].index])
    body = [f for f in bm.faces if fp[f.index] not in skip]
    for f in bm.faces:
        f.select = fp[f.index] in smart
    bmesh.update_edit_mesh(me)
    if any(fp[f.index] in smart for f in bm.faces):
        bpy.ops.uv.smart_project(angle_limit=math.radians(smart_angle), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    for f in bm.faces:
        f.select = fp[f.index] not in smart and fp[f.index] not in skip
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    for f in bm.faces:
        f.select = fp[f.index] not in skip
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.average_islands_scale()
    uvl = bm.loops.layers.uv.active
    groups = {}
    for f in body:
        k = weights.get(fp[f.index], 1.0)
        if k != 1.0:
            groups.setdefault(k, []).append(f)
    for k, fs in groups.items():
        for isl in hs.uv_islands(fs, uvl):
            cen = sum((l[uvl].uv for f in isl for l in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in isl)
            for f in isl:
                for l in f.loops:
                    l[uvl].uv = cen + (l[uvl].uv - cen) * k
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.005, shape_method="CONCAVE", scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def screen_uvs(ob, m):
    """The screen disc: UV 0..1 over the radar shader's square,
    UV*2-1 of length 1 at SCREEN_R (glTF's v runs down, Blender's up)."""
    me = ob.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        if m.fp[poly.index] != "screen":
            continue
        for li in poly.loop_indices:
            p = m.v[me.loops[li].vertex_index]
            uv[li].uv = (0.5 + (p[0] - SC[0]) / (2 * SR), 0.5 + (p[1] - SC[1]) / (2 * SR))


# ================================================================== bake ===
def art_material(name, fimg, bimg):
    """Emission: the front artwork projected on surfaces facing +z, the
    back artwork on those facing -z (object coords, Blender axes)."""
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sn = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sn.inputs[0])

    def math_(op, a, b=None, v=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    v = math_("MULTIPLY", math_("ADD", sep.outputs["Z"], ART_Y), 1 / (2 * ART_Y))
    uf = math_("MULTIPLY", math_("ADD", sep.outputs["X"], ART_X), 1 / (2 * ART_X))
    ub = math_("MULTIPLY", math_("SUBTRACT", ART_X, sep.outputs["X"]), 1 / (2 * ART_X))
    res = []
    for img, u, sgn in ((fimg, uf, -1.0), (bimg, ub, 1.0)):
        cv = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(u, cv.inputs[0])
        nt.links.new(v, cv.inputs[1])
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        tx.extension = "CLIP"
        tx.interpolation = "Cubic"
        nt.links.new(cv.outputs[0], tx.inputs[0])
        msk = math_("GREATER_THAN", math_("MULTIPLY", sn.outputs["Y"], sgn), 0.55)
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "SCALE"
        nt.links.new(tx.outputs["Color"], vm.inputs[0])
        nt.links.new(msk, vm.inputs["Scale"])
        res.append(vm.outputs[0])
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(res[0], add.inputs[0])
    nt.links.new(res[1], add.inputs[1])
    nt.links.new(add.outputs[0], em.inputs["Color"])
    return mt


def curv_attr(ob, iters=5, scale=800.0):
    """Mean curvature (1/m, convex positive) per vertex, smoothed, stored as
    colour "cv" = 0.5 + k / scale: unlike pointiness it does not depend on
    the mesh's density or voxel noise."""
    me = ob.data
    co = hs.co_of(me)
    nr = hs.nrm_of(me)
    e = hs.edges_of(me)
    n = len(co)
    acc = np.zeros_like(co)
    deg = np.zeros(n)
    np.add.at(acc, e[:, 0], co[e[:, 1]])
    np.add.at(acc, e[:, 1], co[e[:, 0]])
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    deg = np.maximum(deg, 1)
    lap = acc / deg[:, None] - co
    el = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
    sl = np.zeros(n)
    np.add.at(sl, e[:, 0], el)
    np.add.at(sl, e[:, 1], el)
    ml = np.maximum(sl / deg, 1e-6)
    k = -4.0 * np.sum(lap * nr, 1) / ml ** 2
    k = hs.laplace(np.clip(k, -4000, 4000), e, n, iters, 0.5)
    if "cv" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["cv"])
    ca = me.color_attributes.new("cv", "FLOAT_COLOR", "POINT")
    c4 = np.ones((n, 4))
    c4[:, :3] = np.clip(0.5 + k / scale, 0, 1)[:, None]
    ca.data.foreach_set("color", c4.ravel())


def cv_material():
    mt = bpy.data.materials.new("bake_cv")
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "cv"
    nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs[0])
    return mt


def labels_of(ob, groups, size):
    me = ob.data
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    for gi, (gname, g) in enumerate(groups.items()):
        for fi in g["faces"]:
            p = me.polygons[fi]
            d.polygon([(uv[li][0] * size, (1 - uv[li][1]) * size) for li in p.loop_indices], fill=gi + 1)
    lab = np.asarray(im).astype(np.int32)
    return hs.grow_labels(lab, 10)


def bake(final, groups, size, ao_dist, art=None):
    """groups: {name: {"faces", "highs", "ext", "ray"}}. Returns per-pass
    arrays (size, size, 4) and the texel labels."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    world = bpy.data.worlds.new("bakew")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.light_settings.distance = ao_dist
    sc.world = world
    sc.render.bake.margin = 8
    sc.render.bake.margin_type = "EXTEND"
    highs = sorted({h for g in groups.values() for h in g["highs"]}, key=lambda o: o.name)
    shade = bpy.data.materials.new("bake_shade")
    shade.use_nodes = True
    emit = hs.emit_material("bake_emit")
    artm = art_material("bake_art", *art) if art else None
    cvm = cv_material()
    for h in highs:
        curv_attr(h)
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o not in highs
    for h in highs:
        h.data.materials.clear()
        h.data.materials.append(shade)
    passes = ["normal", "ao", "idc", "curv"] + (["art"] if art else [])
    out = {k: np.zeros((size, size, 4)) for k in passes}
    labels = labels_of(final, groups, size)
    on = hs.nrm_of(final.data)
    if "on" not in final.data.attributes:
        a = final.data.attributes.new("on", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", on.ravel())
    for gi, (gname, g) in enumerate(groups.items()):
        lo = hs.per_group_low(final, g["faces"], "bake_" + gname, on)
        img = bpy.data.images.new("bk_" + gname, size, size, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        mat = bpy.data.materials.new("bkm_" + gname)
        mat.use_nodes = True
        tn = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tn.image = img
        mat.node_tree.nodes.active = tn
        lo.data.materials.clear()
        lo.data.materials.append(mat)
        for ps in passes:
            for h in highs:
                if ps == "idc":
                    h.data.materials[0] = emit
                    hs.set_emit_pass(emit, ps)
                elif ps == "curv":
                    h.data.materials[0] = cvm
                elif ps == "art":
                    h.data.materials[0] = artm
                else:
                    h.data.materials[0] = shade
            bpy.ops.object.select_all(action="DESELECT")
            for h in g["highs"]:
                h.select_set(True)
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo
            sc.cycles.samples = 64 if ps == "ao" else (1 if ps == "idc" else 4)
            sc.cycles.filter_width = 0.01 if ps == "idc" else 1.5        # IDs must not blend
            kw = dict(use_selected_to_active=True, cage_extrusion=g["ext"], max_ray_distance=g["ray"],
                      margin=8, use_clear=True, target="IMAGE_TEXTURES")
            t0 = time.time()
            if ps == "normal":
                bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", **kw)
            elif ps == "ao":
                bpy.ops.object.bake(type="AO", **kw)
            else:
                bpy.ops.object.bake(type="EMIT", **kw)
            px = np.zeros(size * size * 4, np.float32)
            img.pixels.foreach_get(px)
            px = px.reshape(size, size, 4)[::-1]
            msk = labels == gi + 1
            out[ps][msk] = px[msk]
            log("  baked", gname, ps, "%.1fs" % (time.time() - t0))
        bpy.data.objects.remove(lo)
    return out, labels


# ============================================================ materials ===
def acg(mid, kind, mode="RGB"):
    return hs.acg(mid, kind, mode)


def norm_curv(curv_raw, keys, size, k0=80.0, span=260.0):
    """-1 (concave) .. 1 (convex) from the baked curvature (1/m): radii
    under about 1 / (k0 + span) count fully."""
    k = (curv_raw - 0.5) * 800.0
    c = np.sign(k) * np.clip((np.abs(k) - k0) / span, 0, 1)
    return hs.blur(c * 0.5 + 0.5, 0.7) * 2 - 1


def finish(alb, rough, metal, ao, nrm, det, dk, used, size):
    bn = nrm * 2 - 1
    dn = det * 2 - 1
    out_n = np.dstack([bn[:, :, 0] + dn[:, :, 0] * dk, bn[:, :, 1] + dn[:, :, 1] * dk, bn[:, :, 2]])
    out_n /= np.linalg.norm(out_n, axis=2, keepdims=True) + 1e-9
    out_n = out_n * 0.5 + 0.5
    alb_s = hs.grow_px(hs.srgb(alb), used, 14)
    out_n = hs.grow_px(out_n, used, 14)
    orm = np.dstack([0.5 + 0.5 * ao, np.clip(rough, 0.04, 1.0), np.clip(metal, 0, 1)])
    orm = hs.grow_px(orm, used, 14)
    return alb_s, out_n, orm


def compose_device(bk, labels, m_per_uv, size=ATLAS):
    used = labels > 0
    nrm = bk["normal"][:, :, :3]
    ao = np.clip(bk["ao"][:, :, 0], 0, 1)
    ao = 0.6 * ao + 0.4 * hs.blur(ao, 2)
    idm = np.rint(np.clip(bk["idc"][:, :, 0], 0, 1) * 16).astype(np.int32)
    aux = bk["idc"][:, :, 1]
    dirt = np.clip(bk["idc"][:, :, 2], 0, 1)
    curv = norm_curv(bk["curv"][:, :, 0], idm * used, size)
    cav = np.clip(-curv, 0, 1)
    edge = np.clip(curv, 0, 1)
    art = np.clip(bk["art"][:, :, :3], 0, 1)
    tpu = lambda metres: m_per_uv / metres
    pc = hs.tile_to(acg("Plastic018B", "Color"), tpu(0.16), size)
    pr = hs.tile_to(acg("Plastic018B", "Roughness", "L"), tpu(0.16), size)[:, :, 0]
    pn = hs.tile_to(acg("Plastic018B", "NormalGL"), tpu(0.16), size)
    rc = hs.tile_to(acg("Plastic012A", "Color"), tpu(0.12), size)
    rr = hs.tile_to(acg("Plastic012A", "Roughness", "L"), tpu(0.12), size)[:, :, 0]
    rn = hs.tile_to(acg("Plastic012A", "NormalGL"), tpu(0.12), size)
    lum = lambda c: c[:, :, 0] * 0.3 + c[:, :, 1] * 0.59 + c[:, :, 2] * 0.11
    pl = lum(pc)
    scr = np.clip((pl - hs.blur(pl, 6)) * 9, 0, 1)                   # the scan's scratches and scuffs
    blot = hs.blur(pl, 10) - pl.mean()
    rl = lum(rc)
    n1 = hs.vnoise(size, 7, 21)
    n2 = hs.vnoise(size, 30, 22)
    n3 = hs.vnoise(size, 90, 23, 2)
    alb = np.zeros((size, size, 3))
    rough = np.full((size, size), 0.5)
    metal = np.zeros((size, size))
    det = np.zeros((size, size, 3))
    det[:, :, :2] = 0.5
    det[:, :, 2] = 1.0
    dk = np.zeros((size, size))

    def put(msk, col, r, mt, dn, k):
        alb[msk] = col[msk] if np.ndim(col) == 3 else col
        rough[msk] = r[msk] if np.ndim(r) == 2 else r
        metal[msk] = mt
        det[msk] = dn[msk]
        dk[msk] = k
    full = lambda c: np.dstack([np.full((size, size), v) for v in c])
    # painted case: dark olive over black plastic, the scan's mottling
    olive = hs.lin(np.array([0.245, 0.262, 0.190]))
    var = 1.0 + blot * 1.6 + (n1 - 0.5) * 0.12
    case = np.dstack([olive[i] * var for i in range(3)])
    for key in ("case", "door"):
        msk = idm == ID[key]
        put(msk, case, np.clip(0.58 + (pr - pr.mean()) * 0.8, 0.35, 0.85), 0.0, pn, 0.45)
    # black plastic: bezel, knob, latch, LED ring
    blk = full(hs.lin(np.array([0.085, 0.088, 0.09]))) * (0.9 + 0.25 * (pl - pl.mean()))[:, :, None] * 1.0
    for key in ("bezel", "knob"):
        put(idm == ID[key], blk, np.clip(0.42 + (pr - pr.mean()) * 0.6, 0.25, 0.7), 0.0, pn, 0.25)
    # rubber
    rub = full((0.030, 0.031, 0.032)) * (0.8 + 0.6 * (rl - rl.mean()) * 4 + 0.2)[:, :, None]
    put(idm == ID["rubber"], rub, np.clip(0.72 + (rr - rr.mean()) * 0.6, 0.5, 0.92), 0.0, rn, 0.7)
    # metals: blackened collars and screws
    put(idm == ID["collar"], full(hs.lin(np.array([0.16, 0.16, 0.165]))), 0.38, 1.0, pn, 0.15)
    put(idm == ID["screw"], full(hs.lin(np.array([0.20, 0.20, 0.21]))), 0.42, 1.0, pn, 0.1)
    put(idm == ID["led"], full((0.04, 0.55, 0.12)), 0.12, 0.0, pn, 0.0)
    # ---- wear: paint worn through on the case's edges, scratches
    pm = (idm == ID["case"]) | (idm == ID["door"])
    wear = np.clip((edge * 2.4 + (n2 - 0.5) * 1.2 + (n3 - 0.5) * 0.6 - 0.62) * 2.6, 0, 1) * pm
    under = full(hs.lin(np.array([0.06, 0.06, 0.06])))
    alb = alb * (1 - wear[:, :, None]) + under * wear[:, :, None]
    rough = rough * (1 - wear) + 0.34 * wear
    rim = np.clip(wear * (1 - wear) * 4, 0, 1) * 0.25
    alb *= (1 + rim)[:, :, None]
    alb = alb * (1 - 0.45 * scr[:, :, None] * pm[:, :, None]) + hs.lin(np.array([0.36, 0.37, 0.33])) * (0.45 * scr * pm)[:, :, None]
    rough += 0.12 * scr * pm
    # rubber scuffed pale on the bumpers' corners; black plastic edges polished
    rm = idm == ID["rubber"]
    sc_ = np.clip((edge * 1.4 + (n2 - 0.5) * 0.8 + scr * 0.6 - 0.45) * 2.2, 0, 1) * rm
    alb = alb * (1 - 0.6 * sc_[:, :, None]) + hs.lin(np.array([0.30, 0.29, 0.27])) * (0.6 * sc_)[:, :, None]
    rough += 0.12 * sc_
    bm_ = (idm == ID["bezel"]) | (idm == ID["knob"])
    alb *= (1 + 0.9 * edge * bm_)[:, :, None]
    rough -= 0.1 * edge * bm_
    mm = (idm == ID["screw"]) | (idm == ID["collar"])
    bright = np.clip(edge * 1.8 - 0.2, 0, 1) * mm
    alb = alb * (1 - bright[:, :, None]) + hs.lin(np.array([0.55, 0.55, 0.56])) * bright[:, :, None]
    rough -= 0.12 * bright
    # ---- stencil paint (artwork and the knob's line), chipped
    paint = np.maximum(art[:, :, 0], aux * (idm == ID["knob"]))
    amber = art[:, :, 1]
    chip = np.clip((n3 - 0.70) * 5 + np.clip(edge - 0.5, 0, 1) * 2.0 + scr * 0.45, 0, 1)
    paint *= (1 - chip) * (idm != ID["led"])
    amber *= (1 - chip) * (idm != ID["led"])
    alb = alb * (1 - paint[:, :, None]) + hs.lin(np.array([0.80, 0.78, 0.68])) * paint[:, :, None]
    alb = alb * (1 - amber[:, :, None]) + hs.lin(np.array([0.86, 0.56, 0.10])) * amber[:, :, None]
    rough = rough * (1 - np.maximum(paint, amber)) + 0.6 * np.maximum(paint, amber)
    # ---- occlusion, cavity grime and dust
    alb *= (0.32 + 0.68 * ao)[:, :, None]
    alb *= (1 - 0.25 * cav)[:, :, None]
    g_amt = np.clip((cav * 1.3 + (1 - ao) * 1.4) * (0.35 + 0.65 * dirt) * (0.5 + 0.7 * n1) - 0.12, 0, 0.75)
    g_amt *= (idm != ID["led"])
    grime = hs.lin(np.array([0.30, 0.27, 0.21]))
    alb = alb * (1 - g_amt[:, :, None] * 0.7) + grime * (g_amt * 0.7)[:, :, None] * (0.5 + 0.5 * ao[:, :, None])
    rough += 0.25 * g_amt
    metal *= (1 - g_amt)
    return finish(alb, rough, metal, ao, nrm, det, dk, used, size)


def compose_hand(bk, labels, m_per_uv, size=ATLAS):
    """As hazmat_suit.compose_maps for the suit's PVC, gloves and tape."""
    used = labels > 0
    nrm = bk["normal"][:, :, :3]
    ao = np.clip(bk["ao"][:, :, 0], 0, 1)
    ao = 0.65 * ao + 0.35 * hs.blur(ao, 2)
    idm = np.rint(np.clip(bk["idc"][:, :, 0], 0, 1) * 16).astype(np.int32)
    dirt = np.clip(bk["idc"][:, :, 2], 0, 1)
    curv = norm_curv(bk["curv"][:, :, 0], labels, size)
    cav = np.clip(-curv, 0, 1)
    edge = np.clip(curv, 0, 1)
    tpu = lambda metres: m_per_uv / metres
    pv_c = hs.tile_to(acg("Plastic016A", "Color"), tpu(0.6), size)
    pv_r = hs.tile_to(acg("Plastic016A", "Roughness", "L"), tpu(0.6), size)[:, :, 0]
    pv_n = hs.tile_to(acg("Plastic016A", "NormalGL"), tpu(0.6), size)
    rb_c = hs.tile_to(acg("Plastic012A", "Color"), tpu(0.25), size)
    rb_r = hs.tile_to(acg("Plastic012A", "Roughness", "L"), tpu(0.25), size)[:, :, 0]
    rb_n = hs.tile_to(acg("Plastic012A", "NormalGL"), tpu(0.25), size)
    fb_c = hs.tile_to(acg("Fabric030", "Color"), tpu(0.10), size)
    fb_r = hs.tile_to(acg("Fabric030", "Roughness", "L"), tpu(0.10), size)[:, :, 0]
    fb_n = hs.tile_to(acg("Fabric030", "NormalGL"), tpu(0.10), size)
    lum = lambda c: c[:, :, 0] * 0.3 + c[:, :, 1] * 0.59 + c[:, :, 2] * 0.11
    alb = np.zeros((size, size, 3))
    rough = np.full((size, size), 0.5)
    det = np.zeros((size, size, 3))
    det[:, :, :2] = 0.5
    det[:, :, 2] = 1.0
    dk = np.zeros((size, size))

    def put(msk, col, r, dn, k):
        alb[msk] = col[msk]
        rough[msk] = r[msk] if np.ndim(r) == 2 else r
        det[msk] = dn[msk]
        dk[msk] = k
    pv_l = lum(pv_c)
    var = (pv_l - pv_l.mean()) * 0.9 + 1.0
    yellow = hs.lin(np.array([0.86, 0.71, 0.14]))
    put(idm == ID["suit"], np.dstack([yellow[i] * var for i in range(3)]), np.clip(0.30 + 0.35 * (pv_r - pv_r.mean()) * 2 + 0.06, 0.22, 0.6), pv_n, 0.2)
    rb_l = lum(rb_c)
    rub = np.dstack([np.full((size, size), 0.034) * (0.75 + 0.5 * (rb_l - rb_l.mean()) * 4 + 0.25)] * 3)
    rub[:, :, 2] *= 1.05
    # black rubber (darker than the suit's own gloves: under the Backrooms'
    # warm light the suit's value read grey), a little rougher
    put(idm == ID["glove"], rub * 0.55, np.clip(0.64 + (rb_r - rb_r.mean()) * 0.6, 0.45, 0.9), rb_n, 0.8)
    fb_l = lum(fb_c)
    # worn duct tape: a duller grey than the suit's own (0.58), as this band is
    # right under the eye beside black rubber, where clean silver read as a
    # pale patch; the weave a little stronger
    tape = np.dstack([np.full((size, size), v) for v in hs.lin(np.array([0.42, 0.42, 0.41]))]) * (0.80 + 0.4 * (fb_l - fb_l.mean()) * 3 + 0.20)[:, :, None]
    put(idm == ID["tape"], tape, np.clip(0.42 + (fb_r - fb_r.mean()) * 0.4, 0.3, 0.7), fb_n, 0.35)
    gm = idm == ID["glove"]
    alb *= (0.26 + 0.74 * ao)[:, :, None]
    alb *= (1 - 0.22 * cav - 0.4 * cav * gm)[:, :, None]     # the knuckle creases deeper on the glove
    n1 = hs.vnoise(size, 6, 11)
    n2 = hs.vnoise(size, 24, 12)
    grime_col = hs.lin(np.array([0.33, 0.29, 0.22]))
    g_amt = dirt * (0.35 + 0.65 * np.clip((n1 - 0.35) * 2.2, 0, 1)) * (0.45 + 0.55 * np.clip(cav * 1.5 + (1 - ao) * 1.2, 0, 1))
    g_amt += 0.10 * np.clip(cav * 2 - 0.3, 0, 1)
    g_amt = np.clip(g_amt * (0.6 + 0.6 * n2), 0, 0.7)
    gk = np.where(gm, g_amt * 0.15, g_amt * 0.6)               # (pale grime greys black rubber)
    alb = alb * (1 - gk[:, :, None]) + grime_col * gk[:, :, None] * (0.6 + 0.4 * ao[:, :, None])
    rough = rough + gk * 0.35
    # rubber worn shiny on the finger pads and knuckles, rougher in the creases
    rough -= 0.10 * edge * gm
    rough += 0.12 * cav * gm
    alb *= (1 + 0.25 * edge * gm)[:, :, None]
    return finish(alb, rough, np.zeros((size, size)), ao, nrm, det, dk, used, size)


def save_maps(prefix, alb, nrm, orm):
    paths = []
    for kind, a, mode in (("alb", alb, "RGB"), ("nrm", nrm, "RGB"), ("orm", orm, "RGB")):
        pth = os.path.join(OUT, "%s_%s.png" % (prefix, kind))
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).save(pth, optimize=True)
        paths.append(pth)
    return paths


# ================================================================ export ===
def gltf_output_group():
    ng = bpy.data.node_groups.get("glTF Material Output")
    if ng is None:
        ng = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def pbr_material(name, alb, nrm, orm):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes["Principled BSDF"]

    def tex(path, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        t.image.colorspace_settings.name = cs
        return t
    ta = tex(alb, "sRGB")
    nt.links.new(ta.outputs["Color"], bs.inputs["Base Color"])
    tn = tex(nrm, "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    to = tex(orm, "Non-Color")
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sp.outputs[2], bs.inputs["Metallic"])
    gn = nt.nodes.new("ShaderNodeGroup")
    gn.node_tree = gltf_output_group()
    nt.links.new(sp.outputs[0], gn.inputs["Occlusion"])
    return mt


def screen_material(mock_path):
    mt = bpy.data.materials.new("radar_screen")
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.004, 0.012, 0.007, 1)
    bs.inputs["Roughness"].default_value = 0.35
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(mock_path)
    nt.links.new(t.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 1.0
    return mt


def export(ob, path, images=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for mt in ob.data.materials:
        mt.use_backface_culling = True          # glTF doubleSided = false
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    ob.hide_render = False
    bpy.context.view_layer.objects.active = ob
    for k in [a.name for a in ob.data.attributes if a.name in ("on",)]:
        ob.data.attributes.remove(ob.data.attributes[k])
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False,
                              export_texcoords=True, export_normals=True, export_tangents=True,
                              export_vertex_color="NONE", export_skins=False, export_animations=False,
                              export_materials="EXPORT", export_image_format="AUTO" if images else "NONE", export_yup=True)
    log("exported", path, os.path.getsize(path), "bytes")


def game_maps(prefix, alb, nrm, orm):
    """The game's copy (assets/radar, shaders/radar_device.gdshader), as the
    suit's: <prefix>_alb.jpg (sRGB albedo, the occlusion already in it) and
    <prefix>_nrm.jpg (rg = OpenGL normal xy, b = roughness). Metallic (only
    the screws and the antenna and knob collars) is left out: those parts
    are dark and glossy in the albedo and roughness already."""
    d = os.path.join(OUT, "game")
    os.makedirs(d, exist_ok=True)
    nr = np.dstack([nrm[:, :, 0], nrm[:, :, 1], orm[:, :, 1]])
    for kind, a, q in (("alb", alb, 90), ("nrm", nr, 92)):
        pth = os.path.join(d, "%s_%s.jpg" % (prefix, kind))
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(pth, quality=q)
        log("game map", pth, os.path.getsize(pth), "bytes")


def texel_scale(ob, faces):
    return hs.texel_scale(ob, faces)


# ================================================================== main ===
def build_all():
    """Builds every low and high mesh. Returns dicts of objects/meshes."""
    lowm = device_parts(False)
    scr = build_screen(48)
    dev_low = Mesh()
    for k, m in lowm.items():
        dev_low.merge(m)
    dl = to_object(dev_low, "device_lo")
    cl = Clear(lowm)
    fa = forearm_dir()
    log("forearm direction (device frame)", np.round(fa, 3))
    return lowm, scr, dev_low, dl, cl, fa




GRIP_REF = (0.018, -0.038, math.radians(35))      # the approved grip (palm behind the case's lower half)


def palm_overhang(g):
    """How far (m, summed over the rim) the palm's sides reach out past the
    case's left and right edges: the palm belongs behind the case, only the
    thenar mound wrapping round its left edge (the wrist below the case is
    where the forearm comes from)."""
    tot = 0.0
    for s_ in (0.0, 0.02, 0.04, 0.06):
        p = g.O - g.f * s_ + g.l * 0.045
        tot += max(0.0, -HX - 0.004 - p[0])
        p = g.O - g.f * s_ - g.l * 0.045
        tot += max(0.0, p[0] - HX - 0.004)
    return tot


def place_hand(cl):
    """Searches the hand's place and the thumb's lie: the palm behind the
    case, the thumb's pad resting on the front by the lower left of the
    bezel pointing up and in (30-45 degrees), its knuckle (MCP) by the
    case's left edge, the joints bent gently, clear of the case and off the
    screen; then keeps the one whose fingers fit best round the right side."""
    fronts = []
    for tx in (-0.040, -0.036, -0.032):
        for ty in (-0.040, -0.032, -0.024, -0.016, -0.008):
            for al in np.radians([30, 37, 44]):
                for lift in np.radians([4, 9]):
                    p2, p3 = thumb_front(tx, ty, al, lift)
                    if thumb_off_screen([p2 - nz(p3 - p2) * 0.01, p2, p3]) >= 0.0:
                        fronts.append((tx, ty, al, lift, p2))
    cands = []
    for ox in np.arange(-0.010, 0.0401, 0.004):
        for oy in np.arange(-0.070, 0.0301, 0.004):
            for ang in np.radians([35, 40, 46, 52]):          # steeper, and the fingers run up the back
                g = Grip(ox, oy, ang)
                ovh = palm_overhang(g)
                if ovh > 0.03:
                    continue
                # the palm's middle behind the case (not under it)
                inn = 0.0
                for s_ in (0.0, 0.02, 0.04):
                    p = g.O - g.f * s_
                    inn += max(0.0, abs(p[0]) - (HX - 0.008)) + max(0.0, abs(p[1]) - (HY - 0.008))
                for base_n in (0.016, 0.026, 0.036):
                    b0 = thumb_base(g, base_n)
                    for tx, ty, al, lift, p2 in fronts:
                        d = np.linalg.norm(p2 - b0)
                        if d > THUMB_MC + THUMB_L[0] - 0.001 or d < abs(THUMB_MC - THUMB_L[0]) + 0.006:
                            continue
                        # no S: from the root the thumb heads the way it points
                        u = np.array([math.sin(al), math.cos(al)])
                        if nz(p2[:2] - b0[:2]) @ u < 0.3:
                            continue
                        # near the grip already approved (its framing in game)
                        moved = 0.5 * (math.hypot(ox - GRIP_REF[0], oy - GRIP_REF[1]) / 0.01 + abs(ang - GRIP_REF[2]) / math.radians(10))
                        cands.append((ovh / 0.004 + inn / 0.004 + moved + abs(math.degrees(al) - 37) / 10, ox, oy, ang, (tx, ty, al, base_n, lift)))
    cands.sort(key=lambda c: c[0])
    log("thumb candidates", len(cands))
    good = []
    for c in cands:
        g = Grip(c[1], c[2], c[3])
        th = solve_thumb(cl, g, c[4], coarse=True)
        if not thumb_ok(th):
            continue
        p1 = th[0][1]
        # the knuckle just outside the left edge (the thumb's inside against
        # it), about level with the front: not out in the air, not behind
        kn = abs(p1[0] - (-HX - THUMB_R)) / 0.006 + abs(p1[2] - (ZF - 0.002)) / 0.008
        good.append((c[0] + sum(b for b, _ in th[2][:2]) / 50 + kn, c))
        if len(good) >= 160:
            break
    good.sort(key=lambda x: x[0])
    best = None
    for tscore, c0 in good:
        for extra in np.radians([0, 10, 20, 30]):
            g = Grip(c0[1], c0[2], c0[3])
            fingers, fs = solve_fingers(cl, g, extra)
            pen = 0.0
            for pts, r, info in fingers:
                for p in pts[1:]:
                    pen += max(0.0, p[1] + r * 0.6 - HY) * 1500      # nothing above the top
                    if p[2] > ZF - 0.004:                          # nor over the bezel
                        pen += max(0.0, BZ_RO + r + 0.001 - math.hypot(p[0] - SC[0], p[1] - SC[1])) * 3000
                pen += sum(max(0.0, c - 0.002) for _, c in info) * 400    # resting on the case, not in the air
                tip = pts[-1]
                pen -= 1.0 if tip[0] > HX and tip[2] > ZB else 0.0  # a pad wrapped round the right side
            top = max(p[1] + r * 0.5 for pts, r, _ in fingers for p in pts[1:])
            if top > HY:
                continue                                            # a finger over the top edge
            sc = tscore - fs + pen
            if best is None or sc < best[0]:
                best = (sc, c0[1:] + (extra,))
    g = Grip(*best[1][:3])
    th = solve_thumb(cl, g, best[1][3])
    log("hand placement", best, "palm overhang %.1f mm" % (palm_overhang(g) * 1000),
        "thumb bends", [round(b, 1) for b, _ in th[2]], "knuckle", np.round(th[0][1], 4))
    return (best[0],) + best[1]


def solve_hand(cl, ox, oy, ang, tp, extra=0.0):
    g = Grip(ox, oy, ang)
    fingers, _ = solve_fingers(cl, g, extra)
    return g, fingers, solve_thumb(cl, g, tp)


SMART_DEV = {"knob", "knob_collar", "antenna", "ant_collar", "led", "led_ring", "lanyard", "latch", "key0", "key1", "key2",
             "keypad", "door"}
W_DEV = {"front": 1.5, "key0": 1.4, "key1": 1.4, "key2": 1.4, "keypad": 1.3, "bezel": 1.5, "knob": 1.25, "antenna": 1.15,
         "led": 1.3, "led_ring": 1.3, "back": 0.85, "door": 0.9, "latch": 0.9, "bumper": 1.15, "grip": 0.9, "lanyard": 0.8,
         "ant_collar": 1.1, "knob_collar": 1.1}


def build_device(lowm, scr):
    dev = Mesh()
    for m in lowm.values():
        dev.merge(m)
    dev.merge(scr)
    ob = to_object(dev, "radar_device")
    unwrap(ob, dev, SMART_DEV, W_DEV, skip={"screen"})
    screen_uvs(ob, dev)
    return dev, ob


def run_all():
    lowm, scr, dev_low, dl, cl, fa = build_all()
    _, ox, oy, ang, tp, extra = place_hand(cl)
    g, fingers, thumb = solve_hand(cl, ox, oy, ang, tp, extra)
    for i, f in enumerate(fingers):
        log("finger", i, "angles/clearance mm", [(round(a_, 1), round(c * 1000, 2)) for a_, c in f[2]])
    log("thumb", [(round(a_, 1), round(c * 1000, 2)) for a_, c in thumb[2]], "tip", np.round(thumb[0][-1], 4))
    dl.hide_render = True
    # ---------------------------------------------------------- device
    dev, dob = build_device(lowm, scr)
    body = [i for i, p in enumerate(dev.fp) if p != "screen"]
    highs = device_highs()
    work = os.path.join(OUT, "work")
    os.makedirs(work, exist_ok=True)
    arts = []
    for nm, im in (("art_front", front_art()), ("art_back", back_art())):
        pth = os.path.join(work, nm + ".png")
        im.save(pth)
        img = bpy.data.images.load(pth)
        img.colorspace_settings.name = "Non-Color"
        arts.append(img)
    bk, labels = bake(dob, {"device": {"faces": body, "highs": highs, "ext": 0.0025, "ray": 0.006}}, ATLAS, 0.012, art=arts)
    mpu = texel_scale(dob, [i for i, p in enumerate(dev.fp) if p == "front"])
    alb, nrm, orm = compose_device(bk, labels, mpu)
    dpaths = save_maps("radar_device", alb, nrm, orm)
    mock = os.path.join(OUT, "radar_screen_mock.png")
    radar_mock().save(mock)
    dob.data.materials.clear()
    for mt in (pbr_material("radar_body", *dpaths), screen_material(mock)):
        dob.data.materials.append(mt)
    mi = [1 if p == "screen" else 0 for p in dev.fp]
    dob.data.polygons.foreach_set("material_index", mi)
    for h in highs:
        h.hide_render = True
    log("device: %d tris (body %d, screen %d), %.3f m per atlas width" % (
        dev.tris(), sum(len(dev.f[i]) - 2 for i in body), scr.tris(), mpu))
    export(dob, os.path.join(OUT, "radar_device.glb"))
    export(dob, os.path.join(OUT, "game", "radar_device.glb"), images=False)
    game_maps("radar_device", alb, nrm, orm)
    # ------------------------------------------------------------ hand
    gh = glove_high(g, fingers, thumb, fa, cl)
    set_idc_fn(gh, lambda p: (ID["glove"], 0.0, 0.45))
    ax = gauntlet_axis(g, fa)
    glm = glove_low(gh, 1900, keep=lambda P: gauntlet_coords(P, g, ax)[0] < 0.036)   # under the sleeve from 0.024
    lob = push_out_low(glm, cl)          # the decimate can move vertices back into the case
    contact_report(lob, cl, "low")
    bpy.data.objects.remove(lob)
    slm = sleeve_mesh(g, fa, False)[0]
    tpm = tape_mesh(g, fa, False)
    hand = Mesh().merge(glm).merge(slm).merge(tpm)
    hob = to_object(hand, "radar_hand")
    unwrap(hob, hand, {"glove"}, {"glove": 1.4, "sleeve": 0.75, "tape": 1.0}, smart_angle=72)
    sh = sleeve_high(g, fa)
    set_idc_fn(sh, lambda p: (ID["suit"], 0.0, 0.25))
    th = to_object(tape_mesh(g, fa, True), "tape_hi")
    set_idc_fn(th, lambda p: (ID["tape"], 0.0, 0.8))
    fi = lambda part: [i for i, p in enumerate(hand.fp) if p == part]
    groups = {"glove": {"faces": fi("glove"), "highs": [gh], "ext": 0.004, "ray": 0.012},
              "sleeve": {"faces": fi("sleeve"), "highs": [sh], "ext": 0.009, "ray": 0.022},
              "tape": {"faces": fi("tape"), "highs": [th], "ext": 0.006, "ray": 0.016}}
    dob.hide_render = True
    bk, labels = bake(hob, groups, ATLAS, 0.05)
    mpu_h = texel_scale(hob, fi("sleeve"))
    alb, nrm, orm = compose_hand(bk, labels, mpu_h)
    hpaths = save_maps("radar_hand", alb, nrm, orm)
    hob.data.materials.clear()
    hob.data.materials.append(pbr_material("radar_hand", *hpaths))
    log("hand: %d tris (glove %d, sleeve %d, tape %d)" % (hand.tris(), glm.tris(), slm.tris(), tpm.tris()))
    export(hob, os.path.join(OUT, "radar_hand.glb"))
    export(hob, os.path.join(OUT, "game", "radar_hand.glb"), images=False)
    game_maps("radar_hand", alb, nrm, orm)


# ================================================================ renders ===
def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in obs:
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    return obs


def area(name, loc, tgt, energy, size, color=(1, 1, 1), parent=None):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    l.data.energy = energy
    l.data.size = size
    l.data.color = color
    bpy.context.scene.collection.objects.link(l)
    l.location = loc
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if parent is not None:
        l.parent = parent
        l.matrix_parent_inverse = parent.matrix_world.inverted()
    return l


def setup_render(res, samples=128, transparent=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces = 6


def world(color, strength):
    w = bpy.data.worlds.new("studio")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*color, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = strength
    bpy.context.scene.world = w


def tune_materials(screen_k=2.2):
    for mt in bpy.data.materials:
        if not mt.use_nodes:
            continue
        bs = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None:
            continue
        if mt.name.startswith("radar_screen"):
            bs.inputs["Emission Strength"].default_value = screen_k


def seg_label(img, text, x, y, h, col=(225, 225, 220), anchor="l"):
    d = ImageDraw.Draw(img)
    w = seg_text(lambda pts, f, ww: None, text, 0, 0, h, 1, col)
    x0 = x if anchor == "l" else x - w / 2

    def dr(pts, f, ww):
        d.line([(x0 + px_, y - py_) for px_, py_ in pts], fill=col, width=ww)
    seg_text(dr, text, 0, 0, h, 1, col, anchor="l", stroke=0.13)


def device_sheet(cam):
    """Turnaround: front, back, left, three-quarter top, bezel/antenna."""
    sc = bpy.context.scene
    W, H = 480, 1080
    setup_render((W, H), 128)
    cam.data.sensor_fit = "VERTICAL"
    views = [("FRONT", (0.0, 0.012, 0.75), (0.0, 0.012, 0.0), 22.0),
             ("BACK", (0.0, 0.012, -0.75), (0.0, 0.012, 0.0), 22.0),
             ("LEFT", (-0.75, 0.012, 0.0), (0.0, 0.012, 0.0), 22.0),
             ("3/4 TOP", (0.40, 0.42, 0.50), (0.0, 0.006, 0.0), 26.0),
             ("DETAIL", (0.16, 0.25, 0.30), (0.014, 0.052, 0.004), 13.0)]
    tiles = []
    for nm, loc, tgt, fov in views:
        look(cam, B(loc), B(tgt))
        cam.data.angle_y = math.radians(fov)
        pth = os.path.join(OUT, "work", "sheet_%s.png" % nm.replace("/", "").replace(" ", ""))
        sc.render.filepath = pth
        bpy.ops.render.render(write_still=True)
        tiles.append(Image.open(pth).convert("RGB"))
        log("rendered", nm)
    sheet = Image.new("RGB", (W * len(tiles), H), (30, 30, 30))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * W, 0))
        seg_label(sheet, views[i][0], i * W + 24, H - 30, 22)
        if i:
            ImageDraw.Draw(sheet).line([(i * W, 0), (i * W, H)], fill=(20, 20, 20), width=2)
    seg_label(sheet, "OSKAVA PLR-7  RADAR DEVICE", 24, 46, 26)
    out = os.path.join(OUT, "radar_turnaround.png")
    sheet.save(out)
    log("sheet", out)


def backdrop(W, H):
    """A blurred, yellowish backrooms-like wall: ceiling glow, wall, carpet."""
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    top = np.array([0.95, 0.90, 0.66])
    wall = np.array([0.80, 0.70, 0.40])
    carpet = np.array([0.42, 0.33, 0.18])
    t1 = hs.smoothstep(0.0, 0.35, y)
    t2 = hs.smoothstep(0.50, 0.66, y)
    col = top * (1 - t1[..., None]) + wall * t1[..., None]
    col = col * (1 - t2[..., None]) + carpet * t2[..., None]
    col = np.broadcast_to(col, (H, W, 3)).copy()
    col *= (0.92 + 0.08 * hs.vnoise(max(W, H), 5, 3)[:H, :W])[..., None]
    vig = 1 - 0.35 * ((x - 0.5) ** 2 * 1.6 + (y - 0.45) ** 2 * 1.2)
    col *= vig[..., None]
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
    return im


def first_person(cam, dev_obs, hand_obs):
    sc = bpy.context.scene
    W, H = 2400, 1080
    setup_render((W, H), 128, transparent=True)
    T = godot_pose()
    C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])      # Blender coords -> Godot
    M = Matrix((T @ C).tolist())
    for o in dev_obs + hand_obs:
        o.matrix_world = M
    cam.parent = None
    cam.matrix_world = Matrix.Identity(4)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = math.radians(75)
    cam.data.clip_start = 0.02
    for l in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(l)
    world((0.62, 0.55, 0.36), 0.55)            # the yellow room's bounce light
    area("fp_key", (-0.7, 0.8, 0.35), (-0.15, -0.12, -0.32), 55, 0.9)
    area("fp_fill", (0.8, -0.2, 0.2), (-0.15, -0.12, -0.32), 10, 1.2, (0.95, 0.97, 1.0))
    area("fp_over", (-0.1, 1.2, -0.6), (-0.15, -0.12, -0.32), 25, 1.0, (1.0, 0.80, 0.52))
    pth = os.path.join(OUT, "work", "fp_layer.png")
    sc.render.filepath = pth
    bpy.ops.render.render(write_still=True)
    fg = Image.open(pth).convert("RGBA")
    bg = backdrop(W, H).convert("RGBA")
    out = Image.alpha_composite(bg, fg).convert("RGB")
    res = os.path.join(OUT, "radar_first_person.png")
    out.save(res)
    log("first person", res)
    return res


def side_by_side(new_path):
    """Old in-game shot and the new mock-up at the same framing (both use a
    75 degree vertical FOV, so the mock-up's centre 16:9 crop matches the
    16:9 shot), and the same window round the radar enlarged below."""
    if not OLD_SHOT or not os.path.exists(OLD_SHOT):
        log("no old shot given, skipping the side-by-side")
        return
    old = Image.open(OLD_SHOT).convert("RGB")
    new = Image.open(new_path).convert("RGB")
    cw = new.height * old.width // old.height
    new = new.crop(((new.width - cw) // 2, 0, (new.width - cw) // 2 + cw, new.height))
    W, G, T = 1200, 16, 70
    H1 = W * old.height // old.width
    win = (0.17, 0.42, 0.47, 1.0)                       # x0, y0, x1, y1 (fractions)
    zw = W
    zh = int(zw * (win[3] - win[1]) * old.height / ((win[2] - win[0]) * old.width))
    sheet = Image.new("RGB", (2 * W + G, T + H1 + G + zh), (24, 24, 24))
    for i, im in enumerate((old, new)):
        x = i * (W + G)
        sheet.paste(im.resize((W, H1), Image.LANCZOS), (x, T))
        box = (int(win[0] * im.width), int(win[1] * im.height), int(win[2] * im.width), int(win[3] * im.height))
        sheet.paste(im.crop(box).resize((zw, zh), Image.LANCZOS), (x, T + H1 + G))
    seg_label(sheet, "OLD (IN GAME)", 20, 46, 26)
    seg_label(sheet, "NEW (MOCK-UP, SAME POSE, FOV AND FRAMING)", W + G + 20, 46, 26)
    res = os.path.join(OUT, "radar_old_vs_new.png")
    sheet.save(res)
    log("side by side", res)


def run_render():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dev_obs = import_glb(os.path.join(OUT, "radar_device.glb"))
    hand_obs = import_glb(os.path.join(OUT, "radar_hand.glb"))
    tune_materials()
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = 0.01
    # studio: neutral key, fill and rim travel with the camera; a dim warm light overhead
    world((0.30, 0.30, 0.31), 0.45)
    for o in hand_obs:
        o.hide_render = True
    look(cam, B((0, 0.012, 0.75)), B((0, 0.012, 0)))
    area("key", cam.matrix_world @ Vector((-0.45, 0.35, 0.1)), (0, 0, 0), 12, 0.6, parent=cam)
    area("fill", cam.matrix_world @ Vector((0.55, -0.1, 0.0)), (0, 0, 0), 4, 0.8, (0.96, 0.98, 1.0), parent=cam)
    area("rim", cam.matrix_world @ Vector((0.2, 0.5, -1.1)), (0, 0, 0), 10, 0.5, parent=cam)
    area("over", B((0.0, 0.7, 0.05)), (0, 0, 0), 5, 0.5, (1.0, 0.80, 0.52))
    device_sheet(cam)
    for o in hand_obs:
        o.hide_render = False
    fp = first_person(cam, dev_obs, hand_obs)
    side_by_side(fp)


def main():
    if STAGE == "render":
        run_render()
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    if STAGE == "all":
        run_all()
        return
    lowm, scr, dev_low, dl, cl, fa = build_all()
    log("device low tris", dev_low.tris(), {k: m.tris() for k, m in lowm.items()}, "screen", scr.tris())
    best = place_hand(cl)
    _, ox, oy, ang, tp, extra = best
    g, fingers, thumb = solve_hand(cl, ox, oy, ang, tp, extra)
    for i, f in enumerate(fingers):
        log("finger", i, [(round(a, 1), round(c * 1000, 2)) for a, c in f[2]])
    log("thumb", [(round(a, 1), round(c * 1000, 2)) for a, c in thumb[2]], "tip", np.round(thumb[0][-1], 4))
    if STAGE == "hand":
        so = to_object(scr, "screen")
        gh = glove_high(g, fingers, thumb, fa, cl)
        Vh = [("front", (-0.06, -0.02, 0.30), (-0.012, -0.03, 0)), ("thumb", (-0.17, -0.12, 0.20), (-0.025, -0.04, 0)),
              ("left", (-0.32, -0.05, 0.02), (-0.03, -0.04, 0)), ("back", (0.0, -0.02, -0.45), (0, -0.04, 0)),
              ("behind_below", (0.08, -0.30, -0.24), (-0.015, -0.04, -0.01))]
        # tight on the contacts: the index fingertip (from behind, below,
        # right), the lower left corner and the thumb (from the front)
        d_bb, d_fr = nz(np.array([0.26, -0.295, -0.288])), nz(np.array([-0.048, 0.01, 0.30]))
        tip = fingers[0][0][-1]
        tc = (thumb[0][1] + thumb[0][3]) / 2
        Vh += [("zoom_index", tuple(tip + d_bb * 0.09), tuple(tip)),
               ("zoom_corner", tuple(np.array([-0.046, -0.066, 0.010]) + d_fr * 0.10), (-0.046, -0.066, 0.010)),
               ("zoom_thumb", tuple(tc + d_fr * 0.14), tuple(tc))]
        clay_preview([dl, so, gh], os.path.join(OUT, "shape_hand_glove"), Vh, (600, 600), lens=60)
        return
    if STAGE == "shape":
        his = {}
        hp = device_parts(True)
        for k, m in hp.items():
            his[k] = to_object(m, "hi_" + k)
        remesh_sculpt_shell(his["shell"])
        sculpt_door(his["door"])
        screws = Mesh()
        for (sx, sy) in SCREWS_F:
            screws.merge(screw_head((sx, sy), ZF - 0.0011, (0, 0, 1)))
        for (sx, sy) in SCREWS_B[:4]:
            screws.merge(screw_head((sx, sy), ZB + 0.0011, (0, 0, -1)))
        for (sx, sy) in SCREWS_B[4:]:
            screws.merge(screw_head((sx, sy), ZB - DOOR_T + 0.0010, (0, 0, -1)))
        his["screws"] = to_object(screws, "hi_screws")
        so = to_object(scr, "screen")
        gh = glove_high(g, fingers, thumb, fa, cl)
        gl = to_object(glove_low(gh, 1400), "glove_lo")
        slh = sleeve_high(g, fa)
        sll = to_object(sleeve_mesh(g, fa, False)[0], "sleeve_lo")
        th = to_object(tape_mesh(g, fa, True), "tape_hi")
        tl = to_object(tape_mesh(g, fa, False), "tape_lo")
        V = [("front", (0, 0.0, 0.45), (0, 0, 0)), ("back", (0, 0.0, -0.45), (0, 0, 0)),
             ("left", (-0.45, 0.02, 0.0), (0, 0, 0)), ("three", (0.25, 0.25, 0.32), (0, 0, 0))]
        clay_preview([dl, so], os.path.join(OUT, "shape_low"), V)
        clay_preview(list(his.values()) + [so], os.path.join(OUT, "shape_high"), V)
        Vc = [("bezel", (0.05, 0.06, 0.14), (0.0, 0.03, 0.0)), ("keys", (-0.03, -0.09, 0.12), (0, -0.045, 0.01)),
              ("top", (0.06, 0.18, 0.08), (0, 0.07, 0)), ("backc", (0.05, -0.05, -0.14), (0, -0.02, -0.02))]
        clay_preview(list(his.values()) + [so], os.path.join(OUT, "shape_high_close"), Vc, lens=85)
        Vh = [("front", (0, -0.02, 0.5), (0, -0.04, 0)), ("back", (0, -0.02, -0.5), (0, -0.04, 0)),
              ("left", (-0.5, -0.03, 0.05), (0, -0.04, 0)), ("right", (0.5, -0.03, 0.05), (0, -0.04, 0)),
              ("under", (0.1, -0.5, 0.15), (0, -0.05, 0))]
        clay_preview([dl, so, gl, sll, tl], os.path.join(OUT, "shape_hand_low"), Vh, (600, 600), lens=60)
        clay_preview(list(his.values()) + [so, gh, slh, th], os.path.join(OUT, "shape_hand_high"), Vh, (600, 600), lens=60)
        return


if __name__ == "__main__":
    main()
