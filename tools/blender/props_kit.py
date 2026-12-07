"""Modelled props: the Lobby's office waste bin and mop bucket, and the door
kit every door in the game is built from. No CC0 download exists for any of
them (Poly Haven has none; BlendSwap needs a login), so the geometry is all
scripted here, at real-world size. The maps are ambientCG's (CC0, see
assets/props/LICENSE.md), cut into one small atlas per model with the wear,
dirt and occlusion painted in from the UV layout (which this script owns).

  office_bin   a ~30 L round office wastebasket (0.38 m tall, 0.38 m across
               the rolled rim, tapering to 0.28 m at the foot, 5 mm walls)
               with a black liner bag, folded over the rim on one side and
               slipped in on the other. ~600 tris, 512 maps.
  mop_bucket   a 35 qt (33 L) commercial mop bucket with a side-press
               wringer, on four 3 in castors, a little dirty water in it.
               ~1000 tris, 512 maps.
  door_kit     frames (hollow metal: 2 in faces, 5/8 in stop, 1-15/16 in
               rabbet), leaves (1-3/4 in, 3070 = 36 x 84 in; a pair of
               34 in; the stairwell's 42 in), 4-1/2 in hinges, levers, a
               knob, push bars, kick plates, a slide-track closer, a 10 x 10
               in wired-glass vision panel, a roll-up grille and its hood, a
               sign plate, concrete steps. One 1024 atlas (_alb.webp: rgb
               albedo, a = where the paint tint goes; _nrm.jpg).

Maps: <name>_alb (albedo, occlusion and dirt multiplied in) and <name>_nrm
(rg = OpenGL normal xy, b = roughness), as props_polyhaven.py.

Axes: authored in Godot's (x right, y up, z out of the wall / towards the
front), written to Blender as (x, -z, y) so the glTF comes back the same.
Floor props: origin centred on the footprint at floor level. Door kit: see
door_kit() (origin at the opening's foot, z = 0 on the wall face; leaves
round their hinge axis).

Run (Blender as a Python module):
  /tmp/claude-0/bpyenv/bin/python -I tools/blender/props_kit.py <ambientCG dir> [out dir] [office_bin,mop_bucket,door_kit]
<ambientCG dir> holds each material's 1K-JPG download unzipped in a folder
of its id (https://ambientcg.com/get?file=<id>_1K-JPG.zip): Plastic018B,
Plastic012A, Plastic016A, Plastic006, Metal009, Metal028, PaintedWood009C,
PaintedMetal005, Concrete034.
"""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/props"
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else []
IN = 0.0254


def B(p):
    """Godot axes to Blender's."""
    return Vector((p[0], -p[2], p[1]))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ================================================================ meshes ===

class MB:
    """A mesh in Godot axes: shared vertices, faces with a uv per corner.
    `out` (a direction) orients a face: it's turned to face that way."""

    def __init__(self, atlas):
        self.v = []
        self.f = []
        self.A = atlas

    def vert(self, p):
        self.v.append(tuple(float(c) for c in p))
        return len(self.v) - 1

    def face(self, idx, uvs, out=None):
        if out is not None:
            ps = [Vector(self.v[i]) for i in idx]
            n = Vector((0, 0, 0))
            for k in range(len(ps)):
                n += ps[k].cross(ps[(k + 1) % len(ps)])
            if n.dot(Vector(out)) < 0:
                idx = list(idx)[::-1]
                uvs = list(uvs)[::-1]
        self.f.append((list(idx), list(uvs)))

    def poly(self, ps, uvs, out=None):
        self.face([self.vert(p) for p in ps], uvs, out)

    def uv(self, cell, s, t, margin=3):
        """uv in an atlas cell (x, y, w, h px, top-left origin), s, t in 0..1
        across it (t = 0 at the top), kept `margin` px inside."""
        x, y, w, h = cell
        m = margin / self.A
        u = (x + w * s) / self.A
        v = (y + h * t) / self.A
        u = min(max(u, x / self.A + m), (x + w) / self.A - m)
        v = min(max(v, y / self.A + m), (y + h) / self.A - m)
        return (u, 1.0 - v)

    def tris(self):
        return sum(len(i) - 2 for i, _ in self.f)

    def merge(self, other, xf=None):
        base = len(self.v)
        for p in other.v:
            self.v.append(tuple(xf(p)) if xf else p)
        for idx, uvs in other.f:
            self.f.append(([i + base for i in idx], uvs))

    def build(self, name, sharp=38.0, mirror=False):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bv = [bm.verts.new(B((-p[0], p[1], p[2]) if mirror else p)) for p in self.v]
        uvl = bm.loops.layers.uv.new("UVMap")
        for idx, uvs in self.f:
            if len(set(idx)) < 3:
                continue
            try:
                f = bm.faces.new([bv[i] for i in idx])
            except ValueError:
                continue
            for lp, u in zip(f.loops, uvs):
                lp[uvl].uv = u
            f.smooth = True
        if mirror:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mat = bpy.data.materials.get(MATNAME) or bpy.data.materials.new(MATNAME)
        me.materials.append(mat)
        return ob


MATNAME = "prop"


def ring_rr(hx, hz, r, y, seg=3):
    """A rounded rectangle at height y (half extents hx, hz, corner radius r),
    counter-clockwise from +x seen from above... as points [(x, y, z)]."""
    pts = []
    for cx, cz, a0 in ((hx - r, hz - r, 0.0), (-(hx - r), hz - r, 90.0), (-(hx - r), -(hz - r), 180.0), (hx - r, -(hz - r), 270.0)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    return pts


def loft(mb, rings, cell, s_of, t_of, outward, close=True, cap_lo=None, cap_hi=None):
    """Quads between consecutive rings of points (equal counts). s_of(j, n)
    and t_of(i) give the uvs; outward(i, j) the way face (i, j) looks."""
    n = len(rings[0])
    ids = [[mb.vert(p) for p in r] for r in rings]
    cols = n if close else n - 1
    for i in range(len(rings) - 1):
        for j in range(cols):
            j1 = (j + 1) % n
            idx = [ids[i][j], ids[i + 1][j], ids[i + 1][j1], ids[i][j1]]
            uvs = [mb.uv(cell, s_of(j, n), t_of(i)), mb.uv(cell, s_of(j, n), t_of(i + 1)),
                   mb.uv(cell, s_of(j + 1, n), t_of(i + 1)), mb.uv(cell, s_of(j + 1, n), t_of(i))]
            mb.face(idx, uvs, outward(i, j))
    return ids


def lathe_rings(prof, n, wob=None):
    """Rings for a lathe profile [(r, y)]; wob(i, a) -> (dr, dy) a wrinkle."""
    rings = []
    for i, (r, y) in enumerate(prof):
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            dr, dy = wob(i, a) if wob else (0.0, 0.0)
            ring.append(((r + dr) * math.cos(a), y + dy, (r + dr) * math.sin(a)))
        rings.append(ring)
    return rings


def prof_t(prof):
    """Cumulative length along a profile, 0..1."""
    d = [0.0]
    for a, b in zip(prof, prof[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return [x / d[-1] for x in d], d[-1]


def lathe_out(prof):
    """outward(i, j) for a lathe: the profile's left-hand normal, in 3D."""
    def f(i, j, n_=None):
        return None
    return f


def lathe(mb, prof, n, cell, flip=False, wob=None, s_scale=1.0, t_range=(0.0, 1.0)):
    rings = lathe_rings(prof, n, wob)
    ts, _ = prof_t(prof)

    def out(i, j):
        (r0, y0), (r1, y1) = prof[i], prof[i + 1]
        o = (y1 - y0, -(r1 - r0))           # left of the direction of travel
        if flip:
            o = (-o[0], -o[1])
        a = 2 * math.pi * (j + 0.5) / n
        return (o[0] * math.cos(a), o[1], o[0] * math.sin(a))
    t0, t1 = t_range
    ids = loft(mb, rings, cell, lambda j, n_: j / n_ * s_scale, lambda i: t0 + (t1 - t0) * ts[i], out)
    return ids


def box(mb, lo, hi, cell, faces="xXyYzZ", uvmode="planar", bevel=0.0, s_of=None, t_of=None):
    """An axis-aligned box (Godot axes). faces: which sides (x = -x, X = +x,
    ...). uv: planar on each face, s/t from world metres by s_of(p)/t_of(p)
    (default: s = horizontal, t = down from 2.25 m) mapped into `cell`."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    so = s_of or (lambda p, ax: (p[2] if ax == "x" else p[0]))
    to = t_of or (lambda p, ax: 1.0 - p[1] / 2.25 if ax != "y" else p[2])
    F = {
        "x": ([(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], (-1, 0, 0), "x"),
        "X": ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (1, 0, 0), "x"),
        "y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), "y"),
        "Y": ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0), "y"),
        "z": ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1), "z"),
        "Z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), "z"),
    }
    for k in faces:
        ps, n, ax = F[k]
        mb.poly(ps, [mb.uv(cell, so(p, ax), to(p, ax)) for p in ps], n)


def cbox(mb, lo, hi, c, cell, front="Z", st=None):
    """A box with its front edges chamfered by c (front: Z = +z face, z =
    -z face): front face, four bevels, four sides. st(p) -> (s, t)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    sgn = 1 if front == "Z" else -1
    zf, zb = (z1, z0) if sgn > 0 else (z0, z1)
    zc = zf - sgn * c
    st = st or (lambda p: ((p[0] - x0) / max(x1 - x0, 1e-6), 1.0 - (p[1] - y0) / max(y1 - y0, 1e-6)))
    U = lambda ps: [mb.uv(cell, *st(p)) for p in ps]
    fr = [(x0 + c, y0 + c, zf), (x1 - c, y0 + c, zf), (x1 - c, y1 - c, zf), (x0 + c, y1 - c, zf)]
    ed = [(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)]
    bk = [(x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb)]
    mb.poly(fr, U(fr), (0, 0, sgn))
    outs = [(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)]
    for k in range(4):
        k1 = (k + 1) % 4
        q = [fr[k], ed[k], ed[k1], fr[k1]]
        o = Vector(outs[k]) + Vector((0, 0, sgn))
        mb.poly(q, U(q), tuple(o))
        q2 = [ed[k], bk[k], bk[k1], ed[k1]]
        mb.poly(q2, U(q2), outs[k])


def cyl(mb, a, b, r, n, cell, caps=(True, True), s0=0.0, s1=1.0, t0=0.0, t1=1.0, rot=0.0):
    """A cylinder from point a to b (radius r, n sides)."""
    a = Vector(a)
    b = Vector(b)
    ax = (b - a).normalized()
    up = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(up).normalized()
    w = ax.cross(u).normalized()
    ra, rb = [], []
    for j in range(n):
        an = 2 * math.pi * j / n + rot
        d = u * math.cos(an) + w * math.sin(an)
        ra.append(tuple(a + d * r))
        rb.append(tuple(b + d * r))
    ia = [mb.vert(p) for p in ra]
    ib = [mb.vert(p) for p in rb]
    for j in range(n):
        j1 = (j + 1) % n
        an = 2 * math.pi * (j + 0.5) / n + rot
        o = u * math.cos(an) + w * math.sin(an)
        mb.face([ia[j], ia[j1], ib[j1], ib[j]],
                [mb.uv(cell, s0 + (s1 - s0) * j / n, t0), mb.uv(cell, s0 + (s1 - s0) * (j + 1) / n, t0),
                 mb.uv(cell, s0 + (s1 - s0) * (j + 1) / n, t1), mb.uv(cell, s0 + (s1 - s0) * j / n, t1)], tuple(o))
    for cap, ring, o in ((caps[0], ra, -ax), (caps[1], rb, ax)):
        if cap:
            ids = [mb.vert(p) for p in ring]
            mb.face(ids, [mb.uv(cell, 0.5 + 0.4 * math.cos(2 * math.pi * j / n), 0.5 + 0.4 * math.sin(2 * math.pi * j / n)) for j in range(n)], tuple(o))


def sweep(mb, path, section, cell, caps=True, t_len=1.0):
    """A tube along `path` (Godot points) with a 2D `section` [(u, v)] in the
    plane across it (u along `side`, v along the path's normal)."""
    P = [Vector(p) for p in path]
    rings = []
    for k, p in enumerate(P):
        if k == 0:
            tg = (P[1] - P[0]).normalized()
        elif k == len(P) - 1:
            tg = (P[-1] - P[-2]).normalized()
        else:
            tg = ((P[k + 1] - P[k]).normalized() + (P[k] - P[k - 1]).normalized()).normalized()
        ref = Vector((0, 1, 0)) if abs(tg.y) < 0.95 else Vector((1, 0, 0))
        nrm = tg.cross(ref).normalized()
        bi = nrm.cross(tg).normalized()
        rings.append([tuple(p + nrm * su + bi * sv) for su, sv in section])
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    n = len(section)
    ids = [[mb.vert(p) for p in r] for r in rings]
    for i in range(len(P) - 1):
        for j in range(n):
            j1 = (j + 1) % n
            c = (Vector(rings[i][j]) + Vector(rings[i][j1]) + Vector(rings[i + 1][j]) + Vector(rings[i + 1][j1])) / 4
            o = c - (P[i] + P[i + 1]) / 2
            mb.face([ids[i][j], ids[i][j1], ids[i + 1][j1], ids[i + 1][j]],
                    [mb.uv(cell, j / n, L[i] / L[-1] * t_len), mb.uv(cell, (j + 1) / n, L[i] / L[-1] * t_len),
                     mb.uv(cell, (j + 1) / n, L[i + 1] / L[-1] * t_len), mb.uv(cell, j / n, L[i + 1] / L[-1] * t_len)], tuple(o))
    if caps:
        for k, sg in ((0, -1), (len(P) - 1, 1)):
            tg = (P[1] - P[0]) if k == 0 else (P[-1] - P[-2])
            ids2 = [mb.vert(p) for p in rings[k]]
            mb.face(ids2, [mb.uv(cell, 0.5, 0.5) for _ in ids2], tuple(tg.normalized() * sg))


# ================================================================== maps ===

def rd(mid, kind, size=None, mode="RGB"):
    p = os.path.join(SRC, mid, "%s_1K-JPG_%s.jpg" % (mid, kind))
    im = Image.open(p).convert(mode)
    if size:
        im = im.resize(size, Image.LANCZOS)
    a = np.asarray(im, np.float64) / 255
    return a if mode != "L" else a[:, :, None]


def lin(a):
    return np.power(np.clip(a, 0, 1), 2.2)


def srgb(a):
    return np.power(np.clip(a, 0, 1), 1 / 2.2)


def tiled(a, w, h, scale_px, rot=False):
    """Source map a (H x W x c) resampled to scale_px per tile, rotated 90
    degrees if asked, tiled to fill w x h."""
    if rot:
        a = np.rot90(a)
    c = a.shape[2]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8).squeeze() if c == 1 else (np.clip(a, 0, 1) * 255).astype(np.uint8))
    im = im.resize((scale_px, scale_px), Image.LANCZOS)
    t = np.asarray(im, np.float64) / 255
    if t.ndim == 2:
        t = t[:, :, None]
    reps = (h // scale_px + 1, w // scale_px + 1, 1)
    return np.tile(t, reps)[:h, :w]


def flatten_n(nm, k):
    """Normal map strength k (0 flat .. 1 as is)."""
    out = nm.copy()
    out[:, :, 0] = 0.5 + (nm[:, :, 0] - 0.5) * k
    out[:, :, 1] = 0.5 + (nm[:, :, 1] - 0.5) * k
    return out


def noise(h, w, scale, seed, octaves=4):
    """Smooth value noise 0..1 (h x w)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w))
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        gs = max(2, int(scale * (2 ** o)))
        g = rng.random((gs + 1, gs + 1))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(im, np.float64) / 255 * amp
        tot += amp
        amp *= 0.5
    return acc / tot


class Atlas:
    def __init__(self, size):
        self.n = size
        self.alb = np.ones((size, size, 3)) * 0.5
        self.a = np.zeros((size, size))
        self.nr = np.zeros((size, size, 3))
        self.nr[:, :, 0] = 0.5
        self.nr[:, :, 1] = 0.5
        self.nr[:, :, 2] = 0.6

    def put(self, cell, alb, nr, paint=0.0):
        x, y, w, h = cell
        self.alb[y:y + h, x:x + w] = alb[:h, :w]
        self.nr[y:y + h, x:x + w] = nr[:h, :w]
        self.a[y:y + h, x:x + w] = paint if np.isscalar(paint) else paint[:h, :w]

    def grid(self, cell):
        """s, t (0..1) of every pixel of a cell."""
        x, y, w, h = cell
        s, t = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
        return s, t

    def mul(self, cell, k):
        x, y, w, h = cell
        self.alb[y:y + h, x:x + w] *= k[:, :, None] if k.ndim == 2 else k

    def save(self, name, alpha=False):
        os.makedirs(OUT, exist_ok=True)
        a8 = (np.clip(self.alb, 0, 1) * 255 + 0.5).astype(np.uint8)
        n8 = (np.clip(self.nr, 0, 1) * 255 + 0.5).astype(np.uint8)
        if alpha:
            m8 = (np.clip(self.a, 0, 1) * 255 + 0.5).astype(np.uint8)
            p = os.path.join(OUT, name + "_alb.webp")
            Image.fromarray(np.dstack([a8, m8]), "RGBA").save(p, quality=90, method=6)
        else:
            p = os.path.join(OUT, name + "_alb.jpg")
            Image.fromarray(a8, "RGB").save(p, quality=88)
        write_import(p)
        q = os.path.join(OUT, name + "_nrm.jpg")
        Image.fromarray(n8, "RGB").save(q, quality=92)
        write_import(q)
        print("  maps", p, os.path.getsize(p), q, os.path.getsize(q))


def write_import(path):
    """Godot .import: VRAM compressed with mipmaps (the _nrm maps aren't
    flagged as normal maps: their blue channel is the roughness)."""
    params = {"compress/mode": 2, "compress/normal_map": 2, "mipmaps/generate": "true",
              "process/fix_alpha_border": "true", "process/size_limit": 0, "detect_3d/compress_to": 0}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in params.items():
            f.write(f"{k}={v}\n")


def material_maps(mid, w, h, px_per_tile, rot=False, nk=1.0, rough_add=0.0, ao_k=0.6):
    """An ambientCG material as (albedo sRGB, nrm) arrays of w x h."""
    c = rd(mid, "Color")
    n = rd(mid, "NormalGL")
    r = rd(mid, "Roughness", mode="L")
    alb = tiled(c, w, h, px_per_tile, rot)
    try:
        ao = tiled(rd(mid, "AmbientOcclusion", mode="L"), w, h, px_per_tile, rot)
        alb = srgb(lin(alb) * (1 - ao_k + ao_k * ao))
    except FileNotFoundError:
        pass
    nm = flatten_n(tiled(n, w, h, px_per_tile, rot), nk)
    if rot:
        # (a quarter turn: the tangent x and y swap; OpenGL y up)
        nm = nm[:, :, [1, 0, 2]].copy()
        nm[:, :, 1] = 1.0 - nm[:, :, 1]
    rr = np.clip(tiled(r, w, h, px_per_tile, rot)[:, :, 0] + rough_add, 0.04, 1)
    return alb, np.dstack([nm[:, :, 0], nm[:, :, 1], rr])


def neutral(alb, mean=0.9, keep=0.55):
    """A colour map made a neutral grey of `mean` (sRGB), keeping `keep` of
    its own light/dark variation: a tint multiplies it in the shader."""
    l = alb.mean(2)
    v = (l - l.mean()) * keep
    g = np.clip(mean + v, 0, 1)
    return np.dstack([g, g, g])


def export(obs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_materials="EXPORT", export_image_format="NONE", export_texcoords=True,
                              export_normals=True, export_vertex_color="NONE", export_yup=True)
    print("exported", path, os.path.getsize(path), "bytes")


def tris_of(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def report(ob):
    co = np.array([v.co[:] for v in ob.data.vertices])
    s = co.max(0) - co.min(0)
    print("  %-14s tris %5d  size x %.3f  y(depth) %.3f  z(up) %.3f m" % (ob.name, tris_of(ob), s[0], s[1], s[2]))


# ============================================================ office bin ===

def office_bin():
    """A round office wastebasket, ~30 L: 0.38 m tall, 0.378 m across the
    rolled rim, 0.28 m at the foot ring, 5 mm walls, moulded in grey
    plastic (ambientCG Plastic018B). A black liner (Plastic012A) is folded
    down over the rim round part of it and has slipped in elsewhere, so
    the rim's roll and the wall's thickness show there."""
    reset()
    A = 512
    BIN = (0, 0, 512, 320)
    BAG = (0, 320, 512, 192)
    N = 16
    mb = MB(A)
    prof = [(0.000, 0.009), (0.120, 0.009), (0.129, 0.0), (0.1405, 0.016), (0.1715, 0.338), (0.1775, 0.344),
            (0.1865, 0.354), (0.1880, 0.366), (0.1835, 0.377), (0.1765, 0.3805), (0.1700, 0.377), (0.1640, 0.33),
            (0.1600, 0.27)]
    lathe(mb, prof, N, BIN)
    # The liner: the fold goes over the rim on about 60 % of it.
    def fold(a):
        d = math.cos(a - 0.6)
        return float(np.clip((d + 0.35) / 0.6, 0.0, 1.0)) ** 1.5
    folded = [(0.1795, 0.300), (0.1835, 0.342), (0.1925, 0.364), (0.1820, 0.3845), (0.1655, 0.370),
              (0.1520, 0.230), (0.1150, 0.060), (0.0, 0.040)]
    slipped = [(0.1600, 0.336), (0.1615, 0.341), (0.1625, 0.344), (0.1630, 0.3455), (0.1610, 0.332),
               (0.1520, 0.230), (0.1150, 0.060), (0.0, 0.040)]
    rng = np.random.default_rng(31)
    wr = rng.normal(0, 1, (len(folded), N))
    rings = []
    for i in range(len(folded)):
        ring = []
        for j in range(N):
            a = 2 * math.pi * j / N
            f = fold(a)
            r = slipped[i][0] + (folded[i][0] - slipped[i][0]) * f
            y = slipped[i][1] + (folded[i][1] - slipped[i][1]) * f
            # wrinkles: the loose fold hangs unevenly, the bag sags inside
            if i == 0:
                y += 0.006 * wr[i, j] * f
                r += 0.002 * abs(wr[i, j])
            elif i in (5, 6):
                r += 0.006 * wr[i, j]
                y += 0.004 * wr[i, j]
            elif i in (1, 4):
                r += 0.0015 * wr[i, j]
            ring.append((r * math.cos(a), y, r * math.sin(a)))
        rings.append(ring)
    ts, _ = prof_t(folded)

    def bag_out(i, j):
        (r0, y0), (r1, y1) = folded[i], folded[i + 1]
        o = (y1 - y0, -(r1 - r0))
        a = 2 * math.pi * (j + 0.5) / N
        return (o[0] * math.cos(a), o[1], o[0] * math.sin(a))
    loft(mb, rings, BAG, lambda j, n: j / n, lambda i: ts[i], bag_out)
    ob = mb.build("office_bin", sharp=50)
    report(ob)

    # --- maps
    at = Atlas(A)
    alb, nr = material_maps("Plastic018B", 512, 320, 400, nk=0.8)
    s, t = at.grid(BIN)
    bt, blen = prof_t(prof)
    # profile position of each texel row -> height, and which part
    ys = np.interp(t, bt, [p[1] for p in prof])
    k = np.ones_like(t)
    inside = t > bt[10]
    under = t < bt[3]
    k *= np.where(under, 0.35, 1.0)
    k *= np.where(inside, 0.55 - 0.25 * (t - bt[10]) / (1 - bt[10]), 1.0)
    # the floor's contact darkening, and grime low down
    k *= np.where(~inside & ~under, 0.72 + 0.28 * np.clip(ys / 0.12, 0, 1), 1.0)
    # under the liner's fold: a soft shadow band where it's folded down
    fs = np.array([fold(2 * math.pi * x) for x in s[0]])[None, :]
    band = np.exp(-((ys - 0.296) / 0.012) ** 2) * fs * (~inside)
    k *= 1 - 0.45 * band
    # scuffs and handling marks near the rim
    sc = noise(320, 512, 6, 5)
    k *= 1 - 0.12 * np.clip((sc - 0.55) * 4, 0, 1)
    a2 = srgb(lin(alb) * np.array([1.0, 0.99, 0.965]) * k[:, :, None])
    at.put(BIN, a2, nr)
    alb2, nr2 = material_maps("Plastic012A", 512, 192, 300, nk=1.0, rough_add=-0.08)
    s2, t2 = at.grid(BAG)
    k2 = np.ones_like(t2)
    k2 *= np.where(t2 > ts[4], 0.75 - 0.45 * (t2 - ts[4]) / (1 - ts[4]), 1.0)
    # creases: streaky light/dark along the bag's height
    cr = noise(192, 512, 9, 8, 3)
    k2 *= 0.85 + 0.3 * cr
    at.put(BAG, srgb(lin(alb2) * 0.8 * k2[:, :, None]), nr2)
    at.save("office_bin")
    export([ob], os.path.join(OUT, "office_bin.glb"))


# ============================================================ mop bucket ===

def mop_bucket():
    """A 35 qt (33 L) commercial mop bucket, moulded yellow (ambientCG
    Plastic016A), on four 3 in swivel castors, with a side-press wringer
    across its back end (a trough with a press plate, its lever handle up to
    0.92 m with a black grip), steel (Metal009) pivots and handle. Murky
    water in it. Long axis +x (0.56 m over the rim), 0.37 m wide."""
    reset()
    A = 512
    TUB = (0, 0, 512, 300)
    WRG = (0, 300, 256, 212)
    MET = (256, 300, 128, 106)
    BLK = (384, 300, 128, 106)
    WAT = (256, 406, 256, 106)
    mb = MB(A)
    # Tub: rounded-rectangle sections from the underside up over the rim
    # and down inside to the water.
    secs = [  # (half x, half z, corner r, y)
        (0.170, 0.110, 0.045, 0.100),
        (0.196, 0.132, 0.055, 0.094),
        (0.206, 0.141, 0.060, 0.110),
        (0.231, 0.161, 0.070, 0.300),
        (0.236, 0.165, 0.071, 0.330),
        (0.243, 0.172, 0.074, 0.352),
        (0.257, 0.185, 0.078, 0.362),
        (0.258, 0.186, 0.078, 0.388),
        (0.244, 0.172, 0.074, 0.393),
        (0.238, 0.166, 0.072, 0.372),
        (0.229, 0.158, 0.069, 0.262),
    ]
    rings = [ring_rr(hx, hz, r, y) for hx, hz, r, y in secs]
    n = len(rings[0])
    plen = [0.0]
    for a, b in zip(secs, secs[1:]):
        plen.append(plen[-1] + math.hypot(b[0] - a[0], b[3] - a[3]))
    tt = [x / plen[-1] for x in plen]

    def tub_out(i, j):
        p = Vector(rings[i][j]) + Vector(rings[i][(j + 1) % n])
        rad = Vector((p.x, 0, p.z)).normalized()
        d0 = (secs[i + 1][0] - secs[i][0], secs[i + 1][3] - secs[i][3])
        o = (d0[1], -d0[0])
        return tuple(rad * o[0] + Vector((0, o[1], 0)))
    loft(mb, rings, TUB, lambda j, n_: j / n_, lambda i: tt[i], tub_out)
    # underside and water: fans
    for ring, y, cell, up in ((rings[0], 0.100, TUB, -1), (rings[-1], 0.262, WAT, 1)):
        c = mb.vert((0, y, 0))
        ids = [mb.vert(p) for p in ring]
        for j in range(n):
            j1 = (j + 1) % n
            pa, pb = ring[j], ring[j1]
            if cell == WAT:
                uv = [mb.uv(cell, 0.5, 0.5), mb.uv(cell, 0.5 + pa[0] / 0.5, 0.5 + pa[2] / 0.34),
                      mb.uv(cell, 0.5 + pb[0] / 0.5, 0.5 + pb[2] / 0.34)]
            else:
                uv = [mb.uv(cell, 0.5, 0.985), mb.uv(cell, j / n, 0.985), mb.uv(cell, (j + 1) / n, 0.985)]
            mb.face([c, ids[j], ids[j1]], uv, (0, up, 0))
    # Castors: swivel plate, fork, wheel (3 in), under each corner.
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * 0.150, sz * 0.090
            box(mb, (cx - 0.024, 0.088, cz - 0.024), (cx + 0.024, 0.094, cz + 0.024), MET, faces="xXzZy",
                s_of=lambda p, ax: 0.5, t_of=lambda p, ax: 0.5)
            for fz in (-1, 1):
                box(mb, (cx - 0.018, 0.040, cz + fz * 0.016 - 0.0025), (cx + 0.022, 0.088, cz + fz * 0.016 + 0.0025),
                    MET, faces="xXzZ", s_of=lambda p, ax: (p[0] - cx) * 4 + 0.5, t_of=lambda p, ax: p[1] * 8)
            cyl(mb, (cx + 0.006, 0.038, cz - 0.0125), (cx + 0.006, 0.038, cz + 0.0125), 0.038, 12, BLK)
    # Wringer: a trough across the back end, hooked over the rim, the
    # press plate inside, side frames, the lever pivot and handle.
    xa, xb = 0.040, 0.250            # top of the trough (x)
    xc, xd = 0.075, 0.215            # its bottom, down in the bucket
    zh = 0.128
    yt, yb = 0.600, 0.300
    W = lambda p, ax: (p[2] / 0.3 + 0.5) if ax == "x" else (p[0] / 0.3)
    Tt = lambda p, ax: 1.0 - (p[1] - 0.25) / 0.4 if ax != "y" else p[2] / 0.3 + 0.5
    outer = [(xa, yt), (xb, yt), (xd, yb), (xc, yb)]
    # front/back (x) slopes and the sides (z), outside then inside
    for th, sgn in ((0.0, 1), (0.008, -1)):
        q = [(xa + th, yt, -zh + th), (xa + th, yt, zh - th), (xc + th, yb + th, zh - th), (xc + th, yb + th, -zh + th)]
        mb.poly(q, [mb.uv(WRG, *[W(p, "x"), Tt(p, "x")]) for p in q], (-1 * sgn, -0.1 * sgn, 0))
        q = [(xb - th, yt, zh - th), (xb - th, yt, -zh + th), (xd - th, yb + th, -zh + th), (xd - th, yb + th, zh - th)]
        mb.poly(q, [mb.uv(WRG, *[W(p, "x"), Tt(p, "x")]) for p in q], (1 * sgn, -0.1 * sgn, 0))
        for sz in (-1, 1):
            z = sz * (zh - th)
            q = [(xa + th, yt, z), (xb - th, yt, z), (xd - th, yb + th, z), (xc + th, yb + th, z)]
            mb.poly(q, [mb.uv(WRG, *[W(p, "z"), Tt(p, "z")]) for p in q], (0, 0, sz * sgn))
        q = [(xc + th, yb + th, -zh + th), (xd - th, yb + th, -zh + th), (xd - th, yb + th, zh - th), (xc + th, yb + th, zh - th)]
        mb.poly(q, [mb.uv(WRG, p[0] / 0.3, p[2] / 0.3 + 0.5) for p in q], (0, -sgn, 0))
    # top lip of the trough
    for (p0, p1, o) in (((xa, -zh), (xa, zh), (-1, 0, 0)), ((xb, zh), (xb, -zh), (1, 0, 0))):
        pass
    for z0, z1 in ((-zh, -zh + 0.008), (zh - 0.008, zh)):
        q = [(xa, yt, z0), (xb, yt, z0), (xb, yt, z1), (xa, yt, z1)]
        mb.poly(q, [mb.uv(WRG, p[0] / 0.3, 0.02 + (p[2] - z0) * 2) for p in q], (0, 1, 0))
    for x0, x1 in ((xa, xa + 0.008), (xb - 0.008, xb)):
        q = [(x0, yt, -zh), (x1, yt, -zh), (x1, yt, zh), (x0, yt, zh)]
        mb.poly(q, [mb.uv(WRG, (p[0] - x0) * 2, 0.02 + p[2] / 0.3 + 0.5) for p in q], (0, 1, 0))
    # hooks over the rim, front and back of the trough
    for sz in (-1, 1):
        box(mb, (xa - 0.010, 0.372, sz * 0.172 - 0.018), (xb + 0.006, 0.405, sz * 0.172 + 0.018), WRG, faces="xXYzZ",
            s_of=lambda p, ax: 0.6 + p[0], t_of=lambda p, ax: 0.9)
        # side frame from the hook up to the pivot
        box(mb, (xb - 0.030, 0.405, sz * 0.150 - 0.008), (xb + 0.006, 0.640, sz * 0.150 + 0.008), WRG, faces="xXYzZ",
            s_of=lambda p, ax: 0.8 + (p[0] - xb) * 2, t_of=lambda p, ax: 1.0 - (p[1] - 0.25) / 0.4)
    # press plate inside, at the front of the trough
    q = [(xa + 0.03, 0.58, -0.11), (xa + 0.03, 0.58, 0.11), (xc + 0.02, 0.33, 0.11), (xc + 0.02, 0.33, -0.11)]
    mb.poly(q, [mb.uv(WRG, 0.75, 0.75)] * 4, (1, 0.2, 0))
    # pivot rod, the lever's yoke and the handle
    cyl(mb, (xb - 0.012, 0.625, -0.165), (xb - 0.012, 0.625, 0.165), 0.008, 8, MET)
    for sz in (-1, 1):
        sweep(mb, [(xb - 0.012, 0.625, sz * 0.150), (xb - 0.030, 0.700, sz * 0.090), (xb - 0.055, 0.760, 0.0)],
              [(0.006, 0.006), (-0.006, 0.006), (-0.006, -0.006), (0.006, -0.006)], MET, caps=False)
    hx0, hy0 = xb - 0.055, 0.760
    hx1, hy1 = xb - 0.110, 0.930
    cyl(mb, (hx0, hy0, 0.0), (hx0 + (hx1 - hx0) * 0.7, hy0 + (hy1 - hy0) * 0.7, 0.0), 0.0115, 8, MET, caps=(True, False))
    cyl(mb, (hx0 + (hx1 - hx0) * 0.62, hy0 + (hy1 - hy0) * 0.62, 0.0), (hx1, hy1, 0.0), 0.0165, 8, BLK)
    ob = mb.build("mop_bucket", sharp=40)
    report(ob)

    # --- maps
    at = Atlas(A)
    alb, nr = material_maps("Plastic016A", 512, 300, 360, nk=0.7, rough_add=0.08)
    s, t = at.grid(TUB)
    ys = np.interp(t, tt, [x[3] for x in secs])
    k = np.ones_like(t)
    inside = t > tt[8]
    k *= np.where(t < tt[1], 0.3, 1.0)
    k *= np.where(inside, 0.5, 1.0)
    # grime: scuffed low, a dirty tide line inside, drips down the outside
    k *= np.where(~inside & (t > tt[1]), 0.78 + 0.22 * np.clip((ys - 0.09) / 0.12, 0, 1), 1.0)
    dn = noise(300, 512, 7, 12)
    drip = np.clip((noise(300, 512, 24, 13, 2) - 0.62) * 5, 0, 1) * (~inside) * (ys > 0.2)
    k *= 1 - 0.18 * drip - 0.12 * np.clip((dn - 0.5) * 3, 0, 1)
    tint = np.where(inside[:, :, None], np.array([0.75, 0.72, 0.6]), 1.0)
    a2 = srgb(lin(alb) * tint * k[:, :, None])
    # scratches from Plastic018B's scratch detail, faint
    scr = material_maps("Plastic018B", 512, 300, 300)[0].mean(2)
    a2 = np.clip(a2 + (scr - scr.mean())[:, :, None] * 0.25, 0, 1)
    at.put(TUB, a2, nr)
    alb2, nr2 = material_maps("Plastic016A", 256, 212, 300, nk=0.7, rough_add=0.1)
    s2, t2 = at.grid(WRG)
    k2 = 0.85 + 0.15 * noise(212, 256, 5, 14)
    # the trough's slots (vertical drain slots moulded in the sides)
    slots = ((np.mod(s2 * 14, 1.0) < 0.28) & (t2 > 0.25) & (t2 < 0.7) & (s2 > 0.1) & (s2 < 0.9))
    k2 = k2 * np.where(slots, 0.25, 1.0)
    at.put(WRG, srgb(lin(alb2) * np.array([1.0, 0.97, 0.9]) * k2[:, :, None]), nr2)
    alb3, nr3 = material_maps("Metal009", 128, 106, 200)
    at.put(MET, alb3, nr3)
    alb4, nr4 = material_maps("Plastic006", 128, 106, 200, rough_add=0.25)
    at.put(BLK, srgb(lin(alb4) + 0.012), nr4)
    # water: murky, a little scum
    w = noise(106, 256, 4, 21)
    wc = np.dstack([0.20 + 0.06 * w, 0.19 + 0.05 * w, 0.15 + 0.04 * w])
    wn = np.dstack([np.full_like(w, 0.5), np.full_like(w, 0.5), 0.08 + 0.1 * w])
    at.put(WAT, wc, wn)
    at.save("mop_bucket")
    export([ob], os.path.join(OUT, "mop_bucket.glb"))


# ============================================================== door kit ===

# Atlas cells (1024): paint on steel (a = 1: the tint goes here), paint on
# wood, then brushed steel, black rubber/plastic, wired glass, concrete.
DK = 1024
STEEL = (0, 0, 512, 1024)
WOOD = (512, 0, 256, 1024)
METAL = (768, 0, 256, 256)
DARK = (768, 256, 256, 256)
GLASS = (768, 512, 256, 256)
CONC = (768, 768, 256, 256)

FACE = 2 * IN              # frame face
STOP = 0.625 * IN          # stop height
RAB = 1.9375 * IN          # rabbet depth
LEAF = 1.75 * IN           # leaf thickness
ZF = 0.065                 # frame face, proud of the wall
CLR = 0.003                # leaf clearance at the frame
UNDER = 0.019              # undercut (3/4 in)
AXZ = ZF - 0.0016 + 0.004  # hinge axis: just proud of the leaf's pull face
HT = 84 * IN               # frame opening height (rabbet)


def frame(name, xr, hr, prof, cell=STEEL, strike=False, extras=None, close_back=True):
    """A frame swept round an opening (half width xr to the rabbet, height
    hr) with profile prof [(o, z)]: o out from the rabbet line, z out from
    the wall. Mitred at the head."""
    mb = MB(DK)
    pts = prof + ([prof[0]] if close_back else [])
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    kps = 1.0 / (512 / DK * DK / 1.82)   # profile metres -> s
    kps = 1.0 / 0.91                      # (the cell is ~0.91 m across)

    def P(member, o, z, y_or_x):
        if member == "L":
            return (-(xr + o), y_or_x, z)
        if member == "R":
            return ((xr + o), y_or_x, z)
        return (y_or_x, hr + o, z)
    for member in ("L", "H", "R"):
        for k in range(len(pts) - 1):
            (o0, z0), (o1, z1) = pts[k], pts[k + 1]
            if member == "H":
                a0, a1 = -(xr + o0), (xr + o0)
                b0, b1 = -(xr + o1), (xr + o1)
                q = [P("H", o0, z0, a0), P("H", o0, z0, a1), P("H", o1, z1, b1), P("H", o1, z1, b0)]
                uv = [mb.uv(cell, 0.5 + p[0] / 2.0, 0.004 + (L[k] if i < 2 else L[k + 1]) * 0.45) for i, p in enumerate(q)]
                d = (o1 - o0, z1 - z0)
                o = (0.0, -d[1], d[0])   # left of travel, in (y=o, z)
                # orient: for the head, o grows upwards
                out = (0.0, z1 - z0, -(o1 - o0))
            else:
                top0 = hr + o0
                top1 = hr + o1
                q = [P(member, o0, z0, 0.0), P(member, o0, z0, top0), P(member, o1, z1, top1), P(member, o1, z1, 0.0)]
                sx = 1 if member == "R" else -1
                uv = [mb.uv(cell, 0.02 + (L[k] if i < 2 else L[k + 1]) * kps, 1.0 - p[1] / 2.25) for i, p in enumerate(q)]
                out = (sx * (z1 - z0), 0.0, -(o1 - o0))
            mb.poly(q, uv, out)
    if strike:
        # strike plate on the latch jamb's rabbet soffit, at 40 in
        x = xr - 0.0005
        z0, z1 = ZF - RAB + 0.006, ZF - 0.006
        q = [(x, 0.955, z0), (x, 0.955, z1), (x, 1.07, z1), (x, 1.07, z0)]
        mb.poly(q, [mb.uv(METAL, 0.1 + (p[2] - z0) * 8, 0.1 + (p[1] - 0.955) * 6) for p in q], (-1, 0, 0))
        q = [(x - 0.0004, 0.995, z0 + 0.012), (x - 0.0004, 0.995, z0 + 0.03), (x - 0.0004, 1.03, z0 + 0.03), (x - 0.0004, 1.03, z0 + 0.012)]
        mb.poly(q, [mb.uv(DARK, 0.5, 0.5)] * 4, (-1, 0, 0))
        # rubber silencers on the stop
        for y in (0.5, 1.2, 1.9):
            zs = ZF - RAB + 0.0006
            q = [(x - 0.004, y, zs), (x - 0.012, y, zs), (x - 0.012, y + 0.008, zs), (x - 0.004, y + 0.008, zs)]
            mb.poly(q, [mb.uv(DARK, 0.3, 0.3)] * 4, (0, 0, 1))
    if extras:
        extras(mb)
    return mb


# Hollow metal frame profiles [(o, z)]: o out from the rabbet line, z out of
# the wall. Single rabbet, the stop behind the leaf (the leaf swings out,
# towards +z), the back closed so it reads from any side.
P_SURF = [(0.0035, 0.0), (FACE + 0.0035, 0.0), (FACE, ZF - 0.0125), (FACE - 0.002, ZF), (0.0025, ZF),
          (0.0, ZF - 0.0025), (0.0, ZF - RAB), (-STOP, ZF - RAB), (-STOP, 0.0005)]
# cased opening: no stop
P_CASED = [(0.0035, 0.0), (FACE + 0.0035, 0.0), (FACE, ZF - 0.0125), (FACE - 0.002, ZF), (0.0025, ZF),
           (0.0, ZF - 0.0025), (0.0, 0.0005)]


def p_wrap(z_front, z_back, stop_back=True):
    """A frame wrapping a wall from z_back to z_front: faces both sides, the
    leaf in the front rabbet, the stop behind it."""
    zs = z_front - RAB
    # (listed the same way round as P_SURF, so the faces face outwards)
    return list(reversed([(0.0, z_front - 0.002), (0.002, z_front), (FACE - 0.002, z_front), (FACE, z_front - 0.002),
            (FACE, z_back + 0.002), (FACE - 0.002, z_back), (-STOP + 0.002, z_back), (-STOP, z_back + 0.002),
            (-STOP, zs), (0.0, zs)]))


def hinges(mb, y_list, x=0.0, z=0.0):
    """4-1/2 in hinge barrels round the axis (x, z), with button tips."""
    for y0 in y_list:
        prof = [(0.0, y0 - 0.006), (0.0045, y0 - 0.006), (0.008, y0 - 0.001), (0.008, y0 + 4.5 * IN + 0.001),
                (0.0045, y0 + 4.5 * IN + 0.006), (0.0, y0 + 4.5 * IN + 0.006)]
        ids = lathe(mb, prof, 8, METAL, t_range=(0.1, 0.9))
        # (lathe is round the y axis at 0, 0: shift those verts)
        for row in ids:
            for i in set(row):
                p = mb.v[i]
                mb.v[i] = (p[0] + x, p[1], p[2] + z)


def hinge_ys(top):
    """Hinge bottoms: 10 in from the floor, 5 in down from the head, one
    between (US practice for a 7 ft door)."""
    a = 10 * IN
    c = top - 5 * IN - 4.5 * IN
    return [a, (a + c) / 2, c]


def leaf_slab(mb, w, top, cell, x0=0.0015, zp=-0.004, lite=None, panels=None):
    """The leaf: x from x0 to x0 + w (the hinge axis at 0), y from the
    undercut to top, pull face at z = zp, push face LEAF behind it. Edges
    eased 1.5 mm. lite = (cx, cy, size): a vision panel's opening. panels:
    raised panels [(x0, y0, x1, y1)] on both faces."""
    c = 0.0015
    xa, xb = x0, x0 + w
    ya, yb = UNDER, top
    zf, zb = zp, zp - LEAF
    S = lambda p: ((p[0] - xa) / w, 1.0 - p[1] / 2.25)
    U = lambda ps: [mb.uv(cell, *S(p)) for p in ps]
    # faces split round any opening/panels as a grid
    xs = [xa + c, xb - c]
    ys = [ya + c, yb - c]
    holes = []
    if lite:
        cx, cy, sz = lite
        h = sz / 2
        xs += [cx - h, cx + h]
        ys += [cy - h, cy + h]
        holes.append((cx - h, cy - h, cx + h, cy + h))
    for pnl in panels or []:
        xs += [pnl[0], pnl[2]]
        ys += [pnl[1], pnl[3]]
    xs = sorted(set(round(v, 5) for v in xs))
    ys = sorted(set(round(v, 5) for v in ys))
    hole_set = list(holes) + [tuple(p) for p in (panels or [])]
    for z, sg in ((zf, 1), (zb, -1)):
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                mx, my = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                if any(h[0] < mx < h[2] and h[1] < my < h[3] for h in hole_set):
                    continue
                q = [(xs[i], ys[j], z), (xs[i + 1], ys[j], z), (xs[i + 1], ys[j + 1], z), (xs[i], ys[j + 1], z)]
                mb.poly(q, U(q), (0, 0, sg))
        # eased edges
        fr = [(xa + c, ya + c, z), (xb - c, ya + c, z), (xb - c, yb - c, z), (xa + c, yb - c, z)]
        ed = [(xa, ya, z - sg * c), (xb, ya, z - sg * c), (xb, yb, z - sg * c), (xa, yb, z - sg * c)]
        outs = [(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)]
        for k in range(4):
            k1 = (k + 1) % 4
            q = [fr[k], ed[k], ed[k1], fr[k1]]
            mb.poly(q, U(q), tuple(Vector(outs[k]) + Vector((0, 0, sg))))
    # the four edges
    e = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
    outs = [(0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)]
    for k in range(4):
        (ax, ay), (bx, by) = e[k], e[(k + 1) % 4]
        q = [(ax, ay, zf - c), (bx, by, zf - c), (bx, by, zb + c), (ax, ay, zb + c)]
        if k in (1, 3):
            uv = [mb.uv(cell, 0.004 + (zf - p[2]) * 1.1, 1.0 - p[1] / 2.25) for p in q]
        else:
            uv = [mb.uv(cell, (p[0] - xa) / w, 0.004 + (zf - p[2]) * 0.45) for p in q]
        mb.poly(q, uv, outs[k])
    if lite:
        x0l, y0l, x1l, y1l = holes[0]
        # the opening's liner, the glass (both ways) and the glazing beads
        sides = [((x0l, y0l), (x1l, y0l), (0, 1, 0)), ((x1l, y0l), (x1l, y1l), (-1, 0, 0)),
                 ((x1l, y1l), (x0l, y1l), (0, -1, 0)), ((x0l, y1l), (x0l, y0l), (1, 0, 0))]
        for (ax, ay), (bx, by), o in sides:
            q = [(ax, ay, zf), (bx, by, zf), (bx, by, zb), (ax, ay, zb)]
            mb.poly(q, U(q), o)
        zm = (zf + zb) / 2
        for sg in (1, -1):
            q = [(x0l, y0l, zm), (x1l, y0l, zm), (x1l, y1l, zm), (x0l, y1l, zm)]
            mb.poly(q, [mb.uv(GLASS, (p[0] - x0l) / (x1l - x0l), 1 - (p[1] - y0l) / (y1l - y0l)) for p in q], (0, 0, sg))
            bw = 0.026
            z = zf if sg > 0 else zb
            zt = z + sg * 0.004
            inner = [(x0l + 0.004, y0l + 0.004), (x1l - 0.004, y0l + 0.004), (x1l - 0.004, y1l - 0.004), (x0l + 0.004, y1l - 0.004)]
            outer = [(x0l - bw, y0l - bw), (x1l + bw, y0l - bw), (x1l + bw, y1l + bw), (x0l - bw, y1l + bw)]
            topr = [(x0l - bw + 0.006, y0l - bw + 0.006), (x1l + bw - 0.006, y0l - bw + 0.006),
                    (x1l + bw - 0.006, y1l + bw - 0.006), (x0l - bw + 0.006, y1l + bw - 0.006)]
            for k in range(4):
                k1 = (k + 1) % 4
                o = Vector(outs[k]) * -1
                q = [(inner[k][0], inner[k][1], zm + sg * 0.004), (inner[k1][0], inner[k1][1], zm + sg * 0.004),
                     (topr[k1][0], topr[k1][1], zt), (topr[k][0], topr[k][1], zt)]
                mb.poly(q, U(q), tuple(Vector((0, 0, sg)) - Vector(outs[k]) * 0.5))
                q = [(topr[k][0], topr[k][1], zt), (topr[k1][0], topr[k1][1], zt), (outer[k1][0], outer[k1][1], z), (outer[k][0], outer[k][1], z)]
                mb.poly(q, U(q), tuple(Vector((0, 0, sg)) + Vector(outs[k]) * 0.5))
    for pnl in panels or []:
        px0, py0, px1, py1 = pnl
        for z, sg in ((zf, 1), (zb, -1)):
            g = 0.012          # groove, then the panel's bevel up to its field
            dz = 0.009
            ring0 = [(px0, py0), (px1, py0), (px1, py1), (px0, py1)]
            ring1 = [(px0 + 0.004, py0 + 0.004), (px1 - 0.004, py0 + 0.004), (px1 - 0.004, py1 - 0.004), (px0 + 0.004, py1 - 0.004)]
            ring2 = [(px0 + g + 0.03, py0 + g + 0.03), (px1 - g - 0.03, py0 + g + 0.03), (px1 - g - 0.03, py1 - g - 0.03), (px0 + g + 0.03, py1 - g - 0.03)]
            zr = [z, z - sg * dz, z - sg * 0.003]
            for k in range(4):
                k1 = (k + 1) % 4
                o_in = Vector(outs[k]) * -1
                q = [(ring0[k][0], ring0[k][1], zr[0]), (ring0[k1][0], ring0[k1][1], zr[0]),
                     (ring1[k1][0], ring1[k1][1], zr[1]), (ring1[k][0], ring1[k][1], zr[1])]
                mb.poly(q, U(q), tuple(o_in + Vector((0, 0, sg)) * 0.2))
                q = [(ring1[k][0], ring1[k][1], zr[1]), (ring1[k1][0], ring1[k1][1], zr[1]),
                     (ring2[k1][0], ring2[k1][1], zr[2]), (ring2[k][0], ring2[k][1], zr[2])]
                mb.poly(q, U(q), tuple(Vector((0, 0, sg)) + Vector(outs[k]) * 0.4))
            q = [(ring2[0][0], ring2[0][1], zr[2]), (ring2[1][0], ring2[1][1], zr[2]), (ring2[2][0], ring2[2][1], zr[2]), (ring2[3][0], ring2[3][1], zr[2])]
            mb.poly(q, U(q), (0, 0, sg))


def lever(mb, cx, cy, zface, sg, toward=-1):
    """A lever handle with its rose (2-5/8 in) on a face at z = zface
    (sg: +1 the face looks +z), the lever pointing along x by `toward`,
    returning to the door (ADA)."""
    def T(p):
        return (cx + p[0] * toward, cy + p[1], zface + sg * p[2])
    sub = MB(DK)
    prof = [(0.0333, 0.0), (0.0333, 0.006), (0.028, 0.0098), (0.011, 0.0105), (0.0095, 0.050)]
    # a lathe round z: build round y then turn
    ids = lathe(sub, prof, 10, METAL, t_range=(0.0, 1.0))
    for i in range(len(sub.v)):
        x, y, z = sub.v[i]
        sub.v[i] = (x, -z, y)          # y axis -> z (out of the door)
    # lever: a rounded section along a path
    sec = [(0.0085, 0.0), (0.006, 0.0058), (-0.006, 0.0058), (-0.0085, 0.0), (-0.006, -0.0058), (0.006, -0.0058)]
    path = [(0.0, 0.0, 0.050), (0.025, 0.0, 0.058), (0.105, 0.0, 0.0595), (0.125, 0.0, 0.0525), (0.132, 0.0, 0.032)]
    sweep(sub, path, [(v, u) for u, v in sec], METAL)
    mb.merge(sub, lambda p: T((p[0], p[1], p[2])) if True else p)
    # (sweep/lathe were built in hardware space: x along the lever, z out)
    if sg < 0 or toward < 0:
        # mirrored placements flip winding: re-orient the merged faces
        _reorient_tail(mb, len(sub.f), sg * toward)


def _reorient_tail(mb, count, det):
    if det < 0:
        for k in range(len(mb.f) - count, len(mb.f)):
            idx, uvs = mb.f[k]
            mb.f[k] = (idx[::-1], uvs[::-1])


def knob(mb, cx, cy, zface, sg):
    """A round knob (2-1/4 in) on a 2-1/2 in rose."""
    sub = MB(DK)
    prof = [(0.0318, 0.0), (0.0318, 0.006), (0.026, 0.0105), (0.009, 0.012), (0.009, 0.030), (0.024, 0.040),
            (0.0285, 0.054), (0.020, 0.067), (0.0, 0.070)]
    lathe(sub, prof, 10, METAL)
    for i in range(len(sub.v)):
        x, y, z = sub.v[i]
        sub.v[i] = (x, -z, y)
    mb.merge(sub, lambda p: (cx + p[0], cy + p[1], zface + sg * p[2]))
    _reorient_tail(mb, len(sub.f), sg)


def kick_plate(mb, xa, xb, z, sg, h=10 * IN):
    """A 10 in brushed steel kick plate, 1.3 mm, bevelled edges."""
    y0 = UNDER + 0.006
    st = lambda p: ((p[0] - xa) / (xb - xa) * 0.95 + 0.02, 0.1 + (p[1] - y0) * 3.0)
    if sg > 0:
        cbox(mb, (xa, y0, z), (xb, y0 + h, z + 0.0013), 0.0012, METAL, "Z", st)
    else:
        cbox(mb, (xa, y0, z - 0.0013), (xb, y0 + h, z), 0.0012, METAL, "z", st)


def push_bar(mb, xa, xb, z, sg, y=1.0):
    """A rim exit device: mechanism case at the latch end (xb), the touch
    bar with its black insert, an end cap at the hinge end."""
    def B_(x0, x1, y0, y1, d, cell=METAL):
        st = lambda p: (0.05 + (p[0] - x0) / max(x1 - x0, 1e-6) * 0.9, 0.2 + (p[1] - y0) * 4)
        if sg > 0:
            cbox(mb, (x0, y0, z), (x1, y1, z + d), 0.007, cell, "Z", st)
        else:
            cbox(mb, (x0, y0, z - d), (x1, y1, z), 0.007, cell, "z", st)
    B_(xb - 0.21, xb - 0.01, y - 0.036, y + 0.036, 0.062)
    B_(xa + 0.07, xb - 0.21, y - 0.024, y + 0.024, 0.056)
    B_(xa + 0.01, xa + 0.07, y - 0.03, y + 0.03, 0.058)
    zq = z + sg * 0.0565
    q = [(xa + 0.09, y - 0.009, zq), (xb - 0.23, y - 0.009, zq), (xb - 0.23, y + 0.009, zq), (xa + 0.09, y + 0.009, zq)]
    mb.poly(q, [mb.uv(DARK, 0.2 + i * 0.1, 0.5) for i in range(4)], (0, 0, sg))


def closer_body(mb, top, zp, sg=1):
    """A closer on the pull face at the top, by the hinge (the arm and its
    track are separate: they move)."""
    x0, x1 = 0.035, 0.300
    y1 = top - 0.03
    y0 = y1 - 0.062
    st = lambda p: (0.05 + (p[0] - x0) * 3.2, 0.3 + (p[1] - y0) * 6)
    if sg > 0:
        cbox(mb, (x0, y0, zp), (x1, y1, zp + 0.052), 0.008, METAL, "Z", st)
    else:
        cbox(mb, (x0, y0, zp - 0.052), (x1, y1, zp), 0.008, METAL, "z", st)
    # spindle up to the arm
    cyl(mb, (0.115, y1, zp + sg * 0.030), (0.115, y1 + 0.045, zp + sg * 0.030), 0.007, 6, METAL, caps=(False, True))


ARM_Y = None   # set by door_kit (the arm's height: the head face's middle)


def door_kit():
    reset()
    obs = []
    # ---------------------------------------------------------------- frames
    xr_s = 18 * IN            # 3070
    xr_d = 34 * IN            # pair of 34 in leaves
    xr_w = 32 * IN            # 64 in cased opening (the stair entrance)
    fs = frame("frame_s", xr_s, HT, P_SURF, strike=True)
    obs.append(fs.build("frame_s", sharp=30))
    fd = frame("frame_d", xr_d, HT, P_SURF)
    obs.append(fd.build("frame_d", sharp=30))

    def stair_extras(mb):
        # grille guide channels on the jambs, and the coil hood over it
        for sx in (-1, 1):
            x0 = sx * (xr_w - 0.002)
            x1 = sx * (xr_w - 0.032)
            lo = (min(x0, x1), 0.0, 0.010)
            hi = (max(x0, x1), HT, 0.058)
            box(mb, lo, hi, STEEL, faces="xXZ", s_of=lambda p, ax: 0.6 + p[2] * 2, t_of=lambda p, ax: 1.0 - p[1] / 2.25)
        hood_lo = (-xr_w - FACE - 0.03, HT + FACE + 0.002, 0.0)
        hood_hi = (xr_w + FACE + 0.03, HT + FACE + 0.262, 0.24)
        cbox(mb, hood_lo, hood_hi, 0.01, STEEL, "Z", lambda p: (0.5 + p[0] / 2.0, 0.05 + (p[1] - HT) * 0.4))
        box(mb, hood_lo, hood_hi, STEEL, faces="y", s_of=lambda p, ax: 0.5 + p[0] / 2.0, t_of=lambda p, ax: 0.2 + p[2])
    fw = frame("frame_w", xr_w, HT, P_CASED, extras=stair_extras)
    obs.append(fw.build("frame_w", sharp=30))
    fwr = frame("frame_wrap", xr_s, HT, p_wrap(0.07, -0.07), close_back=True)
    obs.append(fwr.build("frame_wrap", sharp=30))
    # The stairwell's: through a 0.345 m wall (stairwell.gd: from -T - 0.015
    # to W0 + 0.015), a 1.1 x 2.1 m doorway with the frame 15 mm inside it;
    # a threshold across. Built mirrored (see stairwell.gd).
    xr_t = 0.535
    hr_t = 2.085

    def saddle(mb):
        cbox(mb, (-xr_t, -0.004, -0.165), (xr_t, 0.008, 0.18), 0.006, METAL, "Z", lambda p: (0.5 + p[0] / 2.4, 0.5 + p[2] * 1.5))
    ft = frame("frame_stair", xr_t, hr_t, p_wrap(0.18, -0.165), extras=saddle)
    obs.append(ft.build("frame_stair", sharp=30, mirror=True))

    # ---------------------------------------------------------------- leaves
    top = HT - CLR
    zp = -0.004               # pull face (leaf space: hinge axis at 0, 0)
    zc = zp - LEAF / 2
    lw = 2 * xr_s - 2 * CLR + 0.0015 * 0   # 3070 leaf width
    lw = 2 * xr_s - 0.0015 - CLR

    def leaf(name, w, cell=STEEL, lite=False, lever_pull=True, lever_push=True, bar=None, kick=1, closer=True,
             knobs=False, panels=None, top_=top, mirror=False):
        mb = MB(DK)
        lt = (0.0015 + w / 2 + 0.10, 60 * IN, 10 * IN) if lite else None
        leaf_slab(mb, w, top_, cell, lite=lt, panels=panels)
        hinges(mb, hinge_ys(top_ + CLR))
        xl = 0.0015 + w - 2.75 * IN          # backset 2-3/4 in
        if lever_pull:
            lever(mb, xl, 1.0, zp, 1, -1)
        if lever_push:
            lever(mb, xl, 1.0, zp - LEAF, -1, -1)
        if knobs:
            knob(mb, xl, 0.96, zp, 1)
            knob(mb, xl, 0.96, zp - LEAF, -1)
        if bar == "pull":
            push_bar(mb, 0.0015, 0.0015 + w, zp, 1)
        elif bar == "push":
            push_bar(mb, 0.0015, 0.0015 + w, zp - LEAF, -1)
        if kick:
            ka, kb = 0.0015 + 0.0125, 0.0015 + w - 0.0125
            if kick > 0:
                kick_plate(mb, ka, kb, zp, 1)
            else:
                kick_plate(mb, ka, kb, zp - LEAF, -1)
        if closer:
            closer_body(mb, top_, zp, 1)
        o = mb.build(name, sharp=40, mirror=mirror)
        obs.append(o)
        return o
    leaf("leaf_steel", lw)
    leaf("leaf_fire", lw, lite=True)
    leaf("leaf_roof", lw, lever_pull=False, lever_push=True, bar="pull")
    lw_d = xr_d - 0.0015 - CLR / 2 - 0.0015
    leaf("leaf_pair", lw_d, lite=True, lever_pull=False, lever_push=False, bar="pull")
    lw_t = 2 * xr_t - 0.0015 - CLR
    leaf("leaf_stair", lw_t, lite=True, lever_pull=True, lever_push=False, bar="push", kick=-1, top_=hr_t - CLR, mirror=True)
    leaf("leaf_wood", lw, cell=WOOD, lever_pull=False, lever_push=False, kick=0, closer=False)
    pn = [(0.0015 + 0.125, 1.18, 0.0015 + lw - 0.125, top - 0.125), (0.0015 + 0.125, 0.26, 0.0015 + lw - 0.125, 0.96)]
    leaf("leaf_panel", lw, cell=WOOD, lever_pull=False, lever_push=False, kick=0, closer=False, knobs=True, panels=pn)
    # A lever pair on its own (the Lobby's fake doors put it anywhere):
    # origin on the leaf's mid plane at the spindle.
    mb = MB(DK)
    lever(mb, 0.0, 0.0, LEAF / 2, 1, -1)
    lever(mb, 0.0, 0.0, -LEAF / 2, -1, -1)
    obs.append(mb.build("lever", sharp=40))

    # ---------------------------------------------- closer arm and its track
    # The arm: origin at the spindle's top, along +x (0.22 m to the slider).
    mb = MB(DK)
    cbox(mb, (-0.012, -0.004, -0.009), (0.22, 0.004, 0.009), 0.002, METAL, "Z", lambda p: (0.1 + p[0] * 3, 0.5))
    box(mb, (-0.012, -0.004, -0.009), (0.22, 0.004, 0.009), METAL, faces="z", s_of=lambda p, ax: 0.1 + p[0] * 3, t_of=lambda p, ax: 0.6)
    box(mb, (0.20, -0.008, -0.010), (0.235, 0.008, 0.010), DARK, faces="xXYyzZ", s_of=lambda p, ax: 0.5, t_of=lambda p, ax: 0.5)
    obs.append(mb.build("closer_arm", sharp=40))
    # The track: on the head's face, origin at its hinge end, centre line.
    mb = MB(DK)
    cbox(mb, (0.0, -0.0125, 0.0), (0.27, 0.0125, 0.022), 0.003, METAL, "Z", lambda p: (0.1 + p[0] * 3, 0.3 + p[1] * 4))
    box(mb, (0.0, -0.0125, 0.0), (0.27, 0.0125, 0.022), METAL, faces="xX", s_of=lambda p, ax: 0.5, t_of=lambda p, ax: 0.5)
    obs.append(mb.build("closer_track", sharp=40))

    # --------------------------------------------- roll-up grille (stairs)
    # 1.6 x 1.0 m curtain: horizontal rods every 75 mm and staggered links;
    # its origin at the bottom bar's centre, in the guides' plane.
    mb = MB(DK)
    gw = 2 * xr_w - 0.03
    rows = 13
    for i in range(rows + 1):
        y = 0.04 + i * 0.075
        box(mb, (-gw / 2, y - 0.004, -0.004), (gw / 2, y + 0.004, 0.004), METAL, faces="yYZ",
            s_of=lambda p, ax: 0.5 + p[0] / 1.8, t_of=lambda p, ax: 0.1 + (i % 5) * 0.15)
        if i < rows:
            off = 0.075 if i % 2 else 0.0
            x = -gw / 2 + 0.04 + off
            while x < gw / 2 - 0.03:
                q = [(x - 0.005, y + 0.004, 0.001), (x + 0.005, y + 0.004, 0.001), (x + 0.005, y + 0.071, 0.001), (x - 0.005, y + 0.071, 0.001)]
                mb.poly(q, [mb.uv(METAL, 0.3 + (p[0] - x) * 5, 0.2 + (p[1] - y) * 2) for p in q], (0, 0, 1))
                x += 0.15
    cbox(mb, (-gw / 2, 0.0, -0.012), (gw / 2, 0.04, 0.012), 0.004, METAL, "Z", lambda p: (0.5 + p[0] / 1.8, 0.8 + p[1]))
    obs.append(mb.build("grille", sharp=40))

    # --------------------------------------------------------- sign plate
    # An engraved plate, 0.30 x 0.16 x 3 mm, rounded corners, two screws;
    # origin at the back's centre (on the wall). Godot stretches the middle.
    mb = MB(DK)
    w2, h2, r = 0.15, 0.08, 0.012
    ringb = ring_rr(w2, h2, r, 0.0, 3)
    pts = [(p[0], p[2], 0.0) for p in ringb]          # in the xy plane
    edge0 = [(x, y, 0.0) for x, y, _ in pts]
    edge1 = [(x, y, 0.0022) for x, y, _ in pts]
    face_ = [(x * (1 - 0.01 / w2), y * (1 - 0.01 / h2 * 0.6), 0.003) for x, y, _ in pts]
    S = lambda p: (0.5 + p[0] / 0.9, 0.3 + p[1] / 2.25)
    n = len(pts)
    for ring_a, ring_b in ((edge0, edge1), (edge1, face_)):
        for j in range(n):
            j1 = (j + 1) % n
            q = [ring_a[j], ring_a[j1], ring_b[j1], ring_b[j]]
            c = Vector((ring_a[j][0] + ring_a[j1][0], ring_a[j][1] + ring_a[j1][1], 0)).normalized()
            mb.poly(q, [mb.uv(STEEL, *S(p)) for p in q], tuple(c + Vector((0, 0, 0.5 if ring_b is face_ else 0))))
    mb.poly(face_, [mb.uv(STEEL, *S(p)) for p in face_], (0, 0, 1))
    for sx in (-1, 1):
        sub = MB(DK)
        lathe(sub, [(0.0045, 0.0), (0.0035, 0.0015), (0.0, 0.002)], 6, METAL)
        mb.merge(sub, lambda p, sx=sx: (sx * (w2 - 0.018) + p[0], -p[2], 0.003 + p[1]))
    obs.append(mb.build("sign", sharp=40))

    # ------------------------------------------- concrete steps (roof door)
    mb = MB(DK)
    st = lambda p, ax: (0.5 + p[0] / 1.4, 0.5 + (p[2] if ax == "y" else -p[1]) * 1.6)
    so = lambda p, ax: (0.5 + (p[0] if ax != "x" else p[2]) / 1.4)
    to = lambda p, ax: 0.5 + (p[2] if ax == "y" else -p[1]) * 1.6
    box(mb, (-0.65, 0.0, 0.0), (0.65, 0.12, 0.30), CONC, faces="xXYZ", s_of=so, t_of=to)
    box(mb, (-0.65, 0.12, 0.0), (0.65, 0.18, 0.18), CONC, faces="xXYZ", s_of=so, t_of=to)
    obs.append(mb.build("steps", sharp=40))

    for o in obs:
        report(o)

    # ------------------------------------------------------------- maps
    at = Atlas(DK)
    # Paint on steel: a neutral light grey that the tint colours, with the
    # orange peel of powder coat (Metal028's normal + roughness), chips down
    # to bare metal low down and by the latch (PaintedMetal005's scratches),
    # grime near the floor and where hands go.
    alb, nr = material_maps("Metal028", 512, 1024, 512, nk=0.5)
    g = neutral(np.ones_like(alb) * 0.9, 0.92)
    s, t = at.grid(STEEL)
    y = (1.0 - t) * 2.25                        # metres up (leaf/jamb space)
    scr = material_maps("PaintedMetal005", 512, 1024, 600)[0]
    sat = scr.max(2) - scr.min(2)
    chip = np.clip((0.35 - sat) * 4, 0, 1)      # grey where the red paint is gone
    zone = np.clip(1.0 - y / 0.45, 0, 1) ** 1.5 * 0.9 + np.exp(-(((y - 1.0) / 0.25) ** 2)) * np.clip((s - 0.75) * 4, 0, 1) * 0.6
    chip = chip * zone
    mask = 1.0 - chip
    grime = noise(1024, 512, 5, 3)
    dirt = (0.86 + 0.14 * np.clip(y / 0.35, 0, 1)) * (0.94 + 0.06 * grime)
    hand = 1 - 0.1 * np.exp(-(((y - 1.0) / 0.18) ** 2)) * np.clip((s - 0.7) * 3.3, 0, 1)
    gl = g[:, :, 0] * dirt * hand
    bare = 0.42 + 0.1 * grime
    col = gl * mask + bare * (1 - mask)
    at.put(STEEL, np.dstack([col, col, col]), nr, paint=mask)
    # Paint on wood: PaintedWood009C turned so its grain runs up the door,
    # made neutral, its cracks softened, the same dirt.
    alb, nr = material_maps("PaintedWood009C", 256, 1024, 380, rot=True, nk=0.45)
    s, t = at.grid(WOOD)
    y = (1.0 - t) * 2.25
    g = neutral(alb, 0.9, 0.5)[:, :, 0]
    grime = noise(1024, 256, 4, 9)
    dirt = (0.84 + 0.16 * np.clip(y / 0.3, 0, 1)) * (0.93 + 0.07 * grime)
    hand = 1 - 0.12 * np.exp(-(((y - 1.0) / 0.2) ** 2)) * np.clip((s - 0.7) * 3.3, 0, 1)
    c = g * dirt * hand
    at.put(WOOD, np.dstack([c, c, c]), nr, paint=1.0)
    # Brushed steel (hinges, levers, plates, the push bar, the closer)
    alb, nr = material_maps("Metal009", 256, 256, 256, rough_add=0.05)
    at.put(METAL, srgb(lin(alb) * 0.95), nr)
    # Black rubber / plastic
    alb, nr = material_maps("Plastic006", 256, 256, 256, rough_add=0.3)
    at.put(DARK, srgb(lin(alb) + 0.01), nr)
    # Wired glass: near black (dark behind it), a 1/2 in square wire mesh,
    # faint streaks.
    s, t = at.grid(GLASS)
    px = s * 10 * IN
    py = t * 10 * IN
    wire = ((np.mod(px, 0.5 * IN) < 0.0007) | (np.mod(py, 0.5 * IN) < 0.0007)).astype(float)
    streak = noise(256, 256, 3, 17)
    gc = 0.035 + 0.03 * streak + 0.16 * wire
    at.put(GLASS, np.dstack([gc, gc, gc * 1.05]), np.dstack([np.full_like(gc, 0.5), np.full_like(gc, 0.5), 0.06 + 0.4 * wire]))
    # Concrete (the roof steps)
    alb, nr = material_maps("Concrete034", 256, 256, 256, nk=0.8)
    at.put(CONC, srgb(lin(alb) * 0.62), nr)
    at.save("door_kit", alpha=True)
    export(obs, os.path.join(OUT, "door_kit.glb"))


if __name__ == "__main__":
    if not ONLY or "office_bin" in ONLY:
        office_bin()
    if not ONLY or "mop_bucket" in ONLY:
        mop_bucket()
    if not ONLY or "door_kit" in ONLY:
        door_kit()
