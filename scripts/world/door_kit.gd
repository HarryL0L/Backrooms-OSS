class_name DoorKit
extends RefCounted
## The door kit every door in the game is built from: hollow metal frames,
## leaves, hinges, levers, a knob, push bars, kick plates, a slide-track
## closer, a wired-glass vision panel, the stair entrance's roll-up grille,
## a sign plate and concrete steps. Modelled to real sizes by
## tools/blender/props_kit.py (assets/props/door_kit.glb, one 1024 atlas of
## ambientCG maps, CC0: see assets/props/LICENSE.md).
##
## Kit space (Godot axes): a frame's origin is at the foot of its opening,
## in the middle, with z = 0 on the wall face and the door swinging out
## towards +z. A leaf's origin is its hinge axis at floor level, the leaf
## running along +x from it (hinged on the left seen from the front), its
## pull face towards +z. Put a frame at `wall` and its leaf at
## leaf_pivot(half, wall).
##
## Sizes: frame_s 3070 (36 x 84 in) with leaf_steel / leaf_fire (10 x 10 in
## vision panel) / leaf_roof (push bar) / leaf_wood / leaf_panel (the odd
## door: two raised panels, a knob); frame_d a pair of 34 in leaves
## (leaf_pair); frame_w a 64 in cased opening with grille guides and the
## coil hood (grille); frame_wrap 3070 through a 140 mm wall (the odd door);
## frame_stair and leaf_stair, the stairwell's 1.1 x 2.1 m doorway through
## its 345 mm wall (built mirrored: see Stairwell).

const GLB := "res://assets/props/door_kit.glb"
const IN := 0.0254
## Frame opening height (to the rabbet) and the frames' half widths.
const H := 84.0 * IN
const HALF := {"frame_s": 18.0 * IN, "frame_d": 34.0 * IN, "frame_w": 32.0 * IN, "frame_wrap": 18.0 * IN, "frame_stair": 0.535}
const FACE := 2.0 * IN
## The frame's face, proud of the wall; the leaf's hinge axis and mid plane.
const Z_FACE := 0.065
const AXIS_Z := 0.0674
const LEAF_MID_Z := 0.0412
const LEAF := 1.75 * IN
## The 3070 leaf's width (the pair's and the stairwell's are their own).
const LEAF_W := 36.0 * IN - 0.0045
## The leaves clear the floor by this (the light under a door shows in it).
const UNDERCUT := 0.019
## The closer arm: where its spindle is on the leaf (leaf space) and the
## track's centre line (z, frame space: on the head's face); its length.
const ARM_LEN := 0.22
const ARM_Y := 2.1306 - 0.03 + 0.045
const ARM_SPINDLE := Vector2(0.115, -0.004 + 0.03)
const TRACK_Z := Z_FACE + 0.011

static var _meshes := {}
static var _mats := {}
static var _sign_cache := {}


## A kit piece's mesh by name (null if the kit isn't there).
static func mesh(name: String) -> Mesh:
	if _meshes.is_empty():
		var ps := load(GLB) as PackedScene
		if ps == null:
			push_warning("DoorKit: %s missing" % GLB)
			_meshes["_none"] = null
		else:
			var root := ps.instantiate()
			for mi in root.find_children("*", "MeshInstance3D", true, false):
				_meshes[str(mi.name)] = (mi as MeshInstance3D).mesh
			root.free()
	return _meshes.get(name)


static func albedo() -> Texture2D:
	return load("res://assets/props/door_kit_alb.webp")


static func normal() -> Texture2D:
	return load("res://assets/props/door_kit_nrm.jpg")


## The kit's material: `paint` (sRGB, like an albedo colour) where it's
## painted, `hw` (linear multiplier) on the rest, self-lit by `self_light`
## (engine units; `exposure` 1 when that's L.U.C.I.D. light).
static func material(paint: Color, self_light: float, hw := Color(1, 1, 1), exposure := 0.0, gloss := 0.6) -> ShaderMaterial:
	var key := "%s|%.3f|%s|%s|%s" % [paint, self_light, hw, exposure, gloss]
	if _mats.has(key):
		return _mats[key]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/door_kit.gdshader")
	m.set_shader_parameter("albedo_tex", albedo())
	m.set_shader_parameter("nrm_tex", normal())
	var pl := paint.srgb_to_linear()
	m.set_shader_parameter("paint", Vector3(pl.r, pl.g, pl.b))
	m.set_shader_parameter("hardware", Vector3(hw.r, hw.g, hw.b))
	m.set_shader_parameter("light", Vector3(self_light, self_light, self_light))
	m.set_shader_parameter("exposure", exposure)
	m.set_shader_parameter("gloss", gloss)
	_mats[key] = m
	return m


## For MultiMesh instancing: the instance colour is the light, the custom
## data's rgb the paint (linear).
static func instanced_material(hw := Color(1, 1, 1), exposure := 1.0) -> ShaderMaterial:
	var key := "inst|%s|%s" % [hw, exposure]
	if _mats.has(key):
		return _mats[key]
	var m := material(Color.WHITE, 1.0, hw, exposure).duplicate() as ShaderMaterial
	m.set_shader_parameter("instanced", 1.0)
	_mats[key] = m
	return m


## The self-light for an old-style `light` (0..1, LevelEntrance.light: the
## old box doors were lit by an emission of colour x light x 0.9, an sRGB
## colour).
static func old_light(l: float) -> float:
	return pow(clampf(l, 0.0, 1.0) * 0.9, 2.2) * 1.35 + 0.004


## Where a frame's leaf pivots (its hinge axis), the frame standing with
## its back on the wall at z = `wall`: the left leaf, or the right one.
static func leaf_pivot(half: float, wall: float, right := false) -> Vector3:
	var x := half - 0.0015
	return Vector3(x if right else -x, 0.0, wall + AXIS_Z)


## A MeshInstance3D of piece `name` with material `m` (no shadows).
static func part(name: String, m: Material, parent: Node3D, pos := Vector3.ZERO, basis := Basis()) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh(name)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.transform = Transform3D(basis, pos)
	parent.add_child(mi)
	return mi


## The sign plate, `width` wide (the middle stretched, the rounded ends and
## screws kept): origin at the back's centre.
static func sign_mesh(width: float) -> Mesh:
	var w := snappedf(maxf(width, 0.12), 0.005)
	if _sign_cache.has(w):
		return _sign_cache[w]
	var src := mesh("sign")
	if src == null:
		return null
	var arr := src.surface_get_arrays(0)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var d := (w - 0.30) * 0.5
	for i in v.size():
		if absf(v[i].x) > 0.05:
			v[i].x += signf(v[i].x) * d
	arr[Mesh.ARRAY_VERTEX] = v
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_sign_cache[w] = m
	return m


## The closer arm's turn on its leaf for the leaf open at `angle` (its
## pivot's rotation.y), so its slider stays in the track on the frame's
## head. `side`: +1 for a leaf running along +x from its hinge, -1 along
## -x. (Leaf space and frame space share the hinge axis.)
static func arm_angle(angle: float, side := 1.0) -> float:
	var s := Vector3(ARM_SPINDLE.x * side, 0.0, ARM_SPINDLE.y)
	var sp := Basis(Vector3.UP, angle) * s
	var dz := (TRACK_Z - AXIS_Z) - sp.z
	var dx := sqrt(maxf(ARM_LEN * ARM_LEN - dz * dz, 0.0)) * side
	var d := Basis(Vector3.UP, -angle) * Vector3(dx, 0.0, dz)
	return atan2(-d.z, d.x)


## The arm and the track for a leaf on `pivot` (track on `frame_parent`,
## the frame's head face): the arm follows the leaf by itself.
static func add_closer(pivot: Node3D, frame_parent: Node3D, m: Material, side := 1.0, lift := 0.0) -> Node3D:
	var arm := Arm.new()
	arm.side = side
	arm.position = Vector3(ARM_SPINDLE.x * side, ARM_Y + lift, ARM_SPINDLE.y)
	pivot.add_child(arm)
	part("closer_arm", m, arm)
	arm.update()
	var tr_x := pivot.position.x + side * 0.115
	var tr := part("closer_track", m, frame_parent, Vector3(tr_x if side > 0 else tr_x - 0.27, ARM_Y + lift, pivot.position.z - AXIS_Z + Z_FACE))
	tr.name = "CloserTrack"
	return arm


## The closer's arm: turns with its leaf so its end stays in the track.
class Arm extends Node3D:
	var side := 1.0
	## The leaf's pivot's rotation.y when shut (when the pivot also turns the
	## kit into place).
	var base := 0.0
	var _last := INF

	func _process(_delta: float) -> void:
		var p := get_parent() as Node3D
		if p and not is_equal_approx(p.rotation.y, _last):
			update()

	func update() -> void:
		var p := get_parent() as Node3D
		if p == null:
			return
		_last = p.rotation.y
		rotation.y = DoorKit.arm_angle(_last - base, side)
