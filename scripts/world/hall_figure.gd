class_name HallFigure
extends Node3D
## A too-tall, too-thin figure with white glowing eyes and a too-wide glowing
## smile, standing at the far end of
## the Unlit Halls. The body is the downloaded tall figure (EntityBody, CC0:
## assets/entities/LICENSE.md), drawn out thinner still, head bowed; the face
## glows on its head. It only ever appears out of view (so it's simply there when
## you turn around) and it's gone a second after your flashlight finds it, when
## you get close, or when you look away and back. It never moves toward you and never
## attacks.

const SEEN_DIST := 30.0
## The middle of the head from the head bone (the base of the skull), m.
const FACE_AT := Vector3(0.0, 0.1, 0.02)

var gen: WorldGen
var player: Player
var ambience: Ambience
var allowed := false
var crawler: Walker          # never both at once

var _body: EntityBody
var _face: Node3D
var _head_bone := -1
var _head_rest := Basis()
var _glow_mat: StandardMaterial3D
var _halo_mat: StandardMaterial3D
var _halos: Array[MeshInstance3D] = []
var _timer := 0.0
var _present := false
var _was_seen := false
var _unseen_t := 0.0
var _lit_t := 0.0
var _lit_limit := 1.0       # seconds in your flashlight beam before it's gone
var _sway := 0.0
var _audio: AudioStreamPlayer3D
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	_timer = _rng.randf_range(15.0, 35.0)
	_build()
	visible = false
	_audio = AudioStreamPlayer3D.new()
	_audio.bus = "World"
	_audio.unit_size = 6.0
	_audio.max_distance = 40.0
	add_child(_audio)


func _build() -> void:
	# 2.2 m or so, narrow, the head bowed forward under the ceiling.
	_body = EntityBody.new()
	_body.who = "tall"
	_body.tint = Color(0.07, 0.066, 0.062)
	_body.roughness = 0.95
	_body.scale = Vector3(0.86, 1.12, 0.86)
	add_child(_body)
	_body.stoop = 0.55
	_body.play("Idle_Standing")
	_face = Node3D.new()
	add_child(_face)
	_face.position = Vector3(0, 2.1, 0.05)
	var sk := _body.skeleton
	_head_bone = sk.find_bone("head") if sk else -1
	if _head_bone >= 0:
		# Follows the head bone (place_face), its frame lined up with the
		# figure's (+Z ahead) at rest. Not a BoneAttachment: that would
		# inherit the stretched neck's scale and draw the face out with it.
		_face.top_level = true
		_head_rest = sk.get_bone_global_rest(_head_bone).basis.orthonormalized().inverse()
	_build_face(_face)


## Puts the face on the head as it is posed now (after _body.update).
func place_face() -> void:
	if _head_bone < 0:
		return
	var sk := _body.skeleton
	var p := sk.get_bone_global_pose(_head_bone)
	var b := (sk.global_basis * p.basis).orthonormalized() * _head_rest
	_face.global_transform = Transform3D(b, sk.global_transform * p.origin + b * FACE_AT)


## White glowing eyes and a too-wide glowing grin. Lit by nothing - they're
## what you see first in the dark - with a soft glow so they still read from
## 20 m away at low resolution.
func _build_face(head: Node3D) -> void:
	_glow_mat = StandardMaterial3D.new()
	_glow_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_glow_mat.albedo_color = Color(1.0, 1.0, 0.97)
	_halo_mat = StandardMaterial3D.new()
	_halo_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_halo_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_halo_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	_halo_mat.no_depth_test = false
	_halo_mat.albedo_color = Color(0.85, 0.9, 1.0, 0.55)
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 1, 1, 1))
	grad.set_color(1, Color(1, 1, 1, 0))
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.0, 0.5)
	gt.width = 64
	gt.height = 64
	_halo_mat.albedo_texture = gt
	# The head is about 0.1 wide and 0.13 tall (radii); its face is +Z.
	for sx in [-1.0, 1.0]:
		var e := MeshInstance3D.new()
		var sp := SphereMesh.new()
		sp.radius = 0.021
		sp.height = 0.03
		sp.radial_segments = 8
		sp.rings = 4
		e.mesh = sp
		e.material_override = _glow_mat
		e.position = Vector3(sx * 0.037, 0.03, 0.088)
		head.add_child(e)
		_halo(head, e.position + Vector3(0, 0, 0.03), 0.075)
	# The grin: a thin arc much wider than a mouth should be, corners up.
	var segs := 11
	var prev := Vector3.ZERO
	for i in segs + 1:
		var u := -1.0 + 2.0 * i / segs
		var x := u * 0.072
		var y := -0.05 + 0.034 * u * u
		var zz := 0.1 * sqrt(maxf(1.0 - (x / 0.1) ** 2 - (y / 0.13) ** 2, 0.05)) + 0.004
		var pt := Vector3(x, y, zz)
		if i > 0:
			var seg := MeshInstance3D.new()
			var bm := BoxMesh.new()
			bm.size = Vector3(prev.distance_to(pt) + 0.004, 0.009 - 0.004 * absf(u), 0.006)
			seg.mesh = bm
			seg.material_override = _glow_mat
			seg.position = (prev + pt) * 0.5
			var d := (pt - prev).normalized()
			seg.basis = Basis(Quaternion(Vector3.RIGHT, d))
			head.add_child(seg)
		prev = pt
	_halo(head, Vector3(0, -0.035, 0.12), 0.11, 0.45)


func _halo(parent: Node3D, pos: Vector3, size: float, strength := 1.0) -> void:
	var h := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	h.mesh = q
	h.material_override = _halo_mat
	h.position = pos
	h.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	h.transparency = 1.0 - strength
	h.set_meta("size", size)
	parent.add_child(h)
	_halos.append(h)


## Materials to pre-compile during loading (see Game._warm_shaders).
func warm_materials() -> Array[Material]:
	var out: Array[Material] = EntityBody.warm_materials()
	out.append_array([_glow_mat, _halo_mat])
	return out


func _process(delta: float) -> void:
	if _audio.stream == null:
		_audio.stream = Sfx.pick("breath", 2)
	var on: bool = allowed and gen != null and player != null and Settings.get_value("gameplay/entities")
	if not on:
		_hide()
		return
	if not _present:
		if _biome(player.global_position) == WorldGen.DARK:
			_timer -= delta
		if _timer <= 0.0:
			if (crawler and crawler.present) or not _try_spawn():
				_timer = 2.0
		return
	# Barely alive: a slow sway, the head turning a little.
	_sway += delta
	_body.rotation.z = sin(_sway * 0.4) * 0.025
	_body.head_yaw = sin(_sway * 0.23 + 1.0) * 0.25
	_body.update(delta)
	place_face()
	var d := global_position.distance_to(player.global_position)
	# The glow grows with distance so the eyes and smile still read as points
	# of light far down a hall (and at PS1 resolution).
	var k := clampf(d / 6.0, 1.0, 4.0)
	for h in _halos:
		(h.mesh as QuadMesh).size = Vector2.ONE * float(h.get_meta("size")) * k
	var seen := _in_view()
	if seen:
		_was_seen = true
		_unseen_t = 0.0
	else:
		_unseen_t += delta
	# (The figure shader draws the flashlight on it.)
	if _lit_by_flashlight():
		_lit_t += delta
	else:
		_lit_t = 0.0
	if d < 8.0 or _lit_t > _lit_limit or _biome(player.global_position) != WorldGen.DARK \
			or (_was_seen and _unseen_t > 0.6) or d > SEEN_DIST + 10.0:
		_vanish(_was_seen)


func _try_spawn() -> bool:
	# Nearer first; the narrow halls often hide everything that close, and
	# the glowing face still reads from further away.
	return _try_spawn_within(20.0) or _try_spawn_within(26.0)


func _try_spawn_within(dmax: float) -> bool:
	var p := player.global_position
	var eye := p + Vector3.UP * 1.55
	var fwd := -player.camera.global_basis.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var c := gen.cell_of(p)
	var space := get_world_3d().direct_space_state
	var best := []
	var r := ceili(dmax / WorldGen.CELL)
	for gz in range(c.y - r, c.y + r + 1):
		for gx in range(c.x - r, c.x + r + 1):
			var b := gen.biome_at(gx, gz)
			if b != WorldGen.DARK or gen.is_solid(gx, gz, b):
				continue
			var pos := Vector3((gx + 0.5) * WorldGen.CELL, 0.0, (gz + 0.5) * WorldGen.CELL)
			var to := pos - p
			to.y = 0.0
			var dist := to.length()
			if dist < 10.0 or dist > dmax:
				continue
			# Out of view now.
			if fwd.dot(to / dist) > cos(deg_to_rad(70.0)):
				continue
			# Prefers a pool of light (its shape shows best there), but the
			# Unlit Halls have few working lamps, so dark spots are fine too.
			var light := gen.light_level_near(pos + Vector3.UP * 1.5)
			var ok := true
			for hgt in [0.8, 1.6, 2.3]:
				var q := PhysicsRayQueryParameters3D.create(eye, pos + Vector3.UP * hgt)
				q.exclude = [player.get_rid()]
				if not space.intersect_ray(q).is_empty():
					ok = false
					break
			if ok:
				best.append([light, pos])
	if best.is_empty():
		return false
	best.sort_custom(func(a: Array, bb: Array) -> bool: return a[0] > bb[0])
	var pick: Vector3 = best[_rng.randi() % mini(3, best.size())][1]
	global_position = pick
	_light_body(pick)
	_lit_limit = _rng.randf_range(0.8, 1.3)
	look_at(Vector3(player.global_position.x, 0.0, player.global_position.z), Vector3.UP, true)
	_present = true
	_was_seen = false
	_unseen_t = 0.0
	_lit_t = 0.0
	visible = true
	if ambience:
		ambience.hum_duck_figure = 0.5
	return true


func _vanish(with_sound: bool) -> void:
	if with_sound:
		_audio.stream = Sfx.pick("breath", 2)
		_audio.global_position = global_position + Vector3.UP * 2.0
		_audio.pitch_scale = _rng.randf_range(0.8, 1.0)
		_audio.play()
	_hide()
	_timer = _rng.randf_range(50.0, 110.0)


func _hide() -> void:
	if _present and ambience:
		ambience.hum_duck_figure = 1.0
	_present = false
	visible = false


func _in_view() -> bool:
	var cam := player.camera
	var target := global_position + Vector3.UP * 1.6
	var to := target - cam.global_position
	if to.length() > SEEN_DIST or (-cam.global_basis.z).dot(to.normalized()) < cos(deg_to_rad(36.0)):
		return false
	var q := PhysicsRayQueryParameters3D.create(cam.global_position, target)
	q.exclude = [player.get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()


func _lit_by_flashlight() -> bool:
	if not player.flashlight_on:
		return false
	var rig := player.flash_rig
	var target := global_position + Vector3.UP * 1.4
	var to := target - rig.global_position
	var dist := to.length()
	if dist > player.flashlight.spot_range * 0.9:
		return false
	return (-rig.global_basis.z).dot(to / dist) > cos(deg_to_rad(player.flashlight.spot_angle * 0.8))


func _biome(p: Vector3) -> int:
	var c := gen.cell_of(p)
	return gen.biome_at(c.x, c.y)


## The light where it stands, on the body (as the Walker's): the probe
## grid's ambient cube under L.U.C.I.D., else the light level there. It
## keeps to the dark, so a faint shape, like your eyes adjusting.
func _light_body(at: Vector3) -> void:
	if ChunkBuilder.lucid and ChunkManager.current != null:
		var cube := ChunkManager.current.light_cube(at + Vector3.UP * 1.1)
		if cube.size() == 6:
			_body.set_env_cube(cube, 0.8)
			return
	var lv := clampf(gen.light_level_near(at + Vector3.UP * 1.5), 0.0, 1.5)
	var c := Color(0.05, 0.047, 0.043) + Color(0.25, 0.23, 0.2) * lv
	if ChunkBuilder.lucid:
		c = gen.lucid_light_near(at + Vector3.UP * 1.2, Vector3.UP) * 0.8
	_body.set_env_light(c)


## For tests: stand at a position, facing a point.
func debug_place(pos: Vector3, face: Vector3) -> void:
	global_position = pos
	_light_body(pos)
	look_at(Vector3(face.x, pos.y, face.z), Vector3.UP, true)
	_present = true
	visible = true
	_body.update(0.0)
	place_face()
