#!/usr/bin/env python3
"""Select faces of one object by their 3D position and turn them into a texture mask.

  python3 mesh_select.py --obj model.obj --object ak47_Barrel_LOD0 --size 512x512 \
      --box=-1,1,0,1,0.334,0.366 --min-y 0.0415 --abs-x-min 0.0026 --out ears_mask.png --show ears_check.jpg

  --box=x0,x1,y0,y1,z0,z1   (use "=": values may start with "-") face centroid must be inside (model units, +y up)
  --min-y                   all three vertices above this height
  --abs-x-min / --abs-x-max distance of the centroid from the centre plane x=0
  --shared keep|drop        texels also used by unselected faces: keep them in the mask, or drop them
                            (drop = safe for transparency cuts; default)
  --show                    render the model with the selection in magenta (check it before cutting!)
  --profile y|z             print a height/length profile of the object to find the numbers

The mask is white where the selection is. Use it with alpha cuts (transparent) or to paint a colour.
"""
import argparse, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import load_obj, select_faces, footprint, exclusive_footprint, render


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obj', required=True); ap.add_argument('--object', required=True)
    ap.add_argument('--size', default='1024x1024'); ap.add_argument('--box')
    ap.add_argument('--min-y', type=float); ap.add_argument('--abs-x-min', type=float); ap.add_argument('--abs-x-max', type=float)
    ap.add_argument('--shared', choices=['keep', 'drop'], default='drop')
    ap.add_argument('--out'); ap.add_argument('--show'); ap.add_argument('--texture', help='texture for --show')
    ap.add_argument('--profile', choices=['y', 'z'])
    a = ap.parse_args()
    V, T, O = load_obj(a.obj); F = O[a.object]; W, H = map(int, a.size.split('x'))
    box = [float(v) for v in a.box.split(',')] if a.box else None
    sel = select_faces(V, F, box, a.min_y, a.abs_x_max, a.abs_x_min)
    if a.profile:
        C = V[F[:, :3]].mean(1); ax = 1 if a.profile == 'y' else 2
        base = sel if box else np.ones(len(F), bool)
        lo, hi = C[base, ax].min(), C[base, ax].max(); step = (hi - lo) / 20 or 1
        for v in np.arange(lo, hi, step):
            m = base & (C[:, ax] >= v) & (C[:, ax] < v + step)
            if m.sum(): print(f'{a.profile}={v:.4f}: {m.sum():4d} faces, |x|max {np.abs(C[m, 0]).max():.4f}')
        return
    mask = exclusive_footprint(T, F, sel, W, H) if a.shared == 'drop' else footprint(T, F, sel, W, H)
    ys, xs = np.where(mask)
    print(f'{sel.sum()} faces, {mask.sum()} texels' + (f', bbox x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()}' if len(xs) else ''))
    if a.out: Image.fromarray((mask * 255).astype(np.uint8)).save(a.out)
    if a.show:
        tex = np.asarray(Image.open(a.texture).convert('RGBA')).astype(np.float32) / 255 if a.texture else np.full((H, W, 4), [0.3, 0.3, 0.3, 1], np.float32)
        tex = tex.copy(); tex[mask, :3] = [1, 0, 1]
        P = V[F[:, :3]]; C = P[sel].mean((0, 1)) if sel.any() else P.mean((0, 1))
        ext = (np.ptp(P[sel].reshape(-1, 3), axis=0).max() if sel.any() else 0.1) * 4 + 0.02
        ims = []
        for yaw, pitch in [(np.pi / 2, 0), (np.pi / 2 + 0.7, -0.4), (0, -0.1), (-np.pi / 2, 0)]:
            ims.append(Image.fromarray((render(V, T, [(F, 0)], [tex], (yaw, pitch, ext, C, 0.6), 640, 480) * 255).astype(np.uint8)))
        sheet = Image.new('RGB', (1280, 960))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 2) * 640, (i // 2) * 480))
        sheet.save(a.show, quality=90); print('wrote', a.show)


if __name__ == '__main__':
    main()
