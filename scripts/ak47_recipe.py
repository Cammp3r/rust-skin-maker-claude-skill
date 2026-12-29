#!/usr/bin/env python3
"""Full AK47 skin from the four default diffuse textures (see references/models/ak47.md).

usage: python ak47_recipe.py --tex-dir defaults/ --out out/ \
          --colors "#F59A3C,#E81F47,#A93FA8,#0DABE8" [--base "#272a2d"] [--tip "#E81F47"]
defaults/ must contain barrel.png maggrip.png main.png stock.png (downloaded from the editor).
Writes, per material: <name>.png (standard sight) and, for main/barrel, <name>_cleansight.png
(rear sight leaf + front sight ears transparent -> Alpha Cutoff 0.5).
Coordinates assume default sizes (barrel/maggrip 512, main/stock 1024); other sizes are scaled.
"""
import argparse, os
import numpy as np
from skinlib import (load_rgb, save_rgba, recolor_base, stripe_band, parse_colors, hex_rgb,
                     islands, island_at, color_mask, grow, rect_mask)

REF = {'barrel': 512, 'maggrip': 512, 'main': 1024, 'stock': 1024}


def S(v, name, size):
    return v * size / REF[name]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--tex-dir', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--colors', default='#F59A3C,#E81F47,#A93FA8,#0DABE8')
    ap.add_argument('--base', default='#272a2d')
    ap.add_argument('--tip', default='#E81F47')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    base = hex_rgb(a.base)
    cols = parse_colors(a.colors)
    tex = {n: load_rgb(os.path.join(a.tex_dir, f'{n}.png')) for n in REF}

    # main: base + tapering band on both receiver panels
    m = tex['main']; sz = m.shape[1]; s = lambda v: S(v, 'main', sz)
    yy, xx = np.mgrid[0:m.shape[0], 0:sz]
    sticker = (xx - s(312)) ** 2 + (yy - s(528)) ** 2 < s(52) ** 2
    mo, det = recolor_base(m, base, 11, kill=sticker)
    mo = stripe_band(mo, cols, s(78), s(18), s(662), s(34), s(62), det=det, first_at_high_x=True)
    mo = stripe_band(mo, cols, s(324), s(24), s(660), s(34), s(62), xc1=s(312), det=det,
                     first_at_high_x=False)                      # left panel is mirrored
    save_rgba(mo, os.path.join(a.out, 'main.png'))
    alpha = np.ones(mo.shape[:2], np.float32)
    alpha[rect_mask(mo.shape, s(447), s(351), s(477), s(385))] = 0    # rear sight leaf
    save_rgba(mo, os.path.join(a.out, 'main_cleansight.png'), alpha)

    # maggrip, stock: base only
    for n, seed in [('maggrip', 21), ('stock', 31)]:
        o, _ = recolor_base(tex[n], base, seed)
        save_rgba(o, os.path.join(a.out, f'{n}.png'))

    # barrel: base + red post tip; clean sight = ears removed
    b = tex['barrel']; sz = b.shape[1]; s = lambda v: S(v, 'barrel', sz)
    bo, _ = recolor_base(b, base, 41)
    tip = rect_mask(bo.shape, s(104), s(36), s(118), s(58))      # post height runs along x, tip at x=104
    bo[tip] = hex_rgb(a.tip)
    save_rgba(bo, os.path.join(a.out, 'barrel.png'))
    lab, _ = islands(b)
    tower = island_at(lab, s(130), s(330))
    yy, xx = np.mgrid[0:b.shape[0], 0:sz]
    tape = grow(color_mask(b, 'blue'), 2)
    band = (yy >= s(356)) & (yy < s(428))
    ears = grow(tower & ~tape & (yy >= s(358)) & (yy < s(426)), 2) & band & ~tape
    alpha = np.ones(bo.shape[:2], np.float32); alpha[ears] = 0
    save_rgba(bo, os.path.join(a.out, 'barrel_cleansight.png'), alpha)
    print('done ->', a.out, '| ears px:', int(ears.sum()))
