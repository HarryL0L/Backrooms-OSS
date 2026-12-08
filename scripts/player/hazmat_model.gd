class_name HazmatModel
extends Node3D
## A player in a yellow hazmat suit (how other players see you): a baggy
## one-piece PVC suit with an attached hood round a full-face respirator,
## taped rubber gloves and boots, a webbing belt and a chest torch. One
## skinned mesh and one texture atlas (assets/hazmat/hazmat_suit.glb, made by
## tools/blender/hazmat_suit.py) on a Skeleton3D built here, plus the number
## stencilled on the back. About 1.8 m tall; faces +Z. pose_idle()/pose_walk()
## animate it.

## Stencilled on the back.
var tag := "07"

var skeleton: Skeleton3D
var _label: Label3D
var _body: MeshInstance3D

enum { HIPS, SPINE, CHEST, NECK, HEAD, UARM_L, FARM_L, HAND_L, UARM_R, FARM_R, HAND_R,
	THIGH_L, SHIN_L, FOOT_L, THIGH_R, SHIN_R, FOOT_R }
const BONES := [
	# name, parent, global rest position
	["hips", -1, Vector3(0, 0.93, 0)], ["spine", HIPS, Vector3(0, 1.05, 0)], ["chest", SPINE, Vector3(0, 1.25, 0)],
	["neck", CHEST, Vector3(0, 1.44, 0)], ["head", NECK, Vector3(0, 1.52, 0)],
	["uarm_l", CHEST, Vector3(-0.2, 1.4, 0)], ["farm_l", UARM_L, Vector3(-0.22, 1.12, 0)], ["hand_l", FARM_L, Vector3(-0.23, 0.87, 0)],
	["uarm_r", CHEST, Vector3(0.2, 1.4, 0)], ["farm_r", UARM_R, Vector3(0.22, 1.12, 0)], ["hand_r", FARM_R, Vector3(0.23, 0.87, 0)],
	["thigh_l", HIPS, Vector3(-0.1, 0.87, 0)], ["shin_l", THIGH_L, Vector3(-0.1, 0.47, 0)], ["foot_l", SHIN_L, Vector3(-0.1, 0.09, 0)],
	["thigh_r", HIPS, Vector3(0.1, 0.87, 0)], ["shin_r", THIGH_R, Vector3(0.1, 0.47, 0)], ["foot_r", SHIN_R, Vector3(0.1, 0.09, 0)],
]

const SUIT_SCENE := "res://assets/hazmat/hazmat_suit.glb"
const SUIT_ALBEDO := "res://assets/hazmat/hazmat_alb.jpg"
const SUIT_NRM := "res://assets/hazmat/hazmat_nrm.jpg"
## Past this distance the suit is not drawn (the fog has it by then); the
## number on the back goes sooner. Closer in, the mesh's own LODs (made on
## import) thin it out.
const DRAW_DISTANCE := 60.0
const TAG_DISTANCE := 22.0

static var _mats := {}
static var _suit_mesh: Mesh
static var _suit_binds := []          # [bone name] in the mesh's bind order


func _ready() -> void:
	_build()


# --------------------------------------------------------------- materials ---
## The suit's material ("hazmat_suit"), or one of the plain code-built
## materials (shaders/hazmat.gdshader; nothing uses them now that the
## first-person glove and sleeve are modelled, assets/radar).
static func _mat(key: String) -> Material:
	if _mats.has(key):
		return _mats[key]
	var m: Material
	if key == "hazmat_suit":
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/hazmat_suit.gdshader")
		sm.set_shader_parameter("albedo_tex", load(SUIT_ALBEDO))
		sm.set_shader_parameter("nrm_tex", load(SUIT_NRM))
		_mats[key] = sm
		return sm
	# [albedo, roughness, specular, wrinkles] for the opaque parts.
	var spec := {
		"suit": [Color(0.86, 0.68, 0.1), 0.45, 0.55, 1.0],
		"suit_dark": [Color(0.62, 0.47, 0.06), 0.55, 0.4, 0.0],
		"rubber": [Color(0.04, 0.04, 0.045), 0.5, 0.5, 0.0],
		"rubber_fold": [Color(0.04, 0.04, 0.045), 0.5, 0.5, 0.5],
		"sole": [Color(0.025, 0.025, 0.028), 0.85, 0.2, 0.0],
		"tape": [Color(0.42, 0.43, 0.44), 0.7, 0.3, 0.25],
		"mask": [Color(0.09, 0.09, 0.1), 0.5, 0.45, 0.0],
		"filter": [Color(0.32, 0.33, 0.3), 0.45, 0.7, 0.0],
		"zip": [Color(0.2, 0.2, 0.2), 0.4, 0.8, 0.0],
	}
	if spec.has(key):
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/hazmat.gdshader")
		var p: Array = spec[key]
		sm.set_shader_parameter("albedo", p[0])
		sm.set_shader_parameter("roughness", p[1])
		sm.set_shader_parameter("specular_amt", p[2])
		sm.set_shader_parameter("wrinkles", p[3])
		m = sm
	else:
		var st := StandardMaterial3D.new()
		match key:
			"visor":
				st.albedo_color = Color(0.55, 0.62, 0.6, 0.28)
				st.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				st.roughness = 0.03
				st.metallic = 0.3
				st.metallic_specular = 1.0
				st.cull_mode = BaseMaterial3D.CULL_DISABLED
			"lens":
				st.albedo_color = Color(1.0, 0.95, 0.82)
				st.emission_enabled = true
				st.emission = Color(1.0, 0.93, 0.75) * 1.5
		m = st
	_mats[key] = m
	return m


## Light level where the model stands (Backrooms surfaces are self-lit, so
## the model is given the same light as emission).
func set_env_light(c: Color) -> void:
	for mi in find_children("*", "MeshInstance3D", true, false):
		if (mi as MeshInstance3D).material_override is ShaderMaterial:
			UniqueParams.set_param(mi, &"env_light", c)
			UniqueParams.set_param(mi, &"env_pos", Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO))
			UniqueParams.set_param(mi, &"env_neg", Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO))


## L.U.C.I.D.: the light where they stand as an ambient cube from the probe
## grid (ChunkManager.light_cube), see EntityBody.set_env_cube.
func set_env_cube(cube: PackedColorArray) -> void:
	var cp := Basis(Vector3(cube[0].r, cube[0].g, cube[0].b), Vector3(cube[2].r, cube[2].g, cube[2].b), Vector3(cube[4].r, cube[4].g, cube[4].b))
	var cn := Basis(Vector3(cube[1].r, cube[1].g, cube[1].b), Vector3(cube[3].r, cube[3].g, cube[3].b), Vector3(cube[5].r, cube[5].g, cube[5].b))
	for mi in find_children("*", "MeshInstance3D", true, false):
		if (mi as MeshInstance3D).material_override is ShaderMaterial:
			UniqueParams.set_param(mi, &"env_light", Color(0, 0, 0))
			UniqueParams.set_param(mi, &"env_pos", cp)
			UniqueParams.set_param(mi, &"env_neg", cn)


func set_tag(t: String) -> void:
	tag = t
	if _label:
		_label.text = t


## Materials to pre-compile during loading.
static func warm_materials() -> Array[Material]:
	var out: Array[Material] = []
	for k in ["hazmat_suit"]:
		out.append(_mat(k))
	return out


# ------------------------------------------------------------------ meshes ---
## A smooth tube along `pts` with elliptical cross-sections (rx sideways,
## rz front-back) and optional fabric folds. Ends are closed with caps.
static func loft(pts: Array, rx: Array, rz: Array, segs := 18, folds := [], cap := true,
		arc := Vector2(0.0, TAU), crease := 0.0) -> ArrayMesh:
	# A partial arc (arc.y - arc.x < TAU) gives an open strip, e.g. a visor.
	var closed := arc.y - arc.x >= TAU - 0.001
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := []
	var n := pts.size()
	for i in n:
		var p: Vector3 = pts[i]
		var tan: Vector3 = ((pts[mini(i + 1, n - 1)] as Vector3) - (pts[maxi(i - 1, 0)] as Vector3)).normalized()
		var side := Vector3.FORWARD.cross(tan)
		if side.length() < 0.2:
			side = Vector3.RIGHT
		side = side.normalized()
		var fwd := tan.cross(side).normalized()
		var ring := []
		for k in segs + 1:                       # closed rings repeat the first point (UV seam)
			var a := arc.x + (arc.y - arc.x) * k / segs
			var r := 1.0
			for f in folds:                      # [ring index, depth, count]
				if i == 0 or i == n - 1:
					break                        # ends stay round so parts meet cleanly
				var w: float = exp(-pow((i - float(f[0])) / 0.8, 2.0))
				r += f[1] * w * sin(a * f[2] + i * 0.7)
			ring.append(p + side * cos(a) * float(rx[i]) * r - fwd * sin(a) * float(rz[i]) * r)
		rings.append(ring)
	var vlen := [0.0]
	for i in range(1, n):
		vlen.append(float(vlen[i - 1]) + (pts[i] as Vector3).distance_to(pts[i - 1]))
	var put := func(i: int, k: int) -> void:
		st.set_uv(Vector2(float(k) / segs, vlen[i]))
		st.set_uv2(Vector2(crease, 0.0))
		st.add_vertex(rings[i][k])
	for i in n - 1:
		for k in segs:
			put.call(i, k); put.call(i, k + 1); put.call(i + 1, k)
			put.call(i, k + 1); put.call(i + 1, k + 1); put.call(i + 1, k)
	if cap and closed:
		for e in [0, n - 1]:
			var c: Vector3 = pts[e]
			for k in segs:
				st.set_uv(Vector2(0.5, vlen[e])); st.set_uv2(Vector2(crease, 0.0))
				if e == 0:
					st.add_vertex(c); put.call(e, k + 1); put.call(e, k)
				else:
					st.add_vertex(c); put.call(e, k); put.call(e, k + 1)
	st.index()
	st.generate_normals()
	return st.commit()


static func ellipsoid(r: Vector3, segs := 20, rings := 12) -> ArrayMesh:
	var sm := SphereMesh.new()
	sm.radius = 1.0
	sm.height = 2.0
	sm.radial_segments = segs
	sm.rings = rings
	var arr := sm.get_mesh_arrays()
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var nn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	for i in v.size():
		v[i] = v[i] * r
		nn[i] = (nn[i] / r).normalized()
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nn
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


static func cyl(r0: float, r1: float, h: float, segs := 14) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.bottom_radius = r0
	c.top_radius = r1
	c.height = h
	c.radial_segments = segs
	c.rings = 1
	return c



# ------------------------------------------------------------ skinned body ---
## Like loft() but every ring carries bone weights: [[bone, w], [bone, w]].
static func skinned_loft(pts: Array, rx: Array, rz: Array, weights: Array, segs := 20, creases := []) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := pts.size()
	var rings := []
	for i in n:
		var p: Vector3 = pts[i]
		var tan: Vector3 = ((pts[mini(i + 1, n - 1)] as Vector3) - (pts[maxi(i - 1, 0)] as Vector3)).normalized()
		var side := Vector3.FORWARD.cross(tan)
		if side.length() < 0.2:
			side = Vector3.RIGHT
		side = side.normalized()
		var fwd := tan.cross(side).normalized()
		var ring := []
		for k in segs + 1:
			var a := TAU * k / segs
			ring.append(p + side * cos(a) * float(rx[i]) - fwd * sin(a) * float(rz[i]))
		rings.append(ring)
	var vlen := [0.0]
	for i in range(1, n):
		vlen.append(float(vlen[i - 1]) + (pts[i] as Vector3).distance_to(pts[i - 1]))
	var vb := func(i: int, v: Vector3) -> void:
		var w: Array = weights[i]
		var b := PackedInt32Array([0, 0, 0, 0])
		var wt := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])
		for j in w.size():
			b[j] = w[j][0]
			wt[j] = w[j][1]
		st.set_bones(b)
		st.set_weights(wt)
		st.add_vertex(v)
	var pv := func(i: int, k: int) -> void:
		st.set_uv(Vector2(float(k) / segs, vlen[i]))
		st.set_uv2(Vector2(float(creases[i]) if creases.size() > i else 0.0, 0.0))
		vb.call(i, rings[i][k])
	for i in n - 1:
		for k in segs:
			pv.call(i, k); pv.call(i, k + 1); pv.call(i + 1, k)
			pv.call(i, k + 1); pv.call(i + 1, k + 1); pv.call(i + 1, k)
	for e in [0, n - 1]:
		var c: Vector3 = pts[e]
		for k in segs:
			st.set_uv(Vector2(0.5, vlen[e])); st.set_uv2(Vector2.ZERO)
			if e == 0:
				vb.call(e, c); pv.call(e, k + 1); pv.call(e, k)
			else:
				vb.call(e, c); pv.call(e, k); pv.call(e, k + 1)
	st.index()
	st.generate_normals()
	return st.commit()



# ------------------------------------------------------------------- build ---
## The suit's mesh and its bones (by name, in bind order), loaded once.
static func _load_suit() -> void:
	if _suit_mesh:
		return
	var scene: PackedScene = load(SUIT_SCENE)
	var root := scene.instantiate()
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null or mi.skin == null:
			continue
		_suit_mesh = mi.mesh
		var skel := mi.get_node_or_null(mi.skeleton) as Skeleton3D
		for i in mi.skin.get_bind_count():
			var nm := mi.skin.get_bind_name(i)
			if nm == &"" and skel:
				nm = skel.get_bone_name(mi.skin.get_bind_bone(i))
			_suit_binds.append(String(nm))
		break
	root.free()


func _build() -> void:
	skeleton = Skeleton3D.new()
	add_child(skeleton)
	for b in BONES:
		var i := skeleton.add_bone(b[0])
		var par: int = b[1]
		var gpos: Vector3 = b[2]
		if par >= 0:
			skeleton.set_bone_parent(i, par)
			gpos -= BONES[par][2]
		skeleton.set_bone_rest(i, Transform3D(Basis(), gpos))
	skeleton.reset_bone_poses()

	# The suit: modelled in the rest pose, so each bind is just the bone's
	# rest position (the rests have no rotation).
	_load_suit()
	var skin := Skin.new()
	for nm in _suit_binds:
		var bi := skeleton.find_bone(nm)
		var gpos: Vector3 = BONES[bi][2] if bi >= 0 else Vector3.ZERO
		skin.add_named_bind(nm, Transform3D(Basis(), -gpos))
	_body = MeshInstance3D.new()
	_body.name = "Suit"
	_body.mesh = _suit_mesh
	_body.skin = skin
	_body.material_override = _mat("hazmat_suit")
	_body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_body.visibility_range_end = DRAW_DISTANCE
	skeleton.add_child(_body)
	_body.skeleton = NodePath("..")

	# The number on the back, on the chest bone (bone-local: y 1.25).
	var ba := BoneAttachment3D.new()
	ba.bone_name = BONES[CHEST][0]
	skeleton.add_child(ba)
	var lab := Label3D.new()
	_label = lab
	lab.text = tag
	lab.font_size = 96
	lab.pixel_size = 0.0013
	lab.modulate = Color(0.07, 0.07, 0.07)
	lab.outline_size = 0
	lab.position = Vector3(0, 0.035, -0.147)
	lab.rotation = Vector3(0, PI, 0)
	lab.double_sided = false
	lab.visibility_range_end = TAG_DISTANCE
	ba.add_child(lab)
	pose_idle(0.0)


# ------------------------------------------------------------------- poses ---
## 0 standing .. 1 fully crouched; layered on top of idle and walk poses.
var crouch := 0.0
## 0 on the ground .. 1 in the air (legs tucked, arms up for balance).
var air := 0.0
var _off := {}                # bone -> euler offset from crouch/air


func _rot(bone: int, e: Vector3) -> void:
	skeleton.set_bone_pose_rotation(bone, Quaternion.from_euler(e + _off.get(bone, Vector3.ZERO)))


## Crouch is a real squat: thighs forward, knees bent twice as far so the
## shins come back, feet kept flat, hips lowered by exactly what the legs
## give up (so the boots stay on the floor) and the back leaning forward.
## In the air the knees tuck up and the arms lift and spread.
func _overlay() -> Vector3:
	_off.clear()
	var a := 1.05 * crouch
	var tuck := 0.55 * air * (1.0 - crouch * 0.5)
	for L in [true, false]:
		var s := -1.0 if L else 1.0
		_off[THIGH_L if L else THIGH_R] = Vector3(-a - tuck, 0, s * 0.08 * crouch)
		_off[SHIN_L if L else SHIN_R] = Vector3(2.0 * a + tuck * 1.6, 0, 0)
		_off[FOOT_L if L else FOOT_R] = Vector3(-a + tuck * 0.25, 0, 0)
		_off[UARM_L if L else UARM_R] = Vector3(-0.35 * crouch - 0.45 * air, 0, s * 0.3 * air)
		_off[FARM_L if L else FARM_R] = Vector3(-0.45 * crouch - 0.35 * air, 0, 0)
	_off[SPINE] = Vector3(0.4 * crouch, 0, 0)
	_off[CHEST] = Vector3(0.12 * crouch, 0, 0)
	_off[NECK] = Vector3(-0.45 * crouch, 0, 0)
	# Thigh 0.40 + shin 0.38 long: the hips drop by what the bent legs lose.
	var drop := 0.78 * (1.0 - cos(a))
	return BONES[HIPS][2] + Vector3(0, -drop, 0.03 * sin(a))


## Standing, breathing.
func pose_idle(t: float) -> void:
	skeleton.set_bone_pose_position(HIPS, _overlay())
	for L in [true, false]:
		var s := -1.0 if L else 1.0
		_rot(UARM_L if L else UARM_R, Vector3(0.05, 0, s * 0.1))
		_rot(FARM_L if L else FARM_R, Vector3(-0.2, 0, 0))
		_rot(HAND_L if L else HAND_R, Vector3(-0.05, 0, 0))
		_rot(THIGH_L if L else THIGH_R, Vector3(0, 0, s * 0.02))
		_rot(SHIN_L if L else SHIN_R, Vector3(0.04, 0, 0))
		_rot(FOOT_L if L else FOOT_R, Vector3(-0.04, 0, 0))
	_rot(SPINE, Vector3(0.015 * sin(t * 1.4), 0, 0))
	_rot(CHEST, Vector3(0.01 * sin(t * 1.4 + 0.5), 0, 0))
	_rot(NECK, Vector3(0.04, 0, 0))


## Walking/running cycle: phase in radians (one stride per TAU), amount 0..1,
## run 0 (walk) .. 1 (run). Matches the first-person gait.
func pose_walk(phase: float, amount: float, run: float) -> void:
	var hips := _overlay()
	# Short, careful steps when crouched; legs hardly swing in the air.
	amount *= 1.0 - 0.45 * crouch
	amount *= 1.0 - 0.8 * air
	var swing := lerpf(0.42, 0.75, run) * amount
	for L in [true, false]:
		var s := -1.0 if L else 1.0
		var ph := phase + (0.0 if L else PI)
		_rot(THIGH_L if L else THIGH_R, Vector3(-sin(ph) * swing, 0, s * 0.02))
		var knee := maxf(0.0, sin(ph + 1.25)) * lerpf(0.75, 1.5, run) * amount + 0.05
		_rot(SHIN_L if L else SHIN_R, Vector3(knee, 0, 0))
		_rot(FOOT_L if L else FOOT_R, Vector3(-knee * 0.35 + sin(ph) * swing * 0.4, 0, 0))
		_rot(UARM_L if L else UARM_R, Vector3(sin(ph) * swing * 0.75, 0, s * 0.1))
		_rot(FARM_L if L else FARM_R, Vector3(-lerpf(0.3, 1.25, run) * amount - 0.15, 0, 0))
	skeleton.set_bone_pose_position(HIPS, hips + Vector3(0, -absf(cos(phase)) * 0.03 * amount, 0))
	_rot(SPINE, Vector3(lerpf(0.03, 0.15, run) * amount, sin(phase) * 0.06 * amount, 0))
	_rot(CHEST, Vector3(lerpf(0.01, 0.07, run) * amount, -sin(phase) * 0.1 * amount, 0))
	_rot(NECK, Vector3(-lerpf(0.02, 0.12, run) * amount + 0.04, 0, 0))


## Sitting in a car seat, hands on the wheel (the body's origin is where the
## standing player's feet would be, so the hips land on the cushion).
func pose_sit() -> void:
	_off.clear()
	skeleton.set_bone_pose_position(HIPS, BONES[HIPS][2] + Vector3(0, 0, -0.05))
	for L in [true, false]:
		var s := -1.0 if L else 1.0
		_rot(THIGH_L if L else THIGH_R, Vector3(-1.45, 0, s * 0.06))
		_rot(SHIN_L if L else SHIN_R, Vector3(1.35, 0, 0))
		_rot(FOOT_L if L else FOOT_R, Vector3(0.1, 0, 0))
		_rot(UARM_L if L else UARM_R, Vector3(-0.85, 0, s * 0.12))
		_rot(FARM_L if L else FARM_R, Vector3(-0.7, 0, 0))
		_rot(HAND_L if L else HAND_R, Vector3(0.1, 0, 0))
	_rot(SPINE, Vector3(-0.12, 0, 0))
	_rot(CHEST, Vector3(0.0, 0, 0))
	_rot(NECK, Vector3(0.08, 0, 0))
