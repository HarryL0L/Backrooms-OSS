class_name EntranceTell
extends Node3D
## What gives a way into a side level away, once you know to look (the
## notebook teaches it): the wanderer's chalk mark beside it, and the
## level's own tell (SideLevels.info(id).tell: dust drifting out or being
## drawn in, a sound leaking through, a line of different light under the
## door that may flicker, the doors stirring in their frame).
##
## LevelEntrance calls dress() on every entrance into a level (in the
## Backrooms, the Dead Mall, or an exit on into another level, like the
## Stacks' STAIR 2). Phone budget: no lights; the mark is one alpha-tested
## quad, the light under the door two, the dust one CPUParticles3D (a
## dozen motes), the sounds one or two 3D players. Everything is self-lit
## like the world around it (the entrance's `light`), plus the torch.

const MARK_SIZE := 0.3
const CHALK := Color(0.92, 0.92, 0.88)
const PENCIL := Color(0.24, 0.24, 0.27)
## Volumes of the sounds a tell can use instead of the look's own.
const LOOP_DB := {"duct": -9.0, "drips": -7.0, "wind": -12.0, "hum": -17.0, "ventilator": -9.0, "draught": -10.0}
const VOICE_DB := {"shelves": -3.0, "deep_drip": -4.0, "announce": -6.0}

static var _tex := {}
static var _mats := {}

var entrance: LevelEntrance
var tell := {}
var _t := 0.0
var _strip_mat: StandardMaterial3D
var _spill_mat: StandardMaterial3D
var _strip: Node3D
var _light_col := Color.BLACK
var _flick := 0.0
var _flick_t := 0.0
var _flick_on := true
var _voice: AudioStreamPlayer3D
var _voice_t := 3.0
var _motes: CPUParticles3D
var _rng := RandomNumberGenerator.new()


## Puts the mark and the level's tell on entrance `e` (after its _build).
static func dress(e: LevelEntrance) -> void:
	if e.dest == "" or e.look == "none" or not SideLevels.exists(e.dest):
		return
	add_mark(e)
	var t: Dictionary = SideLevels.info(e.dest).get("tell", {})
	if t.is_empty():
		return
	var n := EntranceTell.new()
	n.name = "Tell"
	n.entrance = e
	n.tell = t
	e.add_child(n)


# ------------------------------------------------------------------ mark ---

## Where the mark goes beside each look (local to the entrance; +Z out of
## the wall): [position, size, on the floor].
static func mark_place(look: String) -> Array:
	match look:
		"double":
			return [Vector3(1.08, 1.24, 0.004), 0.24, false]
		"vent":
			return [Vector3(0.55, 0.34, 0.004), 0.24, false]
		"hatch":
			return [Vector3(0.7, 0.004, 0.05), 0.3, true]
		"lift":
			return [Vector3(-0.67, 1.22, 0.104), 0.24, false]
		"stairs":
			return [Vector3(-1.0, 1.25, 0.004), 0.22, false]
		"roof":
			return [Vector3(0.8, 1.1, 0.004), MARK_SIZE, false]
	return [Vector3(0.8, 1.28, 0.004), MARK_SIZE, false]


static func add_mark(e: LevelEntrance) -> MeshInstance3D:
	var mp := mark_place(e.look)
	var pos: Vector3 = mp[0]
	var size: float = mp[1]
	var flat: bool = mp[2]
	# Backrooms entrances stand 2 cm proud of the wall: chalk is on the wall.
	if e.exit_of == null and not flat and String(e.spec.get("in", "backrooms")) == "backrooms" \
			and e.look in ["door", "double", "vent", "roof", "stairs"]:
		pos.z -= 0.016
	# White chalk shows on everything but pale tiles (the pool halls, the
	# concrete rooms' tiled walls): there, grease pencil.
	var pencil := false
	if e.exit_of == null and String(e.spec.get("in", "backrooms")) == "backrooms":
		var par := e.get_parent()
		if par is LevelEntrances and (par as LevelEntrances).gen != null:
			var g: WorldGen = (par as LevelEntrances).gen
			var c := g.cell_of(e.global_position + e.global_basis.z * (0.3 if flat else 1.0))
			pencil = g.biome_at(c.x, c.y) in [WorldGen.POOL, WorldGen.CONCRETE]
		else:
			pencil = (e.spec.get("biomes", []) as Array).size() == 1 and int(e.spec.biomes[0]) == WorldGen.POOL
	var lv := e.light if e.exit_of == null else maxf(e.light, 0.3)
	var mi := MeshInstance3D.new()
	mi.name = "Mark"
	mi.mesh = quad(Vector2(size, size), light_color(lv))
	mi.material_override = material("mark_pencil" if pencil else "mark")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = pos
	# A hand's slant (the same for every door into one level).
	var tilt := (float(absi(e.dest.hash()) % 100) / 100.0 - 0.5) * 0.24
	if flat:
		mi.basis = Basis(Vector3.RIGHT, -PI * 0.5) * Basis(Vector3.BACK, tilt)
	else:
		mi.basis = Basis(Vector3.BACK, tilt)
	e.add_child(mi)
	return mi


## The colour that lights a self-lit prop like the place round it (`l` as
## LevelEntrance.light, 0..1).
static func light_color(l: float) -> Color:
	var k := clampf(l * 1.15 + 0.03, 0.06, 1.0)
	return Color(k, k * 0.98, k * 0.93)


## A quad facing +Z, centred, with every vertex coloured `col` (the light
## the clue shader multiplies the texture by).
static func quad(size: Vector2, col: Color, uv := Rect2(0, 0, 1, 1)) -> ArrayMesh:
	var hx := size.x * 0.5
	var hy := size.y * 0.5
	var v := PackedVector3Array([Vector3(-hx, -hy, 0), Vector3(hx, -hy, 0), Vector3(hx, hy, 0), Vector3(-hx, hy, 0)])
	var u := PackedVector2Array([Vector2(uv.position.x, uv.end.y), uv.end, Vector2(uv.end.x, uv.position.y), uv.position])
	var n := PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	var c := PackedColorArray([col, col, col, col])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = u
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## The shared material for a texture of ours (DoorTrail's clue shader:
## self-lit by the vertex colour, the torch on top, alpha-tested).
static func material(tex_name: String) -> ShaderMaterial:
	if _mats.has(tex_name):
		return _mats[tex_name]
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/clue.gdshader")
	sm.set_shader_parameter("tex", texture(tex_name))
	sm.set_shader_parameter("tiles", 1.0)
	_mats[tex_name] = sm
	return sm


static func texture(tex_name: String) -> ImageTexture:
	if _tex.has(tex_name):
		return _tex[tex_name]
	var img: Image
	match tex_name:
		"mark", "mark_pencil":
			img = mark_image(128, PENCIL if tex_name == "mark_pencil" else CHALK)
		"page", "page_wall":
			img = NotebookPage.paper_image(tex_name == "page_wall")
		_:
			img = mark_image(128, CHALK)
	img.generate_mipmaps()
	var t := ImageTexture.create_from_image(img)
	_tex[tex_name] = t
	return t


## The mark: a tuning fork (two prongs and a stem) with two little arcs
## beside it, as if it's ringing: "listen here". Drawn in ragged chalk
## strokes (DoorTrail's), `size` px square.
static func mark_image(size: int, col: Color, stroke := 4.6) -> Image:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	img.fill(Color(col.r, col.g, col.b, 0.0))
	var rng := RandomNumberGenerator.new()
	rng.seed = 41
	var k := size / 128.0
	var w := stroke * k
	var s := func(a: Vector2, b: Vector2) -> void:
		DoorTrail._chalk(img, a * k, b * k, w, rng, col)
	# prongs (a hand's wobble: not quite parallel)
	s.call(Vector2(33, 14), Vector2(35, 62))
	s.call(Vector2(61, 16), Vector2(59, 62))
	# the U joining them
	var prev := Vector2(35, 62)
	for i in range(1, 12):
		var a := PI * i / 12.0
		var p := Vector2(47, 62) + Vector2(-cos(a) * 12.0, sin(a) * 14.0)
		s.call(prev, p)
		prev = p
	s.call(prev, Vector2(59, 62))
	# the stem, and a short foot
	s.call(Vector2(47, 76), Vector2(48, 112))
	s.call(Vector2(41, 112), Vector2(55, 111))
	# two arcs, ringing, well clear of the prong so they read when small
	for r: float in [22.0, 37.0]:
		var c := Vector2(62, 28)
		var last := c + Vector2(cos(-0.62), sin(-0.62)) * r
		for i in range(1, 9):
			var a := lerpf(-0.62, 0.62, i / 8.0)
			var p := c + Vector2(cos(a), sin(a)) * r
			s.call(last, p)
			last = p
	return img


# ------------------------------------------------------------------ tell ---

func _ready() -> void:
	_rng.randomize()
	var look := entrance.look
	var lv := entrance.light if entrance.exit_of == null else maxf(entrance.light, 0.3)
	if tell.has("sound") and entrance._audio:
		var fn: String = tell.sound
		entrance._audio.stream = AudioSynth.cached(fn)
		entrance._audio.volume_db = LOOP_DB.get(fn, -10.0)
		entrance._audio.play()
	if tell.has("voice"):
		_voice = AudioStreamPlayer3D.new()
		_voice.stream = AudioSynth.cached(String(tell.voice))
		_voice.bus = "World"
		_voice.unit_size = 2.0
		_voice.max_distance = 18.0
		_voice.volume_db = VOICE_DB.get(String(tell.voice), -6.0)
		_voice.attenuation_filter_cutoff_hz = 2500.0
		_voice.position = entrance.use_point()
		add_child(_voice)
		_voice_t = _rng.randf_range(1.0, 4.0)
	if tell.has("light") and look in ["door", "double", "roof"]:
		_light_col = tell.light
		_add_light_line(look)
	if String(tell.get("motes", "")) != "":
		_add_motes(look, String(tell.motes), tell.get("mote_color", Color(1, 0.95, 0.85)), lv)
	set_process(_voice != null or _strip != null or bool(tell.get("breathe", false)) or _motes != null)


func _add_light_line(look: String) -> void:
	var w := LevelEntrance.opening_width(look)
	# (in the gap under the leaf: the kit's leaves clear the floor by 19 mm)
	var y := 0.007
	var z := entrance.wall_z() + DoorKit.LEAF_MID_Z
	var reach := 0.5
	if look == "roof":
		y = 0.186            # on the top step
		reach = 0.08
	_strip_mat = StandardMaterial3D.new()
	_strip_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_strip_mat.albedo_color = _light_col * 2.2
	_strip = Node3D.new()
	add_child(_strip)
	var strip := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(w - 0.05, 0.012, 0.006)
	strip.mesh = bm
	strip.material_override = _strip_mat
	strip.position = Vector3(0.0, y, z)
	strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_strip.add_child(strip)
	# The light spilling out over the floor, fading away from the gap.
	_spill_mat = StandardMaterial3D.new()
	_spill_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_spill_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_spill_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_spill_mat.albedo_texture = _spill_texture()
	_spill_mat.albedo_color = _light_col * 0.55
	_spill_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var spill := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(w + 0.1, reach)
	spill.mesh = q
	spill.material_override = _spill_mat
	spill.rotation.x = -PI * 0.5
	spill.position = Vector3(0.0, y - 0.003 if look == "roof" else 0.004, z + DoorKit.LEAF * 0.5 + reach * 0.5)
	spill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_strip.add_child(spill)


static func _spill_texture() -> Texture2D:
	if _tex.has("spill"):
		return _tex["spill"]
	# Bright at the gap (V = 0: the quad's far edge, -Z after the turn onto
	# the floor), fading out towards you, and softly at the sides.
	var img := Image.create(32, 16, false, Image.FORMAT_RGBA8)
	for y in 16:
		var v := (y + 0.5) / 16.0
		var fall := pow(1.0 - v, 2.2)
		for x in 32:
			var u := (x + 0.5) / 32.0
			var side := smoothstep(0.0, 0.22, u) * smoothstep(1.0, 0.78, u)
			img.set_pixel(x, y, Color(1, 1, 1, fall * side))
	var t := ImageTexture.create_from_image(img)
	_tex["spill"] = t
	return t


## A soft round speck for the motes.
static func _mote_texture() -> Texture2D:
	if _tex.has("mote"):
		return _tex["mote"]
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	for y in 16:
		for x in 16:
			var d := Vector2(x - 7.5, y - 7.5).length() / 7.5
			img.set_pixel(x, y, Color(1, 1, 1, pow(clampf(1.0 - d, 0.0, 1.0), 1.6)))
	img.generate_mipmaps()
	var t := ImageTexture.create_from_image(img)
	_tex["mote"] = t
	return t


func _add_motes(look: String, how: String, col: Color, lv: float) -> void:
	var p := CPUParticles3D.new()
	p.amount = 14
	p.lifetime = 6.0
	p.preprocess = 6.0
	p.local_coords = true
	p.randomness = 0.5
	var q := QuadMesh.new()
	q.size = Vector2(0.018, 0.018)
	p.mesh = q
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _mote_texture()
	var k := clampf(lv * 1.2 + 0.15, 0.2, 0.9)
	m.albedo_color = Color(col.r * k, col.g * k, col.b * k, 0.6)
	p.material_override = m
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1, 1, 1, 0))
	ramp.set_color(1, Color(1, 1, 1, 0))
	ramp.add_point(0.2, Color(1, 1, 1, 1))
	ramp.add_point(0.75, Color(1, 1, 1, 0.8))
	p.color_ramp = ramp
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.spread = 22.0
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.4
	match [look, how]:
		["vent", _]:
			p.position = Vector3(0.0, 0.33, 0.06)
			p.emission_box_extents = Vector3(0.27, 0.17, 0.02)
			p.direction = Vector3(0.0, 0.12, 1.0)
			p.initial_velocity_min = 0.1
			p.initial_velocity_max = 0.22
			p.gravity = Vector3(0.0, 0.025, 0.0)
			p.damping_min = 0.01
			p.damping_max = 0.03
		["hatch", _]:
			p.position = Vector3(0.0, 0.04, 0.0)
			p.emission_box_extents = Vector3(0.42, 0.01, 0.42)
			p.direction = Vector3(0.0, 1.0, 0.0)
			p.initial_velocity_min = 0.04
			p.initial_velocity_max = 0.09
			p.gravity = Vector3(0.0, 0.008, 0.0)
		["stairs", _]:
			p.position = Vector3(0.0, 0.5, 0.08)
			p.emission_box_extents = Vector3(0.7, 0.45, 0.04)
			p.direction = Vector3(0.0, 0.35, 1.0)
			p.initial_velocity_min = 0.12
			p.initial_velocity_max = 0.26
			p.gravity = Vector3(0.0, 0.01, 0.0)
			p.amount = 18
		[_, "in"]:
			var w := LevelEntrance.opening_width(look)
			p.position = Vector3(0.0, 0.18, 0.95)
			p.emission_box_extents = Vector3(w * 0.5, 0.14, 0.25)
			p.direction = Vector3(0.0, -0.12, -1.0)
			p.initial_velocity_min = 0.1
			p.initial_velocity_max = 0.17
			p.gravity = Vector3.ZERO
			p.lifetime = 6.5
		_:
			var w2 := LevelEntrance.opening_width(look)
			p.position = Vector3(0.0, 0.03, 0.11)
			p.emission_box_extents = Vector3(w2 * 0.45, 0.015, 0.03)
			p.direction = Vector3(0.0, 0.3, 1.0)
			p.initial_velocity_min = 0.05
			p.initial_velocity_max = 0.11
			p.gravity = Vector3(0.0, 0.012, 0.0)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-1.2, -0.2, -0.3), Vector3(2.4, 2.2, 2.0))
	_motes = p
	add_child(p)


func _process(delta: float) -> void:
	_t += delta
	var busy := entrance.busy
	var cam := get_viewport().get_camera_3d()
	var near := cam != null and cam.global_position.distance_squared_to(entrance.global_position) < 900.0
	if _motes:
		_motes.emitting = near and not busy
		if near and String(tell.get("motes", "")) == "up" and entrance.look == "stairs":
			# Air pushed up the steps in long breaths.
			_motes.speed_scale = 0.55 + 0.6 * maxf(sin(_t * 0.7), 0.0) + 0.15 * sin(_t * 2.3)
	if _voice and not busy:
		_voice_t -= delta
		if _voice_t <= 0.0:
			var ev: Array = tell.get("every", [8.0, 14.0])
			_voice_t = _rng.randf_range(float(ev[0]), float(ev[1]))
			if near:
				_voice.play()
	if _strip:
		_strip.visible = not busy
		if near and not busy:
			_flicker(delta)
	if bool(tell.get("breathe", false)) and not busy and near:
		# The doors stir: drawn out a little and let back, slow as sleep.
		var a := 0.5 + 0.5 * sin(_t * 0.9) * sin(_t * 0.37 + 1.0)
		var o := a * 0.035
		if entrance.parts.has("leaf"):
			(entrance.parts["leaf"] as Node3D).rotation.y = -o
		if entrance.parts.has("leaf2"):
			(entrance.parts["leaf2"] as Node3D).rotation.y = o * 0.8


func _flicker(delta: float) -> void:
	var mode := String(tell.get("flicker", ""))
	var e := 1.0
	match mode:
		"out":
			# Steady, then out for a second or two, then back with a stutter.
			_flick_t -= delta
			if _flick_t <= 0.0:
				_flick_on = not _flick_on
				_flick_t = _rng.randf_range(4.5, 9.0) if _flick_on else _rng.randf_range(1.2, 2.6)
				_flick = 0.4 if _flick_on else 0.0          # (the stutter, seconds)
			_flick = maxf(_flick - delta, 0.0)
			if not _flick_on:
				e = 0.0
			elif _flick > 0.0:
				e = 1.0 if fmod(_t * 17.0, 1.0) < 0.45 else 0.08
		"screen":
			# A screen's light: restless, shifting brighter and dimmer.
			_flick_t -= delta
			if _flick_t <= 0.0:
				_flick_t = _rng.randf_range(0.06, 0.4)
				_flick = _rng.randf_range(0.35, 1.0) if _rng.randf() < 0.85 else 0.1
			e = _flick
	_strip_mat.albedo_color = _light_col * 2.2 * e
	_spill_mat.albedo_color = _light_col * 0.55 * e
