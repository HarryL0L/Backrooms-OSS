# Hazmat suit: sources and licences

The player suit (`hazmat_suit.glb`, `hazmat_alb.jpg`, `hazmat_nrm.jpg`) is
made by `tools/blender/hazmat_suit.py`.

- The suit, hood, mask, filters, gloves, tape, belt, pouch, torch and warning
  patch are modelled from scratch in that script. No downloaded geometry is
  used for them.
- The patch artwork (an amber field, a black diamond, a drop over a broken
  line and blocks of text bars) is drawn by the script. It is an original
  design: it uses no biohazard trefoil and no other standard symbol artwork.
- Only the boots and the surface textures come from outside, listed below.
  All of them are **CC0 1.0** (public domain,
  https://creativecommons.org/publicdomain/zero/1.0/).
- Each licence was checked on the asset's own page on **2026-12-08**.
- None of this is Kane Pixels material, and no other hazmat suit model was
  used or looked at. The one on Sketchfab is not CC0.

| File(s) | Asset | Author(s) | Source | Licence | Checked | Changes |
|---|---|---|---|---|---|---|
| `hazmat_suit.glb` (boots), boot texels in both maps | Rubber Boots | L | https://polyhaven.com/a/rubber_boots | CC0 1.0 | 2026-12-08 | 2K glTF; scaled to the suit (x1.18 wide, x1.05 long/tall); decimated to 640 tris each for the game mesh; the full scan baked onto it (normal, AO, colour, roughness); green rubber recoloured black, mud kept |
| suit PVC in `hazmat_alb.jpg`, `hazmat_nrm.jpg` | Plastic 016 A | ambientCG | https://ambientcg.com/view?id=Plastic016A | CC0 1.0 | 2026-12-08 | 1K; tinted yellow, its mottling, roughness and normal detail tiled at real scale over the suit |
| gloves, mask facepiece, black plastic | Plastic 012 A | ambientCG | https://ambientcg.com/view?id=Plastic012A | CC0 1.0 | 2026-12-08 | 1K; darkened to black rubber; roughness and normal detail |
| duct tape, webbing belt, patch cloth | Fabric 030 | ambientCG | https://ambientcg.com/view?id=Fabric030 | CC0 1.0 | 2026-12-08 | 1K; tape tinted silver, webbing black; normal detail at two scales |

Considered but not used: Poly Haven's Old Gas Mask
(https://polyhaven.com/a/old_gas_mask, Michał Wiśniewski, CC0 1.0, checked
2026-12-08). It is a vintage hose mask with round eyepieces, so the
script models a modern full-face respirator instead.
