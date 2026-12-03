extends SideLevel
## Level 4.2 - The Flooded Basement: where the Endless Stairwell ends. STAIR 2
## runs on down into black water at "B58"; the fire door at its foot stands
## open, half under, and through it is the building's basement service
## level, flooded to the waist: 72 in block corridors 2.70 m to the slab,
## a boiler room, a storage room, the electrical room, the pump room. The
## jelly jars on the slab are long dead, but for three lighting circuits
## whose cable trays have come down into the water along their runs: their
## breakers trip and reclose on their own, and while a circuit is in, its
## run's water is live. Battery emergency heads, near the end of their
## charge, give the only other light. You find the way by torch, at a wade.
##
## The hazard is fair and readable (scripts and numbers below, tested by
## _test/levels/flooded_maze_test.tscn):
##  - a run only ever goes live after WARN s of warning: the relay closing
##    (a clunk through the walls), the run's lamps stuttering on, arcing at
##    its junction box (cracks, sparks, blue-white flicker on the walls and
##    in the water), a buzz you hear rising as you get near, the run's water
##    trembling. WARN covers a reaction (1.5 s) and wading out of the middle
##    of the longest run at WADE (0.42 m/s): 10.5 s, 1.5 s to spare;
##  - live: the run's lamps burn steady, it buzzes, the water trembles; step
##    in and it takes you (catch_player: a jolt and a fade, no jumpscare);
##  - then the breaker trips (a bang, the lamps die): safe again;
##  - at most two circuits are in at once, and the two that guard the pump
##    room (C2, E2: the only ways to it) never together, so the way out is
##    never shut: at worst you wait out one circuit's warning and live time.
## Nothing chases you. A figure stands far down a corridor and is gone when
## you get near (the battery lights dip; when they come back it isn't
## there); a shape in coveralls floats face down in the dead end of C1;
## things float and bob, and drift off when you wade into them.
##
## The way out: the pump room's fixed steel ladder, up through the floor
## hatch over it into a lit room (the Backrooms' yellow light coming down
## through it): "Climb the ladder" (flooded_entrance.gd).
##
## Coordinates: Blender (x east, y north, z up) from the plan
## (tools/blender/levels/flooded_layout.py -> flooded_layout.gd); Godot
## (x, y, z) = (x, LEVEL_Y + z, -y). The stair shaft sits exactly where
## the Endless Stairwell's storeys do (x 0..SW, y 0..SL), so you arrive
## where you were standing when the water took you.
## Real values and sources: assets/levels/flooded/SPEC.md. Kits:
## tools/blender/levels/flooded.py.

const NAME := "Level 4.2 - The Flooded Basement"
const INTRO := "Cold water to the waist. Something moves it."

const LAYOUT := preload("res://scripts/world/levels/flooded_layout.gd")
const DIR := "res://assets/levels/flooded/"
const TEX := "res://assets/levels/flooded/textures"
const SW_TEX := "res://assets/levels/stairwell/textures"
const AUD := "res://assets/levels/flooded/audio/"
const SHADER_FL := "res://assets/levels/flooded/flooded_lit.gdshader"
const ENTRANCE := "res://scripts/world/levels/flooded_entrance.gd"

## The stair (as the stairwell: tools/blender/levels/stairwell.py).
const IN := 0.0254
const R := 7 * IN
const T := 11 * IN
const NR := 9
const H := 2 * NR * R
const FW := 44 * IN + 0.05
const SW := 2 * FW + 0.75
const RUN := (NR - 1) * T
const LM := 60 * IN
const LH := 48 * IN
const SL := LM + RUN + LH
const SLAB := 0.20
const GUARD_H := 42 * IN
const DOOR_W := 36 * IN
const DOOR_H := 84 * IN
const DOOR_X := SW / 2
const LAMP_Z := DOOR_H + 0.38
const LAMP_HZ := H / 2 + 2.25

## The basement (flooded_layout.py).
const WATER := 1.20                 # the water's surface over B58's landing
const FLOOR := 0.15                 # the basement floor (corridor depth 1.05 m)
const WT := 0.2

## Wading (SPEC.md: Bernardini and Quagliarini 2020, Vp = a M^b, as given by
## Shirvani and Kesserwani, NHESS 21, 3175, 2021): in 1.05 m of still water
## (M = h^2 / 2 = 0.551 m^2) adults of 21 to 44 walk at 0.39-0.47 m/s (mean
## 0.42) and run at 0.54-0.70 m/s (mean 0.62). Walking: WADE, hurrying
## (sprint): WADE_HURRY, the means.
const WADE := 0.42
const WADE_HURRY := 0.62

## The hazard (SPEC.md).
enum { SAFE, WARNING, LIVE }
const WARN := 12.0                  # warning before a run goes live
const LIVE_MIN := 18.0
const LIVE_MAX := 28.0
const DEAD_MIN := 20.0              # the recloser's dead time, tripped
const DEAD_MAX := 60.0
const REACT := 1.5                  # (the reaction time WARN allows for)
const INSET := 0.3                  # a run's live water stops this short of the junctions
const MAX_LIVE := 2
const EXCLUSIVE := [[1, 2]]         # never in together (the pump room's two ways in)

## Photometry (engine units: E / pi at 1 m for a point source,
## I[cd] / (pi * 153.6)).
const JAR_I := 95.5 / (PI * 153.6)
const EM_I := 87.5 / (PI * 153.6)
const ST_I := 593.0 * 0.22 / (PI * 153.6)
const HATCH_I := 28.0 / (PI * 153.6)
const TORCH_I := 4.14               # the torch (2000 cd), as the stairwell meters it
const ARC_I := 14.0                 # an arc's flash (about 7 kcd), blue-white
const JAR_EMIT := 65.4
const EM_EMIT := 92.6
const ST_EMIT := 3103.0 / 153.6
const HATCH_EMIT := 0.31 * 1.6
# The exposure meter's rays: (x, y) angles off the view axis (radians),
# weight: centre weighted.
const METER := [Vector3(0.0, 0.0, 3.0), Vector3(-0.3, 0.0, 1.5), Vector3(0.3, 0.0, 1.5), Vector3(0.0, -0.22, 1.5),
		Vector3(0.0, 0.2, 1.0), Vector3(-0.55, -0.15, 1.0), Vector3(0.55, -0.15, 1.0), Vector3(-0.55, 0.2, 0.7),
		Vector3(0.55, 0.2, 0.7), Vector3(0.0, -0.38, 0.8)]

## A circuit (one light group, one or two runs).
class Circ:
	var id := 0
	var name := ""
	var runs: Array[Rect2] = []        # the runs' corridor rects (Blender)
	var catch: Array[Rect2] = []       # where the water is live (inset at the ends)
	var boxes: Array = []              # [world mouth position, world normal]
	var state := 0
	var t := 0.0
	var len := 0.0
	var lamp := 0.0
	var arc_next := 0.0
	var arc_left := 0.0
	var arc_amt := 0.0
	var arc_box := 0
	var buzz: Array[AudioStreamPlayer3D] = []
	var sparks: Array[MeshInstance3D] = []


var D: Dictionary = LAYOUT.DATA
var circs: Array[Circ] = []
var sim := false                    # tests: the level doesn't run itself (they call sim_step)
var sim_time := 0.0
var sim_caught := 0
var warn_log: Array = []            # [{t, c}] every warning's start
var hazards_on := true
var _rng := RandomNumberGenerator.new()
var _events := true
var _film := false
var _spaces: Array = []             # [id, Rect2 (Blender), kind, floor]
var _walk_rects: Array[Rect2] = []  # where there's water to wade (spaces and doorways)
var _mats: Array[ShaderMaterial] = []
var _water: MeshInstance3D
var _water_mat: ShaderMaterial
var _spark_mat: ShaderMaterial
var _prop_mats: Array[ShaderMaterial] = []
var _rings: Array[Vector4] = []
var _ring_i := 0
var _clock := 0.0
var _streams := {}
var _pool: Array[AudioStreamPlayer3D] = []
var _pool_i := 0
var _wade_audio: AudioStreamPlayer
var _wade_t := 0.0
var _drip_t := 2.0
var _gurgle_t := 12.0
var _splash_t := 40.0
var _last_p := Vector3.INF
var _speed := 0.0
var _ae := 1.0
var _ae_snap := true
var _base_exposure := 1.0
var _arrive_pitch := 0.0
var _arrive_keep := false
var _jar_rgb := Vector3.ONE
var _em_rgb := Vector3.ONE
var _hatch_rgb := Vector3.ONE
var _g3 := 1.0                      # the battery lights' level (they dip)
var _dip_t := -1.0
var _dip_cb := Callable()
var _debris: Array = []             # {mm, i, p (Vector2 blender), v, y, h, ph, yaw, w, light}
var _mms := {}
var _body: MeshInstance3D
var _body_s := 0.0
var _body_dir := 1.0
var _figure: EntityBody
var _fig_state: Array[int] = []     # 0 not yet, 1 standing there, 2 gone
var _fig_on := -1
var _exit: LevelEntrance
var _vc_prev := Vector2.INF
var _caught_by := -1
var _fade: ColorRect
var _light_t := 0.0


# ----------------------------------------------------------------- build ---

func build(p_seed: int) -> void:
	seed_value = p_seed
	_rng.seed = p_seed
	var c := Lucid.kelvin_rgb(2700.0, false, 0.003) * Lucid.wb_gains(4300.0)
	c = c / maxf(Lucid.lum(c), 0.001)
	_jar_rgb = Vector3(c.r, c.g, c.b)
	var e := Lucid.kelvin_rgb(5000.0, false, 0.003) * Lucid.wb_gains(4300.0)
	e = e / maxf(Lucid.lum(e), 0.001)
	_em_rgb = Vector3(e.r, e.g, e.b)
	var hc := Lucid.kelvin_rgb(3500.0, false, 0.003) * Lucid.wb_gains(4300.0)
	hc = hc / maxf(Lucid.lum(hc), 0.001)
	_hatch_rgb = Vector3(hc.r, hc.g, hc.b) * Vector3(1.0, 0.82, 0.42)   # (off the yellow walls up there)
	for k in D.spaces:
		var s: Dictionary = D.spaces[k]
		var r: Array = s.rect
		var rect := Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1])
		_spaces.append([k, rect, s.kind, float(s.floor)])
		_walk_rects.append(rect)
	for d in D.doors:
		var dc: Array = d.c
		_walk_rects.append(Rect2(dc[0] - DOOR_W / 2, dc[1] - WT / 2 - 0.01, DOOR_W, WT + 0.02))
	_load_sounds()
	_load_kits()
	_stair_body()
	_build_water()
	_build_circuits()
	_build_props()
	_build_audio()
	_fig_state.resize(D.figures.size())
	_fig_state.fill(0)
	# The way out: the ladder in the pump room, up through the hatch.
	var lad: Dictionary = D.ladder
	var lx := float(lad.x)
	var ly := float(lad.y)
	_exit = add_exit(Transform3D(Basis(Vector3.UP, PI), _w(lx, ly + 0.55, FLOOR)), "none", "",
			{"label": "Climb the ladder", "script": ENTRANCE, "walk_in": false})
	environment = make_environment({"background": Color(0, 0, 0), "fog": Color(0, 0, 0), "fog_density": 0.045,
			"exposure": 1.0, "glow": 0.35, "saturation": 0.88, "contrast": 1.05})
	environment.adjustment_color_correction = null
	_base_exposure = environment.tonemap_exposure
	sim_reset(p_seed)
	_apply_lights(0.0)


## A Blender point (x, y, z) in the world.
func _w(x: float, y: float, z: float) -> Vector3:
	return Vector3(x, LEVEL_Y + z, -y)


## A world point's Blender (x, y).
static func _b(p: Vector3) -> Vector2:
	return Vector2(p.x, -p.z)


func _load_kits() -> void:
	var lm := DIR + "lightmaps/"
	var surf := {
		"cmu": {"texture": "cmu", "scale": 1.0 / 1.2192, "roughness": 1.0, "specular": 0.3, "normal_depth": 0.9},
		"slab": {"texture": "slab", "scale": 0.5, "roughness": 1.0, "specular": 0.3, "normal_depth": 0.6},
		"metal": {"texture": "metal", "scale": 1.0, "roughness": 1.0, "specular": 0.45, "normal_depth": 0.5},
		"panel": {"texture": "panel", "scale": 1.0, "roughness": 1.0, "specular": 0.45, "normal_depth": 0.4},
		"signs": {"texture": "signs", "scale": 1.0, "roughness": 0.5, "specular": 0.4},
		"paint": {"color": Color(1, 1, 1), "roughness": 0.55, "specular": 0.4},
	}
	var surf_st := {
		"concrete": {"texture": "concrete", "scale": 0.6, "roughness": 1.0, "specular": 0.4, "normal_depth": 0.6},
		"cmu_paint": {"texture": "cmu_paint", "scale": Vector2(1.0 / 1.2192, 1.0 / (H * 0.5)), "roughness": 1.0,
				"specular": 0.3, "normal_depth": 0.9},
		"door_paint": {"texture": "door_paint", "scale": 0.8, "roughness": 1.0, "specular": 0.5, "normal_depth": 0.6},
		"sign_plate": {"texture": "sign_plate", "scale": 1.0, "roughness": 0.5, "specular": 0.4},
		"paint": {"color": Color(1, 1, 1), "roughness": 0.55, "specular": 0.4},
	}
	var kits: Array[Node3D] = []
	kits.append(load_kit(DIR + "fl_stair.glb", "", SW_TEX, surf_st, lm + "fl_stair_groups.png"))
	kits.append(load_kit(DIR + "fl_north.glb", "", TEX, surf, lm + "fl_north_groups.png"))
	kits.append(load_kit(DIR + "fl_mid.glb", "", TEX, surf, lm + "fl_mid_groups.png"))
	kits.append(load_kit(DIR + "fl_south.glb", lm + "fl_south.png", TEX, surf, lm + "fl_south_groups.png"))
	var sh: Shader = load(SHADER_FL)
	for m in _kit_mats:
		var sm := m as ShaderMaterial
		if sm == null:
			continue
		sm.shader = sh
		sm.set_shader_parameter("const_light", Vector3.ZERO)
		sm.set_shader_parameter("water_y", LEVEL_Y + WATER)
		sm.set_shader_parameter("lamp_emit", Vector4(JAR_EMIT, EM_EMIT, ST_EMIT, HATCH_EMIT))
		_mats.append(sm)
	for k in kits:
		if k == null:
			continue
		for mi in k.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			for s in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(s)
				if src and _clean_name(src.resource_name) == "paint":
					(m.get_surface_override_material(s) as ShaderMaterial).set_shader_parameter("kit_vcol", true)


## The stair's collision (the stairwell's: landings, flights as ramps,
## guards, walls): B58 with its doorway, the threshold up into the
## corridor; B57 over it; the jam on B57's flight up.
func _stair_body() -> void:
	var b := StaticBody3D.new()
	b.name = "stair_body"
	add_child(b)
	b.global_position = Vector3(0.0, LEVEL_Y, 0.0)
	var d0 := DOOR_X - DOOR_W / 2
	var d1 := DOOR_X + DOOR_W / 2
	for k in 2:
		var z := k * H
		var z1 := z + H - SLAB
		_bx(b, 0.0, SW, 0.0, LM, z - SLAB, z)
		_bx(b, -0.3, 0.0, -0.2, SL + 0.3, z - SLAB - (1.0 if k == 0 else 0.0), z1)
		_bx(b, SW, SW + 0.3, -0.2, SL + 0.3, z - SLAB - (1.0 if k == 0 else 0.0), z1)
		_bx(b, -0.3, SW + 0.3, SL, SL + 0.3, z - SLAB - (1.0 if k == 0 else 0.0), z1)
		if k == 0:
			_bx(b, -0.3, d0, -0.2, 0.0, -SLAB - 1.0, z1)
			_bx(b, d1, SW + 0.3, -0.2, 0.0, -SLAB - 1.0, z1)
			_bx(b, d0, d1, -0.2, 0.0, DOOR_H, z1)
		else:
			_bx(b, -0.3, SW + 0.3, -0.2, 0.0, z - SLAB, z1)
		_bx(b, 0.0, SW, LM + RUN, SL, z + H / 2 - SLAB, z + H / 2)
		_ramp(b, SW - FW, SW, LM, z, LM + RUN, z + H / 2)
		_ramp(b, 0.0, FW, LM + RUN, z + H / 2, LM, z + H)
		_guard(b, SW - FW, SW - FW + 0.05, LM, z, LM + RUN, z + H / 2)
		_guard(b, FW - 0.05, FW, LM + RUN, z + H / 2, LM, z + H)
		_bx(b, FW - 0.05, SW - FW + 0.05, LM - 0.05, LM, z, z + GUARD_H)
		_bx(b, FW - 0.05, SW - FW + 0.05, LM + RUN, LM + RUN + 0.05, z + H / 2, z + H / 2 + GUARD_H)
	# the jam: B57's flight up, choked (shelving, cartons, a length of tray)
	_bx(b, SW - FW, SW, LM + 0.15, LM + 1.9, H - 0.1, 2.0 * H)
	# over B56: the shaft's walls go on up into the dark (nothing to stand on)
	_bx(b, -0.3, SW + 0.3, -0.3, SL + 0.3, 3.0 * H - SLAB, 3.0 * H)
	# the threshold: B58's landing up 150 mm into the corridor
	_ramp(b, d0, d1, 0.7, 0.0, -0.1, FLOOR)


func _bx(b: StaticBody3D, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> void:
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(x1 - x0, z1 - z0, y1 - y0)
	cs.shape = bs
	cs.position = Vector3((x0 + x1) * 0.5, (z0 + z1) * 0.5, -(y0 + y1) * 0.5)
	b.add_child(cs)


func _guard(b: StaticBody3D, x0: float, x1: float, ya: float, za: float, yb: float, zb: float) -> void:
	var pts := PackedVector3Array()
	for x in [x0, x1]:
		for e in [[ya, za], [yb, zb]]:
			pts.append(Vector3(x, e[1] - R, -e[0]))
			pts.append(Vector3(x, e[1] + GUARD_H, -e[0]))
	var cs := CollisionShape3D.new()
	var cp := ConvexPolygonShape3D.new()
	cp.points = pts
	cs.shape = cp
	b.add_child(cs)


func _ramp(b: StaticBody3D, x0: float, x1: float, ya: float, za: float, yb: float, zb: float, thick := 0.25) -> void:
	var a := Vector3(0.0, za, -ya)
	var c := Vector3(0.0, zb, -yb)
	var d := c - a
	var length := d.length()
	var ax := d / length
	var nrm := Vector3(0.0, ax.z, -ax.y)
	if nrm.y < 0.0:
		nrm = -nrm
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(x1 - x0, thick, length)
	cs.shape = bs
	var mid := (a + c) * 0.5 + Vector3((x0 + x1) * 0.5, 0.0, 0.0) - nrm * thick * 0.5
	cs.transform = Transform3D(Basis(Vector3.RIGHT, nrm, Vector3.RIGHT.cross(nrm)), mid)
	b.add_child(cs)


# ------------------------------------------------------------- the water ---

func _build_water() -> void:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var idx := PackedInt32Array()
	for r in _walk_rects:
		var rr := r as Rect2
		var n0 := verts.size()
		for q in [Vector2(rr.position.x, rr.position.y), Vector2(rr.end.x, rr.position.y), Vector2(rr.end.x, rr.end.y),
				Vector2(rr.position.x, rr.end.y)]:
			verts.append(Vector3(q.x, WATER, -q.y))
			norms.append(Vector3.UP)
		idx.append_array([n0, n0 + 2, n0 + 1, n0, n0 + 3, n0 + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_NORMAL] = norms
	arr[Mesh.ARRAY_INDEX] = idx
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_water = MeshInstance3D.new()
	_water.name = "water"
	_water.mesh = am
	_water_mat = ShaderMaterial.new()
	_water_mat.shader = load(DIR + "flooded_water.gdshader")
	_water.material_override = _water_mat
	_water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_water)
	_water.global_position = Vector3(0.0, LEVEL_Y, 0.0)
	_rings.resize(16)
	_rings.fill(Vector4.ZERO)


func water_level_at(p: Vector3) -> float:
	var bp := _b(p)
	for r in _walk_rects:
		if (r as Rect2).grow(0.05).has_point(bp):
			return LEVEL_Y + WATER
	return -INF


## A ring spreading on the water from world point p (strength 0..1.5).
func ring(p: Vector3, amp: float) -> void:
	_rings[_ring_i] = Vector4(p.x, p.z, _clock, amp)
	_ring_i = (_ring_i + 1) % _rings.size()


# --------------------------------------------------------- the circuits ---

func _build_circuits() -> void:
	_spark_mat = ShaderMaterial.new()
	_spark_mat.shader = load(DIR + "flooded_spark.gdshader")
	_spark_mat.set_shader_parameter("water_y", LEVEL_Y + WATER)
	var sm := _spark_mesh()
	for z in D.zones:
		var c := Circ.new()
		c.id = int(z.id)
		c.name = String(z.name)
		for r in z.rects:
			var rect := Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1])
			c.runs.append(rect)
			# inset at the ends (along the run), not across it
			if rect.size.x > rect.size.y:
				c.catch.append(Rect2(rect.position.x + INSET, rect.position.y, rect.size.x - 2.0 * INSET, rect.size.y))
			else:
				c.catch.append(Rect2(rect.position.x, rect.position.y + INSET, rect.size.x, rect.size.y - 2.0 * INSET))
		for bx in z.boxes:
			var n := Vector3(bx[2], 0.0, -bx[3])
			var mouth := _w(bx[0], bx[1], WATER + 0.18) + n * 0.21
			c.boxes.append([mouth, n])
			var mi := MeshInstance3D.new()
			mi.mesh = sm
			mi.material_override = _spark_mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			mi.global_transform = Transform3D(Basis.looking_at(-n, Vector3.UP), mouth - n * 0.1)
			mi.visible = false
			mi.custom_aabb = AABB(Vector3(-2, -2, -2), Vector3(4, 4, 4))
			c.sparks.append(mi)
			var a := AudioStreamPlayer3D.new()
			var st: AudioStream = (_streams["buzz_loop"] as AudioStream).duplicate() if _streams.has("buzz_loop") else null
			if st is AudioStreamOggVorbis:
				(st as AudioStreamOggVorbis).loop = true
			a.stream = st
			a.bus = "World"
			a.unit_size = 2.5
			a.max_distance = 24.0
			a.volume_db = -80.0
			a.pitch_scale = 1.0 + 0.01 * c.id
			add_child(a)
			a.global_position = mouth
			c.buzz.append(a)
		circs.append(c)


## The sparks' mesh: 28 streaks (two triangles each: UV.x seed, UV.y 0 at
## the head, 1 at the tail; VERTEX.x the side) and the glare quad (UV.x -1,
## VERTEX.xy its corners).
func _spark_mesh() -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in 28:
		var s := float(i) * 0.6180339 + 0.13
		var n0 := v.size()
		for q in [[-1.0, 0.0], [1.0, 0.0], [1.0, 1.0], [-1.0, 1.0]]:
			v.append(Vector3(q[0], 0.0, 0.0))
			uv.append(Vector2(s, q[1]))
		idx.append_array([n0, n0 + 1, n0 + 2, n0, n0 + 2, n0 + 3])
	var g0 := v.size()
	for q in [[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]]:
		v.append(Vector3(q[0], q[1], 0.0))
		uv.append(Vector2(-1.0, 0.0))
	idx.append_array([g0, g0 + 1, g0 + 2, g0, g0 + 2, g0 + 3])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = idx
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return am


## Starts the hazard over (tests: the same seed, the same night).
func sim_reset(sd: int) -> void:
	_rng.seed = sd
	sim_time = 0.0
	sim_caught = 0
	warn_log.clear()
	_caught_by = -1
	var first := [[16.0, 28.0], [30.0, 55.0], [42.0, 70.0]]
	for c in circs:
		c.state = SAFE
		c.t = 0.0
		var f: Array = first[mini(c.id, 2)]
		c.len = _rng.randf_range(f[0], f[1])
		c.lamp = 0.0
		c.arc_left = 0.0
		c.arc_amt = 0.0


## One step of the hazard (the scheduler, the catch) with you at world
## point p. The level runs it every frame; the fairness test runs it
## directly (sim = true) with its own walker.
func sim_step(p: Vector3, dt: float) -> void:
	sim_time += dt
	var bp := _b(p)
	for c in circs:
		c.t += dt
		match c.state:
			SAFE:
				if c.t >= c.len and not _film:
					if _can_warn(c, bp):
						_set_state(c, WARNING)
					else:
						c.len += _rng.randf_range(3.0, 8.0)
			WARNING:
				if c.t >= WARN:
					_set_state(c, LIVE)
			LIVE:
				if c.t >= c.len:
					_set_state(c, SAFE)
	if hazards_on and _caught_by < 0:
		for c in circs:
			if c.state != LIVE:
				continue
			for r in c.catch:
				if r.has_point(bp):
					sim_caught += 1
					_caught_by = c.id
					if not sim:
						_electrocuted(c, p)
					return


func _can_warn(c: Circ, bp: Vector2) -> bool:
	var live := 0
	for o in circs:
		if o != c and o.state != SAFE:
			live += 1
			for pr in EXCLUSIVE:
				if (pr as Array).has(c.id) and (pr as Array).has(o.id):
					return false
	if live >= MAX_LIVE:
		return false
	# more often where you are: a far circuit waits a while (half the time)
	var near := INF
	for r in c.runs:
		near = minf(near, _rect_dist(r, bp))
	if near > 22.0 and _rng.randf() < 0.5:
		return false
	return true


static func _rect_dist(r: Rect2, p: Vector2) -> float:
	var dx := maxf(maxf(r.position.x - p.x, p.x - r.end.x), 0.0)
	var dy := maxf(maxf(r.position.y - p.y, p.y - r.end.y), 0.0)
	return sqrt(dx * dx + dy * dy)


func _set_state(c: Circ, s: int) -> void:
	c.state = s
	c.t = 0.0
	match s:
		WARNING:
			c.len = WARN
			warn_log.append({"t": sim_time, "c": c.id})
			c.arc_next = 0.4
		LIVE:
			c.len = _rng.randf_range(LIVE_MIN, LIVE_MAX)
		SAFE:
			c.len = _rng.randf_range(DEAD_MIN, DEAD_MAX)
	if sim or not _events:
		return
	var at: Vector3 = c.boxes[0][0]
	match s:
		WARNING:
			_play_at(_streams.get("relay_close"), at, -2.0, 1.0, 6.0)
			_play_2d(_streams.get("relay_close"), -20.0, 0.95)
		LIVE:
			_play_at(_streams.get("relay_close"), at, 0.0, 0.8, 6.0)
			_play_2d(_streams.get("relay_close"), -18.0, 0.8)
		SAFE:
			_play_at(_streams.get("relay_trip"), at, 0.0, 1.0, 6.0)
			_play_2d(_streams.get("relay_trip"), -18.0, 1.0)


## Forces circuit i into state s, `into` s into it (shots, the film).
func force_state(i: int, s: int, into := 0.0) -> void:
	var c := circs[i]
	_set_state(c, s)
	c.t = into
	if s == LIVE:
		c.lamp = 1.0


## The run you stepped into was live.
func _electrocuted(c: Circ, p: Vector3) -> void:
	_play_2d(_streams.get("shock"), 0.0, 1.0)
	shake(0.05, 0.6)
	c.arc_amt = 1.0
	c.arc_left = 0.6
	ring(p, 1.5)
	catch_player(["The water was live.", "You never felt it go through you.",
			"Then: the hum, and dry carpet under your hands."])


func circuit_state(i: int) -> int:
	return circs[i].state


func catch_rects(i: int) -> Array[Rect2]:
	return circs[i].catch


# ------------------------------------------------------------- the props ---

func _build_props() -> void:
	var scene := load(DIR + "models/props.glb") as PackedScene
	if scene == null:
		return
	var inst := scene.instantiate()
	var meshes := {}
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var key := String(m.name)
		for k in ["prop_chair", "prop_bottle", "prop_wood", "prop_carton", "prop_body"]:
			if key.begins_with(k) or (m.get_parent() and String(m.get_parent().name).begins_with(k)):
				meshes[k] = m.mesh
	inst.free()
	var tex := {"prop_chair": "models/prop_chair_diff.jpg",
			"prop_bottle": "models/prop_bottle_diff.jpg", "prop_carton": "textures/cardboard_diff.jpg",
			"prop_wood": "", "prop_body": "textures/coverall_diff.jpg"}
	var tint := {"prop_chair": Vector3(0.34, 0.33, 0.30), "prop_bottle": Vector3(0.36, 0.35, 0.30),
			"prop_carton": Vector3.ONE, "prop_wood": Vector3(0.22, 0.17, 0.11), "prop_body": Vector3.ONE}
	var shp: Shader = load(DIR + "flooded_prop.gdshader")
	var mats := {}
	for k in meshes:
		var m := ShaderMaterial.new()
		m.shader = shp
		if tex[k] != "":
			m.set_shader_parameter("albedo_tex", load(DIR + String(tex[k])))
		m.set_shader_parameter("albedo", tint[k])
		m.set_shader_parameter("multimesh", k != "prop_body")
		m.set_shader_parameter("use_vcol", k == "prop_body")
		m.set_shader_parameter("roughness", 0.35 if k in ["prop_chair", "prop_bottle"] else 0.85)
		mats[k] = m
		_prop_mats.append(m)
	# what floats where: cartons, boxes, jugs, timber, two chairs, spread
	# over the corridors and junctions (and a few in the rooms by the doors)
	var kinds := [["prop_carton", 18, -0.008], ["prop_bottle", 10, 0.10], ["prop_wood", 7, 0.024], ["prop_chair", 1, 0.07]]
	var prng := RandomNumberGenerator.new()
	prng.seed = 4206
	var pool: Array = []
	var total := 0.0
	for s in _spaces:
		if s[2] in ["corridor", "junction", "room"]:
			var a: float = (s[1] as Rect2).get_area() * (0.35 if s[2] == "room" else 1.0)
			pool.append([s[1], a])
			total += a
	for kd in kinds:
		var k: String = kd[0]
		if not meshes.has(k):
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = meshes[k]
		mm.instance_count = int(kd[1])
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = mats[k]
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)
		mmi.custom_aabb = AABB(Vector3(-20, LEVEL_Y - 2, -5), Vector3(50, 6, 40))
		_mms[k] = mm
		for i in mm.instance_count:
			var pick := prng.randf() * total
			var rect: Rect2 = pool[0][0]
			for e in pool:
				pick -= float(e[1])
				if pick <= 0.0:
					rect = e[0]
					break
			var inner := rect.grow(-0.45)
			var p := Vector2(prng.randf_range(inner.position.x, inner.end.x), prng.randf_range(inner.position.y, inner.end.y))
			_debris.append({"mm": mm, "i": i, "p": p, "v": Vector2.ZERO, "sink": float(kd[2]), "ph": prng.randf() * TAU,
					"yaw": prng.randf() * TAU, "w": prng.randf_range(-0.05, 0.05), "light": Vector3.ZERO, "kind": k})
	# the shape in coveralls, face down in C1
	if meshes.has("prop_body"):
		_body = MeshInstance3D.new()
		_body.mesh = meshes["prop_body"]
		_body.material_override = mats["prop_body"]
		_body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_body)
		_body_s = 0.3
	_place_props(0.0)


func _place_props(delta: float) -> void:
	var pp := player.global_position if player else Vector3.INF
	var pv := Vector2(player.velocity.x, -player.velocity.z) if player else Vector2.ZERO
	var pb := _b(pp)
	for d in _debris:
		var p: Vector2 = d.p
		var v: Vector2 = d.v
		# wading into it pushes it off; the water drags it to a stop
		var to := p - pb
		var dist := to.length()
		if delta > 0.0 and dist < 0.75 and pp.y < LEVEL_Y + WATER:
			var push := (0.75 - dist) / 0.75
			v += (to / maxf(dist, 0.05) * 0.5 + pv * 0.6) * push * delta * 3.0
			if push > 0.4 and v.length() > 0.08 and randf() < delta * 2.0:
				ring(_w(p.x, p.y, WATER), 0.35)
		v *= exp(-delta * 0.9)
		var np := p + v * delta
		if not _in_walk(np, 0.25):
			v = -v * 0.3
			np = p
		d.p = np
		d.v = v
		d.yaw = float(d.yaw) + (float(d.w) + v.length() * 0.8) * delta
		var t := _clock + float(d.ph)
		var y := WATER - float(d.sink) + sin(t * 1.25) * (0.003 if d.kind == "prop_carton" else 0.01)
		# (a sodden carton lies on the water, flat: it mustn't dip through it)
		var ta := 0.012 if d.kind == "prop_carton" else 0.04
		var tilt := Basis(Vector3.RIGHT, sin(t * 0.9) * ta) * Basis(Vector3.BACK, sin(t * 1.1 + 1.0) * ta)
		var xf := Transform3D(tilt * Basis(Vector3.UP, float(d.yaw)), _w(np.x, np.y, y))
		var mm: MultiMesh = d.mm
		mm.set_instance_transform(d.i, xf)
		var l: Vector3 = d.light
		mm.set_instance_custom_data(d.i, Color(l.x, l.y, l.z, 0.0))
	if _body:
		var a: Array = D.body_path[0]
		var b: Array = D.body_path[1]
		_body_s += _body_dir * delta * 0.035 / Vector2(b[0] - a[0], b[1] - a[1]).length()
		if _body_s > 1.0 or _body_s < 0.0:
			_body_dir = -_body_dir
			_body_s = clampf(_body_s, 0.0, 1.0)
		var e := smoothstep(0.0, 1.0, _body_s)
		var bp := Vector2(lerpf(a[0], b[0], e), lerpf(a[1], b[1], e))
		var t := _clock
		var yaw := PI + 0.25 * sin(t * 0.07) + 0.15
		var tilt := Basis(Vector3.RIGHT, sin(t * 0.6) * 0.02) * Basis(Vector3.BACK, sin(t * 0.45) * 0.025)
		# (its back just out of the water: the mesh's top is 0.627 over its base, scaled 0.85)
		var y := WATER - 0.627 * 0.85 + 0.07 + sin(t * 0.8) * 0.008
		_body.global_transform = Transform3D(tilt * Basis(Vector3.UP, yaw) * Basis().scaled(Vector3.ONE * 0.85), _w(bp.x, bp.y, y))


func _in_walk(p: Vector2, margin: float) -> bool:
	for s in _spaces:
		if s[2] == "stair":
			continue
		if (s[1] as Rect2).grow(-margin).has_point(p):
			return true
	return false


# ---------------------------------------------------------- the figure ---

func _update_figures(delta: float) -> void:
	if not _events or _film and _fig_on < 0:
		return
	var pb := _b(player.global_position)
	var here := _space_at(pb)
	if _fig_on < 0:
		for i in D.figures.size():
			if _fig_state[i] != 0:
				continue
			var f: Dictionary = D.figures[i]
			if not (f.from as Array).has(here):
				continue
			var fp := Vector2(f.p[0], f.p[1])
			var dd := fp.distance_to(pb)
			if dd > 8.0 and dd < 28.0:
				show_figure(i)
				break
		return
	var f2: Dictionary = D.figures[_fig_on]
	var fp2 := Vector2(f2.p[0], f2.p[1])
	var d2 := fp2.distance_to(pb)
	if d2 < 6.5 and _dip_t < 0.0:
		var who := _fig_on
		_dip(func() -> void:
			if _figure:
				_figure.visible = false
			_fig_state[who] = 2
			_fig_on = -1
			var at := _w(fp2.x, fp2.y, WATER)
			_play_at(_streams.get("wash"), at, -8.0, 0.9, 3.0)
			ring(at, 1.2))
	elif not (f2.from as Array).has(here) and d2 > 12.0 and _dip_t < 0.0:
		_figure.visible = false
		_fig_state[_fig_on] = 0
		_fig_on = -1
	if _figure and _figure.visible:
		var fw := _w(fp2.x, fp2.y, FLOOR)
		var to := player.global_position - fw
		_figure.global_transform = Transform3D(Basis(Vector3.UP, atan2(to.x, to.z)), fw)
		_figure.update(delta)


## Puts figure i where it stands (seen from far down its corridor).
func show_figure(i: int) -> void:
	var f: Dictionary = D.figures[i]
	var fw := _w(f.p[0], f.p[1], FLOOR)
	if _figure == null:
		_figure = add_figure(Transform3D(Basis(), fw), "tall", Color(0.55, 0.55, 0.55), 1.0)
		_figure.play("Idle_Standing")
	_figure.visible = true
	_fig_state[i] = 1
	_fig_on = i
	var to := player.global_position - fw
	_figure.global_transform = Transform3D(Basis(Vector3.UP, atan2(to.x, to.z)), fw)
	_figure.set_env_light(_light_color(fw + Vector3(0, 1.6, 0)) * 1.2 * _ae)


## The battery lights dip (all together: the same batteries), `cb` at the
## bottom of the dip.
func _dip(cb: Callable) -> void:
	_dip_t = 0.0
	_dip_cb = cb


func _space_at(bp: Vector2) -> String:
	for s in _spaces:
		if (s[1] as Rect2).has_point(bp):
			return s[0]
	return ""


# -------------------------------------------------------------- the light ---

## Light reaching p (engine units of E / pi): the lamps in the space you're
## in and the ones next to it, by the inverse square (no walls).
func _light_level(p: Vector3) -> Vector3:
	var bp := _b(p)
	var here := _space_at(bp)
	var e := Vector3(0.0015, 0.0015, 0.0015)
	for l in D.lamps:
		var g: int = l.g
		if g < 0 or l.broken:
			continue
		var c := circs[g]
		if c.lamp <= 0.001:
			continue
		var lp := _w(l.p[0], l.p[1], float(D.spaces[l.space].ceil) - 0.14)
		var d2 := maxf(lp.distance_squared_to(p), 0.5)
		if d2 > 120.0:
			continue
		e += _jar_rgb * JAR_I * c.lamp / d2 * _seen_from(here, String(l.space))
	for em in D.emergency:
		var ep := _w(em.p[0] + em.n[0] * 0.15, em.p[1] + em.n[1] * 0.15, float(em.z))
		var d2 := maxf(ep.distance_squared_to(p), 0.6)
		if d2 > 200.0:
			continue
		var sid := _space_at(_b(ep))
		e += _em_rgb * EM_I * float(em.level) * _g3 / d2 * _seen_from(here, sid)
	if bp.x > -0.5 and bp.x < SW + 0.5 and bp.y > -2.5 and bp.y < SL + 0.5:
		for k in 2:
			var sp := _w(DOOR_X, 0.12 if k == 0 else SL - 0.12, LAMP_Z if k == 0 else LAMP_HZ)
			e += _jar_rgb.lerp(Vector3.ONE, 0.6) * ST_I * _g3 / maxf(sp.distance_squared_to(p), 0.6)
	if here == "PUMP" or here == "CE":
		var hp := _w(D.hatch.c[0], D.hatch.c[1], float(D.spaces.PUMP.ceil) + 0.3)
		e += _hatch_rgb * HATCH_I * 3.0 / maxf(hp.distance_squared_to(p), 0.5)
	for c in circs:
		if c.arc_amt > 0.0:
			for bx in c.boxes:
				var d2 := maxf((bx[0] as Vector3).distance_squared_to(p), 0.3)
				e += Vector3(0.7, 0.82, 1.0) * ARC_I * c.arc_amt * 0.3 / d2
	return e


## How much of a lamp in space `there` reaches space `here` (the same
## space, a space opening onto it, or not at all).
func _seen_from(here: String, there: String) -> float:
	if here == there or here == "":
		return 1.0
	var a: Array = D.spaces[here].rect if D.spaces.has(here) else []
	var b: Array = D.spaces[there].rect if D.spaces.has(there) else []
	if a.is_empty() or b.is_empty():
		return 0.3
	var touch := absf(a[2] - b[0]) < 0.01 or absf(b[2] - a[0]) < 0.01 or absf(a[3] - b[1]) < 0.01 or absf(b[3] - a[1]) < 0.01
	return 0.6 if touch else 0.0


func _light_color(p: Vector3) -> Color:
	var e := _light_level(p)
	return Color(e.x, e.y, e.z)


## (At the body cam's exposure: the level's shaders apply it themselves.)
func light_at(p: Vector3) -> Color:
	return _light_color(p) * _ae


func albedo_at(p: Vector3, n: Vector3) -> Color:
	if p.y < LEVEL_Y + WATER + 0.02 and n.y > 0.5:
		return Color(0.03, 0.03, 0.025)
	if n.y > 0.7 or n.y < -0.7:
		return Color(0.29, 0.28, 0.26)
	return Color(0.40, 0.385, 0.35)


## The lamps' light now (groups 0..3), the arcs, the water and the props.
func _apply_lights(delta: float) -> void:
	for c in circs:
		var target := 0.0
		match c.state:
			WARNING:
				var u := c.t / WARN
				var slot := floori(sim_time * 11.0 + c.id * 7.0)
				var hh := _hash(slot * 31 + c.id * 101)
				var on := hh < 0.25 + 0.6 * u
				target = (0.35 + 0.65 * _hash(slot * 17 + 3)) if on else 0.03
			LIVE:
				target = 0.96 + 0.04 * sin(sim_time * 9.0 + c.id)
		if c.arc_left > 0.0:
			target *= 0.35 + 0.65 * randf()
		# a filament heats and cools in a tenth of a second or so
		var rate := 18.0 if target > c.lamp else 9.0
		c.lamp = lerpf(c.lamp, target, 1.0 - exp(-rate * delta)) if delta > 0.0 else target
		set_light_group(c.id, Color(_jar_rgb.x, _jar_rgb.y, _jar_rgb.z), c.lamp)
	set_light_group(3, Color(_em_rgb.x, _em_rgb.y, _em_rgb.z), _g3)
	# arcs: per box slot (0..3)
	var arcs: Array[Vector4] = []
	var zones: Array[Vector4] = []
	var zamt := Vector4.ZERO
	for c in circs:
		for bi in c.boxes.size():
			var mouth: Vector3 = c.boxes[bi][0]
			var amt := c.arc_amt if bi == c.arc_box or c.boxes.size() == 1 else c.arc_amt * 0.25
			arcs.append(Vector4(mouth.x, mouth.y, mouth.z, ARC_I * amt))
			if bi < c.sparks.size():
				var sp: MeshInstance3D = c.sparks[bi]
				sp.visible = amt > 0.02
				sp.set_instance_shader_parameter("burst", clampf(amt, 0.0, 1.0))
		var tremble := 0.0
		if c.state == WARNING:
			tremble = 0.12 + 0.5 * c.t / WARN + c.arc_amt * 0.3
		elif c.state == LIVE:
			tremble = 1.0
		for r in c.runs:
			if zones.size() < 4:
				zamt[zones.size()] = tremble
				zones.append(Vector4(r.position.x, -r.end.y, r.end.x, -r.position.y))
	while arcs.size() < 4:
		arcs.append(Vector4.ZERO)
	while zones.size() < 4:
		zones.append(Vector4.ZERO)
	var torch := Vector4.ZERO
	var tpos := Vector3.ZERO
	var tdir := Vector3.FORWARD
	if player:
		tpos = player.flash_rig.global_position
		tdir = -player.flash_rig.global_basis.z
		if player.flashlight_on:
			var ang := deg_to_rad(player.flashlight.spot_angle)
			torch = Vector4(TORCH_I, player.flashlight.spot_range * 0.6, cos(ang), cos(ang * 0.45))
	for m in _mats:
		m.set_shader_parameter("arcs", arcs)
		m.set_shader_parameter("torch_pos", tpos)
		m.set_shader_parameter("torch_dir", tdir)
		m.set_shader_parameter("torch", torch)
	for m in _prop_mats:
		m.set_shader_parameter("arcs", arcs)
	_spark_mat.set_shader_parameter("now", _clock)
	_water_mat.set_shader_parameter("now", _clock)
	_water_mat.set_shader_parameter("rings", _rings)
	_water_mat.set_shader_parameter("zones", zones)
	_water_mat.set_shader_parameter("zone_amt", zamt)
	_water_mat.set_shader_parameter("arcs", arcs)
	_water_mat.set_shader_parameter("torch_pos", tpos)
	_water_mat.set_shader_parameter("torch_dir", tdir)
	_water_mat.set_shader_parameter("torch", torch)
	var cam := player.camera.global_position if player else _w(DOOR_X, 1.0, 1.6)
	_water_mat.set_shader_parameter("env_light", _light_level(cam - Vector3(0, 0.3, 0)))
	_set_glints(cam)
	_set_refl_box()


## The box the water mirrors: the space you're in, and the one you're
## looking into if that's another (a junction and the corridor beyond).
func _set_refl_box() -> void:
	if player == null:
		return
	var cam := player.camera.global_position
	var f := -player.camera.global_basis.z
	var a := _space_rect(_b(cam))
	if a.size == Vector2.ZERO:
		return
	var b := _space_rect(_b(cam + Vector3(f.x, 0.0, f.z).normalized() * 2.4))
	var r := a.merge(b) if b.size != Vector2.ZERO else a
	var sid := _space_at(_b(cam))
	var ceil_y := LEVEL_Y + (float(D.spaces[sid].ceil) if sid != "" and sid != "S" else H - SLAB)
	_water_mat.set_shader_parameter("refl_box", Vector4(r.position.x, -r.end.y, r.end.x, -r.position.y))
	_water_mat.set_shader_parameter("refl_ceil", ceil_y)


func _space_rect(bp: Vector2) -> Rect2:
	for s in _spaces:
		if (s[1] as Rect2).has_point(bp):
			return s[1]
	return Rect2()


## The lamps mirrored in the water: the eight nearest burning ones.
func _set_glints(cam: Vector3) -> void:
	var cand: Array = []
	for l in D.lamps:
		var g: int = l.g
		if g < 0 or l.broken or circs[g].lamp <= 0.01:
			continue
		var lp := _w(l.p[0], l.p[1], float(D.spaces[l.space].ceil) - 0.15)
		cand.append([lp.distance_squared_to(cam), lp, JAR_EMIT * circs[g].lamp, _jar_rgb, 0.06, Vector4.ZERO])
	for em in D.emergency:
		var ep := _w(em.p[0] + em.n[0] * 0.13, em.p[1] + em.n[1] * 0.13, float(em.z) + 0.09)
		# (its two heads aim out from the wall and 30 degrees down)
		var ax := Vector3(em.n[0] * 0.866, -0.5, -em.n[1] * 0.866)
		cand.append([ep.distance_squared_to(cam), ep, EM_EMIT * float(em.level) * _g3 * 0.5, _em_rgb, 0.07,
				Vector4(ax.x, ax.y, ax.z, 1.0)])
	for k in 2:
		var sp := _w(DOOR_X, 0.12 if k == 0 else SL - 0.12, LAMP_Z if k == 0 else LAMP_HZ)
		cand.append([sp.distance_squared_to(cam), sp, ST_EMIT * 0.22 * _g3, Vector3.ONE, 0.12, Vector4.ZERO])
	var hp := _w(D.hatch.c[0], D.hatch.c[1], float(D.spaces.PUMP.ceil) + 0.25)
	cand.append([hp.distance_squared_to(cam), hp, HATCH_EMIT * 1.5, _hatch_rgb, 0.4, Vector4(0, -1, 0, 1)])
	cand.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var lamps: Array[Vector4] = []
	var cols: Array[Vector3] = []
	var radii: Array[float] = []
	var axes: Array[Vector4] = []
	for i in 8:
		if i < cand.size() and float(cand[i][0]) < 500.0:
			var e: Array = cand[i]
			var lp: Vector3 = e[1]
			lamps.append(Vector4(lp.x, lp.y, lp.z, e[2]))
			cols.append(e[3])
			radii.append(e[4])
			axes.append(e[5])
		else:
			lamps.append(Vector4.ZERO)
			cols.append(Vector3.ZERO)
			radii.append(0.0)
			axes.append(Vector4.ZERO)
	_water_mat.set_shader_parameter("lamps", lamps)
	_water_mat.set_shader_parameter("lamp_axis", axes)
	_water_mat.set_shader_parameter("lamp_rgb", cols)
	_water_mat.set_shader_parameter("lamp_r", radii)


static func _hash(i: int) -> float:
	var x := (i * 374761393 + 668265263) & 0x7FFFFFFF
	x = ((x ^ (x >> 13)) * 1274126177) & 0x7FFFFFFF
	return float(x & 0xFFFF) / 65535.0


# ---------------------------------------------------------- the audio ---

func _load_sounds() -> void:
	for f in DirAccess.get_files_at(AUD):
		var n := f.trim_suffix(".import").trim_suffix(".remap")
		if n.ends_with(".ogg") and not _streams.has(n.get_basename()):
			_streams[n.get_basename()] = load(AUD + n)
	for i in 10:
		var a := AudioStreamPlayer3D.new()
		a.bus = "World"
		a.unit_size = 5.0
		a.max_distance = 60.0
		add_child(a)
		_pool.append(a)


func _pick(prefix: String) -> AudioStream:
	var c := []
	for k in _streams:
		if String(k).begins_with(prefix):
			c.append(_streams[k])
	return c[_rng.randi() % c.size()] if not c.is_empty() else null


func _play_at(st: AudioStream, at: Vector3, db := -6.0, pitch := 1.0, unit := 5.0) -> AudioStreamPlayer3D:
	if st == null or sim or not _events:
		return null
	var a := _pool[_pool_i]
	_pool_i = (_pool_i + 1) % _pool.size()
	a.stream = st
	a.volume_db = db
	a.pitch_scale = pitch
	a.unit_size = unit
	a.global_position = at
	a.play()
	return a


func _play_2d(st: AudioStream, db: float, pitch := 1.0) -> void:
	if st == null or sim or not _events:
		return
	var a := AudioStreamPlayer.new()
	a.stream = st
	a.volume_db = db
	a.pitch_scale = pitch
	a.bus = "World"
	add_child(a)
	a.play()
	a.finished.connect(a.queue_free)


func _build_audio() -> void:
	add_loop(_streams.get("room_loop"), Vector3.INF, -15.0)
	add_loop(_streams.get("hatch_hum"), _w(D.hatch.c[0], D.hatch.c[1], float(D.spaces.PUMP.ceil) + 0.5), -14.0,
			{"unit_size": 2.0, "max_distance": 14.0})
	_wade_audio = AudioStreamPlayer.new()
	var ws: AudioStream = _streams.get("wade_loop")
	if ws:
		ws = ws.duplicate()
		(ws as AudioStreamOggVorbis).loop = true
	_wade_audio.stream = ws
	_wade_audio.bus = "World"
	_wade_audio.volume_db = -60.0
	add_child(_wade_audio)


func _update_audio(delta: float) -> void:
	# your own wading, louder the faster you go
	if _wade_audio.stream and not _wade_audio.playing:
		_wade_audio.play()
	var wading := player.in_water() and player.is_on_floor()
	var k := clampf(_speed / WADE_HURRY, 0.0, 1.0) if wading else 0.0
	_wade_audio.volume_db = lerpf(_wade_audio.volume_db, -40.0 + 34.0 * sqrt(k) if k > 0.03 else -60.0, 1.0 - exp(-6.0 * delta))
	_wade_audio.pitch_scale = 0.9 + 0.2 * k
	# rings from your legs
	_wade_t -= delta * (0.4 + 2.0 * k)
	if wading and k > 0.08 and _wade_t <= 0.0:
		_wade_t = 1.0
		ring(player.global_position + Vector3(0, 0, 0) - player.global_basis.z * 0.25, 0.4 + 0.8 * k)
	# drips off the pipes near you, a gurgle somewhere, something going in far off
	_drip_t -= delta
	if _drip_t <= 0.0:
		_drip_t = _rng.randf_range(0.7, 2.6)
		var p := player.global_position + Vector3(_rng.randf_range(-7, 7), 0, _rng.randf_range(-7, 7))
		if _in_walk(_b(p), 0.1):
			var at := Vector3(p.x, LEVEL_Y + WATER + 0.01, p.z)
			_play_at(_pick("drip_"), at, -10.0, _rng.randf_range(0.9, 1.15), 2.5)
			ring(at, 0.2)
	_gurgle_t -= delta
	if _gurgle_t <= 0.0:
		_gurgle_t = _rng.randf_range(14.0, 30.0)
		var p2 := player.global_position + Vector3(_rng.randf_range(-12, 12), 0, _rng.randf_range(-12, 12))
		_play_at(_pick("gurgle_"), Vector3(p2.x, LEVEL_Y + WATER + 1.5, p2.z), -12.0, _rng.randf_range(0.85, 1.1), 3.0)
	_splash_t -= delta
	if _splash_t <= 0.0:
		_splash_t = _rng.randf_range(40.0, 90.0)
		var ang := _rng.randf() * TAU
		var p3 := player.global_position + Vector3(cos(ang), 0, sin(ang)) * _rng.randf_range(16.0, 24.0)
		_play_at(_pick("splash_far_"), Vector3(p3.x, LEVEL_Y + WATER, p3.z), -10.0, _rng.randf_range(0.8, 1.0), 4.0)
	# the circuits: buzz and arcs
	for c in circs:
		var db := -80.0
		if c.state == WARNING:
			db = lerpf(-32.0, -10.0, c.t / WARN) + c.arc_amt * 6.0
		elif c.state == LIVE:
			db = -6.0 + c.arc_amt * 4.0
		for a in c.buzz:
			if db <= -79.0:
				if a.playing:
					a.volume_db = lerpf(a.volume_db, -80.0, 1.0 - exp(-10.0 * delta))
					if a.volume_db < -70.0:
						a.stop()
				continue
			if not a.playing and a.stream:
				a.play()
			a.volume_db = lerpf(a.volume_db, db, 1.0 - exp(-8.0 * delta))


## Arcing: bursts at the junction boxes (more and more often through the
## warning, now and then while live).
func _update_arcs(delta: float) -> void:
	for c in circs:
		if c.arc_left > 0.0:
			c.arc_left -= delta
			c.arc_amt = randf_range(0.3, 1.0) if c.arc_left > 0.0 else 0.0
			continue
		c.arc_amt = 0.0
		if c.state == SAFE:
			continue
		c.arc_next -= delta
		if c.arc_next <= 0.0:
			var u := c.t / WARN
			c.arc_next = lerpf(2.6, 0.7, u) * _rng.randf_range(0.6, 1.4) if c.state == WARNING else _rng.randf_range(2.0, 5.0)
			c.arc_left = _rng.randf_range(0.08, 0.45)
			c.arc_box = _rng.randi() % c.boxes.size()
			var at: Vector3 = c.boxes[c.arc_box][0]
			_play_at(_pick("arc_"), at, -2.0, _rng.randf_range(0.9, 1.1), 4.0)
			ring(Vector3(at.x, LEVEL_Y + WATER, at.z), 0.5)


# --------------------------------------------------------------- the game ---

func _process(delta: float) -> void:
	if player == null or sim:
		return
	_clock += delta
	var p := player.global_position
	if _last_p.is_finite() and delta > 0.0:
		var v := Vector2(p.x - _last_p.x, p.z - _last_p.z).length() / delta
		_speed = lerpf(_speed, minf(v, 3.0), 1.0 - exp(-8.0 * delta))
	_last_p = p
	if _events and not _done:
		sim_step(p, delta)
	_update_arcs(delta)
	# the battery lights: a faint unsteadiness, and the dip
	var g := 1.0 - 0.03 * (0.5 + 0.5 * sin(_clock * 0.7)) * (0.5 + 0.5 * sin(_clock * 2.3))
	if _dip_t >= 0.0:
		var was := _dip_t
		_dip_t += delta
		var k := _dip_t / 1.1
		g *= 1.0 - 0.94 * sin(clampf(k, 0.0, 1.0) * PI) * (0.7 + 0.3 * randf())
		if was < 0.55 and _dip_t >= 0.55 and _dip_cb.is_valid():
			_dip_cb.call()
			_dip_cb = Callable()
		if _dip_t > 1.1:
			_dip_t = -1.0
	_g3 = g
	_apply_lights(delta)
	_light_t -= delta
	if _light_t <= 0.0:
		_light_t = 0.25
		for d in _debris:
			var dp: Vector2 = d.p
			d.light = _light_level(_w(dp.x, dp.y, WATER + 0.2))
		if _body:
			var l := _light_level(_body.global_position + Vector3(0, 0.6, 0))
			_body.set_instance_shader_parameter("prop_light", Vector4(l.x, l.y, l.z, 0.0))
	_place_props(delta)
	_update_figures(delta)
	_update_audio(delta)
	_update_exposure(delta)
	if _figure and _figure.visible:
		# (lit as the walls round it are, at the body cam's exposure)
		var fl := _figure.global_position + Vector3(0, 1.6, 0)
		_figure.set_env_light(_light_color(fl) * 1.2 * _ae)


## The body cam's exposure: meters the light round you (as the stairwell)
## and the torch's light on what fills the frame: a fan of rays (centre
## weighted, as a camera meters), each the torch's illuminance where it
## lands (inverse square, in or out of the beam) times what that surface
## gives back (the block, the slab; the water a tenth). Applied in the
## shaders (`gain`), not by the tone mapper: a dark scene left to the tone
## mapper bands in the phone's 10-bit colour buffer.
func _update_exposure(delta: float) -> void:
	var cam := player.camera.global_position
	var bs := player.camera.global_basis
	var f := -bs.z
	var l3 := 0.5 * _light_level(cam - Vector3(0, 0.6, 0)) + 0.5 * _light_level(cam + f * 2.5 - Vector3(0, 0.6, 0))
	var l := l3.dot(Vector3(0.3, 0.59, 0.11))
	if player.flashlight_on:
		var space := get_world_3d().direct_space_state
		var cos_o := cos(deg_to_rad(player.flashlight.spot_angle))
		var wy := LEVEL_Y + WATER
		var hc := _w(D.hatch.c[0], D.hatch.c[1], 0.0)
		var hy := LEVEL_Y + float(D.spaces.PUMP.ceil)
		var sum := 0.0
		var wsum := 0.0
		for k in METER.size():
			var m: Vector3 = METER[k]
			var dir := (bs * Vector3(tan(m.x), tan(m.y), -1.0)).normalized()
			var q := PhysicsRayQueryParameters3D.create(cam, cam + dir * 14.0)
			q.exclude = [player.get_rid()]
			var hit := space.intersect_ray(q)
			var d: float = cam.distance_to(hit.position) if not hit.is_empty() else 14.0
			var wd := (cam.y - wy) / maxf(-dir.y, 0.001) if dir.y < 0.0 else INF
			var refl := 1.0
			if wd < d:
				d = wd
				refl = 0.1
			var cone := smoothstep(cos_o, lerpf(cos_o, 1.0, 0.6), dir.dot(f))
			sum += m.z * TORCH_I * (0.04 + cone) / maxf(d * d, 0.5) * refl
			wsum += m.z
			# the hatch's lit hole, if this ray goes up through it (its
			# luminance, as the light on a wall of albedo 0.4 would give)
			if dir.y > 0.05 and hit.is_empty() or (not hit.is_empty() and (hit.position as Vector3).y > hy):
				var th := (hy - cam.y) / maxf(dir.y, 0.001)
				var hp := cam + dir * th
				if absf(hp.x - hc.x) < 0.38 and absf(hp.z - hc.z) < 0.38:
					sum += m.z * HATCH_EMIT / 0.4
		l += sum / wsum
	var target := clampf(0.9 / maxf(l, 0.002), 0.15, 12.0)
	var rate := 0.7 if target > _ae else 3.0
	_ae = lerpf(_ae, target, 1.0 - exp(-delta * rate))
	if _ae_snap:
		_ae = target
		_ae_snap = false
	environment.tonemap_exposure = _base_exposure
	var gn := _ae
	for m in _mats:
		m.set_shader_parameter("gain", gn)
	for m in _prop_mats:
		m.set_shader_parameter("gain", gn)
	_water_mat.set_shader_parameter("gain", gn)
	_spark_mat.set_shader_parameter("gain", gn)


## Wading speed: the player's own drag (0.55 of a walk at full depth) is a
## shallow-water figure; in waist-deep water an adult manages WADE at a
## walk and WADE_HURRY at most (SPEC.md). After the player's physics each
## frame, its velocity is set so that its next frame's step (it eases toward
## its target speed) comes out at the researched speed, so the head bob and
## the footsteps follow it too.
func _clamp_wade(dt: float) -> void:
	if player == null or sim or not player.is_physics_processing() or player.busy() or not player.is_on_floor() \
			or dt <= 0.0:
		_vc_prev = Vector2.INF
		return
	var depth := player.water_depth()
	var s := clampf((depth - 0.25) / 0.45, 0.0, 1.0)
	var vh := Vector2(player.velocity.x, player.velocity.z)
	if s <= 0.0:
		_vc_prev = vh
		return
	var k := 1.0 - exp(-Player.ACCEL * dt)
	# what the player steered for this frame (it eased from our last value)
	var tgt := vh if not _vc_prev.is_finite() else (vh - _vc_prev * (1.0 - k)) / k
	tgt = tgt.limit_length(Player.SPRINT)
	var tl := tgt.length()
	var walk := Player.WALK * Player.WATER_MULT
	var hurry := Player.SPRINT * Player.WATER_MULT
	var want := tl / walk * WADE if tl <= walk else WADE + (tl - walk) / maxf(hurry - walk, 0.01) * (WADE_HURRY - WADE)
	want = minf(lerpf(tl, want, s), tl)
	var goal := tgt / maxf(tl, 0.001) * want if tl > 0.01 else Vector2.ZERO
	# water drag: the step eases toward it
	var vd := vh.lerp(goal, 1.0 - exp(-5.0 * dt)) if vh.length() > goal.length() else goal
	var vc := (vd - tgt * k) / (1.0 - k)
	player.velocity.x = vc.x
	player.velocity.z = vc.y
	_vc_prev = vc


class _Wade:
	extends Node
	var level: Node

	func _physics_process(delta: float) -> void:
		level.call("_clamp_wade", delta)


func on_enter() -> void:
	player.can_climb = false
	var cs := get_tree().current_scene
	_events = cs == null or not String(cs.scene_file_path).contains("level_shots")
	var w := _Wade.new()
	w.level = self
	w.name = "_wade"
	w.process_physics_priority = 100
	add_child(w)
	if _arrive_keep:
		player.pitch = _arrive_pitch
		player._apply_rotation()
	player.set_flashlight(true)
	_ae_snap = true


## Where you arrive: where you stood on STAIR 2's last flight when the water
## took you (the same x, the same spot on the flight, facing the same way,
## the same look up or down), else at the same spot by default: on the
## flight, 0.85 m deep, facing down it to the door.
func arrival() -> Transform3D:
	_arrive_keep = false
	var a: Array = D.arrival
	var bx := float(a[0])
	var by := float(a[1])
	var yaw := PI
	if player:
		var pb := _b(player.global_position)
		if pb.x > SW - FW + 0.15 and pb.x < SW - 0.15 and pb.y > LM + 0.05 and pb.y < LM + RUN * 0.5:
			bx = pb.x
			by = pb.y
			yaw = player.yaw
			_arrive_pitch = player.pitch
			_arrive_keep = true
	var z := (by - LM) * (H * 0.5) / RUN
	if z > WATER - 0.85:
		z = WATER - 0.85
		by = LM + z * RUN / (H * 0.5)
	return Transform3D(Basis(Vector3.UP, yaw), _w(bx, by, z))


func surface_at(_p: Vector3) -> int:
	return Player.SURF_CONCRETE


func camera_far() -> float:
	return 30.0 if low else 40.0


func wants_flashlight() -> bool:
	return true


## Block walls, a concrete slab and a floor of water: long, hard, wet.
func reverb() -> Dictionary:
	return {"room": 0.85, "damp": 0.2, "wet": 0.5}


func warm_materials() -> Array[Material]:
	var out := _kit_mats.duplicate()
	out.append(_water_mat)
	out.append(_spark_mat)
	for m in _prop_mats:
		out.append(m)
	return out


func on_leave() -> void:
	for i in 4:
		set_light_group(i)


func save_state() -> Dictionary:
	var cs := []
	for c in circs:
		cs.append([c.state, c.t, c.len])
	return {"circuits": cs, "figures": Array(_fig_state), "t": sim_time, "body": _body_s}


func load_state(d: Dictionary) -> void:
	var cs: Array = d.get("circuits", [])
	for i in mini(cs.size(), circs.size()):
		var e: Array = cs[i]
		circs[i].state = int(e[0])
		circs[i].t = float(e[1])
		circs[i].len = float(e[2])
		circs[i].lamp = 1.0 if circs[i].state == LIVE else 0.0
	var fs: Array = d.get("figures", [])
	for i in mini(fs.size(), _fig_state.size()):
		_fig_state[i] = 2 if int(fs[i]) != 0 else 0
	sim_time = float(d.get("t", 0.0))
	_body_s = float(d.get("body", 0.3))


# ------------------------------------------------------------------ shots ---

## A view from Blender point (x, y), feet at height z, turned `yaw_deg`
## (0 north, 90 west, 180 south, -90 east), pitched.
func _view(x: float, y: float, z: float, yaw_deg: float, pitch := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(yaw_deg)) * Basis(Vector3.RIGHT, pitch), _w(x, y, z))


func _calm() -> Callable:
	return func() -> void:
		for c in circs:
			_set_state(c, SAFE)
			c.lamp = 0.0
		if _figure:
			_figure.visible = false
		_fig_on = -1
		_ae_snap = true


func _with(i: int, s: int, into: float) -> Callable:
	return func() -> void:
		for c in circs:
			_set_state(c, SAFE)
			c.lamp = 0.0
		force_state(i, s, into)
		if s == WARNING:
			circs[i].arc_left = 0.6
			circs[i].arc_amt = 1.0
		if _figure:
			_figure.visible = false
		_fig_on = -1
		_ae_snap = true


func shots() -> Array:
	var a: Array = D.arrival
	var ya := float(D.zones[0].rects[0][1])
	return [
		{"name": "arrival", "transform": _view(a[0], a[1], a[2], 180.0, -0.30), "flashlight": true, "call": _calm(),
				"wait": 2.5},
		{"name": "arrival_dark", "transform": _view(a[0], a[1], a[2], 195.0, -0.25), "flashlight": false,
				"call": _calm(), "wait": 2.5},
		{"name": "landing_door", "transform": _view(DOOR_X + 0.45, 1.1, 0.0, 190.0, -0.12), "flashlight": true,
				"call": _calm()},
		{"name": "a1_east", "transform": _view(-3.0, -1.11, FLOOR, -90.0, -0.10), "flashlight": true, "call": _calm()},
		{"name": "a1_figure", "transform": _view(6.0, -1.11, FLOOR, -90.0, -0.02), "flashlight": false,
				"call": func() -> void:
					_calm().call()
					show_figure(0), "wait": 2.0},
		{"name": "m1_warn", "transform": _view(6.0, -1.3, FLOOR, 180.0, -0.12), "flashlight": true,
				"call": _with(0, WARNING, 7.0), "wait": 0.6},
		{"name": "m1_live", "transform": _view(6.0, -1.3, FLOOR, 180.0, -0.12), "flashlight": false,
				"call": _with(0, LIVE, 3.0), "wait": 2.0},
		{"name": "boiler", "transform": _view(-2.6, -3.0, FLOOR, 200.0, -0.08), "flashlight": true, "call": _calm()},
		{"name": "storage", "transform": _view(11.0, -2.9, FLOOR, 175.0, -0.10), "flashlight": true, "call": _calm()},
		{"name": "electrical", "transform": _view(-3.2, -11.8, FLOOR, 160.0, -0.06), "flashlight": true, "call": _calm()},
		{"name": "c1_body", "transform": _view(0.0, -18.95, FLOOR, 90.0, -0.24), "flashlight": true, "call": _calm(),
				"wait": 2.0},
		{"name": "e2_warn", "transform": _view(16.0, -9.6, FLOOR, 180.0, -0.10), "flashlight": true,
				"call": _with(2, WARNING, 9.0), "wait": 0.6},
		{"name": "c2_live", "transform": _view(6.2, -19.0, FLOOR, -90.0, -0.08), "flashlight": false,
				"call": _with(1, LIVE, 3.0), "wait": 2.0},
		{"name": "pump_door", "transform": _view(16.0, -18.6, FLOOR, 175.0, -0.05), "flashlight": true, "call": _calm()},
		{"name": "ladder", "transform": _view(13.6, -23.8, FLOOR, 165.0, 0.55), "flashlight": false, "call": _calm(),
				"wait": 2.0},
		{"name": "ya", "transform": _view(6.0, ya + 0.5, FLOOR, 0.0, -0.1), "flashlight": true, "call": _calm()},
	]


# ------------------------------------------------------------------ film ---

## Film (about 50 s): down the last of STAIR 2 into the water and through
## the door; wading by torch along A1; into M1 as its circuit comes in (the
## clunk, the stutter, the arcing) and back out of it before it goes live;
## the figure at the far end of A2, gone when you get near; the pump room,
## the ladder, up into the light.
func film() -> void:
	print("FILM_START frame %d" % Engine.get_frames_drawn())
	_film = true
	_events = true
	_fade_layer()
	for c in circs:
		_set_state(c, SAFE)
		c.lamp = 0.0
	# the half landing of B58: down the flight into the water, to the door
	player.set_flashlight(false)
	player.teleport(_w(SW - FW * 0.5 - 0.05, LM + RUN + 0.25, H * 0.5) + Vector3(0, 0.03, 0), PI)
	_ae_snap = true
	await _fade_to(0.0, 0.8)
	await _wait(0.6)
	await _walk_to([Vector2(SW - FW * 0.5 - 0.05, LM + RUN * 0.45)], 6.0, -0.35)
	player.set_flashlight(true)
	await _walk_to([Vector2(SW - FW * 0.5 - 0.1, LM + 0.2), Vector2(DOOR_X + 0.2, 0.9)], 6.0, -0.22)
	await _fade_to(1.0, 0.4)
	# A1, wading east by torch
	player.teleport(_w(-1.5, -1.0, FLOOR) + Vector3(0, 0.03, 0), deg_to_rad(-90.0))
	_ae_snap = true
	await _fade_to(0.0, 0.4)
	await _walk_to([Vector2(2.2, -1.15)], 5.0, -0.12)
	await _fade_to(1.0, 0.4)
	# M1: in, the circuit comes in; out again; it goes live behind you
	player.teleport(_w(6.0, -1.6, FLOOR) + Vector3(0, 0.03, 0), PI)
	_ae_snap = true
	await _fade_to(0.0, 0.4)
	await _walk_to([Vector2(6.0, -3.4)], 4.5, -0.15)
	force_state(0, WARNING, 0.0)
	circs[0].arc_next = 0.2
	await _turn_to(deg_to_rad(170.0), -0.12, 0.8)
	await _wait(1.6)
	await _turn_to(0.0, -0.05, 1.0)
	await _walk_to([Vector2(6.0, -1.25)], 6.0, -0.05)
	await _turn_to(PI, -0.1, 1.0)
	while circs[0].state == WARNING:
		await get_tree().process_frame
	await _wait(1.4)
	await _fade_to(1.0, 0.4)
	_set_state(circs[0], SAFE)
	# A2: the figure under the emergency light at the far end; gone
	player.teleport(_w(7.3, -1.0, FLOOR) + Vector3(0, 0.03, 0), deg_to_rad(-90.0))
	player.set_flashlight(false)
	_ae_snap = true
	_fig_state[0] = 0
	show_figure(0)
	await _fade_to(0.0, 0.4)
	await _wait(1.2)
	await _walk_to([Vector2(8.3, -1.1)], 3.0, -0.03)
	while _fig_on >= 0:
		await _walk_to([Vector2(player.global_position.x + 0.3, -1.1)], 0.5, -0.03)
	await _wait(1.6)
	player.set_flashlight(true)
	await _wait(0.6)
	await _fade_to(1.0, 0.4)
	# the pump room: in through its door, the ladder, the light, up
	player.teleport(_w(14.4, -22.3, FLOOR) + Vector3(0, 0.03, 0), deg_to_rad(155.0))
	_ae_snap = true
	await _fade_to(0.0, 0.4)
	await _walk_to([Vector2(13.2, -24.6)], 6.0, -0.05)
	await _turn_to(PI, 0.7, 1.4)
	await _wait(0.8)
	if _exit:
		await (_exit as Object).call("climb", player, false)
	await _fade_to(1.0, 0.6)
	_film = false


func _fade_layer() -> void:
	if _fade:
		return
	var layer := CanvasLayer.new()
	layer.layer = 50
	add_child(layer)
	_fade = ColorRect.new()
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade.color = Color(0, 0, 0, 1)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_fade)


func _fade_to(a: float, time: float) -> void:
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", a, time)
	await tw.finished


func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _turn_to(yaw: float, pitch: float, time: float) -> void:
	var y0 := player.yaw
	var p0 := player.pitch
	var t := 0.0
	while t < time:
		t += get_process_delta_time()
		var k := smoothstep(0.0, 1.0, t / time)
		player.yaw = lerp_angle(y0, yaw, k)
		player.pitch = lerpf(p0, pitch, k)
		player._apply_rotation()
		await get_tree().process_frame


## Wades through Blender points (the player's own physics and controls,
## steered), giving up after `limit` s.
func _walk_to(pts: Array, limit: float, pitch := -0.1) -> void:
	var t := 0.0
	Input.action_press("move_forward")
	for q in pts:
		var goal := q as Vector2
		while t < limit and not _done:
			var to := goal - _b(player.global_position)
			if to.length() < 0.25:
				break
			var want := atan2(to.x, to.y)          # (Godot yaw: 0 faces -z = Blender +y; +yaw turns west)
			player.yaw = lerp_angle(player.yaw, -want, 0.1)
			player.pitch = lerpf(player.pitch, pitch, 0.06)
			player._apply_rotation()
			t += get_process_delta_time()
			await get_tree().process_frame
	Input.action_release("move_forward")
