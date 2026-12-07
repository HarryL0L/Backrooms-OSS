# Props: sources and licences

Every model below is from Poly Haven and is **CC0 1.0** (public domain,
https://creativecommons.org/publicdomain/zero/1.0/). The licence was checked on
each asset's own page on **2026-12-07**. The rack paint texture is from
ambientCG, also CC0 (checked on its page the same day). None of this is Kane
Pixels material.

They were converted for phones by `tools/blender/props_polyhaven.py` (1K glTF
downloads, decimated, variants/LODs dropped, scaled to real size, origin on the
floor, maps packed: `_alb` = albedo × AO, `_nrm` = normal xy + roughness).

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
