# Sheet Metal Door - texture map

Mapped while making "Stray Cat Door" (pet-flap door). Default diffuse `metal_door_tier1_bc`:
**512 x 1024**, one material.

- **Both sides of the door use the same texture** - anything you paint appears on both faces
  in the same place (good for holes: a pet flap goes straight through).
- Top strip **y < 108** = handle, hinges and other small parts (red block in a colour test went
  to the handle). Leave it alone unless you map it.
- Door face: **y ≥ 108**, full width. Texture +y = down the door (top of the texture = top of
  the door).
- Lock / handle plate: **x > 392, y 505-705** (keep it bare metal looks good).
- The door in game is shorter/wider than the texture's 1:2: the texture is **squashed
  vertically by ≈ 0.86**. To look square in game, a shape must be ≈ 1.16x taller on the texture.
  Example: a pet flap 156 px wide needs ≈ 184 px height.
- **Transparency works** (Alpha Cutoff 0.5). Accepted Workshop skins for this door use
  transparent parts (e.g. "Fuselage Sheet Metal Door (Glowing) (Transparent) V2"), and an
  official Twitch-drop skin has a window. A see-through flap is fine to submit.
- Pet flap position that worked: frame x 178-334, y 788-972; opening x 200-312, y 816-948;
  keep a 9 px opaque hinge rod across the top of the opening so it reads as a flap.

## Normal / Specular
A normal map generated from a height map (frame raised, scratches as grooves) and a
spec/gloss map (RGB spec, A gloss) worked. Set Spec Color 255/255/255 so the map is not dimmed.
If the frame looks sunken instead of raised, flip the green channel of the normal map.
