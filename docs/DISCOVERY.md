# Level discovery: the notebook, the mark, the tells

There are eleven side levels, and their ways in look like ordinary doors in
an endless maze. Discovery turns finding them into a mystery you solve by
looking and listening, not a quest marker.

## What the player gets

- **The notebook.** Someone came through before you: a piano tuner, who
  found the ways on by listening and kept a field notebook. Its torn,
  numbered, dated pages lie around: on the floor or pinned to a wall, with a
  Use prompt ("Pick up the page"). Picking one up shows it full screen in the
  writer's hand (`PageView`; any tap, click or key puts it away) and keeps
  it. Each page says, obliquely and truthfully, where one level's way in is:
  the kind of place (carpeted rooms, the bare concrete warehouse, the
  white-tiled pool halls, the car park on B1, two floors up...) and what to
  look and listen for. Never directions. Read in order, the pages are also
  the writer's own story, which the notebook never finishes explaining.
- **The mark.** The writer chalked a small tuning fork, ringing, beside
  every door they used ("listen here"); in grease pencil where the wall is
  pale tile (the pool halls, the concrete rooms). Page 1 teaches it. Every entrance
  into a side level carries it: in the Backrooms, in the Dead Mall, and on
  the exits that go on into another level (the Stacks' STAIR 2).
- **The tells.** Each level's ways in give themselves away once you know to
  look: dust drifting out of the crawlspace vent and the archive door, dust
  drawn in under the atrium's doors (which stir in their frame, as if
  breathing), cold rising from the reservoir hatch with a drop that takes too
  long to land, water dripping behind the stairwell door, a line of light
  under a door (office white that goes out and comes back; screen light
  flickering blue under SECURITY; sky blue under ROOF), air pushed up the
  metro steps with a muffled announcement, a breathing machine behind the
  hospital lift.
- **Found Levels** (pause menu): "N of 11 found"; a card per level. Found:
  its name, its line, the day you found it, and how many of its pages you
  have. Not found: "???", and once you've read a page about it, the page's
  clue in the writer's hand and "Pages: x/y". Under the cards, the pages
  you've kept, to read again. A level counts as found the first time you go
  into it (however you got there).

Discovery is per device (`user://discovery.cfg`), across every world and
game; nothing goes over the network, so it never touches multiplayer.

## Where pages lie

- **Page 1, the hook,** lies near where a new world starts (floor 0): 5 to
  11 cells from the spawn along a real route (a breadth-first search over
  the cells you can walk, `NotebookPages.hook_spot`), on a wall at eye height
  when there's one. So it's always within half a minute's walk.
- **The other Backrooms pages** (`"lies": "backrooms"`): each 16 x 16 cell
  area may hold one (11 %), at a spot made from the world seed and the floor
  (`NotebookPages.spot_in_region`: the same place every time for that seed
  and floor), on the floor of an open cell or pinned to one of its walls.
  Which page lies there is one you haven't read yet, picked by the spot's own
  number; read pages never come back, so the rest don't get rarer.
- **Pages inside levels** (`"lies": "<level id>"`) point onward: the
  crawlspace's to the Dead Mall (Ward 0 and the metro), the Stacks' to STAIR
  2 and the stairwell, the stairwell's to the flooded basement below, the
  basement's back up to the roof, and the last one in the Blue Hour. They
  go where the level's `page_spot(k)` says.

Every page's described place is checked against the level's entrance specs
and against real placement for several seeds by `_test/discovery_test.tscn`.

## Adding your level's page and tell

Everything lives in your level's own script, like `NAME` and `INTRO`
(`SideLevels.info()` reads them; the table in `side_levels.gd` has the
defaults for the current levels).

### The tell

```gdscript
const TELL := {
	"motes": "out",                       # "out", "in" or "up": dust in the light
	"mote_color": Color(1.0, 0.9, 0.7),
	"sound": "drips",                     # a looping AudioSynth sound instead of the look's own
	"voice": "announce", "every": [9.0, 16.0],   # an AudioSynth one-shot now and then
	"light": Color(0.8, 0.9, 1.0),        # a line of light under the door (door, double, roof)
	"flicker": "out",                     # "out" (goes out, comes back) or "screen"
	"breathe": true,                      # the doors stir in their frame
}
```

Keep it fair and noticeable once you know to look, and cheap: no lights
(everything is self-lit like the world), a dozen motes, one or two sounds.
New sounds go in `AudioSynth.tell()` (noise, shaped and filtered; no sine
tones, no high-cutoff resonant filters) and in Ambience's prewarm list.
`EntranceTell` puts the tell and the mark on every entrance into your level
for you.

### The page

```gdscript
const PAGES := [
	{"n": 15, "date": "2 Nov.", "lies": "backrooms",
		"where": {"my_level": {"biomes": ["DARK"], "floors": [-99, 99]}},
		"clue": {"my_level": "The dark halls. A door with cold air under it; something ticking behind."},
		"text": """..."""},
]
```

- `n`: the writer's page number, unique (the notebook's are 1-14; a page
  with an existing number replaces that one). `levels` defaults to your level.
- `lies`: `"backrooms"`, `"start"` (only page 1 should), or a level id
  (inside that level).
- `where`: the place the page describes, per level, for the test: the
  biomes and floors (exactly your entrance spec's), `{"in": "mall"}`, or
  `{"via": "<level that has an exit to yours>"}`.
- `clue`: one line for the Found Levels card.
- `text`: in the writer's voice: plain, specific, a little wry; the place
  in plain words (carpeted rooms, bare concrete, the pool halls, the dark,
  the pipes, the car park; a floor where it matters) and the tell to look
  and listen for. Truthful, never directions. A line of their own story if
  it belongs. Keep it under about 150 words so it fits a phone without
  scrolling.

If pages should lie in your level, override `page_spot(k)` when the default
(found with rays near `arrival()`: on a dry floor a metre or two off to one
side, else pinned to a wall above the water) isn't a good place.

## Files

| File | What |
| --- | --- |
| `scripts/discovery/notebook.gd` | `Notebook`: the pages (the lore) |
| `scripts/discovery/discovery.gd` | `Discovery`: what's found and read (user://), the merged pages |
| `scripts/discovery/notebook_page.gd` | `NotebookPage`: the page prop; the default in-level spot |
| `scripts/discovery/notebook_pages.gd` | `NotebookPages`: places pages in the Backrooms |
| `scripts/discovery/entrance_tell.gd` | `EntranceTell`: the mark and the tells on entrances |
| `scripts/ui/page_view.gd` | `PageView`: a page full screen |
| `scripts/ui/found_levels_menu.gd` | `FoundLevelsMenu`: the pause menu's Found Levels page |
| `shaders/notebook_paper.gdshader` | the paper (page view, cards) |
| `assets/discovery/` | the handwriting font (CC0, `LICENSE.md`) |
| `_test/discovery_test.tscn` | the tests; `_test/discovery_shots.tscn` the screenshots |
