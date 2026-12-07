class_name SideLevels
extends RefCounted
## The side levels: their ids, working titles, the line under the title, the
## level a chain goes on to, and where their ways in stand in the world.
##
## A level's own script (scripts/world/levels/<id>_level.gd, extending
## SideLevel) is the only file its author touches: anything here can be
## overridden from it with constants of the same names, read by info():
##     const NAME := "Level 2.1 - The Crawlspace"
##     const INTRO := "Hot air. Sheet metal. No room to turn round."
##     const NEXT := ""                 # where its exits lead ("" = back)
##     const ENTRANCES := [ ...specs, see below... ]
##     const TELL := {"sound": "drips", "light": Color(0.7, 0.75, 0.8)}
##     const PAGES := [ ...notebook pages, see Notebook / docs/DISCOVERY.md ]
## Until a level's script exists (or while it fails to load) create() makes
## a placeholder (PlaceholderLevel): a plain lit room with the level's name
## on the wall and an exit, so the whole game runs while levels are built.
##
## Entrance specs (one Dictionary per way in; LevelEntrances places them):
##   "in": "backrooms" (default) or "mall" (the Dead Mall)
##   "kind": "wall" (set into a wall) or "floor" (a hatch)    [backrooms]
##   "biomes": [WorldGen.LOBBY, ...] or names ["LOBBY", ...]   [backrooms]
##   "floors": [lowest, highest] floor index (default any)     [backrooms]
##   "chance": per 48 m x 48 m region where it can go (0.35)   [backrooms]
##   "pool": true: a floor hatch at the bottom of a pool      [backrooms]
##   "slot": a place in the mall (LevelEntrances.MALL_SLOTS)   [mall]
##   "look": "door", "double", "vent", "hatch", "lift", "stairs", "roof"
##   "sign": text on a plate over it; "label": the Use prompt
##   "script": your own LevelEntrance subclass (look and ride)
##
## The tell (EntranceTell, what gives every way into the level away once
## you know to look; docs/DISCOVERY.md), all optional:
##   "motes": "out" (dust drifting out of it), "in" (drawn in), "up"
##   "mote_color": Color; "sound": a looping AudioSynth sound instead of
##   the look's own; "voice": an AudioSynth one-shot every "every": [a, b] s
##   "light": Color of a line of light under the door; "flicker": "out"
##   (it goes out and comes back) or "screen"; "breathe": the doors stir

const DIR := "res://scripts/world/levels/"
const LEVELS := {
	"crawlspace": {"name": "Level 2.1 - The Crawlspace", "intro": "Hot air. Sheet metal. No room to turn round.",
		"tell": {"motes": "out", "mote_color": Color(1.0, 0.86, 0.62), "sound": "duct"},
		"entrances": [{"kind": "wall", "biomes": ["LOBBY", "PIPES"], "look": "vent", "chance": 0.4}]},
	"filing": {"name": "Level 1.1 - The Stacks", "intro": "Records nobody will ever ask for. The shelves move on their own.",
		"tell": {"motes": "out", "mote_color": Color(0.95, 0.92, 0.82), "voice": "shelves", "every": [7.0, 13.0]},
		"entrances": [{"kind": "wall", "biomes": ["CONCRETE"], "look": "door", "sign": "ARCHIVE",
			"label": "Open the archive door", "chance": 0.45}]},
	"reservoir": {"name": "Level 37.1 - The Drained Reservoir", "intro": "Columns like a cathedral. Far below, the floor.",
		"tell": {"motes": "up", "mote_color": Color(0.8, 0.9, 1.0), "voice": "deep_drip", "every": [4.0, 8.0]},
		"entrances": [{"kind": "floor", "biomes": ["POOL"], "look": "hatch", "label": "Climb down the drain hatch",
			"chance": 0.4}]},
	"stairwell": {"name": "Level 4.1 - The Endless Stairwell", "intro": "B2. B3. B4. It doesn't stop.",
		"tell": {"sound": "drips", "light": Color(0.62, 0.68, 0.74)}, "next": "flooded",
		"entrances": [{"kind": "wall", "biomes": ["GARAGE"], "floors": [-1, -1], "look": "door", "sign": "STAIRS",
			"label": "Take the service stairs", "chance": 0.45}]},
	"flooded": {"name": "Level 4.2 - The Flooded Basement", "intro": "Cold water to the waist. Something moves it.",
		"tell": {"sound": "drips"},
		"entrances": []},
	"office": {"name": "Level 6.1 - The Dimming Floor", "intro": "The lights go out behind you. Don't look back.",
		"tell": {"light": Color(0.85, 0.92, 1.0), "flicker": "out"},
		"entrances": [{"kind": "wall", "biomes": ["LOBBY", "CONCRETE"], "floors": [1, 99], "look": "door",
			"sign": "SUITE 400", "label": "Open the office door", "chance": 0.45}]},
	"atrium": {"name": "Level 8.1 - The Atrium", "intro": "Sixty metres of nothing overhead. Your steps come back late.",
		"tell": {"breathe": true, "motes": "in", "mote_color": Color(1.0, 0.95, 0.8), "sound": "wind"},
		"entrances": [{"kind": "wall", "biomes": ["LOBBY"], "look": "double", "label": "Push the doors", "chance": 0.3}]},
	"ward": {"name": "Level 9.1 - Ward 0", "intro": "A monitor still beeps. Nobody's in the bed.",
		"tell": {"sound": "ventilator"},
		"entrances": [{"in": "mall", "slot": "dept_back_n", "look": "lift", "sign": "WARD 0",
			"label": "Call the hospital lift"}]},
	"surveillance": {"name": "Level 5.1 - The Surveillance Floor", "intro": "Every corridor on a screen. One of them has someone in it.",
		"tell": {"light": Color(0.55, 0.7, 1.0), "flicker": "screen", "sound": "hum"},
		"entrances": [{"kind": "wall", "biomes": ["GARAGE"], "floors": [-99, -1], "look": "door", "sign": "SECURITY",
			"label": "Open the security office", "chance": 0.35}]},
	"metro": {"name": "Level 7.1 - The Metro Station", "intro": "The boards say a train is due. They always say that.",
		"tell": {"motes": "up", "mote_color": Color(0.85, 0.85, 0.8), "voice": "announce", "every": [9.0, 16.0]},
		"entrances": [{"kind": "wall", "biomes": ["GARAGE"], "floors": [-99, -1], "look": "stairs", "sign": "METRO",
			"chance": 0.35},
			{"in": "mall", "slot": "dept_back_s", "look": "stairs", "sign": "METRO"}]},
	"night_city": {"name": "Level 12.1 - The Blue Hour", "intro": "Every light in the city is on. There is nobody left to have switched them on.",
		"tell": {"light": Color(0.25, 0.4, 0.95), "sound": "wind"},
		"entrances": [{"kind": "wall", "biomes": ["CONCRETE", "LOBBY"], "floors": [2, 99], "look": "roof", "sign": "ROOF",
			"label": "Go up to the roof", "chance": 0.35}]},
}
const BIOME_IDS := {"LOBBY": WorldGen.LOBBY, "POOL": WorldGen.POOL, "CONCRETE": WorldGen.CONCRETE,
		"DARK": WorldGen.DARK, "PIPES": WorldGen.PIPES, "GARAGE": WorldGen.GARAGE}

static var _info := {}
static var _scripts := {}


static func ids() -> Array:
	return LEVELS.keys()


static func exists(id: String) -> bool:
	return LEVELS.has(id)


static func script_path(id: String) -> String:
	return DIR + id + "_level.gd"


## The level's script, or null while it doesn't exist (or doesn't load, or
## doesn't extend SideLevel).
static func level_script(id: String) -> GDScript:
	if _scripts.has(id):
		return _scripts[id]
	var s: GDScript = null
	var path := script_path(id)
	if ResourceLoader.exists(path):
		s = load(path) as GDScript
		if s and not (s.can_instantiate() and _extends_side_level(s)):
			push_warning("SideLevels: %s doesn't load as a SideLevel; using the placeholder" % path)
			s = null
	_scripts[id] = s
	return s


static func _extends_side_level(s: Script) -> bool:
	var b := s
	while b:
		if b.get_global_name() == &"SideLevel":
			return true
		b = b.get_base_script()
	return false


## Everything about a level: name, intro, next, entrances (normalised
## specs), tell, page_defs (its own script's PAGES), "built" (its own
## script exists). The level script's constants NAME, INTRO, NEXT,
## ENTRANCES, TELL and PAGES win over the table above. (The pages about a
## level, the notebook's and its own: Discovery.pages_about(id).)
static func info(id: String) -> Dictionary:
	if _info.has(id):
		return _info[id]
	var base: Dictionary = LEVELS.get(id, {})
	var d := {"id": id, "name": base.get("name", "Level ? - " + id.capitalize()), "intro": base.get("intro", ""),
			"next": base.get("next", ""), "entrances": base.get("entrances", []), "tell": base.get("tell", {}),
			"page_defs": [], "built": false}
	var s := level_script(id)
	if s:
		d.built = true
		var c := s.get_script_constant_map()
		for k in [["NAME", "name"], ["INTRO", "intro"], ["NEXT", "next"], ["ENTRANCES", "entrances"],
				["TELL", "tell"], ["PAGES", "page_defs"]]:
			if c.has(k[0]):
				d[k[1]] = c[k[0]]
	var specs := []
	for e in d.entrances:
		specs.append(_normalise(e))
	d.entrances = specs
	_info[id] = d
	return d


static func _normalise(e: Dictionary) -> Dictionary:
	var d := {"in": "backrooms", "kind": "wall", "biomes": [], "floors": [-999, 999], "chance": 0.35,
			"pool": false, "slot": "", "look": "door", "sign": "", "label": "", "script": ""}
	d.merge(e, true)
	var b := []
	for x in d.biomes:
		b.append(BIOME_IDS.get(x, -1) if x is String else int(x))
	d.biomes = b
	if d.kind == "floor" and not e.has("look"):
		d.look = "hatch"
	return d


## Every way in: [[level id, spec], ...].
static func entrances() -> Array:
	var out := []
	for id in LEVELS:
		for e in info(id).entrances:
			out.append([id, e])
	return out


## Makes the level `id` (its own script, or the placeholder).
static func create(id: String) -> SideLevel:
	var s := level_script(id)
	if s:
		var inst: Object = s.new()
		if inst is SideLevel:
			return inst
		push_warning("SideLevels: %s isn't a SideLevel" % script_path(id))
	var p := PlaceholderLevel.new()
	p.info = info(id)
	return p
