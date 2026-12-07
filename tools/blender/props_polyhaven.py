"""Real props from Poly Haven (CC0, see assets/props/LICENSE.md), made fit for
phones: variants and hidden parts dropped, decimated, set at real-world size
with the origin on the floor (or on the wall, for wall-hung things), and their
maps packed to one material each.

Level 1 (the Grey Floors / CONCRETE biome) props share one 2048 atlas
(level1_alb.webp, level1_nrm.jpg) and are merged by ChunkBuilder into one
extra surface per chunk (one draw call): the shelving, cartons, plastic
crates, cement bags, and pallet loads made of them for the warehouse racks.
A carton on a pallet load is a plain box with the scanned carton baked onto
it (Cycles, high to low), and a load keeps only the faces you can see, so a
whole pallet of cartons is ~150-250 triangles.

The Lobby's wall clock, fire alarm and wet floor sign each get their own
512 maps. office_desk / drawer_cabinet (metal_office_desk, drawer_cabinet;
1024 maps) are made only when asked for by name and aren't shipped yet: the
office level's furniture is baked by tools/blender/levels/office.py.

Maps: <name>_alb (albedo, the scan's ambient occlusion multiplied in; alpha
where the source has an opacity map) and <name>_nrm (rg = OpenGL normal xy,
b = roughness; the shaders rebuild z), so one material per model.

Axes: Blender +Z up, front -Y (Godot +Z after export). Floor props: origin
centred on the footprint at floor level. Wall props: origin on the wall
plane, centred, facing out (-Y).

Run (Blender as a Python module, as for the levels):
  /tmp/claude-0/bpyenv/bin/python -I tools/blender/props_polyhaven.py <download dir> [out dir]
where <download dir> holds each asset's 1K glTF as fetched from
https://api.polyhaven.com/files/<asset> (<dir>/<asset>/<asset>_1k.gltf plus
textures/), and plastic_crate_02's opacity map
(textures/plastic_crate_02_opacity_1k.png), and ambientCG PaintedMetal008's
1K-JPG maps in <dir>/PaintedMetal008/ (https://ambientcg.com/get?file=
PaintedMetal008_1K-JPG.zip). Out dir: assets/props. A third argument limits
the run to some parts: level1,rack_paint,wet_floor_sign,wall_clock,...
"""
import json
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/props"
ATLAS = 2048

# Level 1 atlas cells (x, y, w, h in pixels, top-left origin).
CELLS = {
    "rack": (0, 0, 1024, 1024),          # worn_metal_rack
    "shelf3": (1024, 0, 512, 512),       # steel_frame_shelves_03 (frame, wire shelves)
    "shelf3d": (1536, 0, 512, 512),      # ... its boards and drawers
    "chest": (1024, 512, 512, 512),      # wooden_crate_02 (an old wooden chest)
    "box": (0, 1024, 512, 512),          # cardboard_box_01 (its own unwrap)
    "boxlo": (512, 1024, 512, 512),      # the carton baked onto a plain box
    "crate": (0, 1536, 512, 512),        # plastic_crate_02
    "bag": (512, 1536, 512, 512),        # cement_bag
    "shelf1": (1024, 1024, 1024, 1024),  # steel_frame_shelves_01
    "pine": (1536, 512, 512, 512),       # its pine boards, weathered: the pallets
}
# The pine boards in steel_frame_shelves_01's map (pixels in its 1K map).
PINE = (12, 310, 572, 1010)


def tris_of(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def gltf_info(asset):
    return json.load(open(os.path.join(SRC, asset, asset + "_1k.gltf")))


def load(asset, drop=(), scale=1.0):
    """Imports an asset's glTF and joins its meshes (less any whose name has
    a `drop` word) into one object, transforms applied."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, asset, asset + "_1k.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == "MESH" and not any(d in o.name for d in drop)]
    for o in new:
        if o not in keep:
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
        o.parent = None if o.parent not in keep else o.parent
    bpy.context.view_layer.objects.active = keep[0]
    if len(keep) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.parent = None
    ob.scale = ob.scale * scale
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def decimate(ob, target):
    n = tris_of(ob)
    if n <= target:
        return
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = target / n
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="d")


def verts(ob):
    a = np.zeros(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_verts(ob, a):
    ob.data.vertices.foreach_set("co", a.ravel())
    ob.data.update()


def floor_origin(ob):
    """Centred on the footprint, z = 0 at the lowest point."""
    v = verts(ob)
    c = (v.min(0) + v.max(0)) / 2
    v[:, 0] -= c[0]
    v[:, 1] -= c[1]
    v[:, 2] -= v[:, 2].min()
    set_verts(ob, v)


def wall_origin(ob):
    """Centred on the wall plane (y = the back, max y), facing -Y."""
    v = verts(ob)
    c = (v.min(0) + v.max(0)) / 2
    v[:, 0] -= c[0]
    v[:, 2] -= c[2]
    v[:, 1] -= v[:, 1].max()
    set_verts(ob, v)


def size_of(ob):
    v = verts(ob)
    return v.max(0) - v.min(0)


def remap_uvs(ob, rect, mat_index=None, sub=None):
    """Moves the UVs (of faces with material `mat_index`, or all) into an
    atlas rect; `sub` = a (u0, v0, u1, v1) part of the source map to take."""
    me = ob.data
    uv = me.uv_layers.active.data
    x, y, w, h = rect
    u0 = x / ATLAS
    v0 = 1.0 - (y + h) / ATLAS
    su = w / ATLAS
    sv = h / ATLAS
    lo = hi = None
    for p in me.polygons:
        if mat_index is not None and p.material_index != mat_index:
            continue
        for li in p.loop_indices:
            a, b = uv[li].uv
            lo = (min(a, lo[0]), min(b, lo[1])) if lo else (a, b)
            hi = (max(a, hi[0]), max(b, hi[1])) if hi else (a, b)
            if sub:
                a = sub[0] + a * (sub[2] - sub[0])
                b = sub[1] + b * (sub[3] - sub[1])
            uv[li].uv = (u0 + min(max(a, 0.0), 1.0) * su, v0 + min(max(b, 0.0), 1.0) * sv)
    print("   uv range", lo, hi)


def tex(asset, kind, name=None):
    return os.path.join(SRC, asset, "textures", "%s_%s_1k.jpg" % (name or asset, kind))


def lin(a):
    return np.power(a, 2.2)


def srgb(a):
    return np.power(np.clip(a, 0, 1), 1 / 2.2)


def maps(asset, size, mat_name=None, factor=None, opacity=None, ao=0.8):
    """Albedo (rgba, 0..1 floats, sRGB) and normal+roughness (rgb) arrays of
    an asset's material at `size` px."""
    n = mat_name or asset
    d = np.asarray(Image.open(tex(asset, "diff", n)).convert("RGB").resize((size, size), Image.LANCZOS), np.float64) / 255
    arm = np.asarray(Image.open(tex(asset, "arm", n)).convert("RGB").resize((size, size), Image.LANCZOS), np.float64) / 255
    nm = np.asarray(Image.open(tex(asset, "nor_gl", n)).convert("RGB").resize((size, size), Image.LANCZOS), np.float64) / 255
    a = lin(d)
    if factor is not None:
        a = a * np.array(factor[:3])
    # the scan's occlusion, mostly (nothing else darkens creases on our props)
    a = a * (1.0 - ao + ao * arm[:, :, 0:1])
    alb = np.dstack([srgb(a), np.ones((size, size))])
    if opacity:
        alb[:, :, 3] = np.asarray(Image.open(opacity).convert("L").resize((size, size), Image.LANCZOS), np.float64) / 255
    nr = np.dstack([nm[:, :, 0], nm[:, :, 1], arm[:, :, 1]])
    return alb, nr


def save_maps(name, alb, nr, alpha=False, limit=0):
    """`limit`: Godot imports the maps no bigger than this (0: as they are)."""
    os.makedirs(OUT, exist_ok=True)
    a8 = (np.clip(alb, 0, 1) * 255 + 0.5).astype(np.uint8)
    n8 = (np.clip(nr, 0, 1) * 255 + 0.5).astype(np.uint8)
    if alpha:
        p = os.path.join(OUT, name + "_alb.webp")
        Image.fromarray(a8, "RGBA").save(p, quality=88, method=6)
    else:
        p = os.path.join(OUT, name + "_alb.jpg")
        Image.fromarray(a8[:, :, :3], "RGB").save(p, quality=88)
    write_import(p, limit=limit)
    q = os.path.join(OUT, name + "_nrm.jpg")
    Image.fromarray(n8, "RGB").save(q, quality=92)
    write_import(q, normal=False, limit=limit)
    return p, q


def write_import(path, normal=False, limit=0):
    """Godot .import: VRAM compressed with mipmaps. The _nrm maps are not
    flagged as normal maps (their blue channel is the roughness)."""
    params = {"compress/mode": 2, "compress/normal_map": 1 if normal else 2, "mipmaps/generate": "true",
              "process/fix_alpha_border": "true", "process/size_limit": limit, "detect_3d/compress_to": 0}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in params.items():
            f.write(f"{k}={v}\n")


def one_material(ob, name):
    me = ob.data
    me.materials.clear()
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    me.materials.append(m)
    for p in me.polygons:
        p.material_index = 0


def export(obs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_materials="EXPORT", export_image_format="NONE", export_texcoords=True,
                              export_normals=True, export_vertex_color="NONE", export_yup=True)
    print("exported", path, os.path.getsize(path), "bytes")


def report(ob):
    s = size_of(ob)
    print("  %-14s tris %5d  size %.3f x %.3f x %.3f m" % (ob.name, tris_of(ob), s[0], s[1], s[2]))


def shelf_heights(ob, min_area=0.05):
    """Heights of the big upward faces (where things can stand)."""
    hs = {}
    mw = ob.matrix_world
    for p in ob.data.polygons:
        n = mw.to_3x3() @ p.normal
        if n.z > 0.95:
            z = round((mw @ p.center).z, 2)
            hs[z] = hs.get(z, 0.0) + p.area
    return sorted(z for z, a in hs.items() if a > min_area)


# ===================================================== Level 1 atlas ===

def level1():
    reset()
    made = []
    atlas_a = np.zeros((ATLAS, ATLAS, 4))
    atlas_a[:, :, 3] = 1.0
    atlas_n = np.zeros((ATLAS, ATLAS, 3))
    atlas_n[:, :] = (0.5, 0.5, 0.8)

    def put(cell, alb, nr):
        x, y, w, h = CELLS[cell]
        atlas_a[y:y + h, x:x + w] = alb
        atlas_n[y:y + h, x:x + w] = nr

    def prop(name, asset, tris, cell, drop=(), scale=1.0, cells=None):
        """`cells`: source material name -> atlas cell, for a model with more
        than one material."""
        ob = load(asset, drop, scale)
        print(name, "from", asset, tris_of(ob), "tris")
        if cells:
            for i, m in enumerate(ob.data.materials):
                remap_uvs(ob, CELLS[cells[m.name]], mat_index=i)
        else:
            remap_uvs(ob, CELLS[cell])
        decimate(ob, tris)
        floor_origin(ob)
        one_material(ob, "level1")
        ob.name = name
        report(ob)
        made.append(ob)
        return ob

    # --- shelving
    rack = prop("rack", "worn_metal_rack", 3600, "rack")
    a, n = maps("worn_metal_rack", 1024)
    put("rack", a, n)
    print("   rack shelves at", shelf_heights(rack))
    s3 = prop("shelf3", "steel_frame_shelves_03", 3800, "shelf3",
              cells={"steel_frame_shelves_03": "shelf3", "steel_frame_shelves_03_drawers": "shelf3d"})
    a, n = maps("steel_frame_shelves_03", 512)
    put("shelf3", a, n)
    a, n = maps("steel_frame_shelves_03", 512, mat_name="steel_frame_shelves_03_drawers")
    put("shelf3d", a, n)
    print("   shelf3 shelves at", shelf_heights(s3))
    s1 = prop("shelf1", "steel_frame_shelves_01", 3000, "shelf1", scale=0.1)
    a, n = maps("steel_frame_shelves_01", 1024)
    put("shelf1", a, n)
    print("   shelf1 shelves at", shelf_heights(s1))
    put("pine", *weathered_pine(a, n))
    # --- small things
    prop("box", "cardboard_box_01", 360, "box")
    a, n = maps("cardboard_box_01", 512)
    put("box", a, n)
    fac = gltf_info("plastic_crate_02")["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"]
    prop("crate", "plastic_crate_02", 900, "crate")
    a, n = maps("plastic_crate_02", 512, factor=fac,
                opacity=os.path.join(SRC, "plastic_crate_02", "textures", "plastic_crate_02_opacity_1k.png"))
    put("crate", a, n)
    prop("chest", "wooden_crate_02", 1100, "chest")
    a, n = maps("wooden_crate_02", 512)
    put("chest", a, n)
    prop("bag", "cement_bag", 320, "bag")
    prop("baglo", "cement_bag", 96, "bag")
    a, n = maps("cement_bag", 512)
    put("bag", a, n)
    # --- the carton as a plain box, baked
    boxlo, ba, bn = bake_box()
    put("boxlo", ba, bn)
    made.append(boxlo)
    # --- pallet and the loads on it
    pal = pallet()
    made.append(pal)
    made += loads(boxlo, pal)
    # keep the lightest objects only for export
    # Imported at 1024 (the 2048 sources stay for a desktop build): one
    # 2048 RGBA atlas alone is 5.6 MB of ETC2 in the APK.
    save_maps("level1", atlas_a, atlas_n, alpha=True, limit=1024)
    export(made, os.path.join(OUT, "level1_props.glb"))
    sizes = {o.name: [round(float(x), 3) for x in size_of(o)] for o in made}
    print("SIZES", json.dumps(sizes))


def bake_box():
    """cardboard_box_01 baked onto a 12-triangle box of its size (Cycles,
    selected to active): albedo, normal and roughness at 512."""
    scene = bpy.context.scene
    hi = load("cardboard_box_01")
    floor_origin(hi)
    s = size_of(hi)
    # The low box: a little inside the bulges (the bake's cage reaches them).
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    lo = bpy.context.active_object
    lo.name = "boxlo"
    lo.scale = (s[0] * 0.985, s[1] * 0.985, s[2] * 0.985)
    lo.location = (0, 0, s[2] * 0.985 / 2)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # One UV island per face, laid out in a 3 x 2 grid (the top gets a cell
    # of its own like every side), each scaled to keep texel density even.
    me = lo.data
    uv = me.uv_layers.new(name="UVMap").data
    cells = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]
    for k, p in enumerate(me.polygons):
        n = p.normal
        ax = [i for i in range(3) if abs(n[i]) < 0.5]
        cx, cy = cells[k]
        co = [me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices]
        lo_ = [min(c[i] for c in co) for i in range(3)]
        hi_ = [max(c[i] for c in co) for i in range(3)]
        for li, c in zip(p.loop_indices, co):
            fu = (c[ax[0]] - lo_[ax[0]]) / max(hi_[ax[0]] - lo_[ax[0]], 1e-6)
            fv = (c[ax[1]] - lo_[ax[1]]) / max(hi_[ax[1]] - lo_[ax[1]], 1e-6)
            if n[ax[0] ^ 0] < 0:
                pass
            uv[li].uv = ((cx + 0.04 + fu * 0.92) / 3.0, (cy + 0.04 + fv * 0.92) / 2.0)
    imgs = {}
    for kind in ("DIFFUSE", "NORMAL", "ROUGHNESS"):
        imgs[kind] = bpy.data.images.new("bake_" + kind, 512, 512, float_buffer=True)
        if kind != "DIFFUSE":
            imgs[kind].colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new("bake")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = node
    me.materials.append(mat)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.use_cage = False
    scene.render.bake.cage_extrusion = 0.03
    scene.render.bake.max_ray_distance = 0.08
    scene.render.bake.margin = 8
    out = {}
    for kind in ("DIFFUSE", "NORMAL", "ROUGHNESS"):
        node.image = imgs[kind]
        bpy.ops.object.select_all(action="DESELECT")
        hi.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        if kind == "DIFFUSE":
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else:
            bpy.ops.object.bake(type=kind)
        px = np.array(imgs[kind].pixels[:]).reshape(512, 512, 4)[::-1]
        out[kind] = px
    bpy.data.objects.remove(hi)
    # Blender bakes OpenGL-style tangent normals (+Y up), as Poly Haven's nor_gl.
    arm_ao = 1.0
    alb = np.dstack([srgb(out["DIFFUSE"][:, :, :3] * arm_ao), np.ones((512, 512))])
    nr = np.dstack([out["NORMAL"][:, :, 0], out["NORMAL"][:, :, 1], out["ROUGHNESS"][:, :, 0]])
    remap_uvs(lo, CELLS["boxlo"])
    one_material(lo, "level1")
    report(lo)
    return lo, alb, nr


class Mesher:
    """Collects quads (with UVs in the atlas) and keeps only those not
    covered by another solid piece."""

    def __init__(self):
        self.quads = []      # (4 corners, 4 uvs)
        self.solids = []     # (lo, hi) boxes that hide faces against them

    def box(self, lo, hi, uvfn, faces="all", solid=True):
        lo = Vector(lo)
        hi = Vector(hi)
        c = [Vector((x, y, z)) for z in (lo.z, hi.z) for y in (lo.y, hi.y) for x in (lo.x, hi.x)]
        quads = {
            "-z": (c[0], c[2], c[3], c[1]), "+z": (c[4], c[5], c[7], c[6]),
            "-y": (c[0], c[1], c[5], c[4]), "+y": (c[2], c[6], c[7], c[3]),
            "-x": (c[0], c[4], c[6], c[2]), "+x": (c[1], c[3], c[7], c[5]),
        }
        for k, q in quads.items():
            if faces != "all" and k not in faces:
                continue
            self.quads.append((q, uvfn(k, q, lo, hi)))
        if solid:
            self.solids.append((lo, hi))

    def mesh_from(self, name, src, matrix):
        """Adds an existing mesh object's faces (a baked low box) as quads,
        transformed."""
        me = src.data
        uv = me.uv_layers.active.data
        for p in me.polygons:
            q = tuple(matrix @ me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices)
            u = tuple(tuple(uv[li].uv) for li in p.loop_indices)
            self.quads.append((q, u))
        v = [matrix @ Vector(c) for c in src.bound_box]
        self.solids.append((Vector([min(p[i] for p in v) for i in range(3)]), Vector([max(p[i] for p in v) for i in range(3)])))

    def build(self, name, drop_below=None):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        kept = 0
        for q, u in self.quads:
            ctr = sum(q, Vector()) / len(q)
            n = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
            if drop_below is not None and n.z < -0.9 and ctr.z < drop_below + 1e-3:
                continue
            # Hidden: the point just outside the face is inside another solid
            # (not the face's own: the point just inside isn't in that one).
            out_p = ctr + n * 0.001
            in_p = ctr - n * 0.001
            hidden = False
            for lo, hi in self.solids:
                if all(lo[i] - 1e-5 <= out_p[i] <= hi[i] + 1e-5 for i in range(3)) and \
                        not all(lo[i] - 1e-5 <= in_p[i] <= hi[i] + 1e-5 for i in range(3)):
                    hidden = True
                    break
            if hidden:
                continue
            vs = [bm.verts.new(p) for p in q]
            f = bm.faces.new(vs)
            for lp, uvv in zip(f.loops, u):
                lp[uvl].uv = uvv
            kept += 1
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bm2 = bmesh.new()
        bm2.from_mesh(me)
        bmesh.ops.triangulate(bm2, faces=bm2.faces)
        bm2.to_mesh(me)
        bm2.free()
        one_material(ob, "level1")
        return ob


def weathered_pine(a, n):
    """The pine boards of steel_frame_shelves_01's 1K maps, cropped to 512
    and aged for pallet wood: new pine is a bright yellow-orange that reads
    as plastic under the warehouse lamps; a used pallet is greyer, darker
    and rougher."""
    x0, y0, x1, y1 = PINE
    def crop(m):
        im = Image.fromarray(np.clip(m[y0:y1, x0:x1] * 255, 0, 255).astype(np.uint8))
        return np.asarray(im.resize((512, 512), Image.LANCZOS), np.float64) / 255
    pa, pn = crop(a), crop(n)
    rgb = pa[:, :, :3]
    grey = rgb.mean(axis=2, keepdims=True)
    rgb = (grey + (rgb - grey) * 0.62) * 0.8 + np.array([0.03, 0.025, 0.018])
    pa[:, :, :3] = np.clip(rgb, 0, 1)
    pn[:, :, 2] = np.clip(pn[:, :, 2] * 1.1 + 0.05, 0, 1)    # rougher
    return pa, pn


def pine_uv(seed):
    """UVs for a board face on the pallet pine (its own cell), scaled to its
    size (1 m of board ~ 0.45 of the cell's width)."""
    import random
    rnd = random.Random(seed)
    px0, py0, pw, ph = CELLS["pine"]

    def fn(k, q, lo, hi):
        e = hi - lo
        # along the grain = the longest edge of this face
        axes = {"-z": (0, 1), "+z": (0, 1), "-y": (0, 2), "+y": (0, 2), "-x": (1, 2), "+x": (1, 2)}[k]
        a, b = axes
        la, lb = e[a], e[b]
        if lb > la:
            a, b, la, lb = b, a, lb, la
        su = min(la * 0.45 * pw, pw)
        sv = min(max(lb, 0.012) * 0.45 * pw, ph)
        u0 = px0 + rnd.random() * (pw - su)
        v0 = py0 + rnd.random() * (ph - sv)
        out = []
        for p in q:
            fa = (p[a] - lo[a]) / max(la, 1e-6)
            fb = (p[b] - lo[b]) / max(lb, 1e-6)
            px = u0 + fa * su
            py = v0 + fb * sv
            out.append((px / ATLAS, 1.0 - py / ATLAS))
        return out
    return fn


# GMA-style stringer pallet, 1.2 m (x, across the rack beams) by 1.0 m (y),
# 0.144 m high: three bottom boards, three notched stringers, seven top boards.
PAL_X, PAL_Y, PAL_H = 1.2, 1.0, 0.144


def pallet():
    m = Mesher()
    k = 0
    for y in (-0.45, 0.0, 0.45):
        m.box((-0.6, y - 0.05, 0.0), (0.6, y + 0.05, 0.022), pine_uv(k), solid=False)
        k += 1
        # stringer with fork notches: three blocks and the board over the gaps
        for x0, x1 in ((-0.6, -0.42), (-0.09, 0.09), (0.42, 0.6)):
            m.box((x0, y - 0.019, 0.022), (x1, y + 0.019, 0.122), pine_uv(k), faces=("-x", "+x", "-y", "+y"), solid=False)
            k += 1
        for x0, x1 in ((-0.42, -0.09), (0.09, 0.42)):
            m.box((x0, y - 0.019, 0.082), (x1, y + 0.019, 0.122), pine_uv(k), faces=("-y", "+y", "-z"), solid=False)
            k += 1
    for i in range(7):
        x = -0.55 + i * (1.1 / 6)
        m.box((x - 0.05, -0.5, 0.122), (x + 0.05, 0.5, 0.144), pine_uv(100 + i), solid=False)
    ob = m.build("pallet")
    report(ob)
    return ob


def loads(boxlo, pal):
    """Pallet loads for the racks, each one mesh with the pallet: cartons
    (3 x 2 a layer; 1, 2 or a broken top layer) or cement bags (2 a layer,
    the layers crossed). (An empty pallet is `pallet` itself.)"""
    out = []
    bs = size_of(boxlo)     # x 0.38, y 0.51, z 0.34
    bag = bpy.data.objects["baglo"]
    gs = size_of(bag)       # x 0.46, y 0.70, z 0.18

    def with_pallet(m):
        me = pal.data
        uv = me.uv_layers.active.data
        for p in me.polygons:
            q = tuple(me.vertices[me.loops[li].vertex_index].co.copy() for li in p.loop_indices)
            u = tuple(tuple(uv[li].uv) for li in p.loop_indices)
            m.quads.append((q, u))

    def cartons(name, layers, missing=()):
        m = Mesher()
        with_pallet(m)
        k = 0
        for L in range(layers):
            for i in range(3):
                for j in range(2):
                    k += 1
                    if L == layers - 1 and k - 6 * L in missing:
                        continue
                    x = (i - 1) * bs[0]
                    y = (j - 0.5) * bs[1]
                    # alternate cartons turned round, so the print varies
                    rz = math.pi if (i + j + L) % 2 else 0.0
                    mat = Matrix.Translation((x, y, PAL_H + L * bs[2])) @ Matrix.Rotation(rz, 4, "Z")
                    m.mesh_from("c", boxlo, mat)
        ob = m.build(name, drop_below=PAL_H)
        report(ob)
        out.append(ob)

    cartons("load_cartons1", 1)
    cartons("load_cartons2", 2)
    cartons("load_cartons2b", 2, missing=(2, 5, 6))
    cartons("load_cartons1b", 1, missing=(1, 4))
    # cement bags: two a layer side by side, each layer turned a quarter
    # round on the last (as they're stacked to bind)
    for layers in (2, 3):
        parts = []
        for L in range(layers):
            z = PAL_H + L * gs[2] * 0.92
            if L % 2 == 0:
                spots = ((-0.235, 0.0, 0.0), (0.235, 0.0, 0.0))
            else:
                spots = ((0.0, -0.235, math.pi / 2), (0.0, 0.235, math.pi / 2))
            for k2, (x, y, rz) in enumerate(spots):
                o = bag.copy()
                o.data = bag.data.copy()
                bpy.context.scene.collection.objects.link(o)
                o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz + (k2 - 0.5) * 0.04 + L * 0.02, 4, "Z")
                parts.append(o)
        p2 = pal.copy()
        p2.data = pal.data.copy()
        bpy.context.scene.collection.objects.link(p2)
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts + [p2]:
            o.select_set(True)
        bpy.context.view_layer.objects.active = p2
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        ob.name = "load_bags%d" % layers
        report(ob)
        out.append(ob)
    return out


# ================================================ racking upright paint ===

def rack_paint():
    """ambientCG PaintedMetal008 (CC0) for the code-built pallet racking's
    uprights and beams (metal.gdshader `paint_tex`), 512, the same packing."""
    d = os.path.join(SRC, "PaintedMetal008")
    size = 512
    rd = lambda n, m="RGB": np.asarray(Image.open(os.path.join(d, "PaintedMetal008_1K-JPG_%s.jpg" % n)).convert(m)
                                       .resize((size, size), Image.LANCZOS), np.float64) / 255
    c = lin(rd("Color"))
    ao = rd("AmbientOcclusion", "L")[:, :, None]
    alb = np.dstack([srgb(c * (0.3 + 0.7 * ao)), np.ones((size, size))])
    nm = rd("NormalGL")
    nr = np.dstack([nm[:, :, 0], nm[:, :, 1], rd("Roughness", "L")])
    save_maps("rack_paint", alb, nr)
    print("rack_paint done")


# ================================================= separate models ===

def single(name, asset, tris, size, drop=(), wall=False, scale=1.0, dial=False, keep_mat=None):
    reset()
    ob = load(asset, drop, scale)
    print(name, "from", asset, tris_of(ob), "tris")
    if keep_mat is not None:
        idx = [i for i, m in enumerate(ob.data.materials) if m.name == keep_mat][0]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != idx], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    decimate(ob, tris)
    (wall_origin if wall else floor_origin)(ob)
    one_material(ob, name)
    ob.name = name
    report(ob)
    a, n = maps(asset, size)
    if dial:
        a = clock_dial(a)
    save_maps(name, a, n)
    export([ob], os.path.join(OUT, name + ".glb"))


def clock_dial(a):
    """The Lobby's clock is a bad copy: thirteen marks round the dial, no
    numbers, no hands (the hands are dropped from the model). Repaints the
    dial on the scan's own face texture."""
    size = a.shape[0]
    # The dial (measured on the source model): the flat disc 25 mm in from
    # the wall spans UV 0.003-0.544 both ways for a radius of 0.139 m.
    cu, cv = 0.2735, 0.2735
    k = 0.2705 / 0.139
    img = Image.fromarray((np.clip(a[:, :, :3], 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    cx, cy = cu * size, (1 - cv) * size
    rpx = k * size
    paper = (222, 221, 216)
    d.ellipse([cx - 0.1375 * rpx, cy - 0.1375 * rpx, cx + 0.1375 * rpx, cy + 0.1375 * rpx], fill=paper)
    ink = (34, 33, 32)
    # a fine minute ring, and thirteen hour marks
    d.ellipse([cx - 0.128 * rpx, cy - 0.128 * rpx, cx + 0.128 * rpx, cy + 0.128 * rpx], outline=ink, width=1)
    for i in range(13):
        t = i * 2 * math.pi / 13
        r0, r1 = 0.106 * rpx, 0.127 * rpx
        d.line([(cx + math.sin(t) * r0, cy - math.cos(t) * r0), (cx + math.sin(t) * r1, cy - math.cos(t) * r1)],
               fill=ink, width=max(2, int(0.004 * rpx)))
    d.ellipse([cx - 0.005 * rpx, cy - 0.005 * rpx, cx + 0.005 * rpx, cy + 0.005 * rpx], fill=ink)
    out = a.copy()
    out[:, :, :3] = np.asarray(img, np.float64) / 255
    return out


if __name__ == "__main__":
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else []
    if not only or "level1" in only:
        level1()
    if not only or "rack_paint" in only:
        rack_paint()
    # Lobby wall things and dressing (512)
    if not only or "wet_floor_sign" in only:
        single("wet_floor_sign", "WetFloorSign_01", 400, 512)
    if not only or "wall_clock" in only:
        single("wall_clock", "wall_clock", 1100, 512, drop=("hand",), wall=True, dial=True, keep_mat="wall_clock")
    if not only or "fire_alarm" in only:
        single("fire_alarm", "fire_alarm", 900, 512, wall=True)
    # Office (1024)
    if "office_desk" in only:
        single("office_desk", "metal_office_desk", 3500, 1024)
    if "drawer_cabinet" in only:
        single("drawer_cabinet", "drawer_cabinet", 3500, 1024)
