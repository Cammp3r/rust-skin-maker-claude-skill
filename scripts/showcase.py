#!/usr/bin/env python3
"""Clean Workshop preview images from the 3D model: the item alone on a studio background (no game scene,
no UI), smooth shading, soft shadow - like the store tiles of accepted skins.

  python3 showcase.py --obj rifle-ak.obj --map ak47_Body_LOD0=main.png ak47_Barrel_LOD0=barrel.png \
      ak47_MagGrip_LOD0=maggrip.png ak47_stock_LOD0=stock.png --out previews/ --name topo
Writes:
  <name>_icon.png      512x512 Workshop preview / icon (under 1 MB, use as --preview for workshop_upload.py)
  <name>_hero.png      1024x1024 version of the same shot
  <name>_gallery_N.png 1920x1080 extra angles for the Steam page gallery
Options: --bg dark|light|"#RRGGBB" (+ optional --accent "#RRGGBB" glow behind the item),
         --yaw/--pitch for the hero shot (radians; default: side view, item's front to the right),
         --flip to mirror the side, --fill (how much of the frame the item fills).
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import load_obj, parse_map, load_rgba, render_pretty, fit_view


def hexrgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def background(W, H, style, accent=None):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
    if style == 'dark': c0, c1 = hexrgb('#3a3d42'), hexrgb('#141518')
    elif style == 'light': c0, c1 = hexrgb('#f2f2f0'), hexrgb('#b9bcc2')
    else: c0 = hexrgb(style); c1 = c0 * 0.35
    t = np.clip(r, 0, 1)[..., None] ** 1.3
    bg = c0 * (1 - t) + c1 * t
    if accent is not None:
        g = np.exp(-(((xx - W / 2) / (W * 0.33)) ** 2 + ((yy - H * 0.47) / (H * 0.22)) ** 2))[..., None]
        bg = bg + hexrgb(accent) * g * 0.35
    noise = np.random.default_rng(3).normal(0, 0.006, (H, W, 1))     # dithering, no banding
    return np.clip(bg + noise, 0, 1)


def compose(render, bg, shadow=0.55):
    H, W = render.shape[:2]
    a = render[..., 3]
    m = Image.fromarray((a * 255).astype(np.uint8))
    sh = np.asarray(m.filter(ImageFilter.GaussianBlur(W * 0.018))).astype(np.float32) / 255
    sh = np.roll(sh, int(H * 0.035), axis=0)                          # contact shadow below the item
    out = bg * (1 - shadow * sh[..., None])
    return out * (1 - a[..., None]) + render[..., :3] * a[..., None]


def side_yaw(V, flip):
    size = V.max(0) - V.min(0)
    base = -np.pi / 2 if size[2] >= size[0] else 0.0                 # look across the long axis
    return base + (np.pi if flip else 0.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obj', required=True); ap.add_argument('--map', nargs='+', required=True)
    ap.add_argument('--out', default='previews'); ap.add_argument('--name', default='skin')
    ap.add_argument('--bg', default='dark'); ap.add_argument('--accent')
    ap.add_argument('--yaw', type=float); ap.add_argument('--pitch', type=float, default=-0.06)
    ap.add_argument('--flip', action='store_true'); ap.add_argument('--fill', type=float, default=0.86)
    ap.add_argument('--no-gallery', action='store_true')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    V, T, O = load_obj(a.obj); pairs = parse_map(a.map)
    texs = [load_rgba(t) for _, t in pairs]; parts = [(O[o], i) for i, (o, _) in enumerate(pairs)]
    Vi = V[np.unique(np.concatenate([O[o][:, :3] for o, _ in pairs]))]
    yaw = a.yaw if a.yaw is not None else side_yaw(Vi, a.flip)

    def shot(yw, pt, W, H, fill):
        view = fit_view(Vi, yw, pt, 0.42, fill, W, H)
        r = render_pretty(V, T, parts, texs, view, W, H)
        return compose(r, background(W, H, a.bg, a.accent))

    hero = shot(yaw, a.pitch, 1024, 1024, a.fill)
    Image.fromarray((hero * 255 + 0.5).astype(np.uint8)).save(os.path.join(a.out, f'{a.name}_hero.png'))
    icon = Image.fromarray((hero * 255 + 0.5).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
    icon.save(os.path.join(a.out, f'{a.name}_icon.png'), optimize=True)
    print('wrote', f'{a.name}_hero.png', f'{a.name}_icon.png')
    if not a.no_gallery:
        for i, (dy, pt) in enumerate([(0.0, a.pitch), (np.pi, a.pitch), (0.55, -0.32), (np.pi - 0.6, -0.3)], 1):
            g = shot(yaw + dy, pt, 1920, 1080, 0.8)
            Image.fromarray((g * 255 + 0.5).astype(np.uint8)).save(os.path.join(a.out, f'{a.name}_gallery_{i}.png'))
        print('wrote 4 gallery images')


if __name__ == '__main__':
    main()
