# How to make good 3D models for this game

This is the method behind the hazmat suit, the radar, the door kit, the mop bucket and the office furniture. Bad models almost always come from skipping steps 1, 4 or 7.

Examples to read before starting:

- `tools/blender/hazmat_suit.py`: a skinned character, high to low.
- `tools/blender/radar_device.py`: a hard-surface prop with a posed hand.
- `tools/blender/props_kit.py`: lathe, loft and sweep helpers, the bin, the bucket and the doors.

## 1. Look for a real CC0 model first; otherwise reference reality

1. Search Poly Haven (api.polyhaven.com) for a photoscan. Check that its own page says CC0, then log it in a LICENSE.md beside the asset with the name, author, URL and date checked.
2. If no scan exists, build the object yourself. Never build it from guesses:
   - Write down the real-world dimensions in the script as constants, in metres. Examples: a 3070 door is 0.914 × 2.134 m, a 35 qt mop bucket, a 30 L bin is 0.38 m tall.
   - List the parts a real one has: hinges, screws, parting lines, bumpers, seams, tape, labels.
   - The details that make it read as real are the small functional ones, not big shapes.
3. Never use or imitate Kane Pixels material. Sketchfab "Free Standard" and CC-BY assets are not allowed; only CC0 is.

## 2. Build with code in Blender, not with primitives in Godot

- Use Blender as a Python module, headless: `/tmp/claude-0/bpyenv/bin/python -I tools/blender/<name>.py <download dir> <out dir>`.
- Commit the script, so the model can be rebuilt and changed by editing constants.
- Build shapes the way real objects are made:
  - **Lathe** a profile for round things (bins, knobs, antennas, filter canisters).
  - **Loft** rings for tubes and limbs.
  - **Sweep** a section along a path for frames, handles and straps.
  - **Rounded rectangles with fillets** for cases and panels. Real objects have no perfectly sharp edges, so bevel every edge, even 1–2 mm.
- **Never** stack Godot BoxMesh, CylinderMesh or CapsuleMesh shapes to make an object. That is what makes models look like toys.

## 3. Make two versions: high poly and low poly

- The **high poly** has everything:
  - subdivision, bevels, screws, text and decals;
  - folds and creases: scripted displacement or a cloth simulation for fabric, a voxel remesh plus sculpt-by-script for organic parts.
- The **low poly** is the game mesh:
  - a clean mesh at the phone budget;
  - edge loops where it bends (elbows, knees, fingers) so skinning deforms well.

## 4. Bake the detail into textures

Bake from the high poly onto the low poly with Cycles on the CPU:

- normal map;
- ambient occlusion;
- curvature or cavity;
- a material-ID map.

Then build the albedo and roughness:

- Tile real CC0 PBR materials from ambientCG at real-world scale. For example Plastic016A, Plastic012A, Fabric030, Metal009, PaintedMetal005.
- Darken with the AO and cavity bakes.
- Add wear where it really happens: edges, by curvature; knees, boots and bumpers, by position.
- Smooth the curvature before using it as a wear mask, or noise turns into black streaks.

Pack everything into one atlas, 1024 px (2048 at most), with one material per model where possible.

## 5. Phone budgets (Android, Mobile renderer)

| Thing | Triangles | Draw calls |
|---|---|---|
| Small prop | ≤ ~1–2k | 1 |
| Door with frame | ≤ ~1.5k | 1–2 |
| Character | ~6–10k, plus import LODs | 1–3 |
| First-person item with hand | ~5k | 2–4 |

- Repeated props go in a MultiMesh with a visibility range.
- No real-time lights.
- No transparent glass on mobile; fake it in the shader.
- Check the APK size before and after.

## 6. Make it look right in Godot

- Light it like the world: use the level's probe or env light (see `hazmat_suit.gdshader` and `set_env_light`). An unshaded material looks fake.
- Convert colours to linear (sRGB to linear) when you set paint colours from code. Otherwise they come out washed-out or white.
- Check face winding: inward-facing frames disappear.
- Keep the existing API, bone names, animations, collisions and gameplay marks (chalk marks, tells, signs) working.

## 7. Review your own renders and fix what you find

Render before/after side-by-sides at 2400x1080 with the Realistic preset and body cam on. Run Godot under `flock /tmp/claude-0/godot.lock`. Then look for:

- **toy look:** too smooth, too clean, too saturated, sharp box edges;
- **wrong scale** against the player, a hand or a door;
- **clipping:** fingers or limbs through a surface, gaps between parts (hood and mask, shaft and boot);
- **stretching** at joints when posed: crouch, walk, raise;
- **normal-map seams**, black or blotchy bakes (lightmap or AO texel density too low), coloured specks from material-ID bleed;
- **unreadable** text or screens.

Fix each one, render again, and only then report: triangle counts, draw calls, APK size change, assets and licences, test results, and any honest weaknesses.
