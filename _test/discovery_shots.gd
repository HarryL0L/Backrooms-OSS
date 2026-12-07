extends Node
# Dev harness: screenshots of the discovery feature (docs/DISCOVERY.md) in
# the Realistic preset with the body cam (phone values): the Found Levels
# page (some found, some with clues, some ???), a notebook page open, a page
# lying in the world, the chalk mark beside entrances, entrance tells.
# OUT=<dir> (default user://discovery_shots), TAG=<suffix>, VIEWS=<list>.
#   ... --resolution 2400x1080 res://_test/discovery_shots.tscn

const ALL := ["menu", "menu_pages", "page_hook", "page_long", "world_hook", "world_floor", "mark_vent",
		"mark_archive", "tell_office", "tell_stairs", "tell_security", "tell_roof", "tell_metro"]

var game
var out := OS.get_user_data_dir() + "/discovery_shots"
var tag := ""
var views := []
var g: WorldGen


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.get_environment("OUT") != "":
		out = OS.get_environment("OUT")
	tag = OS.get_environment("TAG")
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save.cfg"))
	var want: Array = ALL if OS.get_environment("VIEWS") == "" else Array(OS.get_environment("VIEWS").split(","))
	for v in ALL:
		if want.has(v):
			views.append(v)
	Discovery.path = "user://discovery_shots.cfg"
	Discovery.reset()
	game = load("res://scenes/main.tscn").instantiate()
	add_child(game)
	_run()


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


func _shot(name: String) -> void:
	game.hud._title.modulate.a = 0.0
	game.hud._subtitle.modulate.a = 0.0
	game.hud.set_prompt("")
	await RenderingServer.frame_post_draw
	var path := "%s/%s%s.png" % [out, name, ("_" + tag) if tag != "" else ""]
	get_viewport().get_texture().get_image().save_png(path)
	print("shot ", path)


func _settled() -> bool:
	return game.state == game.State.PLAYING and not game._transition


func _floor(f: int) -> void:
	if game.gen.floor_index == f:
		return
	game._floor = f
	game._use_gen(WorldGen.new(game.gen.seed_value, f), true)
	g = game.gen


## Stand `dist` m in front of the entrance spot `s` (and `side` m along
## it), looking at `look` (local to the entrance).
func _face(s: Dictionary, dist: float, look: Vector3, side := 0.0) -> void:
	var b := Basis(Vector3.UP, float(s.yaw))
	var stand: Vector3 = s.pos + b * Vector3(side, 0, dist)
	stand.y = 0.05
	var p: Player = game.player
	p.teleport(stand, 0.0)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var at: Vector3 = s.pos + b * look
	var f := at - p.camera.global_position
	p.teleport(stand, atan2(-f.x, -f.z), atan2(f.y, Vector2(f.x, f.z).length()))
	await _until(func() -> bool: return game.chunks.is_area_ready(p.global_position, 1), 60.0)
	await _until(func() -> bool: return game.entrances.nearest(p.global_position, String(s.id)) != null, 10.0)
	await _wait(2.5)
	var c := g.cell_of(p.global_position)
	game._biome = g.biome_at(c.x, c.y)


func _entrance(id: String, f: int) -> Dictionary:
	_floor(f)
	var s := LevelEntrances.find(g, id, g.spawn_position(), 16)
	print("%s on floor %d: %s" % [id, f, s.get("pos", "none")])
	return s


func _run() -> void:
	await _until(func() -> bool: return game.state == game.State.MENU, 120.0)
	Settings.set_value("graphics/auto_quality", false)
	Settings.set_value("gameplay/entities", false)
	Settings.set_value("gameplay/jumpscares", false)
	Settings.is_mobile = true
	Settings.apply_preset(Settings.REALISTIC)
	Settings.set_value("graphics/human_eye", true)
	(game.main_menu.find_child("SeedEdit", true, false) as LineEdit).text = "1234"
	game.new_game()
	await _until(_settled, 180.0)
	game.hud.set_fade(0.0)
	Engine.max_fps = 0
	g = game.gen
	var p: Player = game.player
	for v in views:
		match v:
			"menu", "menu_pages":
				_progress()
				game.pause()
				game.open_found_levels()
				await _wait(0.6)
				if v == "menu_pages":
					var sc: ScrollContainer = game.found_menu._scroll
					sc.scroll_vertical = int(sc.get_v_scroll_bar().max_value)
					await _wait(0.3)
				await _shot(v)
				game.found_menu.close()
				game.resume()
			"page_hook", "page_long":
				game.page_view.open(Discovery.page(1 if v == "page_hook" else 12),
						"Kept: 3 of 14 pages" if v == "page_hook" else "", true)
				await _wait(0.8)
				await _shot(v)
				game.page_view.close()
				await _wait(0.2)
			"world_hook":
				_floor(0)
				Discovery._read.erase(1)
				game.pages.clear()
				await _wait(1.0)
				var hs := NotebookPages.hook_spot(g)
				var face: Vector3 = (hs.basis as Basis).z
				var stand: Vector3 = hs.pos + Vector3(face.x, 0, face.z).normalized() * 2.2
				stand.y = 0.05
				p.teleport(stand, 0.0)
				await get_tree().physics_frame
				var f: Vector3 = (hs.pos as Vector3) - p.camera.global_position
				p.teleport(stand, atan2(-f.x, -f.z) + 0.25, atan2(f.y, Vector2(f.x, f.z).length()) * 0.6)
				await _until(func() -> bool: return game.chunks.is_area_ready(p.global_position, 1), 60.0)
				await _wait(2.5)
				await _shot(v)
			"world_floor":
				# A page on the floor somewhere (a region spot, made to show
				# one of the unread pages).
				_floor(0)
				var s := {}
				for r in 40:
					for k in 8:
						var rr := Vector2i(roundi(cos(k * TAU / 8.0) * r * 0.5), roundi(sin(k * TAU / 8.0) * r * 0.5))
						var cand := NotebookPages.spot_in_region(g, rr)
						if not cand.is_empty() and not cand.wall and g.biome_at(cand.cell.x, cand.cell.y) == WorldGen.LOBBY:
							s = cand
							break
					if not s.is_empty():
						break
				print("floor page at ", s.get("pos"))
				if s.is_empty():
					continue
				var stand2: Vector3 = (s.pos as Vector3) + Vector3(-1.4, 0, -0.5)
				stand2.y = 0.05
				p.teleport(stand2, 0.0)
				await _until(func() -> bool: return game.chunks.is_area_ready(p.global_position, 1), 60.0)
				await _wait(2.0)
				# the page the game put there (the nearest one loaded)
				var pg: NotebookPage = null
				for cand2 in game.pages.loaded():
					if pg == null or (cand2 as Node3D).global_position.distance_to(s.pos) < pg.global_position.distance_to(s.pos):
						pg = cand2
				print("loaded pages: ", game.pages.loaded().map(func(x: NotebookPage) -> String: return "%d@%s" % [x.n, x.global_position]))
				if pg == null:
					continue
				var at2 := pg.global_position
				stand2 = at2 + Vector3(-1.3, 0, -0.6)
				stand2.y = 0.05
				p.teleport(stand2, 0.0)
				await get_tree().physics_frame
				var f2: Vector3 = at2 - p.camera.global_position
				p.teleport(stand2, atan2(-f2.x, -f2.z), atan2(f2.y, Vector2(f2.x, f2.z).length()) * 0.8)
				await _wait(2.0)
				await _shot(v)
			"mark_vent":
				var s3 := _entrance("crawlspace", 0)
				if s3.is_empty():
					continue
				await _face(s3, 1.4, Vector3(0.25, 0.4, 0.0), 0.25)
				await _shot(v)
			"mark_archive":
				var s4 := _entrance("filing", 0)
				if s4.is_empty():
					continue
				await _face(s4, 2.2, Vector3(0.35, 1.0, 0.0), 0.5)
				await _shot(v)
			"tell_office":
				var s5 := _entrance("office", 1)
				if s5.is_empty():
					continue
				p.set_flashlight(false)
				await _face(s5, 2.0, Vector3(0.0, 0.5, 0.0), 0.3)
				# catch it lit (it goes out now and then)
				for tl in game.entrances.find_children("Tell", "", true, false):
					tl._flick_on = true
					tl._flick_t = 9.0
					tl._flick = 0.0
				await _wait(0.3)
				await _shot(v)
			"tell_stairs":
				var s6 := _entrance("stairwell", -1)
				if s6.is_empty():
					continue
				await _face(s6, 2.0, Vector3(0.0, 0.6, 0.0), -0.3)
				await _shot(v)
			"tell_security":
				var s7 := _entrance("surveillance", -1)
				if s7.is_empty():
					continue
				await _face(s7, 1.8, Vector3(0.0, 0.5, 0.0), 0.2)
				await _shot(v)
			"tell_roof":
				var s8 := _entrance("night_city", 2)
				if s8.is_empty():
					continue
				await _face(s8, 2.0, Vector3(0.0, 0.6, 0.0), 0.3)
				await _shot(v)
			"tell_metro":
				var s9 := _entrance("metro", -1)
				if s9.is_empty():
					continue
				await _face(s9, 2.4, Vector3(-0.3, 0.9, 0.0), 0.4)
				await _shot(v)
	Discovery.reset()
	Discovery.path = Discovery.PATH
	get_tree().quit()


## Some found, some with clues, some ???.
func _progress() -> void:
	Discovery.reset()
	var t := int(Time.get_unix_time_from_system()) - 86400 * 9
	for id in ["crawlspace", "filing", "stairwell", "office"]:
		Discovery.mark_found(id, t)
		t += 86400 + 3600 * 5
	for n in [1, 2, 5, 6, 7, 8, 11, 12]:
		Discovery.read_page(n, t)
