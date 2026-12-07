class_name Stairwell
extends Node3D
## A closed concrete stairwell between the floors of the Backrooms.
##
## The shaft fills a block of STAIR_W x STAIR_D cells (WorldGen.stair_block)
## and is the same on every floor. Switchback flights: from the landing at
## the door, flight A runs east and down to a half landing, flight B runs back
## west and down to the next landing; going up is the same in reverse. Every
## flight and landing is a solid slab and a full-height wall splits the two
## flights, so from anywhere on the stairs you only see a few metres of the
## shaft, which looks the same from one floor to the next.
##
## That's what makes the floors seamless: only the floor you're on is built.
## Once you're past the half landing (more than half a floor down or up),
## Stairwells moves you up or down by one floor height and the game swaps in
## the next floor's world. The shaft around you is identical, so nothing
## visibly changes. The door on your landing stays shut until the floor
## around it is built.
##
## Built five storeys tall (two above, two below), so the shaft is complete
## within sight wherever you are on it. Only the door at your floor's landing
## opens; the others are always shut.

const CELL := WorldGen.CELL
const H := WorldGen.FLOOR_H
const SX := WorldGen.STAIR_W * CELL      # 7.2 m
const SZ := WorldGen.STAIR_D * CELL      # 4.8 m
const W0 := ChunkBuilder.T + 0.015       # inner wall faces, just inside the world's walls
const LAND := 1.55                        # main landing depth (x)
const MID := SX - W0 - 1.5                # where the half landing starts (x)
const SPLIT := SZ * 0.5                   # the wall between the two flights (z)
const STEPS := 12
const STOREYS := 2                        # above and below
const DOOR_Z0 := CELL * 0.5 - 0.55        # matches the world's E_DOOR (1.1 x 2.1 m)
const DOOR_Z1 := CELL * 0.5 + 0.55
const DOOR_H := 2.1
const LAMP_H := 2.75                       # the wall lights, over each landing
## The door kit's frame through the wall: its faces 15 mm off both wall
## faces (frame_stair: from -T - 0.015 to W0 + 0.015); the kit's axes turned
## a quarter so its x runs along -z (the mesh is built mirrored to suit),
## its z (the side the door swings to) into the shaft; the leaf's hinge
## axis in kit space; the hinge's turn when shut; the closer's height on
## this lower leaf.
const FRAME_X1 := W0 + 0.015
const KIT_BASIS := Basis(Vector3(0, 0, -1), Vector3(0, 1, 0), Vector3(1, 0, 0))
const HINGE := Vector3(0.535 - 0.0015, 0.0, FRAME_X1 - DoorKit.Z_FACE + DoorKit.AXIS_Z)
const DOOR_YAW := PI * 0.5
const ARM_LIFT := (2.085 - 0.003) - 2.1306

# Alpha tells the shader what the surface is: 1 painted block wall, 0.6
# concrete, 0.4 the steps' anti-slip nosing, 0.2 steel (door frames).
const C_CONCRETE := Color(0.5, 0.49, 0.46, 0.6)
const C_WALL := Color(0.66, 0.65, 0.58, 1.0)
const C_DOOR := Color(0.36, 0.4, 0.37)
const C_FRAME := Color(0.3, 0.33, 0.31, 0.2)
const C_NOSING := Color(0.72, 0.62, 0.22, 0.4)

static var _mesh: ArrayMesh
static var _mat: ShaderMaterial
static var _shapes := []          # [Shape3D, Transform3D]

var block: Vector2i
var _door: Node3D
var _door_open := 0.0
var _door_block: CollisionShape3D
var _labels: Array[Label3D] = []
var _rng := RandomNumberGenerator.new()
var _own := {}                    # shared material -> this stairwell's copy


func setup(p_block: Vector2i) -> void:
	block = p_block
	position = Vector3(block.x * CELL, 0.0, block.y * CELL)


func _ready() -> void:
	if _mesh == null:
		_build_shared()
	var mi := MeshInstance3D.new()
	mi.mesh = _mesh
	mi.material_override = _mine(_mat)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(mi)
	var body := StaticBody3D.new()
	for s in _shapes:
		var cs := CollisionShape3D.new()
		cs.shape = s[0]
		cs.transform = s[1]
		body.add_child(cs)
	# Your landing's door blocks the way while it's shut.
	# (through the wall up to the leaf's shaft side: the kit's leaf sits in
	# the frame's rabbet on the shaft side)
	_door_block = CollisionShape3D.new()
	var db := BoxShape3D.new()
	db.size = Vector3(FRAME_X1 + ChunkBuilder.T, DOOR_H, DOOR_Z1 - DOOR_Z0)
	_door_block.shape = db
	_door_block.position = Vector3((FRAME_X1 - ChunkBuilder.T) * 0.5, DOOR_H * 0.5, (DOOR_Z0 + DOOR_Z1) * 0.5)
	body.add_child(_door_block)
	add_child(body)
	# Doors: one per landing; only the one on this floor opens. Their
	# frames (the door kit's, through the wall: one MultiMesh).
	# (and the closers' tracks on their heads, shaft side: another)
	for piece in ["frame_stair", "closer_track"]:
		var fmm := MultiMesh.new()
		fmm.transform_format = MultiMesh.TRANSFORM_3D
		fmm.mesh = DoorKit.mesh(piece)
		if fmm.mesh == null:
			continue
		var at := Vector3.ZERO
		if piece == "closer_track":
			at = KIT_BASIS * Vector3(HINGE.x - 0.115 - 0.27, DoorKit.ARM_Y + ARM_LIFT, FRAME_X1)
		fmm.instance_count = STOREYS * 2 + 1
		for st in range(-STOREYS, STOREYS + 1):
			fmm.set_instance_transform(st + STOREYS, Transform3D(KIT_BASIS, Vector3(0.0, st * H, (DOOR_Z0 + DOOR_Z1) * 0.5) + at))
		var fmi := MultiMeshInstance3D.new()
		fmi.multimesh = fmm
		fmi.material_override = _mine(_frame_material() if piece == "frame_stair" else _hw_material())
		fmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(fmi)
	for st in range(-STOREYS, STOREYS + 1):
		var d := _make_door()
		d.position = Vector3(0.0, st * H, (DOOR_Z0 + DOOR_Z1) * 0.5) + KIT_BASIS * HINGE
		add_child(d)
		for m in d.find_children("*", "MeshInstance3D", true, false):
			(m as MeshInstance3D).material_override = _mine((m as MeshInstance3D).material_override)
		if st == 0:
			_door = d
		# The floor number, stencilled beside the door.
		var l := Label3D.new()
		l.font_size = 160
		l.pixel_size = 0.0035
		l.outline_size = 0
		l.modulate = Color(0.32, 0.3, 0.26)
		l.shaded = false
		l.double_sided = false
		l.position = Vector3(W0 + 0.005, st * H + 1.6, SZ - 1.1)
		l.rotation = Vector3(0, PI * 0.5, 0)
		add_child(l)
		_labels.append(l)
	# Lights: an oval bulkhead on the wall over each landing and half landing:
	# a cast base, an opal glass dome and a cage of bars over it, fed by a
	# galvanised conduit from the slab above.
	for p in lamp_positions():
		var east := p.x > SX * 0.5
		var out := -1.0 if east else 1.0          # into the shaft
		var fit := Node3D.new()
		fit.position = Vector3((SX - W0) if east else W0, p.y, p.z)
		# Local: x out of the wall, y up, z along it.
		fit.rotation.y = PI if east else 0.0
		add_child(fit)
		var parts := []
		var base := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.5
		cyl.bottom_radius = 0.5
		cyl.height = 1.0
		cyl.radial_segments = 24
		base.mesh = cyl
		base.rotation.z = PI * 0.5                 # axis out of the wall
		base.scale = Vector3(0.17, 0.035, 0.27)    # (height, depth, width) before the turn
		base.position = Vector3(0.0175, 0, 0)
		base.material_override = _fitting_material()
		fit.add_child(base)
		parts.append(base)
		var dome := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.5
		sm.height = 1.0
		sm.radial_segments = 24
		sm.rings = 12
		dome.mesh = sm
		dome.scale = Vector3(0.09, 0.11, 0.19)
		dome.position = Vector3(0.035, 0, 0)
		dome.material_override = _bulb_material()
		fit.add_child(dome)
		# The cage: a rim round the glass and two bars arching over it.
		var rim := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.46
		tm.outer_radius = 0.5
		tm.rings = 24
		tm.ring_segments = 6
		rim.mesh = tm
		rim.rotation.z = PI * 0.5                  # in the wall's plane
		rim.scale = Vector3(0.13, 0.08, 0.215)
		rim.position = Vector3(0.04, 0, 0)
		rim.material_override = _fitting_material()
		fit.add_child(rim)
		parts.append(rim)
		for k in [-0.035, 0.035]:
			var arch := MeshInstance3D.new()
			arch.mesh = tm
			arch.scale = Vector3(0.1, 0.06, 0.2)     # flat, round the dome (half in the wall)
			arch.position = Vector3(0.035, k, 0)
			arch.material_override = _fitting_material()
			fit.add_child(arch)
			parts.append(arch)
		var conduit := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.011
		cm.bottom_radius = 0.011
		cm.radial_segments = 8
		var up := H - 0.3 - LAMP_H                 # to the underside of the slab above
		cm.height = up - 0.08
		conduit.mesh = cm
		conduit.position = Vector3(0.016, 0.08 + cm.height * 0.5, 0.0)
		conduit.material_override = _conduit_material()
		fit.add_child(conduit)
		parts.append(conduit)
		for m in parts:
			(m as MeshInstance3D).material_override = _mine((m as MeshInstance3D).material_override)


## This stairwell's own copy of a shared shaft material, knowing where the
## stairwell stands (a material uniform, not an instance uniform: some old
## phone GPU drivers drop those; see UniqueParams).
func _mine(m: Material) -> Material:
	if not _own.has(m):
		var d: ShaderMaterial = m.duplicate()
		d.set_shader_parameter("origin", position)
		_own[m] = d
	return _own[m]


static var _fit_mat: ShaderMaterial
static var _conduit_mat: ShaderMaterial
static var _bulb_mat: StandardMaterial3D


## Painted cast metal, lit like the shaft.
static func _fitting_material() -> ShaderMaterial:
	if _fit_mat == null:
		_fit_mat = _tinted(Color(0.24, 0.25, 0.24), 0.15)
	return _fit_mat


static func _conduit_material() -> ShaderMaterial:
	if _conduit_mat == null:
		_conduit_mat = _tinted(Color(0.55, 0.56, 0.55), 0.05)
	return _conduit_mat


static func _tinted(c: Color, amb: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/stairwell.gdshader")
	m.set_shader_parameter("tint", c)
	m.set_shader_parameter("use_tint", 1.0)
	m.set_shader_parameter("ambient", amb)
	m.set_shader_parameter("lamps", lamp_positions())
	_set_plan(m)
	return m


## The opal glass, glowing.
static func _bulb_material() -> StandardMaterial3D:
	if _bulb_mat == null:
		_bulb_mat = StandardMaterial3D.new()
		_bulb_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_bulb_mat.albedo_color = Color(1.0, 0.93, 0.8) * 1.4
	return _bulb_mat


## The bulbs, in the stairwell's own coordinates.
static func lamp_positions() -> PackedVector3Array:
	var lamps := PackedVector3Array()
	for st in range(-STOREYS, STOREYS + 1):
		# On the west wall over the door landing, on the east wall over the
		# half landing (just off the walls: the shader lights from here).
		lamps.append(Vector3(W0 + 0.1, st * H + LAMP_H, SZ - 1.0))
		lamps.append(Vector3(SX - W0 - 0.1, st * H - H * 0.5 + LAMP_H, SZ * 0.5 + 0.9))
	return lamps


## Writes the floor numbers for the floor you're on.
func set_floor(f: int) -> void:
	for i in _labels.size():
		var fl := f + i - STOREYS
		# Now and then a landing has the wrong number (always the same one).
		var h := hash(Vector3i(block.x, block.y, fl))
		if h % 100 < 12:
			fl += 1 if (h >> 8) % 2 == 0 else -1
		_labels[i].text = WorldGen.floor_name(fl)


## Opens the door on your landing (when the floor beyond is ready).
func update_door(delta: float, player_pos: Vector3, world_ready: bool) -> void:
	var local := player_pos - position
	var near := Vector2(local.x, local.z - CELL * 0.5).length() < 2.1 and absf(local.y) < 1.5
	var target := 1.0 if near and world_ready else 0.0
	_door_open = move_toward(_door_open, target, delta * 1.6)
	_door.rotation.y = DOOR_YAW + smoothstep(0.0, 1.0, _door_open) * deg_to_rad(100.0)
	_door_block.disabled = _door_open > 0.6


## True when p (world) is inside the shaft (or its doorway).
func contains(p: Vector3) -> bool:
	var l := p - position
	return l.x > -0.05 and l.x < SX and l.z > 0.0 and l.z < SZ


## A landing door: the door kit's 42 in hollow metal fire door (leaf_stair:
## a wired-glass vision panel, a push bar on the halls side, a lever on the
## stair side, kick plate, closer) on its hinges at the doorway's -z jamb,
## swinging into the shaft. The kit is built mirrored for this (its x runs
## along -z here: KIT_BASIS, a quarter turn).
static func _make_door() -> Node3D:
	var hinge := Node3D.new()
	hinge.rotation.y = DOOR_YAW
	var leaf := MeshInstance3D.new()
	leaf.mesh = DoorKit.mesh("leaf_stair")
	leaf.material_override = _door_material()
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hinge.add_child(leaf)
	# The closer's arm (its track is on the frame's head, on the shaft side).
	var arm := DoorKit.Arm.new()
	arm.side = -1.0
	arm.base = DOOR_YAW
	arm.position = Vector3(-DoorKit.ARM_SPINDLE.x, DoorKit.ARM_Y + ARM_LIFT, DoorKit.ARM_SPINDLE.y)
	hinge.add_child(arm)
	var am := MeshInstance3D.new()
	am.mesh = DoorKit.mesh("closer_arm")
	am.material_override = _hw_material()
	am.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arm.add_child(am)
	arm.update()
	return hinge


static var _door_mat: ShaderMaterial
static var _frame_mat: ShaderMaterial
static var _hw_mat: ShaderMaterial


static func _kit(m: ShaderMaterial) -> ShaderMaterial:
	m.set_shader_parameter("kit_alb", DoorKit.albedo())
	m.set_shader_parameter("kit_nrm", DoorKit.normal())
	m.set_shader_parameter("use_kit", 1.0)
	return m


static func _door_material() -> ShaderMaterial:
	if _door_mat == null:
		_door_mat = ShaderMaterial.new()
		_door_mat.shader = load("res://shaders/stairwell.gdshader")
		_door_mat.set_shader_parameter("tint", C_DOOR * 1.2)
		_door_mat.set_shader_parameter("use_tint", 1.0)
		_door_mat.set_shader_parameter("ambient", 0.3)     # lit from the halls too
		_door_mat.set_shader_parameter("lamps", lamp_positions())
		_set_plan(_door_mat)
		_kit(_door_mat)
	return _door_mat


static func _frame_material() -> ShaderMaterial:
	if _frame_mat == null:
		_frame_mat = _kit(_door_material().duplicate())
		# (a Vector3: `tint` is a plain vec3, which a Color doesn't set)
		_frame_mat.set_shader_parameter("tint", Vector3(C_FRAME.r, C_FRAME.g, C_FRAME.b) * 0.75)
	return _frame_mat


static func _hw_material() -> ShaderMaterial:
	if _hw_mat == null:
		_hw_mat = _kit(_door_material().duplicate())
	return _hw_mat


## The shaft's plan, for the shader's shading of walls and floors.
static func _set_plan(m: ShaderMaterial) -> void:
	m.set_shader_parameter("w0", W0)
	m.set_shader_parameter("sx", SX)
	m.set_shader_parameter("sz", SZ)
	m.set_shader_parameter("land", LAND)
	m.set_shader_parameter("mid", MID)
	m.set_shader_parameter("split", SPLIT)
	m.set_shader_parameter("floor_h", H)


# ------------------------------------------------------------- geometry ---

static func _build_shared() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_shapes.clear()
	var top := (STOREYS + 1) * H
	var bottom := -(STOREYS + 1) * H
	var run := MID - LAND
	var rise := H * 0.5
	for s in range(-STOREYS, STOREYS + 1):
		var y0 := s * H
		# Landing at the door, and the half landing below it.
		_box(st, Vector3(W0, y0 - 0.3, W0), Vector3(LAND, y0, SZ - W0), C_CONCRETE, true)
		_box(st, Vector3(MID, y0 - rise - 0.3, W0), Vector3(SX - W0, y0 - rise, SZ - W0), C_CONCRETE, true)
		# Flight A: east and down, the door side. Flight B: west and down.
		for i in STEPS:
			var xa0 := LAND + run * i / STEPS
			var xa1 := LAND + run * (i + 1) / STEPS
			var ya := y0 - rise * (i + 1) / STEPS
			_box(st, Vector3(xa0, ya - 0.4, W0), Vector3(xa1, ya, SPLIT - 0.07), C_CONCRETE, false)
			_box(st, Vector3(xa0, ya - 0.012, W0), Vector3(xa0 + 0.05, ya + 0.002, SPLIT - 0.07), C_NOSING, false)
			var xb1 := MID - run * i / STEPS
			var xb0 := MID - run * (i + 1) / STEPS
			var yb := y0 - rise - rise * (i + 1) / STEPS
			_box(st, Vector3(xb0, yb - 0.4, SPLIT + 0.07), Vector3(xb1, yb, SZ - W0), C_CONCRETE, false)
			_box(st, Vector3(xb1 - 0.05, yb - 0.012, SPLIT + 0.07), Vector3(xb1, yb + 0.002, SZ - W0), C_NOSING, false)
		_ramp(Vector3(LAND, y0, W0), Vector3(MID, y0 - rise, SPLIT - 0.07))
		_ramp(Vector3(MID, y0 - rise, SPLIT + 0.07), Vector3(LAND, y0 - H, SZ - W0))
		# The west wall around the door, above it up to the next landing.
		_box(st, Vector3(0.0, y0 + DOOR_H, DOOR_Z0), Vector3(W0, y0 + H - 0.3, DOOR_Z1), C_WALL, true)
		# (The steel frame round the doorway and its threshold are the door
		# kit's frame_stair: _ready.)
	# The wall between the flights, full height.
	_box(st, Vector3(LAND, bottom, SPLIT - 0.07), Vector3(MID, top, SPLIT + 0.07), C_WALL, true)
	# Outer walls (the west one with a door gap at each landing).
	_box(st, Vector3(0.0, bottom, 0.0), Vector3(W0, top, DOOR_Z0), C_WALL, true)
	_box(st, Vector3(0.0, bottom, DOOR_Z1), Vector3(W0, top, SZ), C_WALL, true)
	_box(st, Vector3(0.0, bottom, DOOR_Z0), Vector3(W0, -STOREYS * H - 0.3, DOOR_Z1), C_WALL, true)
	_box(st, Vector3(SX - W0, bottom, 0.0), Vector3(SX, top, SZ), C_WALL, true)
	_box(st, Vector3(0.0, bottom, 0.0), Vector3(SX, top, W0), C_WALL, true)
	_box(st, Vector3(0.0, bottom, SZ - W0), Vector3(SX, top, SZ), C_WALL, true)
	_box(st, Vector3(0.0, top - 0.3, 0.0), Vector3(SX, top, SZ), C_CONCRETE, true)
	_box(st, Vector3(0.0, bottom, 0.0), Vector3(SX, bottom + 0.3, SZ), C_CONCRETE, true)
	st.generate_tangents()
	_mesh = st.commit()
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/stairwell.gdshader")
	_mat.set_shader_parameter("lamps", lamp_positions())
	_set_plan(_mat)


static func _box(st: SurfaceTool, lo: Vector3, hi: Vector3, c: Color, collide: bool) -> void:
	var faces := [
		[Vector3.RIGHT, [Vector3(hi.x, lo.y, lo.z), Vector3(hi.x, hi.y, lo.z), Vector3(hi.x, hi.y, hi.z), Vector3(hi.x, lo.y, hi.z)]],
		[Vector3.LEFT, [Vector3(lo.x, lo.y, hi.z), Vector3(lo.x, hi.y, hi.z), Vector3(lo.x, hi.y, lo.z), Vector3(lo.x, lo.y, lo.z)]],
		[Vector3.UP, [Vector3(lo.x, hi.y, lo.z), Vector3(lo.x, hi.y, hi.z), Vector3(hi.x, hi.y, hi.z), Vector3(hi.x, hi.y, lo.z)]],
		[Vector3.DOWN, [Vector3(lo.x, lo.y, hi.z), Vector3(lo.x, lo.y, lo.z), Vector3(hi.x, lo.y, lo.z), Vector3(hi.x, lo.y, hi.z)]],
		[Vector3.BACK, [Vector3(hi.x, lo.y, hi.z), Vector3(hi.x, hi.y, hi.z), Vector3(lo.x, hi.y, hi.z), Vector3(lo.x, lo.y, hi.z)]],
		[Vector3.FORWARD, [Vector3(lo.x, lo.y, lo.z), Vector3(lo.x, hi.y, lo.z), Vector3(hi.x, hi.y, lo.z), Vector3(hi.x, lo.y, lo.z)]],
	]
	for f in faces:
		var n: Vector3 = f[0]
		var q: Array = f[1]
		for k in [0, 2, 1, 0, 3, 2]:      # clockwise = front in Godot
			st.set_color(c)
			st.set_normal(n)
			var p: Vector3 = q[k]
			st.set_uv(Vector2(p.x + p.z, p.y))
			st.add_vertex(p)
	if collide:
		var bs := BoxShape3D.new()
		bs.size = hi - lo
		_shapes.append([bs, Transform3D(Basis(), (lo + hi) * 0.5)])


## Collision for a flight: a smooth slope under the steps (no stepping up
## edges), from the top edge `a` (x, y, z0) to the bottom edge `b` (x, y, z1).
static func _ramp(a: Vector3, b: Vector3) -> void:
	var d := Vector3(b.x - a.x, b.y - a.y, 0.0)
	var length := d.length()
	var xa := d / length
	var ya := Vector3(-xa.y, xa.x, 0.0)
	if ya.y < 0.0:
		ya = -ya
	var za := xa.cross(ya)
	var bs := BoxShape3D.new()
	var width := absf(b.z - a.z)
	bs.size = Vector3(length, 0.2, width)
	var mid := Vector3((a.x + b.x) * 0.5, (a.y + b.y) * 0.5, (a.z + b.z) * 0.5) - ya * 0.1
	_shapes.append([bs, Transform3D(Basis(xa, ya, za), mid)])
