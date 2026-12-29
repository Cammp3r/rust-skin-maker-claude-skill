#!/usr/bin/env python3
"""Convert Windows HDR screenshots (.jxr, Xbox Game Bar / Steam HDR) to viewable PNGs.

usage: python jxr_to_png.py shot1.jxr [shot2.jxr ...] [--out DIR] [--max 2560]
needs: pip install imagecodecs numpy pillow
Colours are tonemapped, so judge hue, not exact values.
"""
import argparse, os
import numpy as np
from PIL import Image

try:
    import imagecodecs
except ImportError:
    raise SystemExit('pip install imagecodecs')


def convert(path, out_dir, max_side):
    dec = imagecodecs.jpegxr_decode(open(path, 'rb').read())[..., :3]
    raw = dec.astype(np.float32)
    if dec.dtype != np.uint8:                       # float = scRGB linear HDR
        x = np.clip(raw, 0, None)
        x = x / (1 + x * 0.15)                        # gentle tonemap
        x = x / max(np.percentile(x, 99.5), 1e-6)
        x = np.clip(x, 0, 1)
        x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
        img = Image.fromarray((x * 255).astype(np.uint8))
    else:
        img = Image.fromarray(raw.astype(np.uint8))
    if max_side and max(img.size) > max_side:
        img.thumbnail((max_side, max_side))
    name = os.path.splitext(os.path.basename(path))[0] + '.png'
    dst = os.path.join(out_dir, name)
    img.save(dst)
    return dst


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--out', default='.')
    ap.add_argument('--max', type=int, default=0, help='max side in px (0 = full size)')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for f in a.files:
        print(convert(f, a.out, a.max))
