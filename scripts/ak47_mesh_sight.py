#!/usr/bin/env python3
"""AK47 clean sight cut from the 3D model (verified in game, Dec 2026).

Makes every face of the front-sight ears and of the rear-sight leaf transparent and paints the top of the
front post. Better than the old rectangle cut in ak47_recipe.py: some leaf faces sit far away from the
rectangle on the texture, which left small remnants.

  python3 ak47_mesh_sight.py --obj rifle-ak.obj --barrel my_barrel.png --main my_main.png \
      --tip "#ff781e" --out out/
Writes out/<barrel>_cleansight.png and out/<main>_cleansight.png. Set Alpha Cutoff 0.5 on both materials.
Model coordinates are for the Rust AK export (+y up, +z towards the muzzle).
"""
import argparse, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import load_obj, select_faces, footprint, exclusive_footprint

FRONT_ZONE = (-1, 1, -1, 1, 0.334, 0.366)     # front sight block, along z
FRONT_TOP_Y = 0.0415                          # above the top of the sight tower
POST_HALF_X = 0.0026                          # the post is |x| <= this; ears are outside
TIP_Y = 0.0545; TIP_HALF_X = 0.0013           # thin top part of the post
LEAF_BOX = (-1, 1, 0.0485, 1, 0.03, 0.075)    # rear-sight leaf + stem above its base plate


def masks(obj_path, bw=512, bh=512, mw=1024, mh=1024):
    V, T, O = load_obj(obj_path)
    Fb = O['ak47_Barrel_LOD0']; Fm = O['ak47_Body_LOD0']
    ears = select_faces(V, Fb, FRONT_ZONE, FRONT_TOP_Y, abs_x_min=POST_HALF_X)
    tip = select_faces(V, Fb, (-1, 1, TIP_Y, 1, *FRONT_ZONE[4:]), abs_x_max=TIP_HALF_X)
    leaf = select_faces(V, Fm, LEAF_BOX)
    return (exclusive_footprint(T, Fb, ears, bw, bh), footprint(T, Fb, tip, bw, bh),
            exclusive_footprint(T, Fm, leaf, mw, mh))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obj', required=True); ap.add_argument('--barrel', required=True); ap.add_argument('--main', required=True)
    ap.add_argument('--tip', default='#dc2126'); ap.add_argument('--out', default='out')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    b = np.asarray(Image.open(a.barrel).convert('RGBA')).copy(); m = np.asarray(Image.open(a.main).convert('RGBA')).copy()
    ears, tip, leaf = masks(a.obj, b.shape[1], b.shape[0], m.shape[1], m.shape[0])
    h = a.tip.lstrip('#'); b[tip, :3] = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    b[ears, 3] = 0; m[leaf, 3] = 0
    for arr, src in ((b, a.barrel), (m, a.main)):
        p = os.path.join(a.out, os.path.splitext(os.path.basename(src))[0] + '_cleansight.png')
        Image.fromarray(arr, 'RGBA').save(p); print('wrote', p)
    print(f'ears {ears.sum()} px, tip {tip.sum()} px, leaf {leaf.sum()} px')


if __name__ == '__main__':
    main()
