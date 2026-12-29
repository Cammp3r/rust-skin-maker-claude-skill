#!/usr/bin/env python3
"""Draw a straight or tapering multi-colour stripe band onto a texture.

usage: python stripe_band.py base.png --out out.png --colors "#F59A3C,#E81F47,#A93FA8,#0DABE8" \
          --xc 78 --y0 18 --y1 662 --w0 34 --w1 62 [--xc1 70] [--first-low-x]
The band runs along texture Y. --first-low-x puts colours[0] on the low-x side (mirrored panels).
Repeat the command for every panel.
"""
import argparse
from skinlib import load_rgba, save_rgba, stripe_band, parse_colors

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('base'); ap.add_argument('--out', required=True)
    ap.add_argument('--colors', required=True)
    ap.add_argument('--xc', type=float, required=True); ap.add_argument('--xc1', type=float)
    ap.add_argument('--y0', type=float, required=True); ap.add_argument('--y1', type=float, required=True)
    ap.add_argument('--w0', type=float, required=True); ap.add_argument('--w1', type=float)
    ap.add_argument('--first-low-x', action='store_true')
    a = ap.parse_args()
    img = load_rgba(a.base)
    out = stripe_band(img[..., :3], parse_colors(a.colors), a.xc, a.y0, a.y1, a.w0,
                      a.w1 if a.w1 else a.w0, a.xc1, not a.first_low_x)
    save_rgba(out, a.out, img[..., 3])
    print(a.out)
