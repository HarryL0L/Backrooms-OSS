extends Node
# Level discovery (docs/DISCOVERY.md):
#  1. persistence: found levels and read pages survive a reload of the file;
#  2. the notebook: unique page numbers, every page's levels exist, every
#     level has a tell and at least one page;
#  3. the first page lies within a short walk of the start (a real route)
#     for several seeds;
#  4. every page's described place (biomes, floors / the Dead Mall / an
#     exit of another level) really holds that level's ways in, and some are
#     actually placed there for several seeds;
#  5. every placed entrance (every spec of every level, Backrooms and mall)
#     gets the wanderer's mark, and its tell;
#  6. in the game: the hook page is loaded near the start, picking it up
#     reads and keeps it, a tap puts it away; entering a level marks it
#     found; the pages lying inside levels are there; the Stacks' STAIR 2
#     (an exit on into the stairwell) is marked;
#  7. the pause menu's Found Levels page opens on a touch and shows the
#     counts, the cards, "???", the clue.
# Prints PASS / FAIL lines and a summary.
#   ... res://_test/discovery_test.tscn

class _Errors:
	extends Logger
	var count := 0
	var lines: Array[String] = []
	var _lock := Mutex.new()

	func _log_error(function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool,
			error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		if error_type != ERROR_TYPE_SCRIPT and error_type != ERROR_TYPE_SHADER:
			return
		_lock.lock()
		count += 1
		lines.append("%s:%d %s %s %s" % [file, line, function, code, rationale])
		_lock.unlock()

	func _log_message(_message: String, _error: bool) -> void:
		pass


const SEEDS := [1234, 1, 42, 777, 98765, 7355608, 2024]

var game
var fails := 0
var passes := 0
var errors := _Errors.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	OS.add_logger(errors)
	Discovery.path = "user://discovery_test.cfg"
	Discovery.reset()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save.cfg"))
	_run()


func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if ok:
		passes += 1
	else:
		fails += 1


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout


func _until(cond: Callable, limit: float) -> bool:
	var t := 0.0
	while not cond.call():
		await get_tree().process_frame
		t += get_process_delta_time()
		if t > limit:
			return false
	return true


func _run() -> void:
	_persistence()
	_notebook()
	_hook()
	_places()
	await _marks()
	await _in_game()
	print("SUMMARY discovery_test: %d passed, %d failed, %d script errors" % [passes, fails, errors.count])
	for l in errors.lines.slice(0, 10):
		print("  error: ", l)
	Discovery.reset()
	Discovery.path = Discovery.PATH
	get_tree().quit(1 if fails > 0 or errors.count > 0 else 0)


# --------------------------------------------------------------------- 1 ---

func _persistence() -> void:
	Discovery.reset()
	check(Discovery.found_count() == 0 and Discovery.read_count() == 0, "fresh: nothing found, nothing read")
	check(Discovery.mark_found("filing", 1765000000), "mark the Stacks found")
	check(not Discovery.mark_found("filing"), "marking it again isn't news")
	check(not Discovery.mark_found("no_such_level"), "an unknown level can't be found")
	check(Discovery.read_page(3, 1765000100) and Discovery.read_page(12, 1765000200), "read pages 3 and 12")
	check(not Discovery.read_page(999), "a page that doesn't exist can't be read")
	# Forget what's in memory and read the file back.
	Discovery._loaded = false
	Discovery._found = {}
	Discovery._read = {}
	Discovery.load_data()
	check(Discovery.is_found("filing") and Discovery.found_time("filing") == 1765000000,
			"found level and its time survive a reload (%d)" % Discovery.found_time("filing"))
	check(not Discovery.is_found("crawlspace"), "levels not found stay not found")
	check(Discovery.is_read(3) and Discovery.is_read(12) and not Discovery.is_read(1),
			"read pages survive a reload: %s" % [Discovery._read.keys()])
	check(Discovery.clues("atrium").size() == 1 and Discovery.clues("flooded").size() == 1,
			"their clues show for the atrium and the basement")
	var cf := ConfigFile.new()
	check(cf.load(Discovery.path) == OK and cf.get_value("found", "filing", 0) == 1765000000,
			"kept in %s" % Discovery.path)
	check(Discovery.date_text(1765000000) != "", "found date reads as %s" % Discovery.date_text(1765000000))
	Discovery.reset()
	check(not FileAccess.file_exists(Discovery.path) and Discovery.found_count() == 0, "reset forgets it")


# --------------------------------------------------------------------- 2 ---

func _notebook() -> void:
	var seen := {}
	var dup := false
	var bad := []
	for p in Discovery.pages():
		if seen.has(p.n):
			dup = true
		seen[p.n] = true
		for id in p.levels:
			if not SideLevels.exists(id):
				bad.append("%d:%s" % [p.n, id])
		if not (p.lies in ["start", "backrooms"] or SideLevels.exists(p.lies)):
			bad.append("%d lies in %s" % [p.n, p.lies])
		if String(p.text).length() < 200:
			bad.append("%d is short" % p.n)
		for id in p.levels:
			if String((p.clue as Dictionary).get(id, "")) == "" or not (p.where as Dictionary).has(id):
				bad.append("%d has no clue/where for %s" % [p.n, id])
	check(not dup and bad.is_empty(), "%d pages, unique numbers, sound fields %s" % [Discovery.pages().size(), bad])
	check(Discovery.pages_lying("start").size() == 1 and int(Discovery.pages_lying("start")[0].n) == 1,
			"exactly one hook page, page 1")
	var no_tell := []
	var no_page := []
	for id in SideLevels.ids():
		if (SideLevels.info(id).tell as Dictionary).is_empty():
			no_tell.append(id)
		if Discovery.pages_about(id).is_empty():
			no_page.append(id)
	check(no_tell.is_empty(), "every level has a tell %s" % [no_tell])
	check(no_page.is_empty(), "every level has a notebook page %s" % [no_page])
	# Page 1 teaches the mark.
	check(String(Discovery.page(1).sketch) == "mark" and String(Discovery.page(1).text).contains("listen here"),
			"the hook introduces the mark")


# --------------------------------------------------------------------- 3 ---

func _hook() -> void:
	for sd in SEEDS:
		var g := WorldGen.new(sd, 0)
		var s := NotebookPages.hook_spot(g)
		if s.is_empty():
			check(false, "seed %d: no spot for the first page" % sd)
			continue
		var d := (s.pos as Vector3).distance_to(g.spawn_position())
		var route := NotebookPages.route_from_spawn(g, 40)
		var steps: int = route.get(s.cell, -1)
		# 11 cells of route = 26 m: well under the two minutes' walk.
		check(steps >= 0 and steps <= NotebookPages.HOOK_STEPS.y and d < 30.0,
				"seed %d: first page %d steps (%.0f m walk) from the start, %.1f m away, %s" % [sd, steps,
				steps * WorldGen.CELL, d, "on a wall" if s.wall else "on the floor"])
	check(NotebookPages.hook_spot(WorldGen.new(1234, -1)).is_empty(), "no hook on other floors")


# --------------------------------------------------------------------- 4 ---

func _places() -> void:
	for p in Discovery.pages():
		for id in p.levels:
			var w: Dictionary = p.where[id]
			var specs: Array = SideLevels.info(id).entrances
			if w.has("in"):
				var ok := false
				for sp in specs:
					if sp["in"] == w["in"] and LevelEntrances.MALL_SLOTS.has(sp.slot):
						ok = true
				check(ok, "page %d: %s's way in really is in the %s" % [p.n, id, w["in"]])
				continue
			if w.has("via"):
				var host := String(w.via)
				var ok2: bool = SideLevels.info(host).next == id or FileAccess.get_file_as_string(
						SideLevels.script_path(host)).contains("\"%s\"," % id)
				check(ok2, "page %d: %s goes on to %s" % [p.n, host, id])
				continue
			var biomes := []
			for b in w.get("biomes", []):
				biomes.append(SideLevels.BIOME_IDS[b])
			var fl: Array = w.get("floors", [-999, 999])
			# The described place is within one of the level's specs...
			var spec := {}
			for sp in specs:
				if sp["in"] != "backrooms":
					continue
				var inside := int(fl[0]) >= int(sp.floors[0]) and int(fl[1]) <= int(sp.floors[1])
				for b in biomes:
					if not (sp.biomes as Array).has(b):
						inside = false
				# ...and says all of it (no biome of the spec left out).
				if inside and (sp.biomes as Array).size() == biomes.size():
					spec = sp
			check(not spec.is_empty(), "page %d: %s in %s, floors %s, is where its entrances go" % [p.n, id,
					w.get("biomes"), fl])
			if spec.is_empty():
				continue
			# ...and they are really placed there.
			var floors := [clampi(0, int(fl[0]), int(fl[1]))]
			if int(fl[1]) - int(fl[0]) > 0 and int(fl[1]) > 0:
				floors.append(clampi(floors[0] + (1 if int(fl[1]) > 0 else -1), int(fl[0]), int(fl[1])))
			var found := 0
			var tried := 0
			var wrong := []
			for sd in SEEDS.slice(0, 4):
				for f in floors:
					tried += 1
					var g := WorldGen.new(sd, f)
					var s := LevelEntrances.find(g, id, g.spawn_position(), 10)
					if s.is_empty():
						continue
					var c: Vector2i = s.cell
					if not biomes.has(g.biome_at(c.x, c.y)):
						wrong.append("%d/%d" % [sd, f])
						continue
					found += 1
			check(found >= tried - 1 and wrong.is_empty(), "page %d: %s's entrances placed in %d of %d worlds there %s" %
					[p.n, id, found, tried, wrong])


# --------------------------------------------------------------------- 5 ---

func _marks() -> void:
	var holder := Node3D.new()
	add_child(holder)
	var missing := []
	var tells := 0
	var total := 0
	for e in LevelEntrances.specs():
		var id: String = e[0]
		var spec: Dictionary = e[1]
		var n := LevelEntrances.make(id, spec, 0.4)
		holder.add_child(n)
		total += 1
		var mark := n.get_node_or_null("Mark") as MeshInstance3D
		if mark == null or mark.mesh == null or mark.material_override == null:
			missing.append(id)
		if n.get_node_or_null("Tell") != null:
			tells += 1
	check(missing.is_empty() and total > 10, "every entrance spec (%d) gets the mark %s" % [total, missing])
	check(tells == total, "and its level's tell (%d of %d)" % [tells, total])
	# An exit back to the Backrooms isn't marked.
	var ex := LevelEntrance.new()
	ex.dest = ""
	holder.add_child(ex)
	check(ex.get_node_or_null("Mark") == null, "an exit back to the Backrooms has no mark")
	await get_tree().process_frame
	holder.queue_free()


# --------------------------------------------------------------------- 6 ---

func _settled() -> bool:
	return game.state == game.State.PLAYING and not game._transition


func _in(id: String) -> bool:
	return _settled() and game._in_side and game.side_id == id


func _level_pages() -> Array:
	var out := []
	if game.side:
		for n in game.side.find_children("*", "NotebookPage", true, false):
			out.append(n)
	return out


func _tap(at: Vector2) -> void:
	var t := InputEventScreenTouch.new()
	t.index = 0
	t.position = at
	t.pressed = true
	Input.parse_input_event(t)
	await get_tree().process_frame
	await get_tree().process_frame
	var r := InputEventScreenTouch.new()
	r.index = 0
	r.position = at
	r.pressed = false
	Input.parse_input_event(r)
	await get_tree().process_frame
	await get_tree().process_frame


func _in_game() -> void:
	Discovery.reset()
	game = load("res://scenes/main.tscn").instantiate()
	add_child(game)
	await _until(func() -> bool: return game.state == game.State.MENU, 120.0)
	Settings.set_value("graphics/auto_quality", false)
	Settings.set_value("gameplay/entities", false)
	(game.main_menu.find_child("SeedEdit", true, false) as LineEdit).text = "1234"
	game.new_game()
	await _until(func() -> bool: return _settled(), 120.0)
	game.hud.set_fade(0.0)
	var p: Player = game.player

	# The hook page.
	await _until(func() -> bool: return not game.pages.loaded().is_empty(), 5.0)
	var loaded: Array = game.pages.loaded()
	var hook: NotebookPage = loaded[0] if not loaded.is_empty() else null
	check(hook != null and hook.n == 1, "the first page is lying in the world (%s)" % [hook.n if hook else "none"])
	if hook:
		var d := hook.global_position.distance_to(game.gen.spawn_position())
		check(d < 30.0, "%.1f m from the start" % d)
		# Stand in front of it, look at it, Use.
		var face: Vector3 = hook.global_basis.z
		var stand := hook.global_position + Vector3(face.x, 0, face.z).normalized() * 1.0 if absf(face.y) < 0.5 \
				else hook.global_position + Vector3(0, 0, 1.0)
		stand.y = 0.05
		p.teleport(stand, 0.0)
		await get_tree().physics_frame
		var f := hook.global_position - p.camera.global_position
		p.teleport(stand, atan2(-f.x, -f.z), atan2(f.y, Vector2(f.x, f.z).length()))
		await _wait(0.5)
		game._update_use()
		check(not game._use_target.is_empty() and game._use_target[0] == hook,
				"looking at it offers: %s" % [game._use_target[2] if not game._use_target.is_empty() else "nothing"])
		game._use()
		await _wait(0.2)
		check(game.state == game.State.READING and game.page_view.visible and Discovery.is_read(1),
				"picking it up reads it and keeps it")
		check(game.page_view._body.text.begins_with("Day three"), "the page view shows page 1's text")
		await _wait(0.5)
		await _tap(game.page_view.size * 0.5)
		check(game.state == game.State.PLAYING and not game.page_view.visible, "a tap puts it away")
		await _wait(0.6)
		check(game.pages.loaded().filter(func(x: NotebookPage) -> bool: return x.n == 1).is_empty(),
				"and it's gone from the floor")

	# Entering a level marks it found; the pages lying in levels are there.
	check(not Discovery.is_found("crawlspace"), "the crawlspace isn't found yet")
	for id in ["crawlspace", "filing", "stairwell", "flooded", "night_city"]:
		game.debug_enter_side(id)
		var ok: bool = await _until(func() -> bool: return _in(id), 120.0)
		# (long enough for a level's own start-up work, the Blue Hour's
		# reflection capture, to finish before we leave)
		await _wait(3.0)
		check(ok and Discovery.is_found(id) and Discovery.found_time(id) > 0, "into %s: marked found" % id)
		var want := []
		for pg in Discovery.pages_lying(id):
			want.append(int(pg.n))
		var have := []
		for n in _level_pages():
			have.append(n.n)
			if (n as NotebookPage).global_position.distance_to(game.side.arrival().origin) > 4.0:
				check(false, "page %d in %s is far from the arrival" % [n.n, id])
		check(have == want, "%s holds pages %s (%s)" % [id, want, have])
		if id == "filing":
			var st: LevelEntrance = null
			for n in game.side.find_children("*", "LevelEntrance", true, false):
				if (n as LevelEntrance).dest == "stairwell":
					st = n
			check(st != null and st.get_node_or_null("Mark") != null and st.get_node_or_null("Tell") != null,
					"the Stacks' STAIR 2 is marked, with the stairwell's tell")
	check(Discovery.found_count() == 5, "5 of %d found" % SideLevels.ids().size())

	# The Found Levels page, on touch.
	game._leave_side()
	game._return_somewhere_else()
	await _until(func() -> bool: return _settled() and not game._in_side, 120.0)
	game.hud.set_fade(0.0)
	game._using_touch = true
	game.pause()
	await _wait(0.4)
	var btn := game.pause_menu.find_child("FoundLevels", true, false) as Button
	check(btn != null and btn.text.contains("5 of 11"), "the pause menu has: %s" % [btn.text if btn else "nothing"])
	if btn:
		await _tap(btn.get_global_rect().get_center())
		await _wait(0.3)
	var fm: FoundLevelsMenu = game.found_menu
	check(fm.visible and not game.pause_menu.visible, "a tap on it opens the Found Levels page")
	check(fm._count.text == "5 of 11 found", "it says \"%s\"" % fm._count.text)
	var cards := fm._grid.get_children().filter(func(c: Node) -> bool: return not c.is_queued_for_deletion())
	check(cards.size() == 11, "11 cards (%d)" % cards.size())
	var unfound := 0
	var clue_shown := false
	for c in cards:
		var text := ""
		for l in c.find_children("*", "Label", true, false):
			text += (l as Label).text + "\n"
		if not Discovery.is_found(String(c.get_meta("level"))):
			if text.begins_with("???"):
				unfound += 1
			if String(c.get_meta("level")) == "ward" and text.contains("department store"):
				clue_shown = true
	check(unfound == 6, "the 6 not found show ??? (%d)" % unfound)
	# Page 8 (lying in the crawlspace) wasn't picked up: no clue for Ward 0 yet.
	check(not clue_shown, "no clue for Ward 0 before its page is read")
	Discovery.read_page(8)
	fm.refresh()
	await get_tree().process_frame
	for c in fm._grid.get_children():
		if c.is_queued_for_deletion() or String(c.get_meta("level")) != "ward":
			continue
		var t2 := ""
		for l in c.find_children("*", "Label", true, false):
			t2 += (l as Label).text + "\n"
		clue_shown = t2.contains("department store") and t2.contains("Pages: 1/1")
	check(clue_shown, "after page 8 the Ward 0 card shows its clue and Pages: 1/1")
	await _tap((fm.find_child("Back", true, false) as Button).get_global_rect().get_center())
	await _wait(0.3)
	check(not fm.visible and game.pause_menu.visible, "Back (a tap) returns to the pause menu")
	game.resume()
