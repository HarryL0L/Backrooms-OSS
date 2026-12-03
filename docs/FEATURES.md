# Backrooms-OSS: the full feature list

The [README](../README.md) is the short version. This is everything, in
detail. Screenshots here are from earlier builds; the README has current ones.

- [The Backrooms](#the-backrooms)
- [Doors out: the Field and the Dead Mall](#doors-out-the-field-and-the-dead-mall)
- [Side levels](#side-levels)
- [What lives here](#what-lives-here)
- [Rendering](#rendering)
- [Multiplayer](#multiplayer)
- [Controls and settings](#controls-and-settings)
- [Sound, music and assets](#sound-music-and-assets)

## The Backrooms

### One infinite, seamless world

Minecraft-style chunk streaming: chunks are generated nearest-first on
background threads and uploaded under a strict per-frame time budget, so you
never see the world being built and there are no loading screens. Generation
is a pure function of the seed, so any seed can be shared.

Large meandering regions turn the Lobby into the other levels. Borders always
have doorways, so everything connects:

- **Level 0 - The Lobby.** Yellow wallpaper, damp carpet, the hum. Scattered
  outlets, light switches and vent grilles low on the walls, empty mounts
  where something once hung, indents in the carpet where furniture stood,
  rows of archways, plastic bins and buckets against the walls.
- **Level 37 - The Poolrooms.** Tiled halls of still water: round tiled
  columns, arched colonnades, chrome pool ladders, skylights and a dark-green
  waterline band. Somewhere off through the tiles you can always hear people
  you never find.
  ![Poolrooms](screenshots/tiled_baths.jpg)
- **Sun galleries.** Long flooded halls in the Poolrooms lined with tall
  frosted windows. Sunlight is traced through the windows into the lightmap
  (crisp window-shaped patches on the pool floor, with caustics), plus soft
  god rays and a coved ceiling.
  ![Sun gallery](screenshots/sun_gallery_rays.jpg)
- **Level 1 - Habitable Zone.** A damp, 6 m high warehouse: painted
  concrete-block walls with a faded, flaking green dado and damp wicking up
  from the floor, puddles on the slab, orange pallet racking stacked with
  cartons, crates left in the aisles, old warm fluorescents that flicker,
  a dusty haze.
- **Level 2 - Pipe Dreams.** Cramped tunnels of pipes.
  ![Pipe Dreams](screenshots/pipeworks.jpg)
- **Level 0.1 - The Unlit Halls.** Pitch black. Bring your torch.
- **The Car Park.** The first floor down (B1) is mostly an underground car
  park: low concrete ceilings and beams, banded columns stencilled with bay
  numbers (not always in order), painted bays and lane arrows, oil stains,
  wheel stops, bare tube lights, and cars left under dust covers. Now and
  then one isn't: you can open its doors, sit in the driver's seat, switch on
  the dome light and turn the key that's still in it (dashboard, headlights
  and tail lights come on; no driving). The wrecked ones further out have a
  flat battery. Further down there is a car park now and then.

### Floors above and below

Now and then a grey steel door in the wallpaper opens onto a concrete
stairwell. Go down and the floors get older and darker (more pipes, more
unlit halls); go up and they're emptier, more like offices. Every floor has
its own layout, floor numbers are stencilled on the landings (B1, B2...
below), and there's no loading screen: the shaft is identical on every
floor, so the next floor is swapped in while you're between landings.

### A copy that gets worse

The Lobby imitates an ordinary office building, and near where you start it's
a convincing copy. Walk further out (or up or down a floor) and the imitation
slips: exit signs that read EIXT or TIXE, door plaques like ROOM -1 or STAFF
OLNY, doors with no doorway behind them and the handle on the hinge side,
stairs that climb straight into the ceiling, a clock with thirteen hours and
no hands, outlets with three slots, switches upside down or out of reach,
landings with the wrong floor number. Far out, things have come loose: bins
sunk into the carpet or half inside the walls, a bucket stuck upside down in
the ceiling, doors half under the floor or sticking sideways out of a wall.

### Ways through

- **Sodden carpet.** Now and then a dark, sodden patch: the floor under it is
  rotten through, and if you step on it you fall through the dark and land
  somewhere far off in the Lobby.
- **Thin places.** Rare spots where the wallpaper seam doesn't quite line up:
  lean into one and you noclip right through it, out of this part of the
  Lobby entirely.
- **Trails to the doors.** Earlier wanderers marked the way along the real
  route through the maze, up to about twenty-five rooms out: sky-blue painted
  arrows with a little sun lead to the Field, red marker arrows with a music
  note lead to the mall. Closer in, dry leaves and grass blown in from the
  Field, or receipts, ticket stubs and a shopping bag from the mall, pile up
  thicker the nearer you get, and you can hear wind or muffled music through
  the door from about thirty metres.

## Doors out: the Field and the Dead Mall

### Level 10 - The Field

Somewhere on the walls of the Lobby there are rare sky-blue doors with
daylight leaking under them. Walk through one and you're standing in an
endless meadow on a summer afternoon, in the inflow of a tornadic supercell,
and the door behind you is gone.

Under a dark green-grey storm light the rain-free base hangs over you with
its wall cloud turning slowly 6 km off. A tornado comes down from it: it
forms, stands for minutes as a cone, ropes out and lifts, and a new one forms;
it drifts across the far fields and never comes for you, however far you
walk. The rain core stands beside it as a grey curtain, the horizon under the
base glows, and sunlight falls on far fields where the sun gets under the
storm. Rain bands sweep over behind a gust front, lightning strikes with its
thunder arriving at 343 m/s, and one wind field (inflow, gusts running
through the grass as waves, the cold outflow) drives the grass, the rain's
slant, the sky's scud and the sound.

Everything is in real units through the physical camera (L.U.C.I.D.), and
nothing is raymarched at run time. On High, Max and Realistic the grass is
real: a few hundred thousand instanced blades around you, bending with the
wind, wet in the rain, parting as you walk; lower presets keep a shaded lawn.
The only way back is another lone door standing somewhere out in the grass.
The whole design, with its meteorological sources, is in
[FIELD_STORM.md](FIELD_STORM.md).

### The Dead Mall

Some doors are different: bronze-framed frosted glass, warm light behind it
and muffled music on the other side. It opens onto a shopping mall that closed
years ago, about 240 m end to end and three floors high: galleries with glass
balustrades on each side of an atrium that runs the whole length under a glass
vault, shuttered stores on every level (some still lit inside), an arcade with
its screens still on, a leaking roof, dead palms, a dry three-tier fountain at
the bottom of a 15 m atrium under a pyramid skylight, a cafe row, a food
court, a department store at the far end.

The escalators in the Fountain Court still run and carry you up; the glass
lift still works (call it from any floor, choose a floor inside, it chimes
when it arrives), and *Fountain Court* still drifts from the ceiling
speakers. Every prop and section is built in Blender from code
(`tools/blender/mall_props.py`, `mall_kit.py`) with the lighting baked by
Cycles into a lightmap per section, so it looks rich but costs a phone almost
nothing to draw.

The Dead Mall has no one in it.

## Side levels

Self-contained places, reached from rare entrances in the Backrooms or from
each other, each with its own title card. They are built one per author, in
their own files (`scripts/world/levels/<id>_level.gd`, `assets/levels/<id>/`);
the framework and the rules for building one are in
[scripts/world/levels/README.md](../scripts/world/levels/README.md).

- **Level 2.1 - The Crawlspace.** *"Hot air. Sheet metal. No room to turn
  round."* Reached through vents low in the walls of the Lobby and Pipe
  Dreams. The supply trunk above an office floor's suspended ceiling:
  galvanised duct 36 x 30 in clear, tees, mitred elbows with turning vanes
  (one torn half out, so you can get round), an insulated run, a damper with
  a fan behind it, and eggcrate registers in the duct floor looking down into
  empty offices that are still lit. You crawl the whole way, by torchlight.
  The sheet metal pops as warm air comes through, something crawls in the
  parallel duct keeping pace with you, and a pale hand pulls back round a
  bend ahead. The way out is the return grille at the far end: push it out
  and drop through the ceiling onto the Dimming Floor.
- **Level 6.1 - The Dimming Floor.** *"The lights go out behind you. Don't
  look back."* Reached from the Crawlspace, or through a SUITE 400 door on
  the upper floors. One floor of an open-plan office after hours: 48
  workstations, a copier down the spine, black glass all round, ninety
  troffers in fifteen switched banks lit at their real output. The lighting
  panel only believes you're there while you keep still: walk, and the banks
  behind you go out one after another; stop, and they come back, each time a
  little closer to you, leaving a dark gap behind you, and in the gap
  something stands that's never there in the light. The way out is the stair
  door in the west wall.
- **Level 1.1 - The Stacks.** *"Records nobody will ever ask for. The shelves
  move on their own."* Reached through an ARCHIVE door in the Habitable Zone.
  A records centre's storage floor: five storage bays and a sorting room off
  two service corridors, every bay filled wall to wall with mobile shelving
  on floor rails. The open aisles are the only ways through, and the ranges
  roll by themselves: the frames creak, the handles spin, and the carriages
  roll together until they meet with a clunk. Stand in a closing aisle too
  long and it shuts on you, though the warning always leaves time to walk
  out, and a bank always has an aisle open. Range cards and floor plans (one
  of them an old revision) are what you find your way by. In the dark bay
  something knocks from inside the shut shelving, keeping pace with you. Two
  ways on: the exit, or STAIR 2, down.
- **Level 4.1 - The Endless Stairwell.** *"B2. B3. B4. It doesn't stop."*
  Reached through the Stacks' STAIR 2, or a STAIRS door on the car park
  level. A concrete service stair in a painted block shaft, going down round
  an open well. The floor numbers keep counting and stop making sense (B12,
  B14, B27 twice, B112...), the lights get fewer the deeper you go, a door
  slams somewhere below, footsteps come up toward you and stop a flight and a
  half short, and a hand rests on the guard rail two floors down, always two
  floors down. Nothing catches you: this is the dread level. Going back up is
  honest: every flight you went down is a flight to climb. At the bottom the
  stair runs down into black water, which leads on to *Level 4.2 - The
  Flooded Basement* (not built yet: for now a placeholder room).
- **Level 12.1 - The Blue Hour.** *"Every light in the city is on. There is
  nobody left to have switched them on."* Reached through a ROOF door on the
  upper floors. An endless modern city stopped in the middle of a stormy
  night: every street lamp on, thousands of lit windows, signals cycling
  through green, yellow and red for nobody. You come out on a six-storey
  brick roof at a crossing and can walk down the fire stair to the street.
  An overcast lit orange-grey from below by the city, the tower tops lost in
  its scud, rain in heavy bursts, lightning far off and its thunder. The
  testbed for L.U.C.I.D.'s city-scale lighting (see [LUCID.md](LUCID.md)).

**Registered but not built yet** (each is a placeholder room with its name on
the wall until someone builds it): The Drained Reservoir, The Atrium, Ward 0,
The Surveillance Floor, The Metro Station, and The Flooded Basement.

## What lives here

All of it can be turned off in Settings (Entities), and the jumpscares on
their own (Jumpscares).

- **In the Lobby** something is walking, but you'll only ever hear it: heavy
  shoes on the damp carpet somewhere behind the walls (a heel and sole you can
  tell from your own steps, the hum dipping while it walks), coming your way,
  faster if you've been running, stopping to listen when you stand still, and
  never closer than the next room.
- **The Lining** lives behind the wallpaper of the Unlit Halls. You only ever
  see its shape pressing out through the paper, and it only moves when you
  aren't looking. It's drawn by the wallpaper shader itself (a baked height
  map bends the wall's normals, shading and pattern), so it costs almost
  nothing.
- **Someone too tall** stands under the last working lights at the far end of
  a hallway in the Unlit Halls. It's only ever there when you turn around, and
  it's gone when your flashlight reaches it.
- **Something pale on all fours** in the Unlit Halls, that you only see in
  your flashlight: while you aren't looking it creeps closer through the dark,
  in the beam it scuttles off, and if it reaches you it lunges with a shriek,
  leaving you winded and your torch knocked out.
- **The Attendant** walks the car park's lanes: well over two metres tall,
  thin, long-armed and pitch black, a shape you see against the tube lights
  and lose in the dark, whose footsteps and growls you hear long before you
  see it. If it sees you (a torch makes you easier to see, crouching harder)
  or hears you (running, a car door slamming, an engine starting) it comes
  for you, fast, and if it catches you it's in your face, and you're
  somewhere else. Lose it and it searches, then gives up. The cars are where
  you hide: sit in one with the doors shut and the lights off and it can't
  see you. It may look in through the window before it leaves, but if it saw
  you get in, it opens the door.
- **In the side levels**: whatever stands in the Dimming Floor's dark gap,
  the knocking in the Stacks, the hand in the Crawlspace and on the
  stairwell's rail.

## Rendering

The game runs on Godot's **Mobile** renderer on phones (falling back to
OpenGL ES 3 / Compatibility on devices without good Vulkan support). Desktop
builds (Linux, Windows) use **Forward+**, which adds SSR, SSAO, SSIL bounce
light, volumetric fog, SMAA, and optionally **VoxelGI** (Settings → Graphics →
Experimental: real-time bounce light from the flashlight and nearby fixtures).

### Graphics presets

Potato, Low, Medium, High, Max and **Realistic**. The game picks one on first
launch from the device, and an optional watchdog lowers it if the frame rate
drops.

**Realistic** is the game's own look, made to be affordable on phones (it
costs about what Medium does): **L.U.C.I.D.** lighting (Light-Unit Calibrated
Indirect & Direct, [LUCID.md](LUCID.md)). Every fixture gives off its real
luminous flux, the bake works out illuminance in lux with bounce light
carried through all bounces, surfaces reflect it by measured albedos, and a
physical camera (metered exposure in EV100, white balance in Kelvin, AgX)
turns it into an image. Lamps flicker or die without a rebake (their bounce
with them), a probe grid lights entities, players, props and cars, and
glossy floors mirror the lights. On top: photographed CC0 materials
(`assets/textures/`) with real wear, contact shadows and real trim geometry
(skirting boards, door casings, the ceiling's T-bar grid, light fittings).
The heavy work happens on the world threads when a chunk is built; at draw
time it costs close to plain textured rendering. On a desktop it renders at
full resolution with MSAA 4x.

### Lighting at mobile cost (all presets)

Each fixture's light is baked into per-pixel lightmaps as the chunk
generates, on worker threads: direct light with wall occlusion through
doorways, coloured bounce light, contact shadows. The nearest visible fixtures
also get real-time lights for moving highlights on tiles, puddles and water.
Bloom, fog, filmic tonemapping, mirror-like water reflections of the ceiling
lights, underwater caustics, glossy puddles, soft light halos and haze that
imitate volumetric fog on the Mobile renderer, and a flashlight with optional
real-time shadows. Faulty tubes flicker, and their buzzing is synced to the
flicker.

### Only what you could see is drawn

The world is a maze of rooms, so most of what's loaded is behind walls. A few
times a second, rays are cast across the room grid from around you (on a
worker thread) and only the chunks they reach are drawn, typically a third of
those loaded. This is the game's own culling, not the engine's occlusion
culling, which 32-bit Android builds don't have.

### Interactive water

A GPU ripple simulation around you (wakes as you wade, rings and droplets
when you jump in, drips from the ceiling), plus real-time planar water
reflections in the Poolrooms.

### Camera options

- **Body cam** (Settings → Graphics): a chest-mounted wide-angle camera like
  a police body camera. The view is rendered 128 degrees across and bent into
  a fisheye (middle a little enlarged, edges squeezed and curved, corners
  darker; `shaders/eye_lens.gdshader`), from about 24 cm below your eyes; in
  the rain, drops land on its window. Off gives the classic camera and its
  field-of-view slider.
- **Found footage camera** (any preset): the picture is reprocessed like a
  real cheap camera's, so it reads as recorded footage. *Phone camera*:
  over-sharpening, grain that grows in the dark, compression blotching, auto
  exposure that lags and hunts, white balance drift, handheld shake, REC and
  a running timer. *Camcorder (tape)*: soft picture, colour bleeding, faint
  interlace, lifted blacks, tracking glitches and a date stamp.
- **PS1 style**: low-res pixels, wobbly vertices, dithered colour.

## Multiplayer

**LAN, 1-4 players.** Host a new or saved game and friends on the same Wi-Fi
join at any time: hosts are found automatically, or join by IP. Everyone is a
hazmat-suited player (a skinned, procedurally built model with fabric
creases, gloves, boots, a chest torch and a suit number you choose);
movement, crouching, jumping and flashlights are synced and smoothed, and
footsteps are positional.

Joining players appear next to the host, and a hand-held radar (R / RADAR
button) shows where everyone is, with their suit numbers: a bright blip for
someone where you are, a faint one marked ▲1 / ▼2 for someone that many
floors up or down (the floors share one plan, so the stairwells line up), and
just their number with where they are when they're somewhere else entirely.
The Field, the Dead Mall and each side level behind a given door are the same
for everyone who takes that door, so you can go through together. You see
others only where you are; seated players sit in their car. The world is
generated identically from the seed on every device, so nothing but the seed
and player states goes over the network. The entities are personal: each
player sees their own.

## Controls and settings

- **Touch**: a floating joystick, drag-anywhere look, and RUN / CROUCH / JUMP
  / LIGHT / pause buttons. Every button can be moved and resized in the
  layout editor, with adjustable opacity and sensitivity.
- **Keyboard and mouse** (including on Android): mouse capture, WASD, fully
  rebindable keys and mouse buttons.
- **Gamepads**: sticks for move and look, rebindable buttons, full menu
  navigation.
- On-screen controls hide automatically while you use a keyboard, mouse or
  gamepad, and come back when you touch the screen.
- **Movement**: walk, stamina-limited sprint, crouch, crawl (crouch into a gap
  lower than a crouch and you go flat), jump, wading through pools and
  climbing out of them, with head bob and per-surface footsteps.
- **Settings**: graphics preset, render scale with FSR, anti-aliasing, view
  distance, frame rate cap, body cam, field of view, brightness, bloom, water
  reflections and ripples, rain, found footage, film grain and vignette, lens
  effects, halos, flashlight shadows, head bob, entities, jumpscares, reduce
  flashing (softer, rarer lightning), volumes and sensitivities.
- **Autosave and continue**, in the side levels too.

## Sound, music and assets

Most of the game is made by its own code. The Backrooms' wallpaper, carpet,
ceiling tiles, pool tiles, concrete and grass are procedural shaders (the
Realistic preset adds photographed CC0 textures), the Field's sky, storm and
grass are procedural, and the Dead Mall and the side levels are modelled in
Blender from scripts in `tools/blender/`. Most sound effects (fluorescent hum,
room tone, water, wind, footsteps per surface, distant noises) are
synthesized at startup or by scripts in `tools/`. The music (*Empty Hours*,
and the mall's *Fountain Court*) is composed and rendered by
`tools/music/compose.py` and `fountain_court.py`; the rendered OGGs are
included so building needs no Python. All names, levels, creatures and text
are this project's own.

Third-party assets are all **CC0** (public domain), each listed with its
source page:

| What | Source | Listed in |
| --- | --- | --- |
| Carpet, wallpaper and ceiling tile photo textures | ambientCG | `assets/textures/LICENSE.md` |
| The car park's covered car and SUV | Poly Haven ("Covered Car"), 1DInc on BlendSwap ("Generic SUV ZYX0") | `assets/garage/LICENSE.md` |
| The entities' bodies and walk / run clips | Innerscene Free Parts Library (from MakeHuman CC0 assets) | `assets/entities/LICENSE.md` |
| The Poolrooms' far-off voices | Freesound (two CC0 field recordings) | `assets/audio/pool/LICENSE.md` |
| The entities' screams, growls, breathing, footsteps, your heartbeat | Freesound (CC0) | `assets/audio/entities/LICENSE.md` |
| Side level textures | ambientCG, Poly Haven | `assets/levels/<level>/LICENSE.md` |
| The Crawlspace's sheet metal, duct and fan sounds | Freesound (CC0) | `assets/levels/crawlspace/LICENSE.md` |
