# First-person radar: sources and licences

The first-person radar device (`radar_device.glb`, `radar_device_alb.jpg`,
`radar_device_nrm.jpg`) and the hand holding it (`radar_hand.glb`,
`radar_hand_alb.jpg`, `radar_hand_nrm.jpg`) are made by
`tools/blender/radar_device.py` (its `<out dir>/game` output). `*_alb.jpg` is
the albedo with the baked occlusion in it, `*_nrm.jpg` holds the OpenGL normal
in red and green and the roughness in blue (`shaders/radar_device.gdshader`).
The radar screen itself is drawn by `shaders/radar_screen.gdshader`.

- The device is an original design, the "OSKAVA PLR-7 proximity locator".
  The name, the model number and every marking are invented, and it is not
  modelled on any real product or brand. The case, bumpers, grips, bezel, keys,
  knob, antenna, LED, lanyard eyelet, battery door, latch and screws are all
  modelled from scratch in that script. No downloaded geometry is used.
- The lettering uses a 14-segment stencil alphabet that the script defines and
  draws itself. No font file is used. The key icons, bezel ticks and labels
  are drawn by the script as well.
- The mock radar screen the script draws for its previews matches
  `shaders/radar_screen.gdshader`; it is not used in the game.
- The glove, sleeve and tape follow the suit's own recipe in
  `tools/blender/hazmat_suit.py`: the same sizes, high-poly treatment and
  materials, re-posed here.
- Only the surface textures come from outside, listed below. All of them are
  **CC0 1.0** (public domain,
  https://creativecommons.org/publicdomain/zero/1.0/).
- Each one was checked on its own ambientCG page on **2026-12-08**. Each page
  states "All assets are released under the Creative Commons CC0 license".
- None of this is Kane Pixels material, and no such material was used or
  looked at.

| File(s) | Asset | Author | Source | Licence | Checked | Changes |
|---|---|---|---|---|---|---|
| case and door plastic in `radar_device_alb/nrm.jpg` | Plastic 018 B | ambientCG | https://ambientcg.com/view?id=Plastic018B | CC0 1.0 | 2026-12-08 | 1K-JPG. Its mottling sets the case colour variation, its scratches become pale scuffs and chipped paint, and its roughness and normal are tiled at real scale. Tinted dark olive. |
| rubber (bumpers, grips, keys, antenna, glove) in both atlases | Plastic 012 A | ambientCG | https://ambientcg.com/view?id=Plastic012A | CC0 1.0 | 2026-12-08 | 1K-JPG. Darkened to black rubber. Roughness and normal detail. |
| suit PVC (sleeve) in `radar_hand_*.jpg` | Plastic 016 A | ambientCG | https://ambientcg.com/view?id=Plastic016A | CC0 1.0 | 2026-12-08 | 1K-JPG. Tinted the suit's yellow, as in `assets/hazmat`. |
| duct tape (cuff) in `radar_hand_*.jpg` | Fabric 030 | ambientCG | https://ambientcg.com/view?id=Fabric030 | CC0 1.0 | 2026-12-08 | 1K-JPG. Tinted silver, as in `assets/hazmat`. |
