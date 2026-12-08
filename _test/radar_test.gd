extends Node
# Dev harness: a fake second player (crouching, then jumping) in front of
# you, with the hand-held radar up. Screenshots of each.
var game
var out := OS.get_user_data_dir() + "/radar"
var step := 0
var t := 0.0
var base: Vector3
var shots := 0
# `-- realistic [dir]`: the Realistic preset (in memory, not saved), a fixed
# seed, shots to dir, and first two shots of the other player standing in the
# hall facing you (1.5 m and 3 m away). `-- realistic <dir> dark`: the same
# from a spot in the Unlit Halls (the hand and device in the dark), the last
# shot with the flashlight on.
var realistic := false
var dark := false

func _ready():
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() >= 1 and args[0] == "realistic":
		realistic = true
		if args.size() >= 2:
			out = args[1]
		dark = args.size() >= 3 and args[2] == "dark"
		Settings.values.merge(Settings.preset_values(Settings.REALISTIC), true)
		Settings.values["graphics/preset"] = Settings.REALISTIC
		Settings.apply()
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://save.cfg"))
	game = load("res://scenes/main.tscn").instantiate()
	add_child(game)

func fake(pos: Vector3, crouch: bool, ground: bool, vy: float, num: int, id: int, yaw := 0.0):
	game._on_peer_state(id, {"p": pos, "y": yaw, "x": 0.0, "v": Vector3(0, vy, 0), "f": false, "c": crouch, "g": ground, "fl": false})
	game._remotes[id].number = num

func shot(n):
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, n])
	print("shot ", n)

func _process(delta):
	t += delta
	match step:
		0:
			if game.state == game.State.MENU:
				Settings.set_value("graphics/auto_quality", false)
				if realistic:
					# The same world every run (before/after comparisons).
					(game.main_menu.find_child("SeedEdit", true, false) as LineEdit).text = "4242"
				game.new_game(); step = 1
		1:
			if game.state == game.State.PLAYING:
				game.hud.set_fade(0.0)
				game.net.active = true
				if dark:
					_to_dark()
					step = 10; t = 0
					return
				base = game.player.global_position
				step = 2; t = 0
		10:
			if t > 5.0 and game.chunks.is_area_ready(game.player.global_position, 1):
				base = game.player.global_position
				step = 2; t = 0
		2:
			var fwd: Vector3 = -game.player.global_basis.z
			var right: Vector3 = game.player.global_basis.x
			var p: Vector3 = base + fwd * 3.0
			var jumping := t > 4.0
			var h := 0.0
			if jumping:
				var jt := fmod(t - 4.0, 0.9)
				h = 4.2 * jt - 6.0 * jt * jt
			var vy := 4.2 - 12.0 * fmod(t - 4.0, 0.9) if jumping else 0.0
			if realistic and t < 0.9:
				# Close up first (the suit's detail in the hall's light).
				fake(base + fwd * 1.5 + right * 0.15, false, true, 0.0, 42, 5, game.player.yaw + PI - 0.5)
				if t > 0.75 and t - delta <= 0.75:
					shot("hall_close")
			elif realistic and t < 1.9:
				# Standing in the hall, turned towards you (radar down).
				fake(p, false, true, 0.0, 42, 5, game.player.yaw + PI - 0.6)
				if t > 1.7 and t - delta <= 1.7:
					shot("hall")
			else:
				fake(p + Vector3.UP * maxf(h, 0.0), not jumping, not jumping or h <= 0.0, vy, 42, 5)
			fake(base + fwd * 14.0 - right * 9.0, false, true, 0.0, 7, 6)
			fake(base - fwd * 60.0 + right * 10.0, false, true, 0.0, 3, 7)
			game.radar.shown = t >= 2.0
			# Pick-up animation frames.
			for f in [0.15, 0.3, 0.45, 0.75]:
				if t > 2.0 + f and t - delta <= 2.0 + f:
					shot("raise_%d" % int(f * 100))
			if t > 3.0 and shots == 0:
				shot("crouch"); shots = 1
				if dark:
					game.player.set_flashlight(true)
			if t > 4.32 and shots == 1:
				shot("jump"); shots = 2
			if t > 5.0:
				get_tree().quit()


## The darkest of the first spots in the Unlit Halls with room around them
## (as dark_test).
func _to_dark():
	var g = game.gen
	var best := Vector2i.ZERO
	var best_l := INF
	var n := 0
	for r in range(4, 300, 3):
		for k in 24:
			var a := k * TAU / 24.0
			var c: Vector2i = g.spawn_cell + Vector2i(int(cos(a) * r), int(sin(a) * r))
			if g.biome_at(c.x, c.y) == WorldGen.DARK and not g.is_solid(c.x, c.y, 3) and g.biome_at(c.x + 3, c.y) == WorldGen.DARK and g.biome_at(c.x - 3, c.y) == WorldGen.DARK:
				var lv: float = g.light_level_near(Vector3((c.x + 0.5) * 2.4, 1.2, (c.y + 0.5) * 2.4), 4)
				if lv < best_l:
					best_l = lv
					best = c
				n += 1
		if n >= 80:
			break
	if best_l == INF:
		print("no dark spot")
		return
	game.player.teleport(Vector3((best.x + 0.5) * 2.4, 0.05, (best.y + 0.5) * 2.4), 0.0, -0.1)
	print("dark spot ", best, " light ", best_l)
