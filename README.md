# rust-skin-maker

**English** · [Українська](README.uk.md) · [Русский](README.ru.md)

A [Claude](https://claude.ai) skill for making **Rust (Facepunch) Steam Workshop skins** together
with Claude - fewer prompts, fewer test rounds, cleaner results.

You work in Rust's built-in Workshop editor; Claude designs the textures. Claude can't see the
game, so the skill is built around getting from idea to finished skin in as few
"load texture → screenshot → fix" rounds as possible.

## Skins made with it

| [![Topo AK47](images/ak-topo.png)](https://steamcommunity.com/sharedfiles/filedetails/?id=3867482714) | [![AK Retro Stripe](images/ak-retro-stripe.png)](https://steamcommunity.com/sharedfiles/filedetails/?id=3865708996) |
|:---:|:---:|
| **[Topo AK47](https://steamcommunity.com/sharedfiles/filedetails/?id=3867482714)**<br>AK47 - deep slate with amber topographic contour lines, designed on the 3D model so they flow across the whole rifle; clean amber-tipped sight | **[AK Retro Stripe](https://steamcommunity.com/sharedfiles/filedetails/?id=3865708996)**<br>AK47 - anthracite with an 80s racing stripe and a red-tipped front sight |
| [![Cell Block Orange Shirt](images/cell-block-orange-shirt.png)](https://steamcommunity.com/sharedfiles/filedetails/?id=3866804272) | [![Cell Block Orange Pants](images/cell-block-orange-pants.png)](https://steamcommunity.com/sharedfiles/filedetails/?id=3866685094) |
| **[Cell Block Orange Shirt](https://steamcommunity.com/sharedfiles/filedetails/?id=3866804272)**<br>Collared Shirt - faded prison orange with painted chest pockets, a number tape and a stencilled DOC on the back | **[Cell Block Orange Pants](https://steamcommunity.com/sharedfiles/filedetails/?id=3866685094)**<br>Pants - worn prison orange with a knee patch, rivets and stencilled DOC / inmate number |

Also: AK Dark Spectrum, [Matcha Latte Coffee Can](https://steamcommunity.com/sharedfiles/filedetails/?id=3867093793). Made a skin with this skill? Open a PR and add it here.

## What's inside

- **`SKILL.md`** - the step-by-step method Claude follows: picking an idea, getting the default
  textures, mapping where parts sit on the texture, designing, checking in game, publishing.
- **Ready-made model maps** (`references/models/`) - exact texture coordinates for items that
  were already worked out, so nobody has to rediscover them:
  - **AK47** - receiver panels (incl. the mirrored left side), rear sight leaf, front sight
    ears, the sideways front post and how to give it a red tip, stock neck.
  - **Sheet Metal Door** - face/handle areas, vertical squash, transparency.
  - **Pants** - belt, front/back halves, pockets, knees, the side of the thigh, hem.
  - **Collared Shirt** - every UV island (sleeves, rolled band, back, fronts, placket, collar,
    cuffs), button positions, where chest pockets land.
- **Scripts** (`scripts/`, Python 3 + numpy, Pillow, scipy):
  - `jxr_to_png.py` - convert Windows HDR `.jxr` screenshots (Game Bar / Steam HDR) to PNG
  - `uv_islands.py`, `uv_grid.py`, `region_test.py` - texture-mapping tests
  - `recolor_base.py` - recolour a texture but keep scratches and grain, no halos at seams
  - `stripe_band.py` - clean, anti-aliased, tapering multi-colour stripes
  - `alpha_cut.py` - transparent cut-outs for the editor's Alpha Cutoff
  - `ak47_recipe.py` - a complete AK skin (base colour, receiver stripe, clean sight, red post tip)
  - `clothing.py` - clothing skins from a JSON recipe: fabric recolour that keeps the folds,
    pockets, patches, stencils, name tapes, buttons, rivets, dirt, bleach, plus a matching normal map
  - `meshlib.py`, `mesh_preview.py`, `mesh_select.py`, `mesh_pattern.py`, `ak47_mesh_sight.py` -
    **model-based workflow**: give Claude the item's `.obj` (editor → EDIT → **Download**) and it designs on the real 3D shape,
    selects parts in 3D (e.g. a clean AK sight with no remnants) and renders previews before you
    open the game (`references/mesh_workflow.md`)
  - `showcase.py` - clean store-style previews (512 icon, hero, gallery) rendered from the model
  - `workshop_manifest.py`, `workshop_upload.py` - **experimental**: publish straight to the Workshop via
    the Steamworks API from your own PC (e.g. with Claude Code), no editor needed
    (`references/workshop_upload.md`)
  - `package_skin.py` - zip the finished textures with an editor settings note
- **Publishing notes** and **what helps / hurts store acceptance**.

## Install

- **Claude app (claude.ai)**: download `rust-skin-maker.skill` from the
  [Releases](https://github.com/Cammp3r/rust-skin-maker-claude-skill/releases/latest) page (or zip
  this folder) and add it under your skills/capabilities settings, if your plan/organisation allows
  custom skills.
- **Claude Code**: copy this folder to `~/.claude/skills/rust-skin-maker/`.

Scripts need: `pip install numpy pillow scipy imagecodecs numba`

## How to use

Just tell Claude what you want, e.g. *"I want to make an AK skin: anthracite with a retro
racing stripe and a clean front sight"* or *"orange prison pants with dirt, patches and a
stencilled number"*. Claude will check the model map, ask you to download
the default textures from the editor, and build the files.

For an item that isn't mapped yet, Claude will send 1-2 test textures; you load them and send
screenshots. Please contribute the new map back (see below).

## Honest disclaimer

- This skill speeds up making a skin. It **does not guarantee** that Facepunch accepts it into
  the item store - only a few skins are picked each week.
- Don't use other people's art, logos, sports teams or characters.
- This repo contains **no Facepunch textures**. You download the default textures from your own
  Rust editor.
- Coordinates were mapped in December 2026; a Rust update can move things. If a recipe misses,
  re-run one test and update the map.

## Contributing

**This project is alive and will keep getting updates** - new item maps, recipes and fixes
after Rust updates. Right now the AK47, Sheet Metal Door, Pants and Collared Shirt are fully mapped (plus ready
clothing recipes in `references/recipes/`), but the
skill works for **any** item: Claude maps a new one with 1-2 test textures. You can help it grow
so everyone can make skins for more items.

Mapped a new item? Add `references/models/<item>.md` in the same format as `ak47.md`
(materials, sizes, part coordinates, orientation, what worked, what didn't) and open a PR.

## License

MIT - see [LICENSE](LICENSE). Rust is a trademark of Facepunch Studios; this project is not
affiliated with or endorsed by Facepunch or Valve.
