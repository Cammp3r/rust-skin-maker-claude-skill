#!/usr/bin/env python3
"""Make parts of a texture transparent for the editor's Alpha Cutoff (set it to 0.5).

usage examples
  rectangle:   python alpha_cut.py main.png --out main_cut.png --rect 447,351,477,385
  island band: python alpha_cut.py barrel.png --out barrel_cut.png --orig barrel_default.png \
                   --island 130,330 --ymin 356 --ymax 428 --exclude blue --grow 2
  whole island (diagnostic: does this material support transparency at all?):
               python alpha_cut.py barrel.png --out t.png --orig barrel_default.png --island 130,330
Alpha is hard 0/255 only.
"""
import argparse
import numpy as np
from skinlib import load_rgba, load_rgb, save_rgba, rect_mask, islands, island_at, color_mask, grow

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('texture'); ap.add_argument('--out', required=True)
    ap.add_argument('--rect', action='append', default=[], help='x0,y0,x1,y1 (inclusive)')
    ap.add_argument('--orig', help='default texture for island detection')
    ap.add_argument('--island', action='append', default=[], help='x,y inside the island')
    ap.add_argument('--ymin', type=int); ap.add_argument('--ymax', type=int)
    ap.add_argument('--xmin', type=int); ap.add_argument('--xmax', type=int)
    ap.add_argument('--exclude', choices=['blue', 'red'])
    ap.add_argument('--grow', type=int, default=0, help='dilate cut (px) to kill thin outlines')
    a = ap.parse_args()
    img = load_rgba(a.texture)
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cut = np.zeros((h, w), bool)
    for r in a.rect:
        cut |= rect_mask(img.shape, *[int(v) for v in r.split(',')])
    if a.island:
        o = load_rgb(a.orig)
        lab, _ = islands(o)
        isl = np.zeros((h, w), bool)
        for s in a.island:
            x, y = [int(v) for v in s.split(',')]
            isl |= island_at(lab, x, y)
        lim = np.ones((h, w), bool)
        if a.ymin is not None: lim &= yy >= a.ymin
        if a.ymax is not None: lim &= yy < a.ymax
        if a.xmin is not None: lim &= xx >= a.xmin
        if a.xmax is not None: lim &= xx < a.xmax
        excl = grow(color_mask(o, a.exclude), 2) if a.exclude else np.zeros((h, w), bool)
        part = isl & lim & ~excl
        if a.grow:
            part = grow(part, a.grow) & lim & ~excl
        cut |= part
    alpha = img[..., 3].copy()
    alpha[cut] = 0
    save_rgba(img[..., :3], a.out, alpha)
    print(a.out, 'transparent px:', int(cut.sum()))
