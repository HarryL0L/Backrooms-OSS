# Props: sources and licences

Every model below is from Poly Haven and is **CC0 1.0** (public domain,
https://creativecommons.org/publicdomain/zero/1.0/). The licence was checked on
each asset's own page on **2026-12-07**. The rack paint texture is from
ambientCG, also CC0 (checked on its page the same day). None of this is Kane
Pixels material.

They were converted for phones by `tools/blender/props_polyhaven.py` (1K glTF
downloads, decimated, variants/LODs dropped, scaled to real size, origin on the
floor, maps packed: `_alb` = albedo × AO, `_nrm` = normal xy + roughness).

The office bin, the mop bucket and the door kit are modelled from scratch by
script (`tools/blender/props_kit.py`: no downloaded geometry) and textured
with ambientCG materials, all **CC0 1.0**, each licence checked on the
material's own page on **2026-12-07** (rows below).

| File(s) | Asset | Author(s) | Source | Checked | Changes |
|---|---|---|---|---|---|
| `level1_props.glb` `box`, `boxlo`, cartons in `load_cartons*` | Cardboard Box 01 | Rahul Chaudhary | https://polyhaven.com/a/cardboard_box_01 | 2026-12-07 | decimated to 360 tris; low box (12 tris) baked from it in Cycles; atlased |
| `level1_props.glb` `crate` | Plastic Crate 02 | Fabi_G | https://polyhaven.com/a/plastic_crate_02 | 2026-12-07 | decimated to ~900 tris; opacity in the atlas alpha |
| `level1_props.glb` `chest` | Wooden Crate 02 | James Ray Cock, Jurita Burger | https://polyhaven.com/a/wooden_crate_02 | 2026-12-07 | decimated to ~1100 tris; atlased |
| `level1_props.glb` `shelf1`, wood of `pallet` | Steel Frame Shelves 01 | James Ray Cock | https://polyhaven.com/a/steel_frame_shelves_01 | 2026-12-07 | glTF scaled 0.1 to real size; decimated to 3000 tris; the pallet is built from boxes textured with its pine boards |
| `level1_props.glb` `shelf3` | Steel Frame Shelves 03 | Ulan Cabanilla | https://polyhaven.com/a/steel_frame_shelves_03 | 2026-12-07 | decimated to 3800 tris; both materials atlased |
| `level1_props.glb` `rack` | Worn Metal Rack | Luca B | https://polyhaven.com/a/worn_metal_rack | 2026-12-07 | decimated to 3600 tris; atlased |
| `level1_props.glb` `bag`, `baglo`, `load_bags*` | Cement Bag | PierreB3D | https://polyhaven.com/a/cement_bag | 2026-12-07 | decimated to 320 tris (96 for the low bag); atlased |
| `level1_alb.webp`, `level1_nrm.jpg` | maps of the seven assets above | as above | as above | 2026-12-07 | packed into one 2048 atlas |
| `wet_floor_sign.*` | Wet Floor Sign 01 | Fran Calvente | https://polyhaven.com/a/WetFloorSign_01 | 2026-12-07 | 228 tris, 512 px maps |
| `wall_clock.*` | Wall Clock | PierreB3D | https://polyhaven.com/a/wall_clock | 2026-12-07 | ~1100 tris; hands dropped; dial repainted with 13 hour marks (the Lobby's clocks are wrong on purpose) |
| `fire_alarm.*` | Fire Alarm | Slinc | https://polyhaven.com/a/fire_alarm | 2026-12-07 | ~900 tris, 512 px maps |
| `rack_paint_alb.jpg`, `rack_paint_nrm.jpg` | Painted Metal 008 | ambientCG | https://ambientcg.com/view?id=PaintedMetal008 | 2026-12-07 | 1K; packed normal + roughness; used on the code-built pallet-rack uprights and beams |
| `office_bin.glb`, `office_bin_alb.jpg`, `office_bin_nrm.jpg` | own model (about 30 L office bin with rolled rim and liner bag, 608 tris) | this project | `tools/blender/props_kit.py` | 2026-12-07 | textured with Plastic 018 B (bin) and Plastic 012 A (liner), below; 512 atlas |
| `mop_bucket.glb`, `mop_bucket_alb.jpg`, `mop_bucket_nrm.jpg` | own model (35 qt mop bucket on castors with side-press wringer, 812 tris) | this project | `tools/blender/props_kit.py` | 2026-12-07 | textured with Plastic 016 A, Metal 009, Plastic 006, below; 512 atlas |
| `door_kit.glb`, `door_kit_alb.webp`, `door_kit_nrm.jpg` | own models (hollow metal frames, steel / fire / wood / panel / stair leaves, hinges, levers, knob, push bars, closer, grille, sign plate, steps) | this project | `tools/blender/props_kit.py` | 2026-12-07 | textured with Metal 028, Painted Metal 005, Painted Wood 009 C, Metal 009, Plastic 006, Concrete 034, below; wired glass drawn procedurally; one 1024 atlas, alpha = paint mask |
| (bin) | Plastic 018 B | ambientCG | https://ambientcg.com/view?id=Plastic018B | 2026-12-07 | 1K download, cropped and scaled into the 512 atlas |
| (bin liner) | Plastic 012 A | ambientCG | https://ambientcg.com/view?id=Plastic012A | 2026-12-07 | as above, darkened a little for the black bag |
| (bucket, wringer) | Plastic 016 A | ambientCG | https://ambientcg.com/view?id=Plastic016A | 2026-12-07 | as above; faint scratches added from Plastic 018 B |
| (bucket axle, wringer; door hardware) | Metal 009 | ambientCG | https://ambientcg.com/view?id=Metal009 | 2026-12-07 | as above |
| (castors, handle grips; closer body, door seals) | Plastic 006 | ambientCG | https://ambientcg.com/view?id=Plastic006 | 2026-12-07 | as above |
| (steel frames and leaves: surface) | Metal 028 | ambientCG | https://ambientcg.com/view?id=Metal028 | 2026-12-07 | normal and roughness only |
| (steel frames and leaves: paint chips) | Painted Metal 005 | ambientCG | https://ambientcg.com/view?id=PaintedMetal005 | 2026-12-07 | used as a wear mask over the painted cells |
| (wood leaves) | Painted Wood 009 C | ambientCG | https://ambientcg.com/view?id=PaintedWood009C | 2026-12-07 | rotated to vertical grain |
| (steps) | Concrete 034 | ambientCG | https://ambientcg.com/view?id=Concrete034 | 2026-12-07 | as above |
