"""The Flooded Basement (side level "flooded"): the floor plan, in one place.

A building's basement service level, flooded to the waist: a grid of block
service corridors (72 in, 1.83 m wide, 2.70 m to the slab) and four plant
rooms (boiler room, electrical room, storage, the pump room), reached at the
foot of STAIR 2, the Endless Stairwell's bottom landing ("B58"). Sizes and
their sources: assets/levels/flooded/SPEC.md.

This module is plain Python (no bpy). It is the single source of truth for
the layout: tools/blender/levels/flooded.py builds the kits from it, and
`python3 tools/blender/levels/flooded_layout.py [--map out.png]` writes
scripts/world/levels/flooded_layout.gd (the same data for the level script)
and a top-down map.

Coordinates: Blender, metres, x east, y north, z up; Godot (x, y, z) =
(x, z, -y) round SideLevel.LEVEL_Y. The stair shaft sits exactly where the
stairwell level builds its storeys (x 0..SW across, y 0..SL from the door
wall, the landing at z = 0), so the arrival keeps where you were standing.
"""
import json
import math
import os
import sys

IN = 0.0254
FT = 0.3048
# --- the stair (tools/blender/levels/stairwell.py, the same numbers) ---
R = 7 * IN
T = 11 * IN
NR = 9
H = 2 * NR * R                  # 3.2004 floor to floor
CLEAR = 44 * IN
FW = CLEAR + 0.05
WELL = 0.75
SW = 2 * FW + WELL              # 3.085
RUN = (NR - 1) * T
LM = 60 * IN
LH = 48 * IN
SL = LM + RUN + LH              # 4.978
DOOR_W, DOOR_H = 36 * IN, 84 * IN     # 3070 hollow-metal doors (914 x 2134 mm)
DOOR_X = SW / 2
# --- the basement ---
WT = 0.2                        # 8 in concrete block (CMU) walls
CW = 72 * IN                    # corridor clear width, 1.83 m (UFC 4-214-02 minimum 1830 mm)
FLOOR = 0.15                    # basement floor: a 150 mm topping over the stair's landing slab
CEIL_C = FLOOR + 2.70           # corridor slab soffit (2.70 m clear)
CEIL_R = FLOOR + 3.20           # plant rooms (3.20 m clear)
WATER = 1.20                    # the water surface (as at the stairwell's bottom: 1.2 m over the landing)
VIS_Z0 = WATER - 0.38           # walls are modelled from here up (below it the water hides everything)
TRAY_Z = FLOOR + 2.42           # cable tray underside (the 7 ft 0 in head clearance under services: 2.13 m)
PIPE_Z = FLOOR + 2.50
LAMP_Z = CEIL_C                 # jelly jars on the slab

# Corridor centre lines.
XW, XM, XE = -6.0, 6.0, 16.0
YA, YB, YC = -WT - CW / 2, -10.0, -19.0
H2 = CW / 2


def hrun(y, x0, x1):
    return [x0, y - H2, x1, y + H2]


def vrun(x, y0, y1):
    return [x - H2, y0, x + H2, y1]


def junction(x, y):
    return [x - H2, y - H2, x + H2, y + H2]


SPACES = {
    # id: rect [x0, y0, x1, y1], kind, name, kit, ceiling
    "S": {"rect": [0.0, 0.0, SW, SL], "kind": "stair", "name": "STAIR 2", "kit": "fl_stair"},
    "AW": {"rect": junction(XW, YA), "kind": "junction", "kit": "fl_north"},
    "AM": {"rect": junction(XM, YA), "kind": "junction", "kit": "fl_north"},
    "AE": {"rect": junction(XE, YA), "kind": "junction", "kit": "fl_north"},
    "A1": {"rect": hrun(YA, XW + H2, XM - H2), "kind": "corridor", "kit": "fl_north"},
    "A2": {"rect": hrun(YA, XM + H2, XE - H2), "kind": "corridor", "kit": "fl_north"},
    "W1": {"rect": vrun(XW, YB + H2, YA - H2), "kind": "corridor", "kit": "fl_north"},
    "M1": {"rect": vrun(XM, YB + H2, YA - H2), "kind": "corridor", "kit": "fl_north"},
    "E1": {"rect": vrun(XE, YB + H2, YA - H2), "kind": "corridor", "kit": "fl_north"},
    "STORE": {"rect": [XM + H2 + WT, YB + H2 + WT, XE - H2 - WT, YA - H2 - WT], "kind": "room", "name": "STORAGE",
              "kit": "fl_north"},
    "BW": {"rect": junction(XW, YB), "kind": "junction", "kit": "fl_mid"},
    "BM": {"rect": junction(XM, YB), "kind": "junction", "kit": "fl_mid"},
    "BE": {"rect": junction(XE, YB), "kind": "junction", "kit": "fl_mid"},
    "B1": {"rect": hrun(YB, XW + H2, XM - H2), "kind": "corridor", "kit": "fl_mid"},
    "B2": {"rect": hrun(YB, XM + H2, XE - H2), "kind": "corridor", "kit": "fl_mid"},
    "BOILER": {"rect": [XW + H2 + WT, YB + H2 + WT, XM - H2 - WT, YA - H2 - WT], "kind": "room", "name": "BOILER ROOM",
               "kit": "fl_mid"},
    "M2": {"rect": vrun(XM, YC + H2, YB - H2), "kind": "corridor", "kit": "fl_south"},
    "E2": {"rect": vrun(XE, YC + H2, YB - H2), "kind": "corridor", "kit": "fl_south"},
    "CM": {"rect": junction(XM, YC), "kind": "junction", "kit": "fl_south"},
    "CE": {"rect": junction(XE, YC), "kind": "junction", "kit": "fl_south"},
    "C1": {"rect": hrun(YC, XW - H2, XM - H2), "kind": "corridor", "kit": "fl_south"},
    "C2": {"rect": hrun(YC, XM + H2, XE - H2), "kind": "corridor", "kit": "fl_south"},
    "ELEC": {"rect": [XW + H2 + WT, YC + H2 + WT, XM - H2 - WT, YB - H2 - WT], "kind": "room", "name": "ELECTRICAL ROOM",
             "kit": "fl_south"},
    "PUMP": {"rect": [12.0, -26.0, 19.0, YC - H2 - WT], "kind": "room", "name": "PUMP ROOM", "kit": "fl_south"},
}
for _k, _s in SPACES.items():
    _s.setdefault("name", _k)
    _s["ceil"] = CEIL_R if _s["kind"] == "room" else CEIL_C
    _s["floor"] = 0.0 if _s["kind"] == "stair" else FLOOR

# Doors between a room (or the stair) and a corridor: centre (x, y), which
# wall axis ("x": the wall runs along x), the two spaces, the leaf's state.
DOORS = [
    {"id": "stair", "c": [DOOR_X, -WT / 2], "axis": "x", "a": "S", "b": "A1", "leaf": "open_in", "sign": "STAIR 2"},
    {"id": "boiler_n", "c": [-2.6, YA - H2 - WT / 2], "axis": "x", "a": "A1", "b": "BOILER", "leaf": "open",
     "sign": "BOILER ROOM"},
    {"id": "boiler_s", "c": [3.0, YB + H2 + WT / 2], "axis": "x", "a": "BOILER", "b": "B1", "leaf": "open",
     "sign": "BOILER ROOM"},
    {"id": "store", "c": [11.0, YA - H2 - WT / 2], "axis": "x", "a": "A2", "b": "STORE", "leaf": "open",
     "sign": "STORAGE"},
    {"id": "elec_n", "c": [-3.2, YB - H2 - WT / 2], "axis": "x", "a": "B1", "b": "ELEC", "leaf": "open",
     "sign": "ELECTRICAL"},
    {"id": "elec_s", "c": [2.4, YC + H2 + WT / 2], "axis": "x", "a": "ELEC", "b": "C1", "leaf": "open",
     "sign": "ELECTRICAL"},
    {"id": "pump", "c": [XE, YC - H2 - WT / 2], "axis": "x", "a": "CE", "b": "PUMP", "leaf": "open",
     "sign": "PUMP ROOM"},
]

# The energisable runs. Each circuit (a lighting panel's branch whose cable
# tray has come down into the water along the run) is one light group (0..2)
# and one hazard zone: the corridor rects it covers, the junction box where
# its cables go into the water (an arc point, x, y, wall normal).
CIRCUITS = [
    {"id": 0, "name": "LP-2 CKT 7", "runs": ["M1", "B2"], "boxes": [[XM + H2, -5.6, -1, 0], [11.4, YB + H2, 0, -1]]},
    {"id": 1, "name": "LP-3 CKT 4", "runs": ["C2"], "boxes": [[10.6, YC - H2, 0, 1]]},
    {"id": 2, "name": "LP-3 CKT 9", "runs": ["E2"], "boxes": [[XE - H2, -14.2, 1, 0]]},
]
ZONE_OF = {r: c["id"] for c in CIRCUITS for r in c["runs"]}

# Lamps. Jelly jars (100 W A19 under a glass globe and a cast guard) on the
# slab down the middle of every corridor, about every 3.6 m; only the
# energisable runs' ever come on (their circuit); the rest are long dead.
# Emergency units (twin heads, battery, near the end of their charge): group
# 3. B58's two stair fixtures are on their battery too (group 3).
def jar_lamps():
    out = []
    for sid, s in SPACES.items():
        if s["kind"] != "corridor":
            continue
        x0, y0, x1, y1 = s["rect"]
        horiz = (x1 - x0) > (y1 - y0)
        L = (x1 - x0) if horiz else (y1 - y0)
        n = max(1, round(L / 3.6))
        for i in range(n):
            t = (i + 0.5) / n
            p = [x0 + (x1 - x0) * t, (y0 + y1) / 2] if horiz else [(x0 + x1) / 2, y0 + (y1 - y0) * t]
            g = ZONE_OF.get(sid, -1)
            broken = g < 0 and (i + len(sid)) % 3 == 0
            out.append({"p": p, "g": g, "space": sid, "broken": broken})
    return out


LAMPS = jar_lamps()
# Emergency twin heads: position (x, y), height, facing (wall normal into the
# space), how much battery is left (1 = as rated at 90 min).
EMERGENCY = [
    {"p": [XM, YA + H2], "z": FLOOR + 2.35, "n": [0, -1], "level": 0.60},      # AM, north wall (the stair door's end)
    {"p": [XE, YA + H2], "z": FLOOR + 2.35, "n": [0, -1], "level": 0.55},      # AE, north wall (the figure's light)
    {"p": [XW, YB + H2], "z": FLOOR + 2.35, "n": [0, -1], "level": 0.50},      # BW, north wall (the figure's light)
    {"p": [XM + H2, YB], "z": FLOOR + 2.35, "n": [-1, 0], "level": 0.55},      # BM, east wall
    {"p": [XE + H2, YC], "z": FLOOR + 2.35, "n": [-1, 0], "level": 0.60},      # CE, east wall (by the pump room)
    {"p": [-4.0, YA - H2 - WT], "z": FLOOR + 2.70, "n": [0, -1], "level": 0.35},  # boiler room, north wall
    {"p": [4.0, YB - H2 - WT], "z": FLOOR + 2.70, "n": [0, -1], "level": 0.30},   # electrical room, north wall
    {"p": [XW - H2, YC], "z": FLOOR + 2.35, "n": [1, 0], "level": 0.35},      # C1's dead end, west wall
]
# Light from the Backrooms through the open hatch over the pump room's ladder.
HATCH = {"c": [13.0, -25.44], "size": [0.76, 0.76], "slab": 0.25}
LADDER = {"x": 13.0, "y": -26.0, "face": 1}       # on the south wall, rungs facing north
ARRIVAL_STAIR = [SW - FW / 2 - 0.05, LM + RUN * 0.35 / (H / 2), 0.35]   # on the last flight, 0.85 m deep
DEFAULT_ARRIVAL = ARRIVAL_STAIR

# The figure: where it stands (x, y, facing yaw in degrees, Blender), and the
# space you see it from.
FIGURES = [
    {"p": [XE - 0.2, YA - 0.3], "yaw": 90, "from": ["A1", "AM", "A2"], "light": 1},     # AE, under its unit, against the lit east wall
    {"p": [XW + 0.2, YB - 0.3], "yaw": -90, "from": ["BM", "B1"], "light": 2},           # BW, under its unit, against the lit west wall
    {"p": [XW + 0.9, YC + 0.2], "yaw": -90, "from": ["C1", "CM"], "light": 7},           # C1's dead end, in its unit's beam
]
# The floating shape in coveralls: drifts slowly back and forth along C1.
BODY_PATH = [[-4.6, YC + 0.25], [3.4, YC - 0.2]]


def area():
    a = 0.0
    for s in SPACES.values():
        x0, y0, x1, y1 = s["rect"]
        a += (x1 - x0) * (y1 - y0)
    return a


# ------------------------------------------------------------------ walls ---

def touching(a, b, eps=1e-4):
    """Shared edge intervals of two rects that touch: [(axis, at, lo, hi)]."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    out = []
    for at_a, at_b, side in ((ax1, bx0, "E"), (ax0, bx1, "W")):
        if abs(at_a - at_b) < eps:
            lo, hi = max(ay0, by0), min(ay1, by1)
            if hi - lo > eps:
                out.append((side, at_a, lo, hi))
    for at_a, at_b, side in ((ay1, by0, "N"), (ay0, by1, "S")):
        if abs(at_a - at_b) < eps:
            lo, hi = max(ax0, bx0), min(ax1, bx1)
            if hi - lo > eps:
                out.append((side, at_a, lo, hi))
    return out


def door_span(d):
    x, y = d["c"]
    if d["axis"] == "x":
        return [x - DOOR_W / 2, y], [x + DOOR_W / 2, y]
    return [x, y - DOOR_W / 2], [x, y + DOOR_W / 2]


def walls(sid):
    """The walls of a space: [(side, at, lo, hi, kind)] with kind "wall";
    openings onto touching spaces and doors cut out. side: N/S/E/W (the
    wall's face looks into the space: N wall faces south...)."""
    s = SPACES[sid]
    x0, y0, x1, y1 = s["rect"]
    edges = {"N": (y1, x0, x1), "S": (y0, x0, x1), "E": (x1, y0, y1), "W": (x0, y0, y1)}
    cuts = {k: [] for k in edges}
    for oid, o in SPACES.items():
        if oid == sid:
            continue
        for side, at, lo, hi in touching(s["rect"], o["rect"]):
            cuts[side].append((lo, hi))
    for d in DOORS:
        if sid not in (d["a"], d["b"]):
            continue
        (ax, ay), (bx, by) = door_span(d)
        if d["axis"] == "x":
            side = "N" if abs(d["c"][1] - y1) < WT else "S"
            cuts[side].append((ax, bx))
        else:
            side = "E" if abs(d["c"][0] - x1) < WT else "W"
            cuts[side].append((ay, by))
    out = []
    for side, (at, lo, hi) in edges.items():
        segs = [(lo, hi)]
        for c0, c1 in cuts[side]:
            nxt = []
            for a, b in segs:
                if c1 <= a or c0 >= b:
                    nxt.append((a, b))
                    continue
                if c0 > a:
                    nxt.append((a, c0))
                if c1 < b:
                    nxt.append((c1, b))
            segs = nxt
        for a, b in segs:
            if b - a > 1e-3:
                out.append((side, at, a, b))
    return out


def zones():
    """The hazard rects per circuit: the run's corridor rect."""
    out = []
    for c in CIRCUITS:
        rects = [SPACES[r]["rect"] for r in c["runs"]]
        out.append({"id": c["id"], "name": c["name"], "rects": rects, "boxes": c["boxes"]})
    return out


def data():
    sp = {}
    for k, s in SPACES.items():
        sp[k] = {"rect": [round(v, 5) for v in s["rect"]], "kind": s["kind"], "name": s["name"], "kit": s["kit"],
                 "floor": s["floor"], "ceil": round(s["ceil"], 4), "zone": ZONE_OF.get(k, -1)}
    return {
        "spaces": sp,
        "doors": DOORS,
        "zones": zones(),
        "lamps": LAMPS,
        "emergency": EMERGENCY,
        "hatch": HATCH,
        "ladder": LADDER,
        "figures": FIGURES,
        "body_path": BODY_PATH,
        "arrival": ARRIVAL_STAIR,
        "water": WATER,
        "floor": FLOOR,
        "wall_t": WT,
        "cw": CW,
    }


def _gd(v, ind=0):
    """A Python value as a GDScript literal."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(round(v, 5))
    if isinstance(v, str):
        return json.dumps(v)
    pad = "\t" * (ind + 1)
    if isinstance(v, (list, tuple)):
        if all(not isinstance(x, (list, dict, tuple)) for x in v):
            return "[" + ", ".join(_gd(x) for x in v) + "]"
        return "[\n" + ",\n".join(pad + _gd(x, ind + 1) for x in v) + ",\n" + "\t" * ind + "]"
    if isinstance(v, dict):
        if all(not isinstance(x, (list, dict, tuple)) for x in v.values()) and len(v) <= 7:
            return "{" + ", ".join(f"{json.dumps(str(k))}: {_gd(x)}" for k, x in v.items()) + "}"
        return "{\n" + ",\n".join(f"{pad}{json.dumps(str(k))}: {_gd(x, ind + 1)}" for k, x in v.items()) + ",\n" + \
            "\t" * ind + "}"
    raise TypeError(type(v))


def write_gd(path):
    with open(path, "w") as f:
        f.write("extends RefCounted\n## The Flooded Basement's floor plan (spaces, doors, the energisable runs,\n"
                "## lamps, figures). GENERATED by tools/blender/levels/flooded_layout.py: edit that\n"
                "## and re-run it, never this file. Blender coordinates (x east, y north).\n\n")
        f.write("const DATA := " + _gd(data()) + "\n")


ZONE_COL = [(230, 60, 40), (240, 170, 30), (170, 70, 230)]


def draw_map(path, route_sets=None):
    """A top-down plan: walls, doors, the energisable runs, lamps, the
    routes to the pump room's ladder."""
    from PIL import Image, ImageDraw
    S = 30
    X0, Y0, X1, Y1 = -9.5, -28.0, 21.5, 6.5
    W, Hh = int((X1 - X0) * S), int((Y1 - Y0) * S) + 110

    def P(x, y):
        return (int((x - X0) * S), int((Y1 - y) * S))

    im = Image.new("RGB", (W, Hh), (22, 23, 25))
    dr = ImageDraw.Draw(im)
    for sid, s in SPACES.items():
        x0, y0, x1, y1 = s["rect"]
        dr.rectangle([P(x0 - WT, y1 + WT), P(x1 + WT, y0 - WT)], fill=(120, 120, 116))
    for sid, s in SPACES.items():
        x0, y0, x1, y1 = s["rect"]
        col = {"stair": (150, 150, 160), "junction": (58, 72, 80), "corridor": (50, 64, 72), "room": (44, 56, 62)}[s["kind"]]
        dr.rectangle([P(x0, y1), P(x1, y0)], fill=col)
    for c in CIRCUITS:
        for r in c["runs"]:
            x0, y0, x1, y1 = SPACES[r]["rect"]
            zc = ZONE_COL[c["id"]]
            dr.rectangle([P(x0 + 0.08, y1 - 0.08), P(x1 - 0.08, y0 + 0.08)], outline=zc, width=4)
            for k in range(0, 40):
                t = k / 40.0
                if (x1 - x0) > (y1 - y0):
                    xa = x0 + (x1 - x0) * t
                    dr.line([P(xa, y0 + 0.1), P(min(xa + 0.6, x1), y1 - 0.1)], fill=tuple(v // 2 for v in zc), width=1)
                else:
                    ya = y0 + (y1 - y0) * t
                    dr.line([P(x0 + 0.1, ya), P(x1 - 0.1, min(ya + 0.6, y1))], fill=tuple(v // 2 for v in zc), width=1)
        for bx, by, nx, ny in c["boxes"]:
            dr.rectangle([P(bx - 0.25, by + 0.25), P(bx + 0.25, by - 0.25)], fill=(250, 250, 120))
    for d in DOORS:
        (ax, ay), (bx, by) = door_span(d)
        t = WT / 2 + 0.03
        dr.rectangle([P(ax, ay + t), P(bx, by - t)], fill=(200, 196, 180))
    for l in LAMPS:
        x, y = l["p"]
        col = ZONE_COL[l["g"]] if l["g"] >= 0 else (70, 70, 70)
        dr.ellipse([P(x - 0.15, y + 0.15), P(x + 0.15, y - 0.15)], fill=col)
    for e in EMERGENCY:
        x, y = e["p"]
        dr.rectangle([P(x - 0.22, y + 0.22), P(x + 0.22, y - 0.22)], fill=(120, 220, 255))
    hx, hy = HATCH["c"]
    dr.rectangle([P(hx - 0.4, hy + 0.4), P(hx + 0.4, hy - 0.4)], fill=(255, 220, 90))
    for f in FIGURES:
        x, y = f["p"]
        dr.ellipse([P(x - 0.25, y + 0.25), P(x + 0.25, y - 0.25)], outline=(255, 255, 255), width=2)
    (bx0, by0), (bx1, by1) = BODY_PATH
    dr.line([P(bx0, by0), P(bx1, by1)], fill=(220, 120, 40), width=2)
    for col, pts in (route_sets or []):
        dr.line([P(*p) for p in pts], fill=col, width=4)
    ax, ay = ARRIVAL_STAIR[0], ARRIVAL_STAIR[1]
    dr.ellipse([P(ax - 0.35, ay + 0.35), P(ax + 0.35, ay - 0.35)], fill=(60, 140, 230))
    for sid, s in SPACES.items():
        x0, y0, x1, y1 = s["rect"]
        if s["kind"] in ("room", "stair") or s["kind"] == "corridor":
            label = s["name"] if s["kind"] != "corridor" else sid
            dim = f" {x1 - x0:.1f}x{y1 - y0:.1f}" if s["kind"] != "corridor" else ""
            dr.text(P(x0 + 0.2, y1 - 0.15), label + dim, fill=(235, 235, 235))
    dr.text((10, Hh - 104), "The Flooded Basement (Level 4.2), %.0f m2 of water. Blue dot: arrival on STAIR 2's last flight;"
            " gold square: the hatch over the pump room ladder (the way out)." % area(), fill=(230, 230, 230))
    dr.text((10, Hh - 86), "Hatched runs: energisable (the circuit's tray down in the water): red LP-2 CKT 7 (M1 + B2),"
            " amber LP-3 CKT 4 (C2), violet LP-3 CKT 9 (E2); yellow squares: junction boxes (arcs).", fill=(230, 230, 230))
    dr.text((10, Hh - 68), "Dots: jelly-jar lamps (coloured: on the circuit; grey: dead). Cyan squares: emergency units"
            " (battery). White rings: where the figure stands. Orange line: the floating shape's drift.", fill=(230, 230, 230))
    dr.text((10, Hh - 50), "Routes: green: the direct one (A1, M1*, M2, C2*); blue: through the boiler and electrical"
            " rooms (C1, C2*); orange: A2, E1, B2* or round, E2*. (* energisable)", fill=(230, 230, 230))
    dr.text((10, Hh - 32), "Grid: x east, y north (Blender), metres; corridors 1.83 m wide, 2.70 m to the slab; water"
            " 1.05 m deep (1.20 m on the stair's landing).", fill=(230, 230, 230))
    im.save(path)


ROUTES = [
    ((60, 200, 90), [(ARRIVAL_STAIR[0], ARRIVAL_STAIR[1]), (DOOR_X, 0.6), (DOOR_X, YA), (XM, YA), (XM, YB), (XM, YC),
                     (XE, YC), (XE, -22.0), (LADDER["x"], -22.0), (LADDER["x"], -25.4)]),
    ((70, 140, 240), [(DOOR_X - 0.1, YA - 0.2), (-2.6, YA - 0.2), (-2.6, -6.0), (3.0, -6.0), (3.0, YB),
                      (-3.2, YB - 0.2), (-3.2, -15.0), (2.4, -15.0), (2.4, YC + 0.2), (XM, YC + 0.2)]),
    ((240, 140, 40), [(XM, YA + 0.2), (XE + 0.2, YA + 0.2), (XE + 0.2, YB), (XE + 0.2, YC + 0.2)]),
]


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.normpath(os.path.join(here, "..", "..", ".."))
    write_gd(os.path.join(root, "scripts/world/levels/flooded_layout.gd"))
    print("area %.1f m2" % area())
    for k, s in SPACES.items():
        x0, y0, x1, y1 = s["rect"]
        print(k, s["name"], "%.2f x %.2f = %.1f m2" % (x1 - x0, y1 - y0, (x1 - x0) * (y1 - y0)))
    for c in CIRCUITS:
        for r in c["runs"]:
            x0, y0, x1, y1 = SPACES[r]["rect"]
            print("circuit", c["id"], r, "length %.2f" % max(x1 - x0, y1 - y0))
    if "--map" in sys.argv:
        draw_map(sys.argv[sys.argv.index("--map") + 1], ROUTES)
