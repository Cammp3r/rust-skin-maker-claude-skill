#!/usr/bin/env python3
"""Recolour a whole texture to one base colour, keeping scratches/grain/seams.

usage: python recolor_base.py main.png --color "#272a2d" --out main_base.png
       [--kill-circle 312,528,52]   (drop detail of an old sticker so no outline stays)
"""
import argparse
import numpy as np
from skinlib import load_rgb, save_rgba, recolor_base, hex_rgb

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('texture')
    ap.add_argument('--color', default='#272a2d', help='anthracite by default')
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--kill-circle', action='append', default=[], help='x,y,r')
    a = ap.parse_args()
    rgb = load_rgb(a.texture)
    kill = None
    if a.kill_circle:
        yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
        kill = np.zeros(rgb.shape[:2], bool)
        for c in a.kill_circle:
            x, y, r = [float(v) for v in c.split(',')]
            kill |= (xx - x) ** 2 + (yy - y) ** 2 < r ** 2
    out, _ = recolor_base(rgb, hex_rgb(a.color), a.seed, kill)
    save_rgba(out, a.out)
    print(a.out)
