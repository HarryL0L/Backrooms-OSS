extends Node
# The Flooded Basement, played: arriving from the stairwell's bottom, the
# wade, the hazard's warning and catch, the way out.
#  1. Down STAIR 2's last storey with the real controls until the water takes
#     you: you arrive where you were on the flight (the same x and z, facing
#     the same way, the same look), 0.85 m deep on its steps, standing on
#     them (no drop for 3 s), the basement's own level.
#  2. Wading: in a corridor (1.05 m of water) walking comes out at the
#     researched wading speed (FloodedLevel.WADE, 0.42 m/s), hurrying at no
#     more than WADE_HURRY (0.62 m/s).
#  3. The warning: standing in the middle of B2 (the longest run) when its
#     breaker closes, you react (REACT s) and wade out with the real controls
#     and are out of the live water before it goes live (and not caught).
#  4. The catch: wading into M1 while it is live: player_caught (no
#     jumpscare: a fade), and you are back in the Backrooms.
#  5. The way out: the direct route (A1, M1, M2, C2, the pump room) waded
#     with the real controls (the hazard off), the ladder's "Climb the
#     ladder" used like a player: the climb, back in the Backrooms on your
#     feet (never more than 0.6 m below where you were put).
#   ... res://_test/levels/flooded_test.tscn
# Prints PASS / FAIL lines and "flooded_test: N failed".

const L := preload("res://scripts/world/levels/flooded_level.gd")
const SL := preload("res://scripts/world/levels/stairwell_level.gd")
const LAYOUT := preload("res://scripts/world/levels/flooded_layout.gd")

var game
var fails := 0
var out := OS.get_user_data_dir() + "/levels/flooded"


func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok:
		fails += 1


func _until(cond: Callable, limit: float) -> bool:
	var t := 0.0
	while not cond.call():
		await get_tree().process_frame
		t += get_process_delta_time()
		if t > limit:
			return false
	return true


func _settled(id: String) -> bool:
	return game._in_side and not game._transition and game.side_id == id


func _back() -> bool:
	return not game._in_side and game.state == game.State.PLAYING and not game._transition \
			and game.player.is_physics_processing()


func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save.cfg"))
	DirAccess.make_dir_recursive_absolute(out)
	game = load("res://scenes/main.tscn").instantiate()
	add_child(game)
	_run()


## A Blender point of the basement in the world.
func _w(x: float, y: float, z: float) -> Vector3:
	return Vector3(x, SideLevel.LEVEL_Y + z, -y)


func _bp(p: Vector3) -> Vector2:
	return Vector2(p.x, -p.z)


func _run() -> void:
	await _until(func() -> bool: return game.state == game.State.MENU, 120.0)
	Settings.set_value("graphics/auto_quality", false)
	(game.main_menu.find_child("SeedEdit", true, false) as LineEdit).text = "1234"
	game.new_game()
	await _until(func() -> bool: return game.state == game.State.PLAYING and not game._transition, 120.0)
	game.hud.set_fade(0.0)
	var p: Player = game.player

	# 1. The stairwell's bottom, into the water.
	game.debug_enter_side("stairwell")
	if not await _until(func() -> bool: return _settled("stairwell"), 90.0):
		check(false, "into the stairwell")
		_finish()
		return
	var sw = game.side
	sw._events = false
	sw.goto_storey(SL.BOTTOM - 1)
	await _wait(0.6)
	p.controls_enabled = true
	var last := {}
	var at_fade := {}
	Input.action_press("move_forward")
	var t := 0.0
	while t < 120.0:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		if not game._in_side or game.side != sw:
			break
		if game._transition:
			if at_fade.is_empty():
				at_fade = {"p": p.global_position, "yaw": p.yaw, "pitch": p.pitch, "depth": p.water_depth()}
				Input.action_release("move_forward")
			continue
		last = {"p": p.global_position, "yaw": p.yaw, "pitch": p.pitch, "depth": p.water_depth()}
		var to: Vector3 = sw.walk_target(1) - p.global_position
		p.yaw = lerp_angle(p.yaw, atan2(-to.x, -to.z), 0.25)
		p.pitch = lerp_angle(p.pitch, -0.35, 0.05)
		p._apply_rotation()
	Input.action_release("move_forward")
	if not await _until(func() -> bool: return _settled("flooded"), 90.0):
		check(false, "the stairwell's bottom goes on into the flooded basement (%s)" % game.side_id)
		_finish()
		return
	var lv = game.side
	check(lv.get_script() == L, "the flooded basement's own level (not the placeholder)")
	var from: Dictionary = at_fade if not at_fade.is_empty() else last
	var arr := p.global_position
	var low := arr.y
	var floor_frames := 0
	t = 0.0
	while t < 3.0:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		low = minf(low, p.global_position.y)
		floor_frames += 1 if p.is_on_floor() else 0
	var dxz := Vector2(arr.x - from.p.x, arr.z - from.p.z).length()
	print("arrival: the water took you at %s (yaw %.1f, pitch %.1f deg, %.2f m deep); arrived at %s (yaw %.1f, pitch %.1f deg, %.2f m deep)" % [
			from.p, rad_to_deg(from.yaw), rad_to_deg(from.pitch), from.depth, arr, rad_to_deg(p.yaw), rad_to_deg(p.pitch),
			p.water_depth()])
	check(dxz < 0.1, "continuous: arrived %.3f m (in plan) from where the stairwell's water took you" % dxz)
	check(absf(angle_difference(p.yaw, from.yaw)) < deg_to_rad(3.0) and absf(p.pitch - from.pitch) < deg_to_rad(3.0),
			"continuous: facing the same way (yaw off by %.1f deg) with the same look (pitch off by %.1f deg)" % [
			rad_to_deg(absf(angle_difference(p.yaw, from.yaw))), rad_to_deg(absf(p.pitch - from.pitch))])
	check(absf(p.water_depth() - 0.85) < 0.08 and absf(from.depth - p.water_depth()) < 0.12,
			"continuous: %.2f m deep on arrival (the stairwell let you go at %.2f m; its exit depth %.2f)" % [
			p.water_depth(), from.depth, SL.EXIT_DEPTH])
	check(low > arr.y - 0.1 and p.is_on_floor() and floor_frames > 150,
			"standing on the flight's steps: lowest %.3f m below the arrival over 3 s, on the floor %s (%d frames)" % [
			arr.y - low, p.is_on_floor(), floor_frames])
	await _shot("arrival")

	# 2. Wading speed (A1, 1.05 m of water).
	lv.hazards_on = false
	lv._events = false
	for c in lv.circs:
		lv.force_state(c.id, L.SAFE)
	var sp: Vector2 = await _speed(p, _w(-4.0, -1.11, L.FLOOR + 0.05), -PI * 0.5, false)
	check(absf(sp.x - L.WADE) < 0.04, "wading at a walk in %.2f m of water: %.3f m/s (researched %.2f m/s)" % [
			sp.y, sp.x, L.WADE])
	var sp2: Vector2 = await _speed(p, _w(-4.0, -1.11, L.FLOOR + 0.05), -PI * 0.5, true)
	check(sp2.x <= L.WADE_HURRY + 0.02 and sp2.x > L.WADE + 0.05, "wading in a hurry (sprint held): %.3f m/s (at most %.2f m/s)" % [
			sp2.x, L.WADE_HURRY])

	# 3. The warning: B2's breaker closes with you in the middle of it.
	lv.sim_reset(7)
	lv.hazards_on = true
	lv._events = true
	var b2: Rect2 = lv.catch_rects(0)[1]
	var mid := b2.get_center()
	p.teleport(_w(mid.x, mid.y, L.FLOOR + 0.05), -PI * 0.5)
	await _wait(1.0)
	lv.force_state(0, L.WARNING)
	var caught := [false]
	var on_caught := func(_l: Array, _h: Dictionary) -> void: caught[0] = true
	lv.player_caught.connect(on_caught)
	await _wait(L.REACT)
	# out the near end (west, to BM: never energised)
	p.yaw = PI * 0.5
	p._apply_rotation()
	Input.action_press("move_forward")
	var out_t := -1.0
	t = 0.0
	while lv.circuit_state(0) == L.WARNING and t < L.WARN + 1.0:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		if out_t < 0.0 and not _in_catch(lv, 0, _bp(p.global_position)):
			out_t = t + L.REACT
	Input.action_release("move_forward")
	var inside := _in_catch(lv, 0, _bp(p.global_position))
	await _wait(1.0)
	check(not inside and not caught[0] and out_t > 0.0 and lv.circuit_state(0) == L.LIVE,
			"warned in the middle of B2 (%.2f m from its live end): reacted in %.1f s, waded out in %.1f s of the %.0f s warning; it went live behind you, not caught" % [
			mid.x - b2.position.x, L.REACT, out_t, L.WARN])
	lv.force_state(0, L.SAFE)

	# 4. The catch: into M1 while it is live.
	var how := [{}]
	lv.player_caught.disconnect(on_caught)
	lv.player_caught.connect(func(_l: Array, h: Dictionary) -> void:
		caught[0] = true
		how[0] = h)
	caught[0] = false
	p.teleport(_w(6.0, -1.11, L.FLOOR + 0.05), PI)
	await _wait(0.8)
	lv.force_state(0, L.LIVE)
	Input.action_press("move_forward")
	await _until(func() -> bool: return caught[0], 15.0)
	Input.action_release("move_forward")
	check(caught[0] and not (how[0] as Dictionary).has("scare"),
			"wading into M1 while it's live: caught (player_caught, %s)" % ["no jumpscare" if not (how[0] as Dictionary).has("scare") else "a jumpscare"])
	check(await _until(_back, 60.0), "caught: back in the Backrooms")

	# 5. The way out, waded.
	game.debug_enter_side("flooded")
	if not await _until(func() -> bool: return _settled("flooded"), 90.0):
		check(false, "back into the flooded basement")
		_finish()
		return
	lv = game.side
	lv.hazards_on = false
	lv._events = false
	p = game.player
	p.controls_enabled = true
	var route := [Vector2(L.DOOR_X, 0.35), Vector2(L.DOOR_X, -1.0), Vector2(6.0, -1.11), Vector2(6.0, -19.0),
			Vector2(16.0, -19.0), Vector2(16.0, -21.0), Vector2(13.5, -22.6), Vector2(13.0, -24.9)]
	var st := p.global_position
	var w: Dictionary = await _walk_route(p, route, 240.0)
	print("the direct route: %.1f m waded in %.1f s (%.2f m/s), stuck %s, left the water %s" % [w.d, w.t, w.d / maxf(w.t, 0.01),
			w.stuck, w.dry])
	check(w.ok, "waded the direct route from the arrival (%s) to the ladder in %.0f s (%.0f m)" % [st, w.t, w.d])
	# Use the ladder like a player.
	var ex: LevelEntrance = lv._exit
	var tg: Array = ex.use_targets(p)
	if not tg.is_empty():
		var d: Vector3 = (tg[0][1] as Vector3) - p.camera.global_position
		p.yaw = atan2(-d.x, -d.z)
		p.pitch = atan2(d.y, Vector2(d.x, d.z).length())
		p._apply_rotation()
	await _wait(0.4)
	game._update_use()
	var tgt: Array = game._use_target
	check(not tgt.is_empty() and tgt[0] == ex, "the ladder offers: %s" % [tgt[2] if not tgt.is_empty() else "nothing"])
	if not tgt.is_empty():
		var y0 := p.global_position.y
		var hi := -INF
		var shot := false
		game._use()
		t = 0.0
		while game._in_side and t < 30.0:
			await get_tree().physics_frame
			t += get_physics_process_delta_time()
			if game._in_side and game.side == lv:
				hi = maxf(hi, p.camera.global_position.y - y0)
			if not shot and t > 2.5:
				shot = true
				await _shot("climb")
		check(not game._in_side and hi > 3.0, "climbed the ladder up through the hatch (eyes %.2f m over the basement floor) and out" % hi)
		await _until(func() -> bool: return game.state == game.State.PLAYING and not game._transition and p.is_physics_processing(), 120.0)
		var put := p.global_position
		var lo := INF
		t = 0.0
		while t < 5.0:
			await get_tree().physics_frame
			t += get_physics_process_delta_time()
			lo = minf(lo, p.global_position.y)
		check(not game._in_side and lo > put.y - 0.6 and p.is_on_floor(), "back in the Backrooms on your feet at %s (lowest %.2f)" % [put, put.y - lo])
	_finish()


func _in_catch(lv, i: int, bp: Vector2) -> bool:
	for r in lv.catch_rects(i):
		if (r as Rect2).has_point(bp):
			return true
	return false


## Steady speed (m/s, over the last 2 s of 5) walking (or sprinting) from
## `at` facing `yaw`, and the water's depth.
func _speed(p: Player, at: Vector3, yaw: float, hurry: bool) -> Vector2:
	p.teleport(at, yaw)
	p.controls_enabled = true
	await _wait(0.8)
	Input.action_press("move_forward")
	if hurry:
		Input.action_press("sprint")
	var t := 0.0
	var a := Vector3.INF
	var ta := 0.0
	while t < 5.0:
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
		if t >= 3.0 and not a.is_finite():
			a = p.global_position
			ta = t
	var b := p.global_position
	Input.action_release("move_forward")
	Input.action_release("sprint")
	var depth := p.water_depth()
	await _wait(0.6)
	return Vector2(Vector2(b.x - a.x, b.z - a.z).length() / maxf(t - ta, 0.01), depth)


## Walks the route's points (Blender x, y) with the real controls.
func _walk_route(p: Player, pts: Array, limit: float) -> Dictionary:
	var r := {"ok": false, "t": 0.0, "d": 0.0, "stuck": false, "dry": false}
	var i := 0
	var t := 0.0
	var last := p.global_position
	var still := 0.0
	Input.action_press("move_forward")
	while t < limit and i < pts.size():
		await get_tree().physics_frame
		var dt := get_physics_process_delta_time()
		t += dt
		var pp := p.global_position
		var step := Vector2(pp.x - last.x, pp.z - last.z).length()
		r.d += step
		last = pp
		still = still + dt if step < 0.1 * dt else 0.0
		if still > 4.0:
			r.stuck = true
			print("stuck at %s going for %s" % [_bp(pp), pts[i]])
			break
		var tp: Vector2 = pts[i]
		var to := Vector2(tp.x - pp.x, -tp.y - pp.z)
		if to.length() < 0.3:
			i += 1
			continue
		p.yaw = lerp_angle(p.yaw, atan2(-to.x, -to.y), 0.2)
		p.pitch = lerp_angle(p.pitch, -0.2, 0.05)
		p._apply_rotation()
	Input.action_release("move_forward")
	await _wait(0.4)
	r.t = t
	r.ok = i >= pts.size()
	return r


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + "/test_%s.png" % name)


func _finish() -> void:
	Input.action_release("move_forward")
	print("flooded_test: %d failed" % fails)
	game.queue_free()
	for k in 4:
		await get_tree().process_frame
	get_tree().quit(1 if fails > 0 else 0)
