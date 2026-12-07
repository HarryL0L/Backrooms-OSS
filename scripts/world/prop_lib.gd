class_name PropLib
extends RefCounted
## Real props: Poly Haven scans (CC0, see assets/props/LICENSE.md), made fit
## for phones by tools/blender/props_polyhaven.py.
##
## Level 1's (the Grey Floors') shelving, cartons, crates, bags and pallet
## loads share one atlas and are merged by ChunkBuilder into one surface per
## chunk (MAT_PROPS: one draw call), lit from the bake like the rest of the
## chunk. Here they're kept as plain arrays, read by the chunk worker threads.
## The Lobby's wall clock, fire alarm and wet floor signs are instanced
## (MultiMesh) with their own small maps: `model()` / `material()`.

const LEVEL1 := "res://assets/props/level1_props.glb"
const DIR := "res://assets/props/"
## Shelf tops things can stand on (m), measured on the models.
const SHELVES := {"rack": [0.43, 0.92, 1.41], "shelf1": [0.13, 0.64, 1.15, 1.65]}

static var _meshes := {}
static var _models := {}
static var _mats := {}
static var _atlas_mat: ShaderMaterial
static var _mutex := Mutex.new()


## A Level 1 prop as arrays: {v, n, uv, idx: packed arrays, lo, hi: its
## local bounds (Godot axes: +Y up, front +Z, origin on the floor)}. Empty if
## the prop isn't there.
static func mesh(name: String) -> Dictionary:
	_mutex.lock()
	if _meshes.is_empty():
		_load_level1()
	_mutex.unlock()
	return _meshes.get(name, {})


## Loads the Level 1 props now (call on the main thread, before the chunk
## workers want them).
static func warm() -> void:
	mesh("rack")


static func _load_level1() -> void:
	var ps := load(LEVEL1) as PackedScene
	if ps == null:
		push_warning("PropLib: %s missing" % LEVEL1)
		_meshes["_none"] = {}
		return
	var root := ps.instantiate()
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = (mi as MeshInstance3D).mesh
		if m == null or m.get_surface_count() == 0:
			push_warning("PropLib: %s has no surface" % mi.name)
			continue
		var a := m.surface_get_arrays(0)
		var xf: Transform3D = (mi as MeshInstance3D).transform
		var v: PackedVector3Array = xf * (a[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var n: PackedVector3Array = Transform3D(xf.basis, Vector3.ZERO) * (a[Mesh.ARRAY_NORMAL] as PackedVector3Array)
		var lo := Vector3.INF
		var hi := -Vector3.INF
		for p in v:
			lo = lo.min(p)
			hi = hi.max(p)
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(v.size()))
		_meshes[str(mi.name)] = {"v": v, "n": n, "uv": a[Mesh.ARRAY_TEX_UV], "idx": idx, "lo": lo, "hi": hi}
	root.free()


## The material of the Level 1 props surface (prop_atlas.gdshader).
static func atlas_material() -> ShaderMaterial:
	if _atlas_mat == null:
		_atlas_mat = ShaderMaterial.new()
		_atlas_mat.shader = load("res://shaders/prop_atlas.gdshader")
		_atlas_mat.set_shader_parameter("albedo_tex", load(DIR + "level1_alb.webp"))
		_atlas_mat.set_shader_parameter("nrm_tex", load(DIR + "level1_nrm.jpg"))
	return _atlas_mat


## A separate model's mesh (wall_clock, fire_alarm, wet_floor_sign, ...).
static func model(name: String) -> Mesh:
	if not _models.has(name):
		var ps := load(DIR + name + ".glb") as PackedScene
		var m: Mesh = null
		if ps:
			var root := ps.instantiate()
			var mis := root.find_children("*", "MeshInstance3D", true, false)
			if not mis.is_empty():
				m = (mis[0] as MeshInstance3D).mesh
			root.free()
		_models[name] = m
	return _models[name]


## Its material for MultiMesh instancing (real_prop.gdshader; the instance
## colour is the light where it stands). `gloss`: the flashlight's sheen.
static func material(name: String, gloss := 0.5) -> ShaderMaterial:
	if not _mats.has(name):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/real_prop.gdshader")
		m.set_shader_parameter("albedo_tex", load(DIR + name + "_alb.jpg"))
		m.set_shader_parameter("nrm_tex", load(DIR + name + "_nrm.jpg"))
		m.set_shader_parameter("gloss", gloss)
		_mats[name] = m
	return _mats[name]
