class_name Discovery
extends RefCounted
## What this device has discovered: which side levels you've been into (and
## when) and which notebook pages you've read. Kept in user:// (PATH), per
## device, whatever world or game it was in; nothing goes over the network.
## Also the merged list of notebook pages (Notebook.PAGES plus any a level
## adds or replaces with its own PAGES constant). See docs/DISCOVERY.md.

const PATH := "user://discovery.cfg"

## Where it's kept (tests point it somewhere else).
static var path := PATH
static var _loaded := false
static var _found := {}        # level id -> unix time first entered
static var _read := {}         # page number -> unix time first read
static var _pages: Array = []  # merged, sorted by number (cached)


# ------------------------------------------------------------ progress ---

static func load_data() -> void:
	_loaded = true
	_found = {}
	_read = {}
	var cf := ConfigFile.new()
	if cf.load(path) != OK:
		return
	if cf.has_section("found"):
		for k in cf.get_section_keys("found"):
			_found[k] = int(cf.get_value("found", k, 0))
	if cf.has_section("pages"):
		for k in cf.get_section_keys("pages"):
			if String(k).is_valid_int():
				_read[int(k)] = int(cf.get_value("pages", k, 0))


static func save_data() -> void:
	var cf := ConfigFile.new()
	for k in _found:
		cf.set_value("found", k, _found[k])
	for n in _read:
		cf.set_value("pages", str(n), _read[n])
	cf.save(path)


static func _ensure() -> void:
	if not _loaded:
		load_data()


## Forgets everything (and the file). Tests, or a "forget" option.
static func reset() -> void:
	_found = {}
	_read = {}
	_loaded = true
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


## You've gone into level `id`: true the first time.
static func mark_found(id: String, when := -1) -> bool:
	_ensure()
	if _found.has(id) or not SideLevels.exists(id):
		return false
	_found[id] = when if when >= 0 else int(Time.get_unix_time_from_system())
	save_data()
	return true


static func is_found(id: String) -> bool:
	_ensure()
	return _found.has(id)


## When level `id` was first entered (unix time), or 0.
static func found_time(id: String) -> int:
	_ensure()
	return int(_found.get(id, 0))


static func found_count() -> int:
	_ensure()
	var n := 0
	for id in SideLevels.ids():
		if _found.has(id):
			n += 1
	return n


## You've read page `n`: true the first time.
static func read_page(n: int, when := -1) -> bool:
	_ensure()
	if _read.has(n) or page(n).is_empty():
		return false
	_read[n] = when if when >= 0 else int(Time.get_unix_time_from_system())
	save_data()
	return true


static func is_read(n: int) -> bool:
	_ensure()
	return _read.has(n)


static func read_count() -> int:
	_ensure()
	var c := 0
	for p in pages():
		if _read.has(int(p.n)):
			c += 1
	return c


# --------------------------------------------------------------- pages ---

## Every page, by number: the notebook's, with the levels' own PAGES added
## (or replacing the notebook's page of the same number).
static func pages() -> Array:
	if not _pages.is_empty():
		return _pages
	var by := {}
	for p in Notebook.PAGES:
		by[int(p.n)] = _normalise(p, "")
	for id in SideLevels.ids():
		for p in SideLevels.info(id).get("page_defs", []):
			if p is Dictionary and p.has("n"):
				by[int(p.n)] = _normalise(p, id)
	var ns := by.keys()
	ns.sort()
	for n in ns:
		_pages.append(by[n])
	return _pages


## Clears the merged list (after a level's info changes: tests).
static func refresh() -> void:
	_pages = []


static func _normalise(p: Dictionary, owner: String) -> Dictionary:
	var d := {"n": 0, "date": "", "levels": [owner] if owner != "" else [], "lies": "backrooms",
			"where": {}, "clue": {}, "text": "", "sketch": ""}
	d.merge(p, true)
	d.n = int(d.n)
	return d


static func page(n: int) -> Dictionary:
	for p in pages():
		if p.n == n:
			return p
	return {}


## The pages that tell you the way into level `id`.
static func pages_about(id: String) -> Array:
	var out := []
	for p in pages():
		if (p.levels as Array).has(id):
			out.append(p)
	return out


## The pages lying in `where` ("start", "backrooms" or a level id).
static func pages_lying(where: String) -> Array:
	var out := []
	for p in pages():
		if p.lies == where:
			out.append(p)
	return out


## Of those, the ones not read yet.
static func unread_lying(where: String) -> Array:
	var out := []
	for p in pages_lying(where):
		if not is_read(p.n):
			out.append(p)
	return out


## The clue lines for level `id` from the pages you've read.
static func clues(id: String) -> Array:
	var out := []
	for p in pages_about(id):
		if is_read(p.n):
			var c: String = (p.clue as Dictionary).get(id, "")
			if c != "":
				out.append(c)
	return out


## "3 Dec 2026" for a unix time (in this device's time zone).
static func date_text(t: int) -> String:
	if t <= 0:
		return ""
	var bias := int(Time.get_time_zone_from_system().get("bias", 0))
	var d := Time.get_datetime_dict_from_unix_time(t + bias * 60)
	var months := ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
	return "%d %s %d" % [int(d.day), months[clampi(int(d.month) - 1, 0, 11)], int(d.year)]
