# Pants - texture map

Mapped while making "Cell Block Orange Pants" (Dec 2026). One material, diffuse **1024 x 1024**
(grey worn cargo pants), plus a normal map of the same size. The whole texture is one UV area
(the normal map has no flat background), so place details by coordinates.

Recipe: `references/recipes/cell_block_orange_pants.json` (run with `scripts/clothing.py`).

## Layout (texture +y = down the leg; top = waist, bottom = hem)
- **Belt / waistband:** rows **y 20-93** across the full width (belt loops included). Repaint it
  as a plain dark strap, keeping its relief.
- **Left half = front, right half = back.** Panels: x 25-270, x 290-575 (front), x 575-780,
  x 785-1000 (back). Seams between panels are visible on the default diffuse.
- **Back pockets:** x 645-720 and x 835-930, y 120-160. A number stencil centred at
  **(882, 232)**, size 46, sits on the back under a back pocket.
- **Side cargo pockets:** rects x 25-97 / y 413-542, x 493-625 / y 413-548, x 958-1000 / y 418-556.
  Rivets on their top corners look good.
- **Outer side of a front leg:** around **x 40-90, y 230-380** (between the front pocket curve and
  the cargo pocket). A vertical stencil there ("DOC", rotated -90°, centre (62, 300)) shows on
  the side of the thigh in game.
- **Knees:** about y 640-720 (front at x≈150 and x≈425). A stitched patch at
  x 110-222, y 592-708 lands on a front knee.
- **Hem:** y > 975. Fray / dirt there.
- There is a small tear in the default texture around x 400-480, y 600 - it stays visible.

## What worked
- Recolour keeping the original folds (strong shading: `strength 1.0, lo 0.55, hi 1.45,
  fine_abs 1.4` - the default pants diffuse is bright, so absolute grain works).
- Normal map = default normal + relief from patches/stitches/rivets (no green flip needed).
- Not yet verified: whether a stencil on the back reads mirrored. Ask for a back screenshot.
