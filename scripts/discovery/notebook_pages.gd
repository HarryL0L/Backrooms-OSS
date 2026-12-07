class_name NotebookPages
extends Node3D
## Puts the notebook's pages (NotebookPage) into the Backrooms round the
## player:
##  - the first page (the one lying at "start", the hook) near where the
##    world starts, on its first floor: a few rooms from the spawn along a
##    real route (a breadth-first search over the cells you can walk), so
##    it's always within half a minute's walk;
##  - elsewhere, now and then: each REGION x REGION cell area may hold one
##    page (CHANCE), at a spot made from the world seed and the floor, so it
##    is always in the same place for a given seed and floor. Which page
##    lies there is one of the "backrooms" pages you haven't read yet
##    (picked by the spot's own number), so pages you've kept stop turning
##    up and the rest get no rarer.
## A page goes on the floor of an open cell, or pinned to a wall at eye
## height. Taken pages don't come back (Discovery remembers them).

const REGION := 16
const CHANCE := 0.11
const SALT := 4400
const C := WorldGen.CELL
const PASSABLE := [WorldGen.E_OPEN, WorldGen.E_DOOR, WorldGen.E_ARCH, WorldGen.E_GATE, WorldGen.E_PASS]
const DIRS := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
## The hook: this many steps (cells) from the spawn along the way.
const HOOK_STEPS := Vector2i(5, 11)

var gen: WorldGen
var target: Node3D
var _regions := {}          # Vector2i -> Array of NotebookPage
var _hook: NotebookPage
var _hook_done := false
var _scan := 0.0


## Can a page go in this cell (floor clear, not a pool, rack, crates, car
## bay, rock, stair shaft)?
static func cell_ok(g: WorldGen, gx: int, gz: int) -> bool:
	var b := g.biome_at(gx, gz)
	if g.is_solid(gx, gz, b) or g.stair_zone(gx, gz, 2):
		return false
	if b == WorldGen.POOL and (g.pool_noise(gx, gz) or g.gallery(gx, gz)):
		return false
	if b == WorldGen.CONCRETE and (g.rack_at(gx, gz) or g.crates_at(gx, gz)):
		return false
	if b == WorldGen.GARAGE and posmod(gz, 4) < 2:
		return false
	return true


static func _edge(g: WorldGen, a: Vector2i, b: Vector2i) -> int:
	return DoorTrail._edge(g, a, b)


## Can you walk from cell a to its neighbour b?
static func walkable(g: WorldGen, a: Vector2i, b: Vector2i) -> bool:
	var bb := g.biome_at(b.x, b.y)
	if g.is_solid(b.x, b.y, bb) or g.stair_zone(b.x, b.y, 0):
		return false
	if bb == WorldGen.POOL and g.pool_noise(b.x, b.y):
		return false
	return _edge(g, a, b) in PASSABLE


## Steps from the spawn to every cell within `reach` (breadth-first).
static func route_from_spawn(g: WorldGen, reach: int) -> Dictionary:
	var dist := {g.spawn_cell: 0}
	var queue: Array[Vector2i] = [g.spawn_cell]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var d: int = dist[c]
		if d >= reach:
			continue
		for dv in DIRS:
			var nb: Vector2i = c + dv
			if dist.has(nb) or not walkable(g, c, nb):
				continue
			dist[nb] = d + 1
			queue.append(nb)
	return dist


## Where the first page lies in world `g` (its first floor only), or {}:
## {pos, basis, wall, cell, light, steps}.
static func hook_spot(g: WorldGen) -> Dictionary:
	if g.floor_index != 0:
		return {}
	var dist := route_from_spawn(g, HOOK_STEPS.y)
	var best := {}
	var best_k := INF
	for c: Vector2i in dist:
		var d: int = dist[c]
		if d < HOOK_STEPS.x or not cell_ok(g, c.x, c.y) or g.near_spawn(c.x, c.y, 2):
			continue
		var s := _spot(g, c, SALT + 7, true)
		if s.is_empty():
			continue
		# Prefer a page up on a wall (at eye height, it catches the eye),
		# then whichever the seed likes.
		var k := g.rnd(c.x, c.y, SALT + 9) + (0.0 if s.wall else 1.0)
		if k < best_k:
			best_k = k
			s.steps = d
			best = s
	return best


## The page spot in region `r`, or {}: {pos, basis, wall, cell, light, pick}
## (`pick` 0..1 chooses which unread page lies there).
static func spot_in_region(g: WorldGen, r: Vector2i) -> Dictionary:
	if g.rnd(r.x, r.y, SALT) >= CHANCE:
		return {}
	for attempt in 8:
		var gx := r.x * REGION + 1 + int(g.rnd(r.x, r.y, SALT + 1 + attempt * 2) * (REGION - 2))
		var gz := r.y * REGION + 1 + int(g.rnd(r.x, r.y, SALT + 2 + attempt * 2) * (REGION - 2))
		if g.near_spawn(gx, gz, 8) or not cell_ok(g, gx, gz):
			continue
		var s := _spot(g, Vector2i(gx, gz), SALT + 20 + attempt, false)
		if s.is_empty():
			continue
		s.pick = g.rnd(r.x, r.y, SALT + 30)
		return s
	return {}


## A spot in cell `c`: pinned to one of its walls (where it has one, about
## half the time, or always if `wall_first`) or on its floor.
static func _spot(g: WorldGen, c: Vector2i, salt: int, wall_first: bool) -> Dictionary:
	var e: Array = g._cell_edges(c.x, c.y)        # W, E, N, S
	var walls := []
	for i in 4:
		if e[i] == WorldGen.E_WALL:
			walls.append(i)
	var t := ChunkBuilder.T + 0.006
	if not walls.is_empty() and (wall_first or g.rnd(c.x, c.y, salt) < 0.5):
		var side: int = walls[int(g.rnd(c.x, c.y, salt + 1) * walls.size()) % walls.size()]
		var along := (g.rnd(c.x, c.y, salt + 2) - 0.5) * 1.0
		var y := 1.25 + g.rnd(c.x, c.y, salt + 3) * 0.25
		var pos: Vector3
		var yaw := 0.0
		match side:
			0:
				pos = Vector3(c.x * C + t, y, (c.y + 0.5) * C + along)
				yaw = PI * 0.5
			1:
				pos = Vector3((c.x + 1) * C - t, y, (c.y + 0.5) * C + along)
				yaw = -PI * 0.5
			2:
				pos = Vector3((c.x + 0.5) * C + along, y, c.y * C + t)
				yaw = 0.0
			_:
				pos = Vector3((c.x + 0.5) * C + along, y, (c.y + 1) * C - t)
				yaw = PI
		var tilt := (g.rnd(c.x, c.y, salt + 4) - 0.5) * 0.3
		var b := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, tilt)
		return {"pos": pos, "basis": b, "wall": true, "cell": c, "light": _light(g, pos)}
	var fp := Vector3((c.x + 0.25 + g.rnd(c.x, c.y, salt + 5) * 0.5) * C, 0.004,
			(c.y + 0.25 + g.rnd(c.x, c.y, salt + 6) * 0.5) * C)
	var fb := Basis(Vector3.UP, g.rnd(c.x, c.y, salt + 7) * TAU) * Basis(Vector3.RIGHT, -PI * 0.5)
	return {"pos": fp, "basis": fb, "wall": false, "cell": c, "light": _light(g, fp)}


static func _light(g: WorldGen, p: Vector3) -> float:
	return clampf(g.light_level_near(Vector3(p.x, 1.2, p.z)) * 0.22, 0.04, 0.8)


func _make(n: int, s: Dictionary) -> NotebookPage:
	var pg := NotebookPage.new()
	pg.n = n
	pg.light = s.light
	pg.on_wall = s.wall
	add_child(pg)
	pg.global_transform = Transform3D(s.basis, s.pos)
	return pg


func _process(delta: float) -> void:
	if gen == null or target == null:
		return
	_scan -= delta
	if _scan > 0.0:
		return
	_scan = 0.5
	if not _hook_done:
		_hook_done = true
		var hooks := Discovery.unread_lying("start")
		if not hooks.is_empty():
			var hs := hook_spot(gen)
			if not hs.is_empty():
				_hook = _make(int(hooks[0].n), hs)
	var c := gen.cell_of(target.global_position)
	var rc := Vector2i(floori(float(c.x) / REGION), floori(float(c.y) / REGION))
	var keep := {}
	for dz in range(-1, 2):
		for dx in range(-1, 2):
			var r := rc + Vector2i(dx, dz)
			keep[r] = true
			if _regions.has(r):
				continue
			var list := []
			var s := spot_in_region(gen, r)
			if not s.is_empty():
				var pool := Discovery.unread_lying("backrooms")
				# (the one its number picks, or the next not already lying near)
				var first := mini(int(s.pick * pool.size()), pool.size() - 1)
				for i in pool.size():
					var p: Dictionary = pool[(first + i) % pool.size()]
					if not _showing(int(p.n)):
						list.append(_make(int(p.n), s))
						break
			_regions[r] = list
	for r in _regions.keys():
		if not keep.has(r):
			for pg in _regions[r]:
				if is_instance_valid(pg):
					pg.queue_free()
			_regions.erase(r)


## A page is already lying somewhere round you.
func _showing(n: int) -> bool:
	for r in _regions:
		for pg in _regions[r]:
			if is_instance_valid(pg) and pg.n == n and not pg.taken:
				return true
	return false


func clear() -> void:
	for r in _regions:
		for pg in _regions[r]:
			if is_instance_valid(pg):
				pg.queue_free()
	_regions.clear()
	if is_instance_valid(_hook):
		_hook.queue_free()
	_hook = null
	_hook_done = false


## Loaded pages (for tests): the hook first if it's there.
func loaded() -> Array:
	var out := []
	if is_instance_valid(_hook) and not _hook.taken:
		out.append(_hook)
	for r in _regions:
		for pg in _regions[r]:
			if is_instance_valid(pg) and not pg.taken:
				out.append(pg)
	return out
