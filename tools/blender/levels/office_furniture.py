"""The Dimming Floor's furniture (see office.py): the pieces that repeat in
the kits, made once at real sizes and shared, with one 1024 px atlas for
all of them (one material, "furniture": one draw call per kit).

  - mobile pedestal: one of Poly Haven metal_office_desk's three-drawer
    pedestals (a photoscan, CC0), cut out of the desk, capped, sized to a
    15 x 22 x 27.5 in pedestal and decimated;
  - task chair (BIFMA sizes: 19 in seat at 18.5 in, 26 in five-star base on
    casters, gas lift, height-adjustable arms), 24 in LCD monitor,
    keyboard, desk phone, waste basket (black and blue), 36 in three-drawer
    lateral file, floor-standing multifunction copier, laser printer on its
    stand, wheeled recycling tote: modelled here, textured with ambientCG
    CC0 photo materials (Fabric031, Plastic012B, Plastic018A, Metal027).

Every piece is unwrapped into its own rectangle of the atlas and its
materials are baked into it in Cycles (base colour with the piece's own
ambient occlusion multiplied in, tangent-space normal, roughness), so a
piece's seams, gaps and recesses read even where the level's lightmap (a
few cm per texel) can't show them. Pieces: origin on the floor at the
footprint's centre, front toward Blender +y.

Two halves:
  1. --atlas (run once, needs the downloads): builds and bakes the pieces,
     writes assets/levels/office/office_furniture.glb (the shared meshes,
     atlas UVs) and textures/furniture_{diff,nor,rough}.jpg.
       /tmp/claude-0/bpyenv/bin/python -I tools/blender/levels/office_furniture.py --atlas <dl dir> [out]
     <dl dir> holds metal_office_desk/ (Poly Haven's 1k glTF + bin + its
     textures/, from https://api.polyhaven.com/files/metal_office_desk) and
     acg/<Asset>/<Asset>_1K-JPG_*.jpg for the four ambientCG materials
     (https://ambientcg.com/get?file=<Asset>_1K-JPG.zip).
  2. office.py imports this module: load_pieces() reads the GLB into
     level_kit Builders (placed into the kits like any other geometry, so
     they bake into the lightmaps), and patch_kit() keeps their atlas UVs
     and smooth shading through Kit.export.
"""
import math
import os
import sys

import bpy  # noqa: I001
import bmesh
from mathutils import Matrix, Vector

ATLAS = 1024
MAT = "furniture"               # the one kit material (atlas)
SHARP = math.radians(50)        # edges sharper than this stay hard
LM_MARGIN = 0.002               # lightmap island margin, as a fraction of the map
LM_MIN_ISLAND = 3.0 / 1024      # smallest lightmap island (its longer side)
GLB = "office_furniture.glb"

# Atlas rectangles: x, y, w, h in pixels, top-left origin.
RECTS = {
    "chair": (0, 0, 512, 512),
    "pedestal": (512, 0, 256, 512),
    "lateral": (768, 0, 256, 512),
    "copier": (0, 512, 512, 256),
    "monitor": (512, 512, 256, 256),
    "printer": (768, 512, 256, 256),
    "keyboard": (0, 768, 256, 128),
    "phone": (0, 896, 256, 128),
    "bin": (256, 768, 256, 128),
    "bin_blue": (256, 896, 256, 128),
    "recycler": (512, 768, 256, 256),
    "mug": (768, 768, 256, 256),
}


# ===================================================== the kit side ===

def _clean(n):
    dot = n.rfind(".")
    return n[:dot] if dot > 0 and n[dot + 1:].isdigit() else n


def load_pieces(K, path):
    """{name: K.Builder} from the furniture GLB: faces smooth, edges over
    SHARP hard, UV layer "uv" = atlas UVs, materials by name."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    out = {}
    for ob in [o for o in bpy.data.objects if o not in before]:
        if ob.type != "MESH":
            continue
        me = ob.data
        for a in list(me.attributes):
            if a.name == "custom_normal":
                me.attributes.remove(a)
        if me.uv_layers:
            me.uv_layers[0].name = "uv"
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > SHARP)
        b = K.Builder()
        b.bm.free()
        b.bm = bm
        b.mats = [_clean(m.name) if m else MAT for m in me.materials]
        out[_clean(ob.name)] = b
    for ob in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(ob, do_unlink=True)
    return out


def _grow_islands(me, least):
    """Scales up, about its centre, every island of UV map "lightmap"
    whose longer side is under `least`. Returns how many."""
    lm = me.uv_layers["lightmap"].data
    parent = list(range(len(me.polygons)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edge_faces = {}
    for p in me.polygons:
        li = list(p.loop_indices)
        for a, b in zip(li, li[1:] + li[:1]):
            va, vb = me.loops[a].vertex_index, me.loops[b].vertex_index
            key = (va, vb) if va < vb else (vb, va)
            uva, uvb = lm[a].uv, lm[b].uv
            uvk = (round(uva.x, 6), round(uva.y, 6), round(uvb.x, 6), round(uvb.y, 6)) if va < vb else \
                (round(uvb.x, 6), round(uvb.y, 6), round(uva.x, 6), round(uva.y, 6))
            other = edge_faces.setdefault((key, uvk), p.index)
            if other != p.index:
                parent[find(p.index)] = find(other)
    isl = {}
    for p in me.polygons:
        isl.setdefault(find(p.index), []).append(p)
    n = 0
    for faces in isl.values():
        lis = [li for p in faces for li in p.loop_indices]
        xs = [lm[li].uv.x for li in lis]
        ys = [lm[li].uv.y for li in lis]
        ext = max(max(xs) - min(xs), max(ys) - min(ys))
        if ext >= least:
            continue
        f = least / max(ext, least * 0.05)
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        for li in lis:
            u = lm[li].uv
            lm[li].uv = (cx + (u.x - cx) * f, cy + (u.y - cy) * f)
        n += 1
    return n


def squeeze_pngs(folder):
    """Re-saves the kit's lightmaps at full zlib effort (Blender writes them
    lightly compressed): the same pixels, ~25% smaller."""
    from PIL import Image
    for f in sorted(os.listdir(folder)):
        if f.endswith(".png"):
            p = os.path.join(folder, f)
            before = os.path.getsize(p)
            Image.open(p).save(p, optimize=True, compress_level=9)
            print("lightmap %s: %d -> %d bytes" % (f, before, os.path.getsize(p)))


def patch_kit(K, keep=(MAT,)):
    """Kit.export box-projects UV 0 and flat shades every face; faces of the
    `keep` materials keep their own UVs (the atlas) and smooth shading."""
    def box_uvs(ob, scale=1.0):
        me = ob.data
        uv = me.uv_layers.get("uv") or me.uv_layers.new(name="uv")
        names = [m.name if m else "" for m in me.materials]
        for p in me.polygons:
            if _clean(names[p.material_index]) in keep:
                p.use_smooth = True
                continue
            n = p.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    u, w = v.x, v.y
                elif ax == 0:
                    u, w = v.y, v.z
                else:
                    u, w = v.x, v.z
                uv.data[li].uv = (u / scale, w / scale)
    def lightmap_uvs(ob, margin=0.003):
        """As level_kit's, but the `keep` faces' lightmap islands are their
        atlas islands (so the two UV maps split the mesh along the same
        seams: fewer vertices), all scaled to one texel density and packed
        together."""
        me = ob.data
        lmuv = me.uv_layers.new(name="lightmap")
        me.uv_layers.active = lmuv
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        keep_i = {i for i, m in enumerate(me.materials) if m and _clean(m.name) in keep}
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bm = bmesh.from_edit_mesh(me)
        for f in bm.faces:
            f.select = f.material_index not in keep_i
        bmesh.update_edit_mesh(me)
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=1.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        me = ob.data
        src, dst = me.uv_layers["uv"], me.uv_layers["lightmap"]
        for p in me.polygons:
            if p.material_index in keep_i:
                for li in p.loop_indices:
                    dst.data[li].uv = src.data[li].uv
        me.uv_layers.active = me.uv_layers["lightmap"]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        # Packed with the margin as a fixed fraction of the map (two texels
        # of a 1024 lightmap). level_kit's SCALED margin, on this many small
        # islands, spaced them so far apart that a kit used ~1-5% of the map
        # and the furniture's islands fell between texels (baked black).
        # The pack also keeps the islands' scale once they fit, and the east
        # kit's come out at ~5%: so blow them up past 0..1 and pack them back
        # down until they fill a quarter of the map (or three tries). Islands
        # under LM_MIN_ISLAND (casters, key caps, cords) are grown first: at
        # under a texel they would take their light from a neighbour's margin.
        def use():
            lm = ob.data.uv_layers["lightmap"].data
            a = 0.0
            for p in ob.data.polygons:
                li = list(p.loop_indices)
                u0 = lm[li[0]].uv
                for k in range(1, len(li) - 1):
                    b, c = lm[li[k]].uv, lm[li[k + 1]].uv
                    a += abs((b.x - u0.x) * (c.y - u0.y) - (b.y - u0.y) * (c.x - u0.x)) / 2
            return a

        bpy.ops.uv.pack_islands(margin=LM_MARGIN, margin_method="FRACTION", rotate=True, shape_method="CONCAVE",
                                scale=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        for it in range(3):
            u = use()
            k = math.sqrt(0.6 / max(u, 1e-6)) if u < 0.25 else 1.0
            for d in ob.data.uv_layers["lightmap"].data:
                d.uv = d.uv * k
            n = _grow_islands(ob.data, LM_MIN_ISLAND * k)
            print(ob.name, "lightmap use %.1f%%, x%.2f, %d small islands grown" % (u * 100, k, n))
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.pack_islands(margin=LM_MARGIN, margin_method="FRACTION", rotate=True,
                                    shape_method="CONCAVE", scale=True)
            bpy.ops.object.mode_set(mode="OBJECT")
            if use() > 0.25:
                break
        me = ob.data
        print(ob.name, "lightmap use %.1f%% (final)" % (use() * 100))
        me.uv_layers.active = me.uv_layers["uv"]
        me.uv_layers["uv"].active_render = True

    K.box_uvs = box_uvs
    K.lightmap_uvs = lightmap_uvs


# ================================================= the atlas side ===

class P:
    """A piece being modelled: one bmesh, per-face bake material names."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _add(self, t, m, matrix=None):
        if matrix is not None:
            bmesh.ops.transform(t, matrix=matrix, verts=t.verts)
        i = self.mi(m)
        for f in t.faces:
            f.material_index = i
        me = bpy.data.meshes.new("_t")
        t.to_mesh(me)
        t.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def box(self, size, loc, m, rot=(0, 0, 0), bevel=0.0, segs=1, faces=None):
        """A box; bevel rounds its edges; faces: drop faces whose normal
        points along any of these axis names ('-z', '+y', ...)."""
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=Vector(size), verts=t.verts)
        if faces:
            drop = []
            for f in t.faces:
                for d in faces:
                    ax = "xyz".index(d[1])
                    if (f.normal[ax] > 0.9 and d[0] == "+") or (f.normal[ax] < -0.9 and d[0] == "-"):
                        drop.append(f)
            bmesh.ops.delete(t, geom=drop, context="FACES_ONLY")
        if bevel > 0:
            bmesh.ops.bevel(t, geom=t.edges[:], offset=min(bevel, min(size) * 0.45), segments=segs,
                            affect="EDGES", profile=0.5)
        self._add(t, m, Matrix.LocRotScale(Vector(loc), _q(rot), None))

    def frustum(self, lo, hi, m, rot=(0, 0, 0), loc=(0, 0, 0)):
        """A box whose bottom is lo=(x0, x1, y0, y1, z) and top hi=(...)."""
        t = bmesh.new()
        vs = []
        for (x0, x1, y0, y1, z) in (lo, hi):
            vs += [t.verts.new(c) for c in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            t.faces.new([vs[i] for i in q])
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        self._add(t, m, Matrix.LocRotScale(Vector(loc), _q(rot), None))

    def hull(self, lo, hi, m, top=None):
        """A closed hull from a bottom quad lo and a top quad hi (4 points
        each, counter-clockwise seen from above); top: the top's material."""
        t = bmesh.new()
        a = [t.verts.new(c) for c in lo]
        b = [t.verts.new(c) for c in hi]
        if not top:
            t.faces.new(list(reversed(a)))
        ft = t.faces.new(b)
        for k in range(4):
            t.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        if top:
            ti = self.mi(top)
        i = self.mi(m)
        for f in t.faces:
            f.material_index = ti if (top and f == ft) else i
        me = bpy.data.meshes.new("_t")
        t.to_mesh(me)
        t.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def cyl(self, r1, r2, h, loc, m, segs=12, rot=(0, 0, 0), caps=True):
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=caps, segments=segs, radius1=r1, radius2=r2, depth=h)
        self._add(t, m, Matrix.LocRotScale(Vector(loc), _q(rot), None))

    def lathe(self, prof, m, segs=12, cap_bottom=False):
        """Revolves a profile [(r, z), ...] round z (outside faces)."""
        t = bmesh.new()
        rings = []
        for r, z in prof:
            ring = [t.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                    for k in range(segs)]
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                t.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
        if cap_bottom:
            t.faces.new(list(reversed(rings[0])))
        self._add(t, m)

    def quad(self, corners, m):
        t = bmesh.new()
        t.faces.new([t.verts.new(c) for c in corners])
        self._add(t, m)

    def obj(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        for n in self.mats:
            me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def _q(rot):
    from mathutils import Euler
    return Euler(rot).to_quaternion()


# ---------------------------------------------------------- pieces ---
# Bake materials (see MATS below) by name; "screen" / "paper" faces keep
# the kit's own flat materials and take no atlas space.

def chair():
    """A mid-back task chair: 26 in five-star nylon base on casters, gas
    lift with its shroud, 19.5 x 19 in seat (top at 0.49 m), 18 x 20 in
    back on a spine, T arms at 0.66 m. Front +y. (About 450 triangles:
    48 of these in the kits.)"""
    c = P()
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        rot = (0, 0, a)
        c.frustum((0.04, 0.30, -0.026, 0.026, 0.07), (0.04, 0.29, -0.02, 0.02, 0.105), "nylon", rot=rot)
        R = Matrix.Rotation(a, 4, "Z")
        p = R @ Vector((0.30, 0, 0))
        c.box((0.036, 0.03, 0.03), (p.x, p.y, 0.068), "nylon", rot=rot, faces=("+z",))
        c.cyl(0.026, 0.026, 0.034, (p.x, p.y, 0.026), "nylon", segs=6, rot=(math.pi / 2, 0, a + math.pi / 2))
    c.cyl(0.055, 0.045, 0.06, (0, 0, 0.095), "nylon", segs=8, caps=False)
    c.cyl(0.036, 0.036, 0.16, (0, 0, 0.20), "nylon", segs=8, caps=False)       # gas lift shroud
    c.cyl(0.024, 0.024, 0.16, (0, 0, 0.34), "chrome", segs=8, caps=False)      # its piston
    c.box((0.24, 0.26, 0.05), (0, 0.0, 0.405), "steel_dark")                    # tilt mechanism
    c.box((0.03, 0.02, 0.10), (0.13, 0.08, 0.40), "nylon", rot=(0.4, 0, 0))     # its lever
    c.box((0.50, 0.48, 0.016), (0, 0.01, 0.437), "nylon")                       # seat pan
    c.box((0.495, 0.475, 0.07), (0, 0.015, 0.478), "fabric", bevel=0.03, segs=2, faces=("-z",))   # seat cushion
    tilt = 0.17
    bc = Vector((0, -0.265, 0.80))
    c.box((0.46, 0.055, 0.52), bc, "fabric", rot=(tilt, 0, 0), bevel=0.025)                       # back cushion
    c.box((0.44, 0.02, 0.50), bc + Vector((0, -0.036, 0.006)), "nylon", rot=(tilt, 0, 0), faces=("+y",))
    c.box((0.07, 0.20, 0.035), (0, -0.17, 0.41), "steel_dark")
    c.box((0.07, 0.035, 0.30), (0, -0.285, 0.55), "steel_dark", rot=(tilt * 0.6, 0, 0))
    for s in (-1, 1):
        c.box((0.15, 0.05, 0.022), (s * 0.18, -0.02, 0.418), "steel_dark")
        c.box((0.032, 0.06, 0.24), (s * 0.265, -0.03, 0.535), "nylon", faces=("-z", "+z"))
        c.box((0.085, 0.26, 0.032), (s * 0.265, -0.0, 0.665), "nylon", bevel=0.01)
    return c


def monitor():
    """A 24 in LCD (16:9, 527 x 297 mm active area) on a fixed stand.
    The screen (the kit's "screen") faces +y, front at y = -0.0015 as the
    level's waking monitor expects."""
    m = P()
    m.box((0.555, 0.022, 0.335), (0, -0.0135, 0.365), "plastic_black", bevel=0.004)     # bezel
    m.frustum((-0.23, 0.23, -0.06, -0.024, 0.235), (-0.20, 0.20, -0.05, -0.024, 0.495), "plastic_black")
    m.quad([(-0.2635, -0.0015, 0.2165), (0.2635, -0.0015, 0.2165), (0.2635, -0.0015, 0.5135), (-0.2635, -0.0015, 0.5135)],
           "screen")
    m.box((0.06, 0.022, 0.29), (0, -0.075, 0.16), "plastic_black", rot=(-0.12, 0, 0), bevel=0.006)    # neck
    m.box((0.24, 0.19, 0.014), (0, -0.045, 0.007), "plastic_black", bevel=0.006, faces=("-z",))       # foot
    m.box((0.006, 0.002, 0.004), (0.24, -0.0012, 0.205), "led")
    return m


def keyboard():
    """A full-size keyboard, 440 x 140 mm, 18 mm high at the front to 30 mm
    at the back; keys on its own baked top. Front +y."""
    k = P()
    k.hull([(-0.22, -0.07, 0), (0.22, -0.07, 0), (0.22, 0.07, 0), (-0.22, 0.07, 0)],
           [(-0.217, -0.067, 0.030), (0.217, -0.067, 0.030), (0.217, 0.067, 0.018), (-0.217, 0.067, 0.018)],
           "plastic_black", top="keys")
    return k


def phone():
    """A desk phone (VoIP set): sloped base 200 x 210 mm, handset on the
    left in its cradle, keypad and display. Front +y."""
    p = P()
    p.hull([(-0.10, -0.105, 0), (0.10, -0.105, 0), (0.10, 0.105, 0), (-0.10, 0.105, 0)],
           [(-0.098, -0.10, 0.075), (0.098, -0.10, 0.075), (0.098, 0.10, 0.03), (-0.098, 0.10, 0.03)],
           "plastic_black", top="phone_top")
    p.box((0.05, 0.21, 0.035), (-0.072, 0.0, 0.07), "plastic_black", rot=(-0.21, 0, 0), bevel=0.012)   # handset
    return p


def basket(m):
    """A round office waste basket: 26 cm across the top, 36 cm high."""
    b = P()
    b.lathe([(0.112, 0.0), (0.131, 0.35), (0.123, 0.355), (0.105, 0.012)], m, segs=10, cap_bottom=False)
    b.cyl(0.105, 0.105, 0.002, (0, 0, 0.013), m, segs=10, caps=True)
    return b


def recycler():
    """A wheeled recycling tote, 500 x 400 x 600 mm, slotted lid."""
    r = P()
    r.frustum((-0.23, 0.23, -0.18, 0.18, 0.02), (-0.25, 0.25, -0.20, 0.20, 0.56), "plastic_blue")
    r.box((0.52, 0.42, 0.04), (0, 0, 0.58), "plastic_blue", bevel=0.01)
    r.box((0.30, 0.04, 0.004), (0, 0.06, 0.601), "slot")
    for sx in (-1, 1):
        for sy in (-1, 1):
            r.cyl(0.02, 0.02, 0.02, (sx * 0.2, sy * 0.15, 0.02), "nylon", segs=8, rot=(0, math.pi / 2, 0))
    r.box((0.36, 0.03, 0.03), (0, -0.215, 0.53), "plastic_blue", bevel=0.008)
    return r


def mug():
    m = P()
    m.lathe([(0.038, 0.0), (0.041, 0.095), (0.036, 0.095), (0.033, 0.012)], "ceramic", segs=8)
    m.cyl(0.034, 0.034, 0.002, (0, 0, 0.013), "coffee", segs=8)
    m.box((0.012, 0.03, 0.06), (0.046, 0, 0.05), "ceramic", faces=("-x",))
    return m


def lateral():
    """A 36 in three-drawer lateral file (36 x 18 x 40 in): drawer fronts
    on a 4 mm reveal, recessed full-width pulls, label holders, a lock,
    a recessed plinth. Front +y."""
    W, D, H = 36 * 0.0254, 18 * 0.0254, 40 * 0.0254
    L = P()
    L.box((W - 0.004, D - 0.02, H - 0.02), (0, -0.01, (H - 0.02) / 2), "paint", faces=("-z",))
    L.box((W, D + 0.004, 0.02), (0, 0.0, H - 0.01), "paint", bevel=0.003)
    L.box((W - 0.04, 0.01, 0.07), (0, D / 2 - 0.035, 0.035), "steel_dark")                 # plinth
    fh = (H - 0.02 - 0.075 - 0.008) / 3
    for i in range(3):
        z0 = 0.075 + i * (fh + 0.004)
        zc = z0 + fh / 2
        L.box((W - 0.012, 0.02, fh), (0, D / 2 - 0.01, zc), "paint", faces=("-y",))
        L.box((W - 0.16, 0.012, 0.028), (0, D / 2 + 0.002, z0 + fh - 0.03), "pull", faces=("-y",))   # pull
        L.box((0.08, 0.004, 0.04), (0, D / 2 + 0.002, z0 + fh - 0.085), "label", faces=("-y",))   # label holder
    L.cyl(0.011, 0.011, 0.006, (W / 2 - 0.06, D / 2 + 0.002, H - 0.06), "chrome", segs=10, rot=(math.pi / 2, 0, 0))
    return L


def copier():
    """A floor-standing A3 multifunction copier (620 x 700 mm, 1.16 m to
    the top of its document feeder): paper drawers, front door, the inner
    output bay under the scanner, the tilted control panel, the feeder
    and its trays. Front +y."""
    c = P()
    W, D = 0.60, 0.64
    # Paper deck: four drawers on casters.
    c.box((W, D, 0.48), (0, -0.01, 0.26), "copier_grey", faces=("-z",))
    for i in range(4):
        z = 0.06 + i * 0.112 + 0.054
        c.box((W - 0.01, 0.012, 0.104), (0, D / 2 - 0.004, z), "copier_grey", bevel=0.003)
        c.box((0.18, 0.012, 0.022), (-0.14, D / 2 + 0.004, z + 0.03), "copier_dark")           # handle recess
        c.box((0.03, 0.004, 0.05), (0.24, D / 2 + 0.004, z), "copier_dark")                  # paper gauge
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.cyl(0.022, 0.022, 0.02, (sx * 0.26, sy * 0.27, 0.022), "nylon", segs=8, rot=(0, math.pi / 2, 0))
    c.box((W - 0.03, D - 0.03, 0.03), (0, -0.01, 0.033), "copier_dark")
    # Engine: front door, the output bay (left), the right column.
    c.box((W + 0.02, D + 0.02, 0.32), (0, -0.01, 0.66), "copier_grey", bevel=0.006)
    c.box((W - 0.02, 0.012, 0.29), (0, D / 2 + 0.006, 0.66), "copier_grey", bevel=0.004)      # front door
    c.box((0.16, 0.01, 0.02), (0.0, D / 2 + 0.014, 0.79), "copier_dark")
    c.box((0.20, D, 0.22), (0.21, -0.01, 0.93), "copier_grey", bevel=0.005)                  # right column
    c.box((0.42, D - 0.02, 0.02), (-0.10, -0.02, 0.83), "copier_dark")                      # output tray
    c.box((0.30, 0.22, 0.012), (-0.10, -0.03, 0.846), "paper_sheet", rot=(0, 0, 0.03))       # a few sheets left
    c.box((0.42, 0.06, 0.20), (-0.10, -0.30, 0.93), "copier_grey")                          # bay's back wall
    # Scanner and feeder.
    c.box((W + 0.02, D + 0.02, 0.10), (0, -0.01, 1.09), "copier_grey", bevel=0.006)
    c.box((0.48, 0.42, 0.012), (-0.02, -0.04, 1.146), "copier_dark")                        # feeder exit
    c.frustum((-0.30, 0.30, -0.33, 0.33, 1.14), (-0.29, 0.29, -0.32, 0.30, 1.16), "copier_grey")
    c.frustum((-0.22, 0.20, -0.30, 0.10, 1.16), (-0.21, 0.19, -0.29, 0.08, 1.185), "copier_grey")   # feeder tray
    # Control panel: tilted, on an arm at the front right.
    c.box((0.32, 0.15, 0.03), (0.12, D / 2 + 0.03, 1.02), "copier_grey", rot=(-0.45, 0, 0), bevel=0.006)
    c.box((0.30, 0.13, 0.002), (0.12, D / 2 + 0.037, 1.037), "panel", rot=(-0.45, 0, 0))
    return c


def printer():
    """A workgroup laser printer (420 x 400 x 300 mm) on a steel stand
    (500 x 450 x 700 mm, on casters, a door). Front +y."""
    p = P()
    p.box((0.50, 0.45, 0.66), (0, 0, 0.37), "paint", faces=("-z",))
    p.box((0.47, 0.012, 0.6), (0, 0.226, 0.37), "paint", bevel=0.003)          # door
    p.box((0.012, 0.012, 0.12), (0.2, 0.236, 0.5), "chrome")
    p.box((0.52, 0.47, 0.02), (0, 0, 0.71), "steel_dark")
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl(0.02, 0.02, 0.018, (sx * 0.21, sy * 0.18, 0.02), "nylon", segs=8, rot=(0, math.pi / 2, 0))
    z0 = 0.72
    p.box((0.42, 0.40, 0.11), (0, 0, z0 + 0.055), "copier_grey", bevel=0.006)          # paper tray deck
    p.box((0.40, 0.01, 0.09), (0, 0.202, z0 + 0.055), "copier_grey", bevel=0.003)
    p.box((0.14, 0.006, 0.016), (0, 0.208, z0 + 0.08), "copier_dark")
    p.frustum((-0.21, 0.21, -0.20, 0.20, z0 + 0.11), (-0.20, 0.20, -0.19, 0.13, z0 + 0.30), "copier_grey")
    p.frustum((-0.15, 0.15, -0.17, 0.05, z0 + 0.299), (-0.14, 0.14, -0.16, 0.04, z0 + 0.301), "copier_dark")   # output
    p.box((0.12, 0.05, 0.006), (0.12, 0.155, z0 + 0.282), "panel_small", rot=(-0.6, 0, 0))
    return p


PIECES = {
    "chair": chair, "monitor": monitor, "keyboard": keyboard, "phone": phone,
    "bin": lambda: basket("plastic_black"), "bin_blue": lambda: basket("plastic_blue"),
    "recycler": recycler, "mug": mug, "lateral": lateral, "copier": copier, "printer": printer,
}
# Faces that keep a kit material of their own (no atlas space).
KIT_MATS = {"screen"}


# --------------------------------------------------------- textures ---
# Bake materials: (texture source, linear albedo target, roughness scale,
# metres per repeat). Sources: ambientCG assets, "flat", or a decal made
# here (mapped onto the piece's own top: see DECALS).
MATS = {
    "fabric": ("Fabric031", (0.040, 0.042, 0.050), 1.0, 0.18),
    "nylon": ("Plastic012B", (0.030, 0.030, 0.031), 0.8, 0.35),
    "plastic_black": ("Plastic012B", (0.028, 0.028, 0.030), 0.7, 0.35),
    "plastic_blue": ("Plastic012B", (0.018, 0.055, 0.15), 0.8, 0.35),
    "steel_dark": ("Metal027", (0.035, 0.035, 0.037), 0.8, 0.6),
    "chrome": ("flat", (0.55, 0.55, 0.56), 0.25, 1.0),
    "paint": ("Metal027", (0.33, 0.32, 0.30), 1.0, 0.8),
    "pull": ("flat", (0.03, 0.03, 0.03), 0.9, 1.0),
    "label": ("flat", (0.62, 0.60, 0.55), 0.9, 1.0),
    "copier_grey": ("Plastic018A", (0.55, 0.54, 0.51), 0.8, 0.5),
    "copier_dark": ("Plastic012B", (0.05, 0.05, 0.05), 0.8, 0.35),
    "slot": ("flat", (0.01, 0.01, 0.01), 1.0, 1.0),
    "ceramic": ("flat", (0.70, 0.69, 0.66), 0.3, 1.0),
    "coffee": ("flat", (0.04, 0.02, 0.01), 0.2, 1.0),
    "led": ("flat", (0.2, 0.5, 0.9), 0.3, 1.0),
    "paper_sheet": ("flat", (0.80, 0.80, 0.78), 0.9, 1.0),
    "keys": ("decal", None, 0.7, 1.0),
    "phone_top": ("decal", None, 0.7, 1.0),
    "panel": ("decal", None, 0.4, 1.0),
    "panel_small": ("decal", None, 0.5, 1.0),
}


def make_decals(dst):
    """Small generated images for the keyboard's keys, the phone's keypad,
    the copier's and printer's panels (sRGB PNG)."""
    import numpy as np
    from PIL import Image, ImageDraw

    def lin2s(c):
        return tuple(int(round(255 * (v ** (1 / 2.2)))) for v in c)

    out = {}
    # Keyboard: 104 keys on a 19 mm pitch over 440 x 128 mm.
    W, H = 880, 256
    img = Image.new("RGB", (W, H), lin2s((0.02, 0.02, 0.022)))
    d = ImageDraw.Draw(img)
    s = W / 0.428                       # px per metre
    pitch = 0.019
    rows = [[1] + [0.5] + [1] * 4 + [0.5] + [1] * 4 + [0.5] + [1] * 4,
            [1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [2.25] + [1] * 10 + [2.75],
            [1.25] * 3 + [6.25] + [1.25] * 4]
    rng = np.random.default_rng(3)
    for r, row in enumerate(rows):
        x = 0.006
        y = 0.008 + r * pitch + (0.006 if r > 0 else 0)
        for wkey in row:
            if wkey == 0.5:
                x += 0.5 * pitch
                continue
            x0, x1 = x * s + 2, (x + wkey * pitch) * s - 2
            y0, y1 = y * s + 2, (y + pitch) * s - 2
            g = 0.045 + rng.uniform(-0.006, 0.006)
            d.rounded_rectangle((x0, y0, x1, y1), radius=5, fill=lin2s((g, g, g * 1.04)))
            d.rounded_rectangle((x0 + 4, y0 + 3, x1 - 4, y1 - 7), radius=4, fill=lin2s((g * 1.25, g * 1.25, g * 1.3)))
            if wkey < 1.6:
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 3
                d.rectangle((cx - 3, cy - 4, cx + 3, cy + 4), fill=lin2s((0.35, 0.35, 0.35)))
            x += wkey * pitch
    for r in range(1, 6):       # the numeric pad
        for k in range(4):
            x = 0.006 + 18.6 * pitch + k * pitch
            y = 0.014 + r * pitch
            x0, x1, y0, y1 = x * s + 2, (x + pitch) * s - 2, y * s + 2, (y + pitch) * s - 2
            if x1 < W:
                d.rounded_rectangle((x0, y0, x1, y1), radius=5, fill=lin2s((0.05, 0.05, 0.052)))
    out["keys"] = img
    # Phone top: display, keypad, a row of line keys, speaker grille.
    img = Image.new("RGB", (256, 256), lin2s((0.025, 0.025, 0.027)))
    d = ImageDraw.Draw(img)
    d.rectangle((96, 40, 236, 100), fill=lin2s((0.06, 0.07, 0.065)))
    d.rectangle((100, 44, 232, 96), fill=lin2s((0.10, 0.12, 0.11)))
    for r in range(4):
        for k in range(3):
            x, y = 120 + k * 36, 120 + r * 30
            d.rounded_rectangle((x, y, x + 28, y + 22), radius=5, fill=lin2s((0.09, 0.09, 0.095)))
    for k in range(6):
        d.rounded_rectangle((60, 40 + k * 22, 84, 56 + k * 22), radius=3, fill=lin2s((0.07, 0.07, 0.07)))
    for k in range(8):
        d.line((100, 230 - k * 3, 230, 230 - k * 3), fill=lin2s((0.012, 0.012, 0.012)), width=1)
    out["phone_top"] = img
    # Copier panel: a touch screen (asleep: dark grey-blue), keys, a
    # green power LED, the start key.
    img = Image.new("RGB", (512, 224), lin2s((0.12, 0.12, 0.115)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20, 20, 300, 200), radius=8, fill=lin2s((0.02, 0.022, 0.026)))
    d.rectangle((30, 30, 290, 190), fill=lin2s((0.012, 0.016, 0.022)))
    for r in range(4):
        for k in range(3):
            x, y = 330 + k * 44, 40 + r * 38
            d.rounded_rectangle((x, y, x + 34, y + 28), radius=6, fill=lin2s((0.30, 0.30, 0.29)))
    d.ellipse((470, 160, 500, 190), fill=lin2s((0.05, 0.25, 0.10)))
    d.rounded_rectangle((330, 186, 460, 210), radius=6, fill=lin2s((0.04, 0.12, 0.30)))
    d.ellipse((480, 30, 492, 42), fill=lin2s((0.1, 0.6, 0.2)))
    out["panel"] = img
    img = Image.new("RGB", (256, 112), lin2s((0.30, 0.30, 0.29)))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, 120, 70), fill=lin2s((0.03, 0.04, 0.035)))
    for k in range(4):
        d.ellipse((140 + k * 26, 30, 160 + k * 26, 50), fill=lin2s((0.08, 0.08, 0.08)))
    d.ellipse((140, 70, 152, 82), fill=lin2s((0.1, 0.5, 0.15)))
    out["panel_small"] = img
    paths = {}
    for k, im in out.items():
        p = os.path.join(dst, f"decal_{k}.png")
        im.save(p)
        paths[k] = p
    return paths


# How much of a photo's tonal variation to keep: Metal027's stains read as
# stucco on the files' broad painted faces; factory paint and moulded
# plastic are more even.
CONTRAST = {"Metal027": 0.45, "Plastic018A": 0.6}


def acg_maps(src, asset, target, dst):
    """An ambientCG material's maps, colour turned grey and scaled so its
    linear mean is `target` (keeps the photo's variation), as PNGs."""
    import numpy as np
    from PIL import Image
    base = os.path.join(src, "acg", asset, f"{asset}_1K-JPG_")
    a = np.asarray(Image.open(base + "Color.jpg").convert("RGB"), np.float64) / 255.0
    la = a ** 2.2
    g = la.mean(axis=2, keepdims=True)
    g = g / g.mean()
    g = 1.0 + (g - 1.0) * CONTRAST.get(asset, 1.0)
    la = g * np.array(target)[None, None, :]
    key = f"{asset}_{'_'.join('%.3f' % t for t in target)}"
    p = os.path.join(dst, key + "_col.png")
    Image.fromarray(np.clip(la ** (1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8)).save(p)
    return p, base + "NormalGL.jpg", base + "Roughness.jpg"


# ------------------------------------------------------------- bake ---

def _img_node(nt, path, non_color=False, ext="REPEAT"):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    n.extension = ext
    return n


def bake_material(name, spec, src, tmp, decals, metres_per_uv, decal_box):
    """A Cycles material for baking: textures on the piece's "local" UVs at
    their real size, or a decal over the piece's top (object x, y)."""
    kind, target, rough_k, tile = spec
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if kind == "flat":
        bsdf.inputs["Base Color"].default_value = (*target, 1)
        bsdf.inputs["Roughness"].default_value = rough_k
        return m
    if kind == "decal":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        (x0, x1, y0, y1) = decal_box[name.split(":")[-1]]
        mp.inputs["Location"].default_value = (-x0 / (x1 - x0), -y0 / (y1 - y0), 0)
        mp.inputs["Scale"].default_value = (1 / (x1 - x0), 1 / (y1 - y0), 1)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        im = _img_node(nt, decals[name.split(":")[-1]], ext="EXTEND")
        nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        nt.links.new(im.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = rough_k
        return m
    col, nor, rough = acg_maps(src, kind, target, tmp)
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "local"
    mp = nt.nodes.new("ShaderNodeMapping")
    k = metres_per_uv / tile
    mp.inputs["Scale"].default_value = (k, k, 1)
    nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
    ci = _img_node(nt, col)
    ri = _img_node(nt, rough, True)
    ni = _img_node(nt, nor, True)
    for n in (ci, ri, ni):
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(ci.outputs["Color"], bsdf.inputs["Base Color"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = rough_k
    nt.links.new(ri.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "local"
    nm.inputs["Strength"].default_value = 0.8
    nt.links.new(ni.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def unwrap(ob, skip_mats):
    """UV layer "local": a smart unwrap packed into 0..1 (faces of
    skip_mats left out). Returns metres per UV unit."""
    import numpy as np
    me = ob.data
    loc = me.uv_layers.new(name="local")
    me.uv_layers.active = loc
    bpy.context.view_layer.objects.active = ob
    for o in bpy.data.objects:
        o.select_set(o == ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    skip = {i for i, m in enumerate(me.materials) if m.name in skip_mats}
    for f in bm.faces:
        f.select = f.material_index not in skip
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.02, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=0.012, rotate=True, shape_method="CONCAVE", scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    loc = me.uv_layers["local"]
    a3 = au = 0.0
    for p in me.polygons:
        if p.material_index in skip:
            continue
        a3 += p.area
        uv = [loc.data[li].uv for li in p.loop_indices]
        s = 0.0
        for i in range(1, len(uv) - 1):
            e1, e2 = uv[i] - uv[0], uv[i + 1] - uv[0]
            s += abs(e1.x * e2.y - e1.y * e2.x) / 2
        au += s
    return float(np.sqrt(a3 / max(au, 1e-9)))


def bake_piece(ob, w, h, samples, high=()):
    """Bakes albedo (with AO), normal and roughness of ob into w x h maps
    on its "local" UVs; from the `high` objects onto ob when given (a scan
    onto its low-poly stand-in). Returns float arrays (h, w, c), rows top
    first, the empty texels filled from their neighbours (no dark seams in
    the mip maps)."""
    import numpy as np
    scene = bpy.context.scene

    def one(kind, from_high, **kw):
        for o in bpy.data.objects:
            o.select_set(o == ob or (from_high and o in high))
            o.hide_render = not (o == ob or o in high)
        bpy.context.view_layer.objects.active = ob
        img = bpy.data.images.new("bake", w, h, alpha=True, float_buffer=True)
        img.generated_color = (0, 0, 0, 0)
        if kind in ("NORMAL", "ROUGHNESS", "AO"):
            img.colorspace_settings.name = "Non-Color"
        nodes = []
        for m in ob.data.materials:
            nd = m.node_tree.nodes.new("ShaderNodeTexImage")
            nd.image = img
            m.node_tree.nodes.active = nd
            nodes.append((m, nd))
        if from_high:
            kw.update(use_selected_to_active=True, cage_extrusion=0.025, max_ray_distance=0.06)
        bpy.ops.object.bake(type=kind, uv_layer="local", margin=6, **kw)
        for m, nd in nodes:
            m.node_tree.nodes.remove(nd)
        px = np.array(img.pixels[:]).reshape(h, w, 4)[::-1].copy()
        bpy.data.images.remove(img)
        return fill(px[:, :, :3], px[:, :, 3] > 0.5)
    hi = bool(high)
    scene.cycles.samples = 4
    alb = one("DIFFUSE", hi, pass_filter={"COLOR"})
    nor = one("NORMAL", hi)
    rough = one("ROUGHNESS", hi)
    scene.cycles.samples = samples
    ao = one("AO", False)
    alb = alb * (0.35 + 0.65 * ao[:, :, :1])
    return alb, nor, rough


def fill(px, mask):
    """Push-pull: texels outside `mask` take the blurred colour of the
    nearest baked ones."""
    import numpy as np
    if mask.all() or not mask.any():
        return px
    levels = [(px * mask[:, :, None], mask.astype(np.float64))]
    while min(levels[-1][1].shape) > 1:
        c, m = levels[-1]
        h, w = (c.shape[0] + 1) // 2 * 2, (c.shape[1] + 1) // 2 * 2
        c = np.pad(c, ((0, h - c.shape[0]), (0, w - c.shape[1]), (0, 0)))
        m = np.pad(m, ((0, h - m.shape[0]), (0, w - m.shape[1])))
        c2 = c.reshape(h // 2, 2, w // 2, 2, 3).sum(axis=(1, 3))
        m2 = m.reshape(h // 2, 2, w // 2, 2).sum(axis=(1, 3))
        levels.append((c2, m2))
    c, m = levels[-1]
    col = c / np.maximum(m, 1e-9)[:, :, None]
    for c, m in reversed(levels[:-1]):
        up = np.repeat(np.repeat(col, 2, axis=0), 2, axis=1)[:c.shape[0], :c.shape[1]]
        own = c / np.maximum(m, 1e-9)[:, :, None]
        col = np.where((m > 0)[:, :, None], own, up)
    return np.where(mask[:, :, None], px, col)


def load_pedestal(src):
    """One three-drawer pedestal of Poly Haven's metal_office_desk (its
    east one): a low-poly stand-in (the carcass as a box on the scan's own
    faces, the drawer fronts decimated from the scan, the legs) onto which
    the scan is baked. Returns (low, high objects); the caller bakes, then
    finish_pedestal() turns it to face +y and sizes it to 15 x 22 x
    27.5 in."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(src, "metal_office_desk", "metal_office_desk_1k.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    body = next(o for o in new if o.name == "metal_office_desk")
    drawers = [o for o in new if o.name.startswith("metal_office_desk_drawer_0") and o.name[-1] in "123"]
    for o in new:
        if o not in drawers and o != body:
            bpy.data.objects.remove(o, do_unlink=True)
    high = [body] + drawers
    mw = body.matrix_world
    vs = [mw @ v.co for v in body.data.vertices]
    ped = [v for v in vs if v.x > 0.5 and 0.12 < v.z < 0.73]
    x0, x1 = min(v.x for v in ped), max(v.x for v in ped)
    y0, y1 = min(v.y for v in ped), max(v.y for v in ped)
    z0 = min(v.z for v in ped)
    print("pedestal carcass x %.3f..%.3f y %.3f..%.3f z0 %.3f" % (x0, x1, y0, y1, z0))
    lo = P()
    lo.box((x1 - x0 - 0.004, y1 - y0 - 0.004, 0.72 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (0.72 + z0) / 2), "ped",
           faces=("+y", "-z"))
    # The drawer fronts: a plate each on the scan's own (its handle, pull
    # and gaps come in with the bake).
    for d in drawers:
        dv = [d.matrix_world @ v.co for v in d.data.vertices]
        cx = sum(v.x for v in dv) / len(dv)
        plate = min(v.y for v in dv if abs(v.x - cx) > 0.12)
        dx0, dx1 = min(v.x for v in dv), max(v.x for v in dv)
        dz0, dz1 = min(v.z for v in dv), max(v.z for v in dv)
        lo.box((dx1 - dx0 - 0.003, y0 - plate, dz1 - dz0 - 0.003), ((dx0 + dx1) / 2, (plate + y0) / 2, (dz0 + dz1) / 2),
               "ped", faces=("+y",))
    for sx in (x0 + 0.035, x1 - 0.035):            # its four legs
        for sy in (y0 + 0.035, y1 - 0.035):
            lo.box((0.024, 0.024, z0), (sx, sy, z0 / 2), "ped", faces=("+z", "-z"))
    low = lo.obj("pedestal")
    low.data.materials[0] = bake_material("pedestal:ped", ("flat", (0.1, 0.1, 0.1), 0.5, 1.0), src, "", {}, 1.0, {})
    return low, high


def finish_pedestal(low, high):
    for o in high:
        bpy.data.objects.remove(o, do_unlink=True)
    me = low.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    bmesh.ops.translate(bm, vec=(-cx, -cy, -min(zs)), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi, 3, "Z"), verts=bm.verts)
    bmesh.ops.scale(bm, vec=(15 * 0.0254 / (max(xs) - min(xs)), 22 * 0.0254 / (max(ys) - min(ys)),
                             27.5 * 0.0254 / (max(zs) - min(zs))), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()


def make_atlas(src, out):
    import numpy as np
    from PIL import Image
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.light_settings.distance = 0.12            # AO reach
    scene.world = w
    tmp = os.path.join(out, ".furniture_tmp")
    os.makedirs(tmp, exist_ok=True)
    decals = make_decals(tmp)
    alb_atlas = np.zeros((ATLAS, ATLAS, 3))
    nor_atlas = np.zeros((ATLAS, ATLAS, 3))
    nor_atlas[:, :] = (0.5, 0.5, 1.0)
    rough_atlas = np.ones((ATLAS, ATLAS))
    finals = []
    decal_box = {"keys": (-0.214, 0.214, -0.064, 0.064), "phone_top": (-0.098, 0.098, -0.10, 0.10),
                 "panel": (-0.03, 0.27, D_PANEL[0], D_PANEL[1]), "panel_small": (0.06, 0.18, 0.12, 0.19)}
    for name in list(PIECES) + ["pedestal"]:
        high = ()
        if name == "pedestal":
            ob, high = load_pedestal(src)
            skip = set()
        else:
            ob = PIECES[name]().obj(name)
            skip = {m for m in KIT_MATS}
        s = unwrap(ob, skip)
        if name != "pedestal":
            for i, mslot in enumerate(ob.data.materials):
                if mslot.name in KIT_MATS:
                    continue
                ob.data.materials[i] = bake_material(f"{name}:{mslot.name}", MATS[mslot.name], src, tmp, decals, s,
                                                     decal_box)
        x, y, rw, rh = RECTS[name]
        alb, nor, rough = bake_piece(ob, rw, rh, 24 if "--fast" not in sys.argv else 4, high)
        if name == "pedestal":
            finish_pedestal(ob, high)
        alb_atlas[y:y + rh, x:x + rw] = alb
        nor_atlas[y:y + rh, x:x + rw] = nor
        rough_atlas[y:y + rh, x:x + rw] = rough[:, :, 0]
        # Atlas UVs (Blender v up) into "uv"; materials to the kit's names.
        me = ob.data
        loc = me.uv_layers["local"]
        uv = me.uv_layers.new(name="uv")
        for li in range(len(me.loops)):
            u, v = loc.data[li].uv
            uv.data[li].uv = ((x + u * rw) / ATLAS, (ATLAS - y - rh + v * rh) / ATLAS)
        me.uv_layers.remove(me.uv_layers["local"])
        for i, mslot in enumerate(list(me.materials)):
            base = mslot.name.split(":")[-1]
            fin = base if base in KIT_MATS else MAT
            me.materials[i] = bpy.data.materials.get(fin) or bpy.data.materials.new(fin)
        # merge duplicate slots
        names = [m.name for m in me.materials]
        uniq = list(dict.fromkeys(names))
        for p in me.polygons:
            p.material_index = uniq.index(names[p.material_index])
        while len(me.materials) > len(uniq):
            me.materials.pop()
        for i, n in enumerate(uniq):
            me.materials[i] = bpy.data.materials[n]
        for p in me.polygons:
            p.use_smooth = True
        print("%-9s tris %5d  %.3f m per uv" % (name, sum(len(p.vertices) - 2 for p in me.polygons), s))
        finals.append(ob)
    # Maps: albedo sRGB 1024; normal 512; roughness 256 (grey).
    def srgb(a):
        return np.clip(np.power(np.clip(a, 0, 1), 1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8)
    tdir = os.path.join(out, "textures")
    Image.fromarray(srgb(alb_atlas)).save(os.path.join(tdir, "furniture_diff.jpg"), quality=90)
    Image.fromarray(np.clip(nor_atlas * 255 + 0.5, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(
        os.path.join(tdir, "furniture_nor.jpg"), quality=90)
    Image.fromarray(np.clip(rough_atlas * 255 + 0.5, 0, 255).astype(np.uint8)).resize((256, 256), Image.LANCZOS).save(
        os.path.join(tdir, "furniture_rough.jpg"), quality=90)
    for fn in ("furniture_diff.jpg", "furniture_nor.jpg", "furniture_rough.jpg"):
        write_import(os.path.join(tdir, fn), normal=fn.endswith("_nor.jpg"))
    # The shared meshes.
    for o in bpy.data.objects:
        o.hide_render = False
        o.select_set(o in finals)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, GLB), export_format="GLB", use_selection=True,
                              export_apply=True, export_materials="EXPORT", export_image_format="NONE",
                              export_texcoords=True, export_normals=True)
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    print("atlas done")


D_PANEL = (0.295, 0.415)     # the copier panel's decal box in y (its own top, tilted)


def write_import(path, normal=False):
    params = {"compress/mode": 2, "compress/normal_map": 1 if normal else 0, "mipmaps/generate": "true",
              "process/fix_alpha_border": "true", "detect_3d/compress_to": 0}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in params.items():
            f.write(f"{k}={v}\n")


if __name__ == "__main__" and "--atlas" in sys.argv:
    i = sys.argv.index("--atlas")
    rest = [a for a in sys.argv[i + 1:] if not a.startswith("--")]
    make_atlas(rest[0], rest[1] if len(rest) > 1 else "assets/levels/office")
