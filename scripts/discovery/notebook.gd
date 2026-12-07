class_name Notebook
extends RefCounted
## The field notebook: torn, numbered, dated pages left by someone who came
## through before you. They tuned pianos for a living, so they found the
## ways on (the side levels' entrances) by listening, and marked every one
## they used with a little tuning fork in chalk, ringing (EntranceTell
## draws it beside every entrance). Each page says, obliquely and
## truthfully, where one level's way in is and what gives it away; read in
## order, the pages are also their own story, which the notebook never
## finishes explaining.
##
## A page:
##   "n": its number (the writer's; unique), "date": as written,
##   "levels": the side levels it tells you the way into ([] for none),
##   "lies": where it lies: "start" (near where a new world starts, on its
##     first floor: the hook), "backrooms" (anywhere in the Backrooms) or a
##     side level's id (inside that level, SideLevel.page_spot),
##   "where": per level, the place the page describes, for the tests
##     (_test/discovery_test): {"biomes": [...], "floors": [lo, hi]} for the
##     Backrooms, {"in": "mall"} for the Dead Mall, {"via": id} for an exit
##     of another level,
##   "clue": per level, the line the Found Levels page shows once it's read,
##   "text": the page, "sketch": "mark" to draw the mark under the text.
## A level adds or replaces pages from its own script (const PAGES, same
## shape; a page with a number already here replaces it): docs/DISCOVERY.md.

const PAGES := [
	{"n": 1, "date": "3 Oct.", "levels": ["crawlspace"], "lies": "start", "sketch": "mark",
		"where": {"crawlspace": {"biomes": ["LOBBY", "PIPES"]}},
		"clue": {"crawlspace": "A vent low on a wall, in the carpeted rooms or the pipe tunnels. Warm air breathes out of it; dust drifts in the light; the metal ticks."},
		"text": """Day three, by my watch.

I tune pianos for a living, so I'll start with what I know. The lights here hum at a hundred and twenty: between B-flat and B, the worst interval there is, and it never stops. Everything else I've worked out by listening.

There are ways on from these rooms. They look like any other door, so I mark the ones I've been through: a fork, two prongs and a stem, and two little arcs beside it, as if it's ringing. It means listen here.

The first was a vent, low on the wall, in the carpeted rooms (the pipe tunnels have them too). Warm air breathing out, dust drifting, the metal ticking as it warms. Crawl in.

I'll keep notes. Somebody should."""},

	{"n": 2, "date": "5 Oct.", "levels": ["filing"], "lies": "backrooms",
		"where": {"filing": {"biomes": ["CONCRETE"]}},
		"clue": {"filing": "Bare concrete, racks and crates. A grey door marked ARCHIVE; paper dust sifting out under it; now and then a long rumble far behind it."},
		"text": """Bare concrete, racks to the ceiling, crates nobody ordered. Somewhere along a wall, a grey door that says ARCHIVE. You'll know it before you read it: paper dust sifting out under it, and from far behind it, now and then, a long low rumble, like furniture moved in an empty flat upstairs.

Inside, the shelves move on their own. Walk, don't stand.

I read forty files before I made myself stop. Every one is a request for something that was never delivered. I filled in a blank one, a request for one way home, signed it, and filed it under H.

It's the most hopeful thing I've done in days and I know exactly how stupid it is."""},

	{"n": 3, "date": "7 Oct.", "levels": ["atrium"], "lies": "backrooms",
		"where": {"atrium": {"biomes": ["LOBBY"]}},
		"clue": {"atrium": "The carpeted rooms. A pair of doors that stir in their frame, out and back, as if breathing; dust drawn in under them."},
		"text": """In the carpeted rooms, a pair of doors side by side. The tell is the doors themselves. Stand still and watch the gap between them: they stir. Out a little, back a little, slow as sleep, as if the room behind is breathing. The dust on the carpet drifts in under them.

Behind them is the biggest room I have ever stood in. I sang an A into it to find out how big. It came back four seconds later, a quarter-tone flat.

I didn't sing again. It felt like being answered."""},

	{"n": 4, "date": "9 Oct.", "levels": ["reservoir"], "lies": "backrooms",
		"where": {"reservoir": {"biomes": ["POOL"]}},
		"clue": {"reservoir": "The white-tiled pool halls, on the dry floor: a steel hatch. Cold rising through its seams; a drop below that takes too long to land."},
		"text": """In the white-tiled pool halls, out on the dry floor, never in the water: a square steel hatch. Kneel by it. Cold comes up through the seams; you can see it carry the dust. Wait for a drop to fall somewhere under it, and count. It takes too long to land.

That's how far down it goes.

My watch stopped last night at ten past four. I go by sleeps now. Three since the archive. I've been eating the crackers in halves so I can say I've had two meals."""},

	{"n": 5, "date": "12 Oct.", "levels": ["stairwell"], "lies": "backrooms",
		"where": {"stairwell": {"biomes": ["GARAGE"], "floors": [-1, -1]}},
		"clue": {"stairwell": "One floor down, B1, the car park (only B1). A door marked STAIRS on a driving lane; water dripping behind it; grey light under it."},
		"text": """Take a stairwell down one floor, to B1: a car park. Low concrete, oil stains, some of the keys still in. Only B1. I went further down and it isn't there.

Off one of the driving lanes, a door that says STAIRS. Water dripping behind it, slow and steady, and a thin grey light under it, not the car park's yellow.

The stair goes down for longer than anything should. I took it a little way and came back up. Not yet.

I slept in the back of a hatchback with the doors locked. At what I'm calling two in the morning someone tried the handle. Once. I didn't look up."""},

	{"n": 6, "date": "14 Oct.", "levels": ["surveillance"], "lies": "backrooms",
		"where": {"surveillance": {"biomes": ["GARAGE"], "floors": [-99, -1]}},
		"clue": {"surveillance": "The car park, B1 or deeper. A door marked SECURITY; blue-white screen light flickering under it; a thin electrical whine."},
		"text": """In the car park, B1 or below, a door marked SECURITY. Blue-white light flickering under it, the way a television lights a dark room, and a thin electrical whine you feel in your fillings more than hear.

Every corridor is on a screen in there. I watched them for a long time. On one of them I was walking away from the camera, down a hallway I didn't recognise.

I was sitting in the chair at the time.

Nell's recital is today, the 14th. I've been going through her piece in my head, so that someone is."""},

	{"n": 7, "date": "16 Oct.", "levels": ["metro"], "lies": "backrooms",
		"where": {"metro": {"biomes": ["GARAGE"], "floors": [-99, -1]}},
		"clue": {"metro": "The car park, B1 or deeper. Steps going down under a shutter stuck half open, marked METRO; air pushing up them; a muffled voice saying the same thing."},
		"text": """The car park again, B1 or deeper. Steps going down behind a shutter stuck half open, and a sign: METRO. Stand at the top. The air comes up at you in long pushes, as if something big is moving down there, and every so often a voice, too muffled for words, says the same sentence and stops.

I sat on the top step for a whole sleep, waiting for the train it keeps promising. I know a train from a recording. It's a recording.

I went down anyway. You will too."""},

	{"n": 8, "date": "19 Oct.", "levels": ["ward", "metro"], "lies": "crawlspace",
		"where": {"ward": {"in": "mall"}, "metro": {"in": "mall"}},
		"clue": {"ward": "The Dead Mall (a frosted-glass door with music behind it, red arrows leading there): the department store's back wall, the left staff door. A lift, and a machine breathing behind it.",
			"metro": "Or in the Dead Mall: the department store's back wall, the right staff door. Steps down to the trains."},
		"text": """Now and then, in the yellow rooms, a door of frosted glass with light behind it and music coming through. Someone has drawn red arrows on the walls that lead to them. Follow them.

It's a shopping centre, shut. The music is a tape slowed down a fraction. I hummed along. I'm ashamed of how much it helped.

At the very back of the department store there are two staff doors. The left one is a hospital lift, WARD 0 on the plate. Listen at it: a machine, breathing for somebody. In, hold, out. The right one is steps down to the trains.

I'm writing this in a duct. I don't know why I came back in here. It's warm."""},

	{"n": 9, "date": "22 Oct.", "levels": ["office"], "lies": "backrooms",
		"where": {"office": {"biomes": ["LOBBY", "CONCRETE"], "floors": [1, 99]}},
		"clue": {"office": "Upstairs: the first floor or higher, carpet or concrete. A door marked SUITE 400; office-white light under it that goes out and comes back."},
		"text": """Up a stairwell: the first floor or higher, in the carpeted rooms or the concrete ones. A door with SUITE 400 on it. Office-white light under it, the colour of a Monday morning, and every so often it goes out, and after a while comes back.

That's the floor. That's what it does. The lights go out behind you, bank by bank, and come back when you stand still. Don't look back.

I looked back.

There was a gap in the light behind me the shape of a person. Then the lights came on, and there wasn't."""},

	{"n": 10, "date": "24 Oct.", "levels": ["night_city"], "lies": "backrooms",
		"where": {"night_city": {"biomes": ["CONCRETE", "LOBBY"], "floors": [2, 99]}},
		"clue": {"night_city": "Two floors up or more, carpet or concrete. A steel door marked ROOF, two steps up to it; blue light under it, sky, not lamps; cold wind."},
		"text": """Higher: the second floor up, or further, in the carpeted or the concrete rooms. A steel door that says ROOF, two steps up to it. The light under it is blue. Not lamp blue. Sky. Cold air comes under it, and wind, real wind, going over something wide.

I haven't been through. I stood with my hand on the bar for a long time. I'm keeping it, the way you keep the last chocolate.

The 14th was a while ago now. I keep telling myself she took the second half slower, like we said."""},

	{"n": 11, "date": "27 Oct.", "levels": ["stairwell"], "lies": "filing",
		"where": {"stairwell": {"via": "filing"}},
		"clue": {"stairwell": "Or from inside the archive: STAIR 2, at the far end of the second corridor, past the shelves that move."},
		"text": """If you're reading this, you got past the first shelves. Good.

The way out of here is the exit in the dark bay. But there's another door: at the far end of the second corridor, the one you only reach through shelving that moves. STAIR 2. Service stairs, going down.

Something knocks inside the shut shelves in the dark bay and keeps pace with you. It's only knocking. Keep walking.

I'm taking the stair. I want to know where the water is coming from."""},

	{"n": 12, "date": "Oct.?", "levels": ["flooded"], "lies": "stairwell",
		"where": {"flooded": {"via": "stairwell"}},
		"clue": {"flooded": "Down the endless stair, all the way, past every locked door. At the bottom it runs on into black water. Walk into it."},
		"text": """Don't count the floors. They stop making sense somewhere in the teens, and then they stop being numbers you'd want to say out loud.

Keep going down. All the way. No door opens; I tried them all. At the bottom the stair runs on into black water. Walk into it. It's cold, and it's a way.

Footsteps come up towards you and stop a flight and a half short. A hand on the rail, two floors down. Always two floors down.

At B27 my mark was on the door. My hand, my fork. The arcs were on the wrong side.

I have never been to B27."""},

	{"n": 13, "date": "", "levels": ["night_city"], "lies": "flooded",
		"where": {"night_city": {"biomes": ["CONCRETE", "LOBBY"], "floors": [2, 99]}},
		"clue": {"night_city": "Out of the water: go up, floor after floor, and find the roof door."},
		"text": """Waist deep, black, cold. Keep to the walls and watch the lights: when a run of them starts to stutter and the water hums, get out of that water and wait. It warns you. It always warns you.

The pump room has a ladder up into light. Yellow light. I nearly cried.

When you're back up there, go up. Floor after floor, as far as you have to, and find the roof door. That's where I'm going. I've decided.

My hands shake too much now to tune anything. That's all right. Nothing here is in tune."""},

	{"n": 14, "date": "", "levels": [], "lies": "night_city", "where": {}, "clue": {},
		"text": """Every light in the city is on. I've walked for an hour and haven't seen a person or a car or a bird.

Under the rain I can hear it. A hundred and twenty. Between B-flat and B. It's here as well. I think it has been in me since the first day, the way perfect pitch is, and I carried it through every door.

I've stopped marking them. Let there be one door nobody follows me through.

Nell, if this reaches you somehow: slower in the second half. You were right. I never said."""},
]
