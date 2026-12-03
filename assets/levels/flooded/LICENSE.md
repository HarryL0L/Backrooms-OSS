# The Flooded Basement: third-party assets

Every third-party asset below is **CC0 1.0** (public domain dedication),
checked on the asset's own page on 2026-12-03. The ambientCG pages read
"All assets are released under the Creative Commons CC0 license, making
them free to use without attribution - even in commercial circumstances.".
The Poly Haven pages list "License: CC0".

Everything else in this folder is made by this project's own scripts and
needs no entry:

- the four kits (`fl_stair.glb`, `fl_north.glb`, `fl_mid.glb`,
  `fl_south.glb`) and their lightmaps (`lightmaps/`). They come from
  `tools/blender/levels/flooded.py`, and all their geometry is modelled in
  code from the plan in `tools/blender/levels/flooded_layout.py`. B58's
  stair geometry is the Endless Stairwell's own code
  (`tools/blender/levels/stairwell.py`), and `fl_stair` uses the
  stairwell's textures (`assets/levels/stairwell/textures`, listed in
  `assets/levels/stairwell/LICENSE.md`).
- the 2 x 4 timber, the sodden carton and the shape in coveralls in
  `models/props.glb`, modelled in code by `flooded.py --props`.
- `textures/signs_diff.jpg`. It is drawn by `flooded.py --textures` with the
  Stacks' stroke lettering: no fonts, original wording, no brands (BOILER
  ROOM, ELECTRICAL ROOM, STORAGE, PUMP ROOM, DANGER HIGH VOLTAGE, STAIR 2,
  KEEP CLEAR, LP-3).
- the block joints in `cmu_*` and the rust mask in `metal_*`. These are
  procedural, drawn by `flooded.py --textures`.
- every sound in `audio/`. They are synthesised by `flooded.py --sounds`
  (noise shaped in the frequency domain, no tones). They are placeholders
  until real CC0 recordings can be fetched, because Freesound blocks
  automated access.
- the shaders:
  - `flooded_lit.gdshader(inc)`, a modified copy of the project's own
    `shaders/level_lit.gdshaderinc`;
  - `flooded_water.gdshader`;
  - `flooded_prop.gdshader`;
  - `flooded_spark.gdshader`.

No lore, names or imagery from any existing Backrooms work are used.

## Textures

They were downloaded as 1K JPG packs on 2026-12-03, the day their pages
were checked.

These changes apply to all of them:
- the colour is rescaled so its linear mean equals the albedo in SPEC.md;
- the image is resized (diffuse 256-1024 px, normal 512 px, roughness
  256 px);
- the OpenGL normal map is used.

| Used as | Asset | Author | Page | Licence | Changes |
| --- | --- | --- | --- | --- | --- |
| `cmu_*` (the painted block walls) | Painted Plaster 017 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=PaintedPlaster017 | CC0 1.0 | Warm grey (linear mean 0.40, 0.385, 0.35), 25 % of its colour kept. Procedural 8 x 16 in block joints are drawn into the colour, normal and roughness maps (running bond, tileable), with a per-block tone. |
| `slab_*` (the slab soffits, the floor under the water) | Concrete 034 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Concrete034 | CC0 1.0 | Grey-brown (linear mean 0.29, 0.28, 0.26), 30 % of its colour kept. |
| `metal_*` (doors, ducts, the boilers' casings) | Painted Metal 004 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=PaintedMetal004 | CC0 1.0 | Greyed to a dark green-grey (0.15, 0.17, 0.16), with Rust 009 blended in from the bottom through a low-frequency noise mask. |
| `metal_diff.jpg` (the rust in it) | Rust 009 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Rust009 | CC0 1.0 | Darkened to (0.10, 0.05, 0.025), masked as above. |
| `panel_*` (electrical enclosures) | Painted Metal 004 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=PaintedMetal004 | CC0 1.0 | ANSI 61 grey (0.36, 0.37, 0.36). |
| `cardboard_diff.jpg` (the sodden cartons) | Cardboard 001 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Cardboard001 | CC0 1.0 | Darkened by water (0.20, 0.15, 0.09), 80 % of its colour kept. |
| `coverall_diff.jpg` (the shape in coveralls) | Fabric 030 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Fabric030 | CC0 1.0 | Faded orange-brown canvas (0.30, 0.12, 0.04). |

## Models

They were downloaded from Poly Haven as glTF (1K) on 2026-12-03, the day
their pages were checked.

| Used as | Asset | Author | Page | Licence | Changes |
| --- | --- | --- | --- | --- | --- |
| `prop_chair` in `models/props.glb`, `models/prop_chair_diff.jpg` (a chair floating upside down) | Plastic Monobloc Chair 01 | Kuutti Siitonen | https://polyhaven.com/a/plastic_monobloc_chair_01 | CC0 1.0 | Decimated to 12 %, turned upside down; diffuse darkened (sodden). |
| `prop_bottle` in `models/props.glb`, `models/prop_bottle_diff.jpg` (floating jugs) | Plastic Bottle Gallon | Rahul Chaudhary | https://polyhaven.com/a/plastic_bottle_gallon | CC0 1.0 | Decimated to 10 %, laid on its side; diffuse darkened. |
