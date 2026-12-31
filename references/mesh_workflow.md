# Model-based workflow (preferred)

Use the item's **3D model (.obj)** whenever the person can provide one. It replaces most of the
guessing and test rounds of the texture-only workflow:

- every texel's 3D position is known, so patterns are designed in 3D and stay continuous across
  UV seams (a stripe or contour line flows from receiver to grip to stock without breaking);
- parts are selected by where they are on the model ("faces above the sight tower, outside the
  post") instead of by rectangles on the texture - this also catches faces whose UVs sit far
  away from the obvious area (the AK rear leaf has faces near x 1019 on `main.png`);
- previews are rendered before anything goes into the game;
- text orientation is visible on the preview (no more mirrored labels).

First result (Dec 2026): AK "Topo" - designed and cut entirely from the model, looked the same in
game as in the preview, clean sight without remnants, in one round.

## Getting the model
The in-game Workshop editor exports it: **Workshop → the item → EDIT tab → `Download` button at the
top of the MATERIALS panel** (next to `Info` and `Import`). It saves the item's model as **.obj with
UVs** (object names like `ak47_Body_LOD0`, one per material). No extra tools needed.
The model is still Facepunch's asset, so:
- never commit `.obj/.fbx/.blend` files or renders of the bare model to a public repo or pack;
- only commit what you learned from them (coordinates, selection rules) in `references/models/`.
Before using a model file, check it is plain OBJ text (`file model.obj`).

Other slots worth knowing in the same editor: **Emission** (+ Emission Color) makes parts glow -
e.g. contour lines or a sight tip; **Occlusion** (+ scale) and **Normal Scale** exist per material.

## Steps
1. `scripts/mesh_preview.py --obj M.obj --list` - object names and bounding boxes
   (Rust exports: +y up; the AK's +z points to the muzzle).
2. `scripts/mesh_preview.py --obj M.obj --map OBJ=tex.png ... --uvcheck uv.jpg` - the magenta
   UV wireframe must sit exactly on the painted parts of each default texture. If it does not,
   the model is a different version or the mapping object→texture is wrong.
3. Design:
   - `scripts/mesh_pattern.py` - bake a 3D pattern (topo contours, wrapping bands, camo) into all
     textures at once, keeping the original wear;
   - or your own code on `meshlib.uv_position_map()` (3D position + normal per texel).
4. Parts: `scripts/mesh_select.py --profile y|z` to find heights/lengths, then a `--box=...`
   selection with `--show check.jpg` (magenta) and `--out mask.png`. Use `--shared drop`
   (default) for transparency so texels shared with other faces are not cut.
5. `scripts/mesh_preview.py ... --out preview.jpg [--view yaw,pitch,dist,tx,ty,tz,fov]` - send
   the preview with the textures. Then ask for in-game screenshots as usual (lighting, LODs and
   the editor can still differ).

Needs `pip install numba` (software rasteriser, no GPU).
