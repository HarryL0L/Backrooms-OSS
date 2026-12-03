extends Node
# The Flooded Basement's hazard is fair. Runs the level's own scheduler (its
# sim_step: the breakers closing and tripping, the catch) for several
# minutes with several seeds and a walker who wanders the basement at the
# researched wading speed (FloodedLevel.WADE, 0.42 m/s), lingers in the
# energisable runs on purpose, never steps into a run that is warning or
# live, and wades out of one REACT s after its warning starts. On a grid of
# GRID m cells where a 0.3 m radius person fits (the level's real collision,
# probed) it checks:
#  1. fair warning: at every warning, from every cell of the run a person
#     who reacts after REACT s and wades out at WADE is out of the live
#     water (the level's catch rects) before it goes live (margin >= 0);
#  2. the walker is never caught;
#  3. no pocket: the exit (the ladder) is joined to the arrival and to every
#     cell outside the energised runs at every moment (a flood fill every
#     SNAP s): the way out is never shut, not even for a moment;
#  4. bounded time: from the arrival and from random cells at random
#     moments, the ladder is reached within EXIT_MAX s at WADE, waiting
#     where a run is warning or live (an earliest-arrival search through the
#     recorded breaker states);
#  5. the rules hold: never more than two circuits in at once, C2 and E2
#     (the pump room's two ways in) never together, every live spell came
#     after a full warning.
#   ... res://_test/levels/flooded_maze_test.tscn [-- seeds=5 minutes=5]
# Prints PASS / FAIL lines and "flooded_maze_test: N failed".

const L := preload("res://scripts/world/levels/flooded_level.gd")
const LAYOUT := preload("res://scripts/world/levels/flooded_layout.gd")

var game
var fails := 0
const GRID := 0.25
const DT := 0.1
const SNAP := 0.5
const EXIT_MAX := 300.0
const STARTS := 25

var lv
var gw := 0
var gh := 0
var x0 := 0.0
var y0 := 0.0
var free := PackedByteArray()
var zone := PackedInt32Array()          # circuit whose live water the cell is in, or -1
var cells := PackedInt32Array()          # the free cells
var nbr: Array = []                      # cell -> [[cell, metres], ...]
var out_dist := PackedFloat32Array()     # zone cells: metres to the nearest cell outside the live water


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


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save.cfg"))
	game = load("res://scenes/main.tscn").instantiate()
	add_child(game)
	_run()


func _run() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			args[kv[0]] = kv[1]
	var seeds := int(args.get("seeds", "5"))
	var minutes := float(args.get("minutes", "5"))
	await _until(func() -> bool: return game.state == game.State.MENU, 120.0)
	Settings.set_value("graphics/auto_quality", false)
	(game.main_menu.find_child("SeedEdit", true, false) as LineEdit).text = "1234"
	game.new_game()
	await _until(func() -> bool: return game.state == game.State.PLAYING and not game._transition, 120.0)
	game.hud.set_fade(0.0)
	game.debug_enter_side("flooded")
	if not await _until(func() -> bool: return game._in_side and not game._transition and game.side_id == "flooded", 90.0):
		check(false, "into the flooded basement")
		_quit()
		return
	lv = game.side
	lv.sim = true
	game.player.controls_enabled = false
	# the player out of the way of the probes (up the stair, out of the water)
	game.player.teleport(Vector3(L.SW - L.FW * 0.5, SideLevel.LEVEL_Y + L.H * 0.5 + 0.1, -(L.LM + L.RUN + 0.5)), 0.0)
	await get_tree().physics_frame
	await get_tree().physics_frame
	_grid()
	RenderingServer.render_loop_enabled = false
	var exit_c := _nearest(Vector2(LAYOUT.DATA.ladder.x, LAYOUT.DATA.ladder.y + 0.6))
	var arr_c := _nearest(Vector2(L.DOOR_X + 0.4, 1.0))
	print("grid: %d x %d cells of %.2f m, %d free (%.0f m2), %d in the live water; exit cell %d, arrival cell %d" % [
			gw, gh, GRID, cells.size(), cells.size() * GRID * GRID, _count_zone(), exit_c, arr_c])
	_islands(exit_c)
	# 1 (static part): the longest way out of each circuit's live water
	var need_max := {}
	for i in cells:
		var z := zone[i]
		if z >= 0:
			need_max[z] = maxf(float(need_max.get(z, 0.0)), L.REACT + out_dist[i] / L.WADE)
	var worst := {"margin": INF, "caught": 0, "events": 0, "cut": 0.0, "exit": 0.0, "arrival": 0.0, "rules": true,
			"lives": 0}
	for s in seeds:
		var r: Dictionary = _seed(1000 + s * 7919, minutes, exit_c, arr_c, need_max)
		print("seed %d: %d warnings (min fair-warning margin %.2f s), %d live spells, walker caught %d, longest cut-off %.1f s, ladder reached in max %.0f s (median %.0f s, from the arrival %.0f s) from %d starts; rules %s; walker spent %.0f s in the runs" % [
				s, r.events, r.margin, r.lives, r.caught, r.cut, r.exit, r.median, r.arrival, r.starts,
				"held" if r.rules else "BROKEN", r.in_runs])
		worst.margin = minf(worst.margin, r.margin)
		worst.caught += r.caught
		worst.events += r.events
		worst.lives += r.lives
		worst.cut = maxf(worst.cut, r.cut)
		worst.exit = maxf(worst.exit, r.exit)
		worst.arrival = maxf(worst.arrival, r.arrival)
		worst.rules = worst.rules and r.rules
		await get_tree().process_frame
	RenderingServer.render_loop_enabled = true
	for z in need_max:
		print("circuit %d: the longest way out of its live water takes %.2f s (%.1f s reaction + wading at %.2f m/s); warning %.1f s" % [
				z, need_max[z], L.REACT, L.WADE, L.WARN])
	check(worst.margin >= 0.0 and worst.events > 0, "fair warning: out of the live water at %.2f m/s after %.1f s of reaction before every run went live (%d warnings, min margin %.2f s)" % [
			L.WADE, L.REACT, worst.events, worst.margin])
	check(worst.caught == 0 and worst.lives > 0, "the walker (reacts in %.1f s, wades out) was never caught (%d caught, %d live spells)" % [
			L.REACT, worst.caught, worst.lives])
	check(worst.cut <= 0.0, "no pocket: the ladder joined to the arrival and every cell outside the live water at every moment (longest cut-off %.1f s, %d seeds x %.0f min)" % [
			worst.cut, seeds, minutes])
	check(worst.exit <= EXIT_MAX, "bounded: the ladder reached within %.0f s at a wade from every sampled spot and moment (worst %.0f s, from the arrival %.0f s)" % [
			EXIT_MAX, worst.exit, worst.arrival])
	check(worst.rules, "the rules held: at most %d circuits in at once, C2 and E2 never together, every live spell after a full %.0f s warning" % [
			L.MAX_LIVE, L.WARN])
	print("flooded_maze_test: %d failed" % fails)
	_quit()


func _quit() -> void:
	game.queue_free()
	for k in 4:
		await get_tree().process_frame
	get_tree().quit(1 if fails > 0 else 0)


# ------------------------------------------------------------------ grid ---

func _cell_pos(i: int) -> Vector2:
	return Vector2(x0 + (i % gw + 0.5) * GRID, y0 + (i / gw + 0.5) * GRID)


func _index(p: Vector2) -> int:
	var cx := int(floor((p.x - x0) / GRID))
	var cy := int(floor((p.y - y0) / GRID))
	if cx < 0 or cy < 0 or cx >= gw or cy >= gh:
		return -1
	return cy * gw + cx


func _nearest(p: Vector2) -> int:
	var best := -1
	var bd := INF
	for i in cells:
		var d := _cell_pos(i).distance_squared_to(p)
		if d < bd:
			bd = d
			best = i
	return best


## Cells a person fits in but can't get to from the ladder even with every
## circuit out (nooks behind a pipe or the debris: nobody can be in them)
## are dropped; every space must still be joined to the ladder.
func _islands(exit_c: int) -> void:
	var none: Array = []
	none.resize(lv.circs.size())
	none.fill(false)
	var seen := _flood(exit_c, none)
	var comp := PackedInt32Array()
	comp.resize(gw * gh)
	comp.fill(-1)
	var dropped := 0
	var keep := PackedInt32Array()
	var spaces_ok := {}
	for sp in lv._spaces:
		spaces_ok[sp[0]] = false
	for i in cells:
		if seen[i] == 1:
			keep.append(i)
			for sp in lv._spaces:
				if (sp[1] as Rect2).has_point(_cell_pos(i)):
					spaces_ok[sp[0]] = true
			continue
		if comp[i] >= 0:
			continue
		var q := [i]
		comp[i] = i
		var head := 0
		var lo := _cell_pos(i)
		var hi := lo
		while head < q.size():
			var a: int = q[head]
			head += 1
			lo = lo.min(_cell_pos(a))
			hi = hi.max(_cell_pos(a))
			for e in nbr[a]:
				var j: int = e[0]
				if comp[j] < 0 and seen[j] == 0:
					comp[j] = i
					q.append(j)
		dropped += q.size()
		print("  unreachable nook: %d cells, x %.2f..%.2f, y %.2f..%.2f" % [q.size(), lo.x, hi.x, lo.y, hi.y])
	cells = keep
	var missing: Array = []
	for k in spaces_ok:
		if not spaces_ok[k]:
			missing.append(k)
	check(missing.is_empty(), "every space joined to the ladder with the circuits out (%d unreachable nook cells dropped; spaces cut off: %s)" % [
			dropped, ", ".join(missing) if not missing.is_empty() else "none"])


func _count_zone() -> int:
	var n := 0
	for i in cells:
		if zone[i] >= 0:
			n += 1
	return n


## Where a person fits: inside the water's rects (the stair only on its
## landing), with nothing of the level's collision within 0.3 m at knee and
## chest height.
func _grid() -> void:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for r in lv._walk_rects:
		lo = lo.min((r as Rect2).position)
		hi = hi.max((r as Rect2).end)
	x0 = lo.x
	y0 = lo.y
	gw = int(ceil((hi.x - lo.x) / GRID))
	gh = int(ceil((hi.y - lo.y) / GRID))
	free.resize(gw * gh)
	zone.resize(gw * gh)
	zone.fill(-1)
	var space := lv.get_world_3d().direct_space_state as PhysicsDirectSpaceState3D
	var sph := SphereShape3D.new()
	sph.radius = 0.3
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = sph
	q.collide_with_areas = false
	q.exclude = [game.player.get_rid()]
	for i in gw * gh:
		var p := _cell_pos(i)
		var inside := false
		for r in lv._walk_rects:
			if (r as Rect2).has_point(p):
				inside = true
				break
		if not inside:
			continue
		var floor_z := L.FLOOR
		if p.y > 0.0:
			if p.y > L.LM - 0.35 or p.x < 0.35 or p.x > L.SW - 0.35:
				continue                     # (the stair: only its landing)
			floor_z = 0.0
		var ok := true
		for hgt in [0.75, 1.35]:
			q.transform = Transform3D(Basis(), Vector3(p.x, SideLevel.LEVEL_Y + floor_z + hgt, -p.y))
			if not space.intersect_shape(q, 1).is_empty():
				ok = false
				break
		if ok:
			free[i] = 1
			cells.append(i)
	for c in lv.circs:
		for i in cells:
			for r in c.catch:
				if (r as Rect2).has_point(_cell_pos(i)):
					zone[i] = c.id
	nbr.resize(gw * gh)
	for i in cells:
		var cx := i % gw
		var cy := i / gw
		var e: Array = []
		for d in [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]:
			var nx: int = cx + d[0]
			var ny: int = cy + d[1]
			if nx < 0 or ny < 0 or nx >= gw or ny >= gh:
				continue
			var j := ny * gw + nx
			if free[j] == 0:
				continue
			if d[0] != 0 and d[1] != 0 and (free[cy * gw + nx] == 0 or free[ny * gw + cx] == 0):
				continue
			e.append([j, GRID * (1.4142 if d[0] != 0 and d[1] != 0 else 1.0)])
		nbr[i] = e
	# the way out of the live water, for every cell in it
	out_dist.resize(gw * gh)
	out_dist.fill(INF)
	var open: Array = []
	for i in cells:
		if zone[i] < 0:
			out_dist[i] = 0.0
			open.append(i)
	_dijkstra(open, out_dist, func(_j: int) -> bool: return true)


## Distances (m) from the cells already set in `dist` (in `open`) over cells
## allow(j) allows (a simple label-correcting sweep: the grid is small).
func _dijkstra(open: Array, dist: PackedFloat32Array, allow: Callable) -> void:
	var q := open.duplicate()
	var head := 0
	while head < q.size():
		var i: int = q[head]
		head += 1
		for e in nbr[i]:
			var j: int = e[0]
			var nd: float = dist[i] + float(e[1])
			if nd < dist[j] - 1e-4 and allow.call(j):
				dist[j] = nd
				q.append(j)


## The cells joined to `from` over cells not in an energised run (`blocked`
## circuits).
func _flood(from: int, blocked: Array) -> PackedByteArray:
	var seen := PackedByteArray()
	seen.resize(gw * gh)
	var q := [from]
	seen[from] = 1
	var head := 0
	while head < q.size():
		var i: int = q[head]
		head += 1
		for e in nbr[i]:
			var j: int = e[0]
			if seen[j] == 0 and (zone[j] < 0 or not blocked[zone[j]]):
				seen[j] = 1
				q.append(j)
	return seen


# ------------------------------------------------------------------ seed ---

func _seed(sd: int, minutes: float, exit_c: int, arr_c: int, need_max: Dictionary) -> Dictionary:
	lv.sim_reset(sd)
	var rng := RandomNumberGenerator.new()
	rng.seed = sd + 1
	var r := {"margin": INF, "caught": 0, "events": 0, "cut": 0.0, "exit": 0.0, "median": 0.0, "arrival": 0.0,
			"starts": 0, "rules": true, "lives": 0, "in_runs": 0.0}
	var nc: int = lv.circs.size()
	var pos := _cell_pos(arr_c)
	var path: Array = []
	var target := -1
	var linger := 0.0
	var flee_at := -1.0
	var replan := 0.0
	var timeline: Array = []            # per SNAP: [blocked per circuit]
	var cut_run := 0.0
	var prev_state: Array = []
	prev_state.resize(nc)
	prev_state.fill(L.SAFE)
	var n_steps := int(minutes * 60.0 / DT)
	var per_snap := int(round(SNAP / DT))
	var log_seen := 0
	for k in n_steps:
		var t := k * DT
		lv.sim_step(Vector3(pos.x, SideLevel.LEVEL_Y + L.FLOOR, -pos.y), DT)
		# the rules
		var in_now := 0
		for c in lv.circs:
			if c.state != L.SAFE:
				in_now += 1
			if prev_state[c.id] == L.SAFE and c.state == L.LIVE:
				r.rules = false
			if prev_state[c.id] == L.WARNING and c.state == L.LIVE:
				r.lives += 1
			prev_state[c.id] = c.state
		if in_now > L.MAX_LIVE or (lv.circs[1].state != L.SAFE and lv.circs[2].state != L.SAFE):
			r.rules = false
		# 1. every new warning: the margin
		while log_seen < lv.warn_log.size():
			var e: Dictionary = lv.warn_log[log_seen]
			log_seen += 1
			r.events += 1
			r.margin = minf(r.margin, L.WARN - float(need_max.get(int(e.c), 0.0)))
		# the walker
		var ci := _index(pos)
		var here_z := _zone_at(pos)
		if here_z >= 0:
			r.in_runs += DT
		var blocked: Array = []
		for c in lv.circs:
			blocked.append(c.state != L.SAFE)
		if here_z >= 0 and blocked[here_z]:
			# a warning while you're in it: react, then wade out the short way
			if flee_at < 0.0:
				flee_at = t + L.REACT
				path = []
			if t >= flee_at and path.is_empty():
				# (back to the middle of the cell you're in first: you may be
				# half a step into the run from a cell outside it)
				path = [ci] + _path_out(ci)
		else:
			flee_at = -1.0
			replan -= DT
			if linger > 0.0:
				linger -= DT
			elif path.is_empty() or replan <= 0.0:
				replan = 1.0
				if target < 0 or ci == target:
					if ci == target:
						linger = rng.randf_range(2.0, 18.0) if here_z >= 0 else rng.randf_range(0.0, 4.0)
					# somewhere new: often into a run (to be warned in it), sometimes the ladder
					var roll := rng.randf()
					if roll < 0.45:
						target = _random_zone_cell(rng)
					elif roll < 0.6:
						target = exit_c
					else:
						target = cells[rng.randi() % cells.size()]
				path = _path_to(ci, target, blocked)
		if flee_at >= 0.0 and t < flee_at:
			pass                         # (still reacting)
		elif not path.is_empty():
			var step := L.WADE * DT
			while step > 0.0 and not path.is_empty():
				var nxt := _cell_pos(path[0])
				var dv := nxt - pos
				var dl := dv.length()
				# a fair walker doesn't step into water that's warning or live
				var nz := zone[path[0]]
				if here_z < 0 and nz >= 0 and blocked[nz]:
					path = []
					break
				if dl <= step:
					pos = nxt
					step -= dl
					path.pop_front()
				else:
					pos += dv / dl * step
					step = 0.0
		if lv.sim_caught > r.caught:
			r.caught = lv.sim_caught
			lv._caught_by = -1          # (count on)
		# 3. the snapshot: the ladder joined to the arrival and everything outside the runs
		if k % per_snap == 0:
			timeline.append(blocked.duplicate())
			var seen := _flood(exit_c, blocked)
			var cut := seen[arr_c] == 0
			if not cut:
				for i in cells:
					if zone[i] < 0 and seen[i] == 0:
						cut = true
						break
			cut_run = cut_run + SNAP if cut else 0.0
			r.cut = maxf(r.cut, cut_run)
	# 4. bounded: earliest arrival at the ladder through the recorded states
	var times: Array = []
	var starts := [[arr_c, 0]]
	for s in STARTS:
		var c := cells[rng.randi() % cells.size()]
		while zone[c] >= 0:
			c = cells[rng.randi() % cells.size()]
		starts.append([c, rng.randi() % maxi(timeline.size() / 2, 1)])
	for si in starts.size():
		var tt := _earliest(starts[si][0], starts[si][1], exit_c, timeline)
		times.append(tt)
		if si == 0:
			r.arrival = tt
	r.starts = starts.size()
	times.sort()
	r.exit = times[times.size() - 1]
	r.median = times[times.size() / 2]
	return r


## The circuit whose live water point p (Blender x, y) is in, or -1.
func _zone_at(p: Vector2) -> int:
	for c in lv.circs:
		for r in c.catch:
			if (r as Rect2).has_point(p):
				return c.id
	return -1


func _random_zone_cell(rng: RandomNumberGenerator) -> int:
	for k in 200:
		var c := cells[rng.randi() % cells.size()]
		if zone[c] >= 0:
			return c
	return cells[0]


## The shortest path (cells) from a to b avoiding runs that are in.
func _path_to(a: int, b: int, blocked: Array) -> Array:
	if a < 0 or b < 0:
		return []
	var dist := PackedFloat32Array()
	dist.resize(gw * gh)
	dist.fill(INF)
	dist[b] = 0.0
	_dijkstra([b], dist, func(j: int) -> bool: return zone[j] < 0 or not blocked[zone[j]] or j == a)
	if dist[a] == INF:
		return []
	return _descend(a, dist)


## The shortest way out of the live water from cell a.
func _path_out(a: int) -> Array:
	return _descend(a, out_dist)


func _descend(a: int, dist: PackedFloat32Array) -> Array:
	var out: Array = []
	var i := a
	var guard := 0
	while dist[i] > 1e-4 and guard < 5000:
		guard += 1
		var best := i
		var bd := dist[i]
		for e in nbr[i]:
			var j: int = e[0]
			if dist[j] + float(e[1]) <= bd + 1e-3 and dist[j] < dist[best]:
				best = j
				bd = dist[j] + float(e[1])
		if best == i:
			break
		out.append(best)
		i = best
	return out


## Earliest time (s) from cell a at snapshot k0 to the ladder, wading at
## WADE, never entering a run while it's in (waiting at its edge instead).
func _earliest(a: int, k0: int, goal: int, timeline: Array) -> float:
	var arr := PackedFloat32Array()
	arr.resize(gw * gh)
	arr.fill(INF)
	var t0 := k0 * SNAP
	arr[a] = t0
	var buckets := {}
	var bk := int(t0 / DT)
	buckets[bk] = [a]
	var horizon := (timeline.size() - 1) * SNAP
	while bk * DT <= horizon + EXIT_MAX:
		if buckets.has(bk):
			for i in buckets[bk]:
				var ti := arr[i]
				if int(ti / DT) != bk:
					continue
				if i == goal:
					return ti - t0
				for e in nbr[i]:
					var j: int = e[0]
					var tj := ti + float(e[1]) / L.WADE
					var z := zone[j]
					if z >= 0:
						# wait for the run to be out (safe) before stepping in
						var guard := 0
						while guard < 2000:
							var ks := mini(int(tj / SNAP), timeline.size() - 1)
							if not timeline[ks][z]:
								break
							tj = (ks + 1) * SNAP + 0.01
							guard += 1
					if tj < arr[j] - 1e-3:
						arr[j] = tj
						var b := int(tj / DT)
						if not buckets.has(b):
							buckets[b] = []
						buckets[b].append(j)
			buckets.erase(bk)
		bk += 1
	return INF
