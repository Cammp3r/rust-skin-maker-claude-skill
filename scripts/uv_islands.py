#!/usr/bin/env python3
"""Find UV islands on a default texture and write a numbered colour map + JSON summary.

usage: python uv_islands.py barrel.png [--out islands_barrel.png]
Load the PNG as Diffuse in the editor to see which island is which part, or just use it to
plan tests. Islands that touch on the texture may merge into one - split them with
region_test.py if needed.
"""
import argparse, colorsys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skinlib import load_rgb, islands


def font(size):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf']:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('texture')
    ap.add_argument('--out', default=None)
    ap.add_argument('--thresh', type=float, default=0.07)
    a = ap.parse_args()
    rgb = load_rgb(a.texture)
    lab, keep = islands(rgb, a.thresh)
    out = np.full(rgb.shape, 90, np.uint8)
    info = []
    for k, l in enumerate(keep, 1):
        m = lab == l
        out[m] = np.array(colorsys.hsv_to_rgb((k * 0.618) % 1, 1, 1)) * 255
        ys, xs = np.where(m)
        info.append({'id': k, 'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                     'center': [int(xs.mean()), int(ys.mean())], 'pixels': int(m.sum())})
    img = Image.fromarray(out)
    d = ImageDraw.Draw(img)
    f = font(max(12, rgb.shape[1] // 36))
    for i in info:
        d.text(tuple(i['center']), str(i['id']), font=f, fill=(255, 255, 255), anchor='mm',
               stroke_width=2, stroke_fill=(0, 0, 0))
    dst = a.out or a.texture.rsplit('.', 1)[0] + '_islands.png'
    img.save(dst)
    json.dump(info, open(dst.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
    print(dst)
    for i in info:
        print(i)
