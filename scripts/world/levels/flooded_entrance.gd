extends LevelEntrance
## The Flooded Basement's way out: the pump room's fixed steel ladder (in
## the kit: 16 in between the rails, rungs every 12 in, 7 in off the wall,
## OSHA 1910.23) up through the open hatch in the slab over it, into the
## lit room above: the Backrooms' yellow light coming down through the hole.
## Nothing to build here (the kit has the ladder, the hatch and the light);
## using it climbs: up out of the water, wet rungs, hand over hand, the
## light filling the view, and the game fades.

const RUNG := 0.3048


func _build() -> void:
	pass


func use_point() -> Vector3:
	return Vector3(0.0, 1.55, 0.25)


func enter(p: Player) -> void:
	busy = true
	await climb(p, true)


## Climbs the ladder (eyes up the rungs into the hatch's light). The level's
## film calls it too.
func climb(p: Player, _for_real := true) -> void:
	var lv := exit_of
	if lv and lv.has_method("_play_2d"):
		lv.call("_play_2d", (lv.get("_streams") as Dictionary).get("climb"), -4.0)
	# local: +z toward where you stand (away from the wall), y up from the
	# basement floor; the origin is over the hatch's middle, 0.55 m out
	# from the wall, the rungs 0.37 m in front of it
	var eyes := [
		_world(Vector3(0.0, 1.55, 0.30)),
		_world(Vector3(0.0, 1.95, 0.04)),
		_world(Vector3(0.0, 2.55, 0.0)),
		_world(Vector3(0.0, 3.05, -0.02)),
		_world(Vector3(0.0, 3.55, 0.0)),
	]
	await ride(p, eyes, 4.2, 0.95)
