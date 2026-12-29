#!/usr/bin/env python3
"""Numbered colour-grid test texture.

usage: python uv_grid.py main.png --cells 8 --prefix A [--keep-shapes]
Writes test_<name>.png the same size as the input. Use a different prefix per material
(B barrel, M maggrip, A main, S stock...) so screenshots are unambiguous.
--keep-shapes darkens cells where the original is dark, so part outlines stay readable.
Cell number = row * cells + col + 1.
"""
import argparse, colorsys, os
import numpy as np
from PIL import Image, ImageDraw
from skinlib import load_rgb
from uv_islands import font

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('texture')
    ap.add_argument('--cells', type=int, default=8)
    ap.add_argument('--prefix', default='')
    ap.add_argument('--keep-shapes', action='store_true')
    a = ap.parse_args()
    rgb = load_rgb(a.texture)
    h, w, _ = rgb.shape
    n = a.cells
    cw, ch = w // n, h // n
    ov = np.zeros_like(rgb)
    for j in range(n):
        for i in range(n):
            hue = ((i * 3 + j * 5) % 16) / 16.0
            v = 1.0 if (i + j) % 2 == 0 else 0.7
            ov[j * ch:(j + 1) * ch, i * cw:(i + 1) * cw] = colorsys.hsv_to_rgb(hue, 1, v)
    if a.keep_shapes:
        lum = rgb.mean(2, keepdims=True)
        ov = ov * (0.35 + 0.65 * np.clip(lum * 2.2, 0, 1))
    img = Image.fromarray((ov * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    f = font(max(12, min(cw, ch) // 3))
    for j in range(n):
        for i in range(n):
            d.text((i * cw + cw // 2, j * ch + ch // 2), f"{a.prefix}{j * n + i + 1}", font=f,
                   fill=(255, 255, 255), anchor='mm', stroke_width=max(2, cw // 40), stroke_fill=(0, 0, 0))
    img.putalpha(255)
    dst = os.path.join(os.path.dirname(a.texture) or '.', 'test_' + os.path.basename(a.texture))
    img.save(dst)
    print(dst)
