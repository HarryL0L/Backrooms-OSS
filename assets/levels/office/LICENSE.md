# The Dimming Floor: third-party assets

Every third-party asset below is **CC0 1.0** (public domain dedication),
checked on the asset's own page on 2026-11-10 (each page reads "CC0
license, making them free to use without..."). Everything else in this
folder is made by this project's own scripts and needs no entry:

- the GLB kits and lightmaps (`tools/blender/levels/office.py`, the shell,
  ceiling and panel systems modelled in code from the dimensions in
  SPEC.md),
- the furniture (`office_furniture.glb`, `textures/furniture_*`, made by
  `tools/blender/levels/office_furniture.py --atlas`): the task chair,
  monitor, keyboard, phone, baskets, lateral file, copier, printer and
  recycling tote are modelled in code and textured by baking the CC0
  ambientCG materials below into one atlas; the mobile pedestal is baked
  from the Poly Haven scan below (see "Models"); the key, keypad and panel
  decals are drawn by the script,
- the composites and generated textures (`carpet_*` quarter-turn layout,
  `blinds_diff`, `lens_diff`; `office.py --textures`),
- every sound in `audio/` (synthesised by `office.py --sounds`, see SPEC.md
  "Sound"; placeholders until real CC0 recordings can be fetched),
- `office_lit.gdshader(inc)`, a modified copy of the project's own
  `shaders/level_lit.gdshaderinc`.

## Textures (ambientCG, "Creative Commons CC0" on each page)

Downloaded as the 1K JPG packs. Changes common to all: colour rescaled so
its linear mean equals the albedo in SPEC.md (and tinted), resized to 512 px
(roughness 256 px), NormalGL used as the normal map.

| Used as | Asset | Author | Page | Changes |
| --- | --- | --- | --- | --- |
| `carpet_*` | Carpet 012 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Carpet012 | dark blue-grey; laid out as 2 x 2 tiles, alternate tiles turned 90 degrees (quarter-turn carpet tiles), normal map turned with them |
| `ceiling_tile_*` | Office Ceiling 001 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=OfficeCeiling001 | none beyond the common changes (6 tiles per repeat = 2 ft grid) |
| `wall_paint_*` | Painted Plaster 017 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=PaintedPlaster017 | warm off-white |
| `panel_fabric_*` | Fabric 030 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Fabric030 | blue-grey panel fabric |
| `laminate_*` | Wood 049 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Wood049 | desaturated to a grey-beige laminate |

Added 2026-12-07 for the furniture atlas (`furniture_*`), each page checked
that day ("Creative Commons CC0 license"). Changes: colour turned grey and
scaled to the albedo in `office_furniture.py` (MATS), tiled at a real size
and baked (Cycles) with the piece's own ambient occlusion into the atlas;
normal and roughness baked alongside.

| Used as | Asset | Author | Page |
| --- | --- | --- | --- |
| chair upholstery | Fabric 031 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Fabric031 |
| black / blue plastic (chair base, monitor, keyboard, phone, baskets, tote) | Plastic 012 B | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Plastic012B |
| light grey plastic (copier, printer) | Plastic 018 A | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Plastic018A |
| powder-coated steel (lateral file, printer stand, chair mechanism) | Metal 027 | ambientCG (Lennart Demes) | https://ambientcg.com/view?id=Metal027 |

## Models (Poly Haven, CC0)

| Used as | Asset | Author | Page | Licence (checked 2026-12-07) |
| --- | --- | --- | --- | --- |
| the mobile pedestal under every worksurface | Metal Office Desk | Poly Haven (Ulan Cabanilla) | https://polyhaven.com/a/metal_office_desk | CC0 1.0 Universal ("CC0 1.0 Universal - public domain dedication, no attribution required" on the page) |

Changes: the 1k glTF's east three-drawer pedestal (its carcass, drawers,
handles and legs) baked high-to-low (Cycles: colour, normal, roughness,
with ambient occlusion) onto a 62-triangle stand-in, turned to face the
chair and scaled to a 15 x 22 x 27.5 in pedestal; the rest of the desk is
not used.

Looked at and not used: Poly Haven drawer_cabinet (a wood and black-steel
home shelf unit, not office furniture), Television_01 / television_02 (TVs,
not computer monitors), plastic_monobloc_chair_01 (a garden chair). Poly
Haven has no swivel chair, copier, filing cabinet or panel system.

## Figure

What stands in the dark is the project's CC0 MakeHuman body
(`assets/entities`, see `assets/entities/LICENSE.md`) through `EntityBody`.
