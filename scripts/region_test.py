#!/usr/bin/env python3
"""Targeted tests for small parts (sights, posts, ears). Start from a design or the default.

Modes
  bands  : colour horizontal bands inside an island (bright on the left half, darker on the
           right half) -> tells which y-range and which half a part uses.
           python region_test.py bands base.png --orig barrel.png --seed 130,330 --y0 276 --y1 444 --step 21 --exclude blue
  cells  : paint a few rectangles in very different solid colours -> which one is the part?
           python region_test.py cells base.png --rect 224,64,255,95 --rect 448,352,479,383 ...
  ends   : two-colour test to find the orientation of a part (red at one end, blue at the other)
           python region_test.py ends base.png --rect 104,24,153,92 --axis x
Output: <base>_test.png. Read the colour on the part in a full-resolution, cropped screenshot.
"""
import argparse
import numpy as np
from skinlib import load_rgba, load_rgb, save_rgba, islands, island_at, color_mask, grow

PALETTE = np.array([(1, 0, 0), (1, .55, 0), (1, 1, 0), (0, .86, 0), (0, 1, 1), (0, .24, 1),
                    (1, 0, 1), (1, 1, 1), (.6, 0, 1), (.5, .25, 0)], np.float32)


def rect(s):
    return [int(v) for v in s.split(',')]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['bands', 'cells', 'ends'])
    ap.add_argument('base')
    ap.add_argument('--orig', help='default texture (needed for bands: island + exclude masks)')
    ap.add_argument('--seed', help='x,y inside the island (bands)')
    ap.add_argument('--y0', type=int); ap.add_argument('--y1', type=int)
    ap.add_argument('--step', type=int, default=20)
    ap.add_argument('--split-x', type=int, help='x where the darker half starts (bands)')
    ap.add_argument('--exclude', choices=['blue', 'red'])
    ap.add_argument('--rect', action='append', default=[])
    ap.add_argument('--axis', choices=['x', 'y'], default='x')
    a = ap.parse_args()
    img = load_rgba(a.base)
    rgb, alpha = img[..., :3].copy(), img[..., 3]
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    if a.mode == 'bands':
        o = load_rgb(a.orig)
        lab, _ = islands(o)
        sx, sy = rect(a.seed)
        isl = island_at(lab, sx, sy)
        if a.exclude:
            isl &= ~grow(color_mask(o, a.exclude), 2)
        ys, xs = np.where(isl)
        split = a.split_x if a.split_x is not None else int(xs.mean())
        for k, y in enumerate(range(a.y0, a.y1, a.step)):
            m = isl & (yy >= y) & (yy < y + a.step)
            c = PALETTE[k % len(PALETTE)]
            rgb[m & (xx < split)] = c
            rgb[m & (xx >= split)] = c * 0.55
            print(f'band {k}: y {y}-{y + a.step}  colour {tuple((c * 255).astype(int))}')
    elif a.mode == 'cells':
        for k, r in enumerate(a.rect):
            x0, y0, x1, y1 = rect(r)
            rgb[y0:y1 + 1, x0:x1 + 1] = PALETTE[k % len(PALETTE)]
            print(f'cell {k}: {r} colour {tuple((PALETTE[k % len(PALETTE)] * 255).astype(int))}')
    else:
        x0, y0, x1, y1 = rect(a.rect[0])
        if a.axis == 'x':
            mid = (x0 + x1) // 2
            rgb[y0:y1 + 1, x0:mid] = (1, 0, 0); rgb[y0:y1 + 1, mid:x1 + 1] = (0, .24, 1)
        else:
            mid = (y0 + y1) // 2
            rgb[y0:mid, x0:x1 + 1] = (1, 0, 0); rgb[mid:y1 + 1, x0:x1 + 1] = (0, .24, 1)
        print('red = low end, blue = high end of', a.axis)
    dst = a.base.rsplit('.', 1)[0] + '_test.png'
    save_rgba(rgb, dst, alpha)
    print(dst)
