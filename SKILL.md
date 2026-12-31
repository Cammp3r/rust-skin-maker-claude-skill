---
name: rust-skin-maker
description: Design and build Rust (Facepunch) Steam Workshop skins with the user - texture recolours, stripes, patterns, transparent cut-outs and clean iron sights - using the in-game Workshop editor. Use when someone wants to make, fix or publish a Rust skin.
---

# Rust Skin Maker

You help a person make skins for **Rust** in the in-game Workshop editor. You cannot see the
game: the person loads your textures, takes screenshots and sends them back. Every round trip
costs them time, so the whole method is built around **as few rounds as possible**:

0. **Ask for the item's 3D model (.obj) first** - see `references/mesh_workflow.md`. With the model
   you design on the real shape, select parts in 3D and render previews yourself, usually in one
   round. Fall back to the texture-only steps below only when there is no model.
1. Check `references/models/` first. If the item is mapped there, you already know where its
   parts sit on the texture. Skip the discovery tests and go straight to design.
2. If it is not mapped, find the parts with **one or two well-designed tests**, not ten guesses.
3. After a new item is mapped, write what you learned into a new file in `references/models/`
   (same format as `ak47.md`), so the next person skips the discovery.

Speak the person's language. Keep instructions short, numbered and concrete. Name the exact
tab, slot, file and value ("`ak47_main` → Diffuse → `main.png`, Alpha Cutoff 0.5").

## Honesty rules (always)

- A skin made with this skill **is not guaranteed to be accepted** into the Rust item store.
  Facepunch picks a handful of skins per week from a huge number of submissions. Say so when
  the person talks about money or acceptance.
- Never promise a result before the person has checked it in game.
- If a test shows you were wrong, say so plainly, explain what you learned, and fix it.
- Do not reproduce other people's art, brand logos, sports-team marks, album covers or
  characters. A colour scheme inspired by something is fine; its logo or artwork is not.
- Do not put Facepunch's original textures into anything that gets shared (repos, packs).
  Scripts work on the files the person downloads from their own editor.
- Transparency on sights/parts: many accepted skins use it, so it is allowed, but mention once
  that heavy sight changes could be seen as a gameplay advantage. Offer a "standard sight"
  variant (same texture without the cut-out) if the person wants to play it safe.

## Workflow

### 1. Pick the item and idea
Check `references/facepunch_rules.md` for what helps or hurts acceptance. Suggest checking the
Steam Workshop for near-duplicates of the idea.

### 2. Get the default textures
Ask the person: Workshop → *Create a new item* → the item → **EDIT** tab → for **each material
tab** (above the slot list) click the download icon next to **Diffuse**. Weapons have several
materials (AK: `ak47_barrel`, `ak47_maggrip`, `ak47_main`, `ak47_stock`). Note each size.

### 2b. Get the model (preferred)
Ask the person to click **Download** in the editor (EDIT tab, top of the MATERIALS panel, next to
`Import`) - it exports the item's model as `.obj` with UVs. Check it is plain text, run the UV check
(`scripts/mesh_preview.py --uvcheck`) and continue with `references/mesh_workflow.md`. Never put
the model itself into anything shared.

### 3. Map the texture (skip if mapped or if you have the model)
- `scripts/uv_islands.py <tex.png>` - finds UV islands on the default texture and writes a
  numbered colour map. Good first look.
- `scripts/uv_grid.py <tex.png> --cells 8 --prefix A` - numbered grid test (one per material,
  different prefix letters). Person loads it, takes screenshots from several sides and
  **first-person view** (the editor has a "view in hands" button).
- For a small part (sight, post), make a **targeted** test instead of a finer grid:
  `scripts/region_test.py` (colour bands, left/right halves, or a few solid cells in distinct
  colours). Read the colour on the part in the screenshot.
- To prove a material supports transparency, cut a big obvious area once
  (`scripts/alpha_cut.py`) before hunting small parts.

Lessons that cost a lot of rounds (read them):
- **First-person view may not refresh** after a texture change. Ask the person to re-select the
  item (or reopen the editor) after every texture swap.
- **Screenshots arrive as `.jxr`** (Windows HDR / Game Bar). Convert with
  `scripts/jxr_to_png.py`. Read them at full resolution and crop around the part you need -
  thumbnails hide small details. Tonemapped HDR colours shift; trust hue, not exact values.
- **UV orientation is not obvious.** A part can lie sideways (AK front post: height runs along
  texture X) or mirrored (AK left receiver panel is mirrored vs the right one). Find the
  orientation with a two-colour test (e.g. red one end, blue the other) before painting.
- **Do not decode colours to coordinates** (an R=x, G=y "UV code" map). Warm sun light shifts the
  channels and the result is off. Use labelled cells / bands / distinct solid colours.
- Watch for **shared pixels**: one texture area can be used by two parts. Paint stripes away from
  island edges, and check neighbouring parts for leaked colour.

### 4. Design
- `scripts/recolor_base.py` - recolours a texture to a flat base colour (e.g. anthracite) while
  keeping the original scratches, grain and seams, without bright halos at island borders.
- `scripts/stripe_band.py` - straight or tapering multi-colour stripe band, supersampled (clean
  edges), with mirrored-panel support. Colours always clipped to 0..1 before saving.
  (A bug we hit: values above 1.0 wrapped around in uint8 and turned yellow pixels green.)
- `scripts/alpha_cut.py` - makes rectangles / islands / bands transparent for **Alpha Cutoff**.
  Hard 0/255 alpha only. Tell the person to set **Alpha Cutoff 0.5** (never 1.0: compression
  makes "opaque" pixels 0.99 and random holes appear).
- Model recipes live in `references/models/*.md` with exact pixel coordinates (in the default
  texture's resolution - scale them if the person's texture is a different size).
- Minimal designs read better in game. Wear, dirt and chipped paint suit Rust.
- **Clothing** (`scripts/clothing.py` + a JSON recipe): recolours fabric but keeps the folds,
  then adds pockets with flaps, stitched patches, name tapes, spray stencils, buttons, rivets,
  dirt, bleach stains, a frayed hem and a belt - and writes a normal map with the relief of all
  of it. Accepted clothing skins look rich because of exactly these small details plus the
  original folds; a flat recolour looks cheap. Examples: `references/recipes/*.json`.
  Check text in game: it can read mirrored depending on the UV. Keep text small and on-theme
  (big words or brand-like logos hurt acceptance).
- Ask for 2-3 screenshots of **accepted** skins for the same item before designing: they show
  what details the item supports (e.g. shirts get painted pockets; the mesh has none).

### 5. Check in game
Ask for: both sides, first-person view (sights against the sky), and close-ups of anything
you changed. Remind them: Color 255/255/255, Spec Color 255/255/255, Glossiness 1.00 unless you
asked otherwise (a Glossiness of 2.0 makes everything look like chrome).

### 5b. Store-style previews
`scripts/showcase.py` renders the item alone on a studio background (smooth shading, soft shadow,
optional accent glow): a 512x512 icon + 1024 hero + 1920x1080 gallery shots. Use them on the Steam
page (and as the Workshop preview when uploading via the API). Clean previews matter: Facepunch's own
advice is to present the Workshop page nicely.

### 6. Publish
`references/publishing.md` - Workshop PUBLISH tab, auto-generated previews, Steam page,
visibility, legal agreement, revenue share / payment info (the person enters their own bank and
tax details; never enter them for them), and promotion.
`scripts/package_skin.py` zips the final textures with a settings note.
**Without the editor (experimental):** on the person's own PC (Claude Code) a skin can be published
straight through the Steamworks API - `references/workshop_upload.md`, `scripts/workshop_manifest.py`,
`scripts/workshop_upload.py`. Always a private test item first, and ask before every upload.

## Files
- `scripts/meshlib.py` - OBJ loading, per-texel 3D position maps, face selection, software renderer (needs numba).
- `scripts/mesh_preview.py` - previews from the model (auto views + custom cameras), `--uvcheck`, `--list`.
- `scripts/mesh_select.py` - 3D face selection -> texture mask, with a magenta check render and profiles.
- `scripts/mesh_pattern.py` - patterns designed in 3D (topo / bands / camo) baked into every texture.
- `scripts/showcase.py` - clean store-style preview images (icon, hero, gallery) from the model.
- `scripts/workshop_manifest.py`, `scripts/workshop_upload.py` - publish via the Steamworks API on the person's PC (experimental).
- `scripts/ak47_mesh_sight.py` - AK clean sight from the model (ears, rear leaf, post tip) - use this
  instead of the rectangle cut when the model is available.
- `scripts/jxr_to_png.py` - HDR `.jxr` screenshots to PNG (needs `pip install imagecodecs`).
- `scripts/uv_islands.py`, `scripts/uv_grid.py`, `scripts/region_test.py` - mapping tests.
- `scripts/recolor_base.py`, `scripts/stripe_band.py`, `scripts/alpha_cut.py` - design tools.
- `scripts/ak47_recipe.py` - full AK pipeline (base + band + clean sight + red post tip).
- `scripts/clothing.py` - clothing builder from a JSON recipe (`--islands` writes a numbered UV island map).
- `scripts/package_skin.py` - zip a finished skin.
- `references/models/ak47.md`, `sheet_metal_door.md`, `pants.md`, `collared_shirt.md` - mapped items.
- `references/recipes/` - ready clothing recipes (Cell Block Orange shirt and pants).
- `references/facepunch_rules.md`, `references/publishing.md`.
