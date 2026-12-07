class_name NotebookPage
extends Node3D
## A torn notebook page (Notebook) lying on the floor or pinned to a wall:
## a slightly folded A5 sheet, ruled, with faded writing, self-lit like the
## place round it (and lit by the torch). Use picks it up; the game (in
## HOST_GROUP) shows it full screen (PageView) and keeps it (Discovery).
## Local space: the page faces +Z (up when it lies on the floor).
## One draw call; no light.

const HOST_GROUP := "notebook_host"
const SIZE := Vector2(0.15, 0.21)

## Its page number (Notebook).
var n := 0
## How lit it is where it lies, 0..1 (like LevelEntrance.light).
var light := 0.5
## Pinned to a wall (flat, a pin at the top) rather than on the floor.
var on_wall := false
var taken := false


func _ready() -> void:
	add_to_group("usable")
	var mi := MeshInstance3D.new()
	mi.name = "Sheet"
	mi.mesh = EntranceTell.quad(SIZE, EntranceTell.light_color(light)) if on_wall \
			else _folded(EntranceTell.light_color(light))
	mi.material_override = EntranceTell.material("page_wall" if on_wall else "page")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func use_targets(_p: Player) -> Array:
	if taken:
		return []
	return [["read", global_transform * Vector3(0.0, 0.0, 0.02), "Pick up the page"]]


func use(_id: String, _p: Player) -> String:
	if taken:
		return ""
	taken = true
	visible = false
	get_tree().call_group(HOST_GROUP, "read_page", n, self)
	return ""


## The sheet with a soft fold down the middle and one corner lifted, so it
## reads as paper lying there, not a decal.
static func _folded(col: Color) -> ArrayMesh:
	var hx := SIZE.x * 0.5
	var hy := SIZE.y * 0.5
	var lift := 0.008
	var v := PackedVector3Array([
		Vector3(-hx, -hy, 0.0), Vector3(0.0, -hy, lift), Vector3(hx, -hy, 0.002),
		Vector3(-hx, hy, 0.0), Vector3(0.0, hy, lift), Vector3(hx, hy, 0.018)])
	var u := PackedVector2Array([Vector2(0, 1), Vector2(0.5, 1), Vector2(1, 1), Vector2(0, 0), Vector2(0.5, 0), Vector2(1, 0)])
	var nrm := PackedVector3Array()
	var c := PackedColorArray()
	for i in 6:
		nrm.append(Vector3.BACK)
		c.append(col)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = u
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 4, 1, 0, 3, 4, 1, 5, 2, 1, 4, 5])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## The page's texture: off-white, ruled in faded blue with a margin, lines
## of grey-blue writing too small to read from where you stand, the top
## edge torn from the binding, a little grime round the edges; a red pin at
## the top when it's on a wall.
static func paper_image(wall: bool) -> Image:
	var w := 96
	var h := 136
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var noise := FastNoiseLite.new()
	noise.seed = 9
	noise.frequency = 0.06
	var torn := PackedFloat32Array()
	for x in w:
		torn.append(2.0 + absf(noise.get_noise_1d(x * 3.0)) * 7.0 + rng.randf() * 1.5)
	for y in h:
		for x in w:
			var paper := Color(0.86, 0.84, 0.76)
			var g := noise.get_noise_2d(x, y) * 0.05 + rng.randf_range(-0.02, 0.02)
			var edge := minf(minf(x, w - 1 - x), minf(y, h - 1 - y))
			var grime := clampf(1.0 - edge / 9.0, 0.0, 1.0) * 0.12
			var c := Color(paper.r + g - grime, paper.g + g - grime, paper.b + g - grime * 1.3)
			if y > 16 and (y - 16) % 9 == 0:
				c = c.lerp(Color(0.55, 0.62, 0.75), 0.45)
			if x == 14 or x == 15:
				c = c.lerp(Color(0.8, 0.45, 0.42), 0.35)
			var a := 1.0 if float(y) > torn[x] else 0.0
			img.set_pixel(x, y, Color(c.r, c.g, c.b, a))
	# Writing: wavering runs of ink on the rules.
	var ink := Color(0.18, 0.2, 0.32)
	for row in range(0, 12):
		var y0 := 16 + row * 9 - 2
		var x := 19.0 + (rng.randf() * 4.0 if row > 0 else 18.0)
		var end := w - 6.0 - rng.randf() * (30.0 if row % 4 == 3 else 8.0)
		while x < end:
			var word := rng.randf_range(4.0, 12.0)
			var x1 := minf(x + word, end)
			while x < x1:
				var yy := y0 - 1 + int(sin(x * 1.7 + row) * 1.2 + rng.randf() * 1.2)
				for k in 2:
					if yy - k >= 0 and yy - k < h:
						img.set_pixel(int(x), yy - k, img.get_pixel(int(x), yy - k).lerp(ink, 0.8))
				x += 1.0
			x += rng.randf_range(2.0, 4.0)
	if wall:
		for y in range(5, 14):
			for x in range(42, 54):
				var d := Vector2(x - 47.5, y - 9.5).length()
				if d < 4.2:
					var k := 1.0 - d / 5.0
					img.set_pixel(x, y, Color(0.75 * k + 0.1, 0.12 * k, 0.1 * k, 1.0))
	return img


## A place for the k-th page lying in side level `level` (SideLevel's
## default page_spot): near where you arrive, off to one side, found with
## rays: on the floor 1-2 m away where it's dry, or else pinned to a wall
## above the water. A transform with +Z the way the page faces, or null.
static func find_spot(level: SideLevel, k: int) -> Variant:
	if not level.is_inside_tree():
		return null
	var space := level.get_world_3d().direct_space_state
	var a := level.arrival()
	var fwd := -a.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length() > 0.01 else Vector3.FORWARD
	var excl: Array[RID] = []
	if level.player:
		excl.append(level.player.get_rid())
	var eye := a.origin + Vector3.UP * 0.4
	var turns := [0.6, -0.6, 0.0, 1.1, -1.1, 1.7, -1.7, 2.4, -2.4, PI]
	for i in turns.size():
		var ang: float = turns[(i + k * 3) % turns.size()]
		var dir := fwd.rotated(Vector3.UP, ang)
		var hit := _ray(space, eye, eye + dir * 3.0, excl)
		var reach := 3.0 if hit.is_empty() else eye.distance_to(hit.position)
		if reach < 1.0:
			continue
		var p := eye + dir * minf(reach - 0.4, 1.7)
		var down := _ray(space, p, p + Vector3.DOWN * 3.0, excl)
		if down.is_empty() or (down.normal as Vector3).y < 0.85:
			continue
		var fp: Vector3 = down.position
		var water := level.water_level_at(fp)
		if water < fp.y + 0.02:
			var yaw := level.seed_value % 628 / 100.0 + ang
			return Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -PI * 0.5), fp + Vector3.UP * 0.003)
		# Under water: pin it to the wall ahead, clear of the water.
		if hit.is_empty():
			continue
		var y := maxf(water + 0.55, fp.y + 1.3)
		var o := Vector3(eye.x, y, eye.z)
		var wall := _ray(space, o, o + dir * 3.0, excl)
		if wall.is_empty() or absf((wall.normal as Vector3).y) > 0.3:
			continue
		var nrm: Vector3 = wall.normal
		var b := Basis.looking_at(-nrm, Vector3.UP)        # -Z into the wall: +Z faces out
		return Transform3D(b, (wall.position as Vector3) + nrm * 0.006)
	return null


static func _ray(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3, excl: Array[RID]) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.exclude = excl
	return space.intersect_ray(q)
