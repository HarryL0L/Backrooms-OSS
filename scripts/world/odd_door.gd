class_name OddDoor
extends Node3D
## The mysterious door: a sky-blue painted door in a white frame with a brass
## knob, daylight leaking from the gap under it (the door kit's two-panel
## wood leaf in its hollow metal frame: DoorKit). Nothing else in the Backrooms
## looks like it. In the Yellow Halls it sits on a wall; in the Field it stands alone
## in the grass (and the Backrooms hum leaks out of it instead).
## The door faces local +Z; the player walks into it to go through.

signal entered

const W := 0.92
const H := 2.06

## Lit by real lights (Field) rather than self-lit like the emissive Backrooms.
var outdoor := false
## Standing alone in the field (frame and back visible) rather than on a wall.
var freestanding := false
## Mall style: dark bronze frame, frosted glass lit warm from behind, a push
## bar. In the Backrooms it leads to the Dead Mall (you can hear the music
## through it); in the mall it is the way back (you hear the hum).
var mall := false
var inside_mall := false

var _pivot: Node3D
var _strip_z := 0.03
var _glow: MeshInstance3D
var _audio: AudioStreamPlayer3D
var _used := false


func _ready() -> void:
	var paint := _mat(Color(0.33, 0.62, 0.86), 0.55)
	var frame := _mat(Color(0.93, 0.92, 0.88), 0.6)
	if mall:
		paint = _mat(Color(0.86, 0.8, 0.66), 0.2)        # frosted glass, lit from behind
		frame = _mat(Color(0.2, 0.16, 0.12), 0.45)
	var brass := _mat(Color(0.78, 0.62, 0.30), 0.3)
	brass.metallic = 0.9
	var light := StandardMaterial3D.new()
	light.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	light.albedo_color = Color(1.0, 0.97, 0.88) if not outdoor else Color(1.0, 0.92, 0.55)
	if mall:
		_mall_leaf(paint, frame, brass)
	else:
		_kit_leaf()
	# Light from "the other side": a strip under the door, and the whole
	# opening once the door swings.
	# (in the gap under the leaf, the 19 mm undercut)
	_box(light, Vector3(W - 0.04, 0.012, 0.01), Vector3(0.0, 0.006, _strip_z))
	_glow = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(W, H)
	_glow.mesh = q
	_glow.material_override = light
	# (behind the leaf, inside the stop; in front of it when the leaf is in
	# the back rabbet, free-standing)
	_glow.position = Vector3(0.0, H * 0.5, 0.03 if freestanding and not mall else -0.03)
	_glow.visible = false
	add_child(_glow)
	# Walk-in trigger in front (and behind, when free-standing).
	var area := Area3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(W * 0.8, 1.6, 0.5 if not freestanding else 0.3)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.9, 0.25 if not freestanding else 0.0)
	area.add_child(cs)
	area.body_entered.connect(_on_body)
	add_child(area)
	if freestanding:
		# Solid frame posts so it can't be walked through sideways.
		var body := StaticBody3D.new()
		for sx in [-1.0, 1.0]:
			var c2 := CollisionShape3D.new()
			var b2 := BoxShape3D.new()
			b2.size = Vector3(0.09, H + 0.09, 0.14)
			c2.shape = b2
			c2.position = Vector3(sx * (W * 0.5 + 0.045), (H + 0.09) * 0.5, 0.0)
			body.add_child(c2)
		add_child(body)
	# A sound that gives it away when you're close.
	_audio = AudioStreamPlayer3D.new()
	_audio.stream = AudioSynth.cached("draught" if not outdoor else "hum")
	_audio.unit_size = 1.6 if not outdoor else 3.0
	_audio.max_distance = 14.0 if not outdoor else 40.0
	_audio.volume_db = -6.0 if not outdoor else -2.0
	if not outdoor and not mall:
		# Wind from a wide open space where there shouldn't be one.
		_audio.stream = AudioSynth.cached("wind")
		_audio.unit_size = 3.0
		_audio.max_distance = 30.0
		_audio.volume_db = -3.0
	if mall and not inside_mall:
		# Muzak from the other side, muffled by the door.
		var st: AudioStream = load(MallLevel.MUSIC).duplicate()
		if st is AudioStreamOggVorbis:
			(st as AudioStreamOggVorbis).loop = true
		_audio.stream = st
		_audio.attenuation_filter_cutoff_hz = 900.0
		_audio.unit_size = 3.5
		_audio.max_distance = 34.0
		_audio.volume_db = -1.0
	elif inside_mall:
		_audio.stream = AudioSynth.cached("hum")
	_audio.position = Vector3(0.0, 1.0, 0.1)
	add_child(_audio)
	_audio.play()


## The door kit's (DoorKit): a hollow metal frame through a 140 mm wall
## (half of it in the wall, as the old one), painted white; a two-panel
## painted wood leaf, sky blue, brass hinges and knobs. Free-standing, the
## leaf sits in the back rabbet so it swings away from you.
func _kit_leaf() -> void:
	var lk := 0.0 if outdoor else pow(0.55, 2.2) * 1.35
	var hw := Color(2.1, 1.45, 0.62)       # satin brass over the kit's steel
	var fm := DoorKit.material(Color(0.93, 0.92, 0.88), lk, hw, 0.0, 0.5)
	var lm := DoorKit.material(Color(0.33, 0.62, 0.86), lk, hw, 0.0, 0.5)
	var back := -1.0 if freestanding else 1.0
	var fr := DoorKit.part("frame_wrap", fm, self)
	fr.scale = Vector3(1.0, 1.0, back)
	_pivot = Node3D.new()
	var half: float = DoorKit.HALF.frame_wrap
	# (frame_wrap's faces are at z = +-0.07 about its origin: the leaf's
	# axis is 0.07 - 0.065 off the generic kit's)
	var axz := 0.07 - DoorKit.Z_FACE + DoorKit.AXIS_Z
	_pivot.position = Vector3(-(half - 0.0015), 0.0, axz * back)
	add_child(_pivot)
	var leaf := DoorKit.part("leaf_panel", lm, _pivot)
	leaf.scale = Vector3(1.0, 1.0, back)
	leaf.name = "Leaf"
	_strip_z = (0.07 - DoorKit.Z_FACE + DoorKit.LEAF_MID_Z) * back


## The mall's: dark bronze frame, frosted glass lit from behind, push bar.
func _mall_leaf(paint: StandardMaterial3D, frame: StandardMaterial3D, brass: StandardMaterial3D) -> void:
	_box(frame, Vector3(0.09, H + 0.09, 0.14), Vector3(-W * 0.5 - 0.045, (H + 0.09) * 0.5, 0.0))
	_box(frame, Vector3(0.09, H + 0.09, 0.14), Vector3(W * 0.5 + 0.045, (H + 0.09) * 0.5, 0.0))
	_box(frame, Vector3(W + 0.18, 0.09, 0.14), Vector3(0.0, H + 0.045, 0.0))
	_pivot = Node3D.new()
	_pivot.position = Vector3(-W * 0.5, 0.0, 0.0)
	add_child(_pivot)
	var leaf := _box(paint, Vector3(W, H - 0.02, 0.045), Vector3(W * 0.5, H * 0.5 + 0.01, 0.0), _pivot)
	_box(frame, Vector3(W, 0.09, 0.06), Vector3(W * 0.5, 0.05, 0.0), _pivot)
	_box(frame, Vector3(W, 0.09, 0.06), Vector3(W * 0.5, H - 0.05, 0.0), _pivot)
	_box(frame, Vector3(0.07, H, 0.06), Vector3(0.035, H * 0.5, 0.0), _pivot)
	_box(frame, Vector3(0.07, H, 0.06), Vector3(W - 0.035, H * 0.5, 0.0), _pivot)
	_box(brass, Vector3(W * 0.75, 0.04, 0.04), Vector3(W * 0.5, 1.0, 0.06), _pivot)   # push bar
	leaf.name = "Leaf"


func _on_body(body: Node3D) -> void:
	if _used or not (body is Player):
		return
	_used = true
	entered.emit()


## Swings the door open onto the light behind it.
func open() -> void:
	_glow.visible = true
	var tw := create_tween()
	tw.tween_property(_pivot, "rotation:y", -1.75 if not freestanding else 1.75, 0.7) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	await tw.finished


static var _mats := {}


func _mat(c: Color, rough: float) -> StandardMaterial3D:
	# Shared between doors (same colours every time) so spawning one is cheap.
	var key := "%s|%s|%s" % [c, rough, outdoor]
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	_mats[key] = m
	m.albedo_color = c
	m.roughness = rough
	if not outdoor:
		# Backrooms surfaces are self-lit (baked light is emitted), so the door
		# carries its own share of the room's light.
		m.emission_enabled = true
		m.emission = c * 0.55
	return m


func _box(m: Material, size: Vector3, pos: Vector3, parent: Node3D = self) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = m
	mi.position = pos
	parent.add_child(mi)
	return mi
