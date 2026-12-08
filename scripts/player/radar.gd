class_name Radar
extends Node3D
## Hand-held radar for LAN games: held low in the left hand (hazmat glove and
## sleeve), it shows where the other players are relative to where you look,
## with their suit numbers. Raised and lowered with the radar button.
## The device and the hand are modelled (assets/radar, made by
## tools/blender/radar_device.py, true size, both in this node's frame) and
## lit like the world, as the hazmat suit is: game.gd gives the light where
## you stand with set_env_light()/set_env_cube().

const RANGE := 28.0
const UP := Vector3(-0.15, -0.125, -0.32)
const DOWN := Vector3(-0.2, -0.5, -0.2)
const ROT_UP := Vector3(0.4, 0.3, 0.06)
const ROT_DOWN := Vector3(1.3, 1.1, 0.9)     # lying in the hand at the hip
const RAISE_TIME := 0.6
## The model is true size (a 9.6 x 14.4 cm case); a touch over the old
## code-built one's 0.85, which read small.
const MODEL_SCALE := 1.0

const DEVICE_SCENE := "res://assets/radar/radar_device.glb"
const HAND_SCENE := "res://assets/radar/radar_hand.glb"
const TEX := {
	"device": ["res://assets/radar/radar_device_alb.jpg", "res://assets/radar/radar_device_nrm.jpg"],
	"hand": ["res://assets/radar/radar_hand_alb.jpg", "res://assets/radar/radar_hand_nrm.jpg"],
}

var shown := false
var _raise := 0.0
var _screen_mat: ShaderMaterial
var _body_mat: ShaderMaterial
var _hand_mat: ShaderMaterial
var _labels: Array[Label3D] = []
var _sweep := 0.0
var _sway := Vector2.ZERO
var _last_look := Vector2.INF
## Whether game.gd has given the light where you stand (else update()'s
## `light` level is used).
var _env_given := false
## The screen disc: centre and radius (the shader's rings end at SCREEN_R).
const SCREEN_R := 0.036
const SCREEN_C := Vector3(0, 0.022, 0.0151)
## Where a blip's number sits: this far beside the blip (its near edge) and
## above or below it (see _label_at()).
const LABEL_GAP := Vector2(0.0027, 0.006)
const LABEL_SIZE := 0.00032
const LABEL_H := 0.0085                       # the digits' height, about

static var _meshes := {}                    # scene path -> [[mesh, transform], ...]


func _ready() -> void:
	var dev := Node3D.new()
	add_child(dev)
	_body_mat = _model_mat("device")
	_body_mat.set_shader_parameter("led", 1.0)
	_body_mat.set_shader_parameter("gain", 1.5)
	_body_mat.set_shader_parameter("torch_gain", 0.6)
	_hand_mat = _model_mat("hand")
	_hand_mat.set_shader_parameter("torch_gain", 0.3)
	_screen_mat = ShaderMaterial.new()
	_screen_mat.shader = preload("res://shaders/radar_screen.gdshader")
	# The device: the case (one atlas) and the screen disc, two surfaces.
	for e in _load_meshes(DEVICE_SCENE):
		var mi := _instance(dev, e)
		var m: Mesh = e[0]
		for s in m.get_surface_count():
			var sm := m.surface_get_material(s)
			var is_screen := sm != null and String(sm.resource_name).contains("screen")
			mi.set_surface_override_material(s, _screen_mat if is_screen else _body_mat)
	# Glove gripping the left side (palm behind, thumb over the front on the
	# left key), the sleeve taped over its gauntlet running down out of view.
	for e in _load_meshes(HAND_SCENE):
		_instance(dev, e).material_override = _hand_mat
	for i in 4:
		var l := Label3D.new()
		l.pixel_size = LABEL_SIZE
		l.font_size = 36
		l.outline_size = 8
		l.modulate = Color(1.0, 0.9, 0.5)
		l.outline_modulate = Color(0, 0, 0, 0.8)
		l.shaded = false
		l.fixed_size = false
		l.visible = false
		dev.add_child(l)
		_labels.append(l)
	rotation = ROT_DOWN
	scale = Vector3.ONE * MODEL_SCALE
	position = DOWN
	visible = false


static func _model_mat(key: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/radar_device.gdshader")
	m.set_shader_parameter("albedo_tex", load(TEX[key][0]))
	m.set_shader_parameter("nrm_tex", load(TEX[key][1]))
	return m


## The meshes of a model scene with their transforms, loaded once.
static func _load_meshes(path: String) -> Array:
	if _meshes.has(path):
		return _meshes[path]
	var out := []
	var root := (load(path) as PackedScene).instantiate() as Node3D
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh:
			var xf := Transform3D.IDENTITY
			var p: Node = mi
			while p != root:
				xf = (p as Node3D).transform * xf
				p = p.get_parent()
			out.append([mi.mesh, xf])
	root.free()
	_meshes[path] = out
	return out


func _instance(parent: Node3D, e: Array) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = e[0]
	mi.transform = e[1]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


static func warm_materials() -> Array[Material]:
	var out: Array[Material] = []
	var sm := ShaderMaterial.new()
	sm.shader = preload("res://shaders/radar_screen.gdshader")
	out.append(sm)
	out.append(_model_mat("device"))
	return out


## Light level where you stand (the world's surfaces are self-lit; the case
## and the hand get the same light, as the hazmat suit does).
func set_env_light(c: Color) -> void:
	_env_given = true
	var zero := Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	_env(c, zero, zero, Color(0, 0, 0))


## L.U.C.I.D.: the light where you stand as an ambient cube from the probe
## grid (ChunkManager.light_cube), as HazmatModel.set_env_cube.
func set_env_cube(cube: PackedColorArray) -> void:
	_env_given = true
	var cp := Basis(Vector3(cube[0].r, cube[0].g, cube[0].b), Vector3(cube[2].r, cube[2].g, cube[2].b), Vector3(cube[4].r, cube[4].g, cube[4].b))
	var cn := Basis(Vector3(cube[1].r, cube[1].g, cube[1].b), Vector3(cube[3].r, cube[3].g, cube[3].b), Vector3(cube[5].r, cube[5].g, cube[5].b))
	_env(Color(0, 0, 0), cp, cn, cube[2])


## The case and hand: the light and the cube; the screen's glass: the light
## and the cube's light from above (what it reflects).
func _env(c: Color, cp: Basis, cn: Basis, up: Color) -> void:
	for m in [_body_mat, _hand_mat]:
		m.set_shader_parameter("env_light", c)
		m.set_shader_parameter("env_pos", cp)
		m.set_shader_parameter("env_neg", cn)
	_screen_mat.set_shader_parameter("env_light", c)
	_screen_mat.set_shader_parameter("env_up", up)


## Pick-up: the hand brings it up from the hip in an arc, turning it to face
## you and settling with a small overshoot; putting it away runs backwards.
## While held it lags a little behind turns and bobs with your steps.
func _pose(delta: float, me: Player) -> void:
	var k := _raise
	# Ease out with overshoot (back), position slightly ahead of rotation.
	var c := 1.6
	var e := 1.0 + (c + 1.0) * pow(k - 1.0, 3.0) + c * pow(k - 1.0, 2.0)
	var er := smoothstep(0.0, 1.0, clampf(k * 1.15 - 0.1, 0.0, 1.0))
	var arc := Vector3(-0.06, 0.0, 0.05) * sin(k * PI)   # swings in from the side
	var look := Vector2(me.yaw, me.pitch)
	if _last_look.is_finite():
		var d := Vector2(angle_difference(_last_look.x, look.x), look.y - _last_look.y)
		_sway = (_sway + d * 0.6).limit_length(0.12)
	_last_look = look
	_sway = _sway.lerp(Vector2.ZERO, 1.0 - exp(-7.0 * delta))
	var hs := Vector2(me.velocity.x, me.velocity.z).length()
	var bob := minf(hs / Player.WALK, 1.4) * 0.006
	var ph := me._step_phase
	var held := Vector3(_sway.x * 0.25 + sin(ph) * bob, -_sway.y * 0.2 - absf(cos(ph)) * bob, 0.0)
	position = DOWN.lerp(UP, e) + arc + held * k
	rotation = ROT_DOWN.lerp(ROT_UP, er) + Vector3(_sway.y * 0.6, _sway.x * 0.8, -_sway.x * 0.5) * k


## Where a blip's number goes (device frame), w its width: beside the blip
## to its upper right, or the first other place round it (upper left, lower
## right, lower left, level right, level left) where all of it is on the
## screen and clear of `taken` (rects already used: the other numbers and
## blips, the lines for those somewhere else), else where it overlaps least.
## Its rect is added to `taken`.
func _label_at(p: Vector2, w: float, taken: Array) -> Vector3:
	var b := p * SCREEN_R
	var o := Vector2(w * 0.5 + LABEL_GAP.x, LABEL_GAP.y)
	var size := Vector2(w, LABEL_H)
	var best := b + o
	var best_bad := INF
	for c in [o, Vector2(-o.x, o.y), Vector2(o.x, -o.y), -o, Vector2(o.x, 0.0), Vector2(-o.x, 0.0)]:
		var q: Vector2 = b + c
		var r := Rect2(q - size * 0.5, size)
		var out := Vector2(absf(q.x) + w * 0.5, absf(q.y) + LABEL_H * 0.35).length() - SCREEN_R * 0.95
		var bad := maxf(out, 0.0) * 0.02
		for t in taken:
			bad += (t as Rect2).intersection(r).get_area()
		if bad < best_bad - 1e-9:
			best_bad = bad
			best = q
			if bad <= 0.0:
				break
	taken.append(Rect2(best - size * 0.5, size))
	return SCREEN_C + Vector3(best.x, best.y, 0.001)


## The width of a label's text at LABEL_SIZE (metres).
func _text_w(l: Label3D) -> float:
	var font: Font = l.font if l.font else ThemeDB.fallback_font
	return font.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.font_size).x * LABEL_SIZE


## others: Array of [world position, suit number, note]. The note marks
## someone on another floor ("▲1": a faint blip at their spot) or somewhere
## else entirely ("FIELD": no blip, a line along the top). me: the local player.
## light: the light level where you stand, used only if game.gd has not given
## the light itself (set_env_light / set_env_cube).
func update(delta: float, me: Player, others: Array, light: float) -> void:
	_raise = move_toward(_raise, 1.0 if shown else 0.0, delta / RAISE_TIME)
	visible = _raise > 0.0
	if not visible:
		_last_look = Vector2.INF
		return
	_pose(delta, me)
	_sweep = fmod(_sweep + delta * 2.4, TAU)
	_screen_mat.set_shader_parameter("sweep", _sweep)
	if not _env_given:
		var zero := Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
		_env(Color(1.0, 0.97, 0.9) * clampf(light, 0.3, 1.1) * 0.9, zero, zero, Color(0, 0, 0))
	var torch := 1.0 if me.flashlight_on else 0.0
	_body_mat.set_shader_parameter("torch", torch)
	_hand_mat.set_shader_parameter("torch", torch)
	var inv := me.global_basis.inverse()
	var blips: Array[Vector4] = []
	var taken := []                           # rects (device frame, from SCREEN_C) the numbers keep off
	var place := []                           # [label, blip position] still to place
	var row := 0
	for i in 4:
		var l := _labels[i]
		if i >= others.size():
			blips.append(Vector4.ZERO)
			l.visible = false
			continue
		var note: String = others[i][2] if (others[i] as Array).size() > 2 else ""
		var at: Vector3 = others[i][0]
		l.visible = true
		if not at.is_finite():
			blips.append(Vector4.ZERO)
			l.text = "%02d %s" % [int(others[i][1]), note]
			# Lines across the screen from the top, shrunk to the chord there.
			var y := SCREEN_R * (0.75 - 0.3 * row)
			row += 1
			var w := _text_w(l)
			var k := minf(1.0, 1.7 * sqrt(SCREEN_R * SCREEN_R - y * y) / maxf(w, 0.0001))
			l.pixel_size = LABEL_SIZE * k
			l.position = SCREEN_C + Vector3(0.0, y, 0.001)
			taken.append(Rect2(-w * k * 0.5, y - LABEL_H * k * 0.5, w * k, LABEL_H * k))
			continue
		var rel: Vector3 = inv * (at - me.global_position)
		var p := Vector2(rel.x, -rel.z) / RANGE
		var rim := p.length() > 0.9
		if rim:
			p = p.normalized() * 0.9
		var strength := 0.55 if rim else 1.0
		if note != "":
			strength *= 0.4                   # another floor
		blips.append(Vector4(p.x, p.y, strength, 1.0 if rim else 0.0))
		l.text = "%02d%s" % [int(others[i][1]), note]
		l.pixel_size = LABEL_SIZE
		taken.append(Rect2(p * SCREEN_R - Vector2(0.002, 0.002), Vector2(0.004, 0.004)))
		place.append([l, p, _text_w(l)])
	# The widest (another floor's) first: short numbers fit in more places.
	place.sort_custom(func(x: Array, y: Array) -> bool: return x[2] > y[2])
	for e in place:
		(e[0] as Label3D).position = _label_at(e[1], e[2], taken)
	_screen_mat.set_shader_parameter("blips", blips)
