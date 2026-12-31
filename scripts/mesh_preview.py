#!/usr/bin/env python3
"""Render previews of a skin on the item's 3D model, or check that the model's UVs match the textures.

  # previews (6 auto views in one sheet)
  python3 mesh_preview.py --obj rifle-ak.obj --map ak47_Body_LOD0=main.png ak47_Barrel_LOD0=barrel.png \
      ak47_MagGrip_LOD0=maggrip.png ak47_stock_LOD0=stock.png --out preview.jpg
  # extra camera: yaw,pitch,dist,tx,ty,tz,fov  (yaw 0 looks along +z; AK first-person sight view below)
  python3 mesh_preview.py ... --view 0,-0.02,0.62,0,0.055,0.37,0.5
  # UV check: draws every object's UV wireframe over its texture -> uvcheck.jpg
  python3 mesh_preview.py --obj model.obj --map ... --uvcheck uvcheck.jpg
  # list objects in the file
  python3 mesh_preview.py --obj model.obj --list

Transparent texels (alpha < 0.5) are not drawn, like Alpha Cutoff 0.5 in the editor.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import load_obj, parse_map, render, auto_views, load_rgba


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obj', required=True); ap.add_argument('--map', nargs='*', default=[])
    ap.add_argument('--out', default='preview.jpg'); ap.add_argument('--view', action='append', default=[])
    ap.add_argument('--only-views', action='store_true', help='render only --view cameras')
    ap.add_argument('--uvcheck'); ap.add_argument('--list', action='store_true')
    ap.add_argument('--size', default='960x540')
    a = ap.parse_args()
    V, T, O = load_obj(a.obj)
    if a.list:
        for k, f in O.items():
            vv = V[np.unique(f[:, :3])]
            print(f'{k}: {len(f)} triangles, bbox {vv.min(0).round(3)} .. {vv.max(0).round(3)}')
        return
    pairs = parse_map(a.map)
    for o, _ in pairs:
        if o not in O: sys.exit(f'object {o!r} not in {list(O)}')
    if a.uvcheck:
        tiles = []
        for o, t in pairs:
            im = Image.open(t).convert('RGB'); w, h = im.size; d = ImageDraw.Draw(im)
            for f in O[o]:
                d.polygon([(T[i, 0] * w, (1 - T[i, 1]) * h) for i in f[3:6]], outline=(255, 0, 255))
            im.thumbnail((640, 640)); tiles.append(im)
        cols = 2; rows = (len(tiles) + 1) // 2
        sheet = Image.new('RGB', (640 * cols, 640 * rows), (40, 40, 40))
        for i, im in enumerate(tiles): sheet.paste(im, ((i % cols) * 640, (i // cols) * 640))
        sheet.save(a.uvcheck, quality=90); print('wrote', a.uvcheck, '- the magenta wireframe must sit exactly on the painted parts')
        return
    W, H = map(int, a.size.split('x'))
    texs = [load_rgba(t) for _, t in pairs]
    parts = [(O[o], i) for i, (o, _) in enumerate(pairs)]
    Vall = V[np.unique(np.concatenate([O[o][:, :3] for o, _ in pairs]))]
    views = [] if a.only_views else auto_views(Vall)
    for s in a.view:
        y, p, dist, tx, ty, tz, fov = map(float, s.split(','))
        views.append(((y, p, dist, np.array([tx, ty, tz]), fov), 'custom'))
    ims = [Image.fromarray((render(V, T, parts, texs, v, W, H) * 255).astype(np.uint8)) for v, _ in views]
    cols = 2; rows = (len(ims) + 1) // 2
    sheet = Image.new('RGB', (W * cols, H * rows))
    for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * W, (i // cols) * H))
    sheet.save(a.out, quality=90); print('wrote', a.out, [n for _, n in views])


if __name__ == '__main__':
    main()
