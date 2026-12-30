# Collared Shirt - texture map

Mapped while making "Cell Block Orange Shirt" (Dec 2026). One material, diffuse **1024 x 1024**
(very dark default colour), normal map 1024 x 1024 with a flat (128,128,255) background, so
UV islands can be found automatically: `scripts/clothing.py ... --islands` writes the numbered
map. The shirt in game has rolled-up short sleeves.

Recipe: `references/recipes/cell_block_orange_shirt.json`.

## Islands (ids from `normal_islands()`; texture +y = down the body)
| id | part | box (x0-x1, y0-y1) |
|----|------|--------------------|
| 1, 2 | sleeves (shoulder cap at top) | 15-382 / 8-378, 394-763 / 56-436 |
| 1, 2 below **y ≈ 255** | the rolled-up sleeve band (seam at y≈250) | |
| 11 + 8 | **back** panel (8 = thin top strip above the yoke seam) | 4-423 / 438-1017 |
| 10 | front panel without buttons | 411-655 / 414-1020 |
| 9 | front panel with the button placket (placket x 660-702) | 658-926 / 404-1020 |
| 3 | collar | 875-1006 / 65-515 |
| 4, 5 | small collar-stand pieces | 790-845 / 104-373 |
| 12, 13 | cuffs of the rolled sleeves | 919-1020 / 530-1020 |

- Buttons on the default texture: **x 690, y 608 / 678 / 755 / 836 / 915**.
- Chest pockets that land on the chest in game: rects **492-606 / 585-700** and
  **722-836 / 585-700**, flap edge y 622. A name/number tape above the first one:
  496-602 / 552-576.
- Back: a big stencil centred **(212, 640)** size 130 plus a number at (212, 745) size 54 sits
  in the middle of the back below the yoke.
- Underarm grime: spots around (30/400, 650) on the back and (440/900, 650) on the fronts.

## What worked
- The default diffuse is almost black, so use **relative** shading (`strength 0.45, lo 0.8,
  hi 1.18`, no `fine_abs`): absolute grain from a dark texture gives ugly black streaks.
- Accepted shirt skins (Sergeant Shirt, Autumn Hunter's Shirt) paint pockets, flaps, name tapes
  and buttons directly on the texture - the mesh has no pockets. Do the same.
- Darker collar, cuffs, rolled band and placket make it read as a real shirt.
