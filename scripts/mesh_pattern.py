#!/usr/bin/env python3
"""Paint a pattern in 3D and bake it into the item's textures (continuous across UV seams).

  python3 mesh_pattern.py --obj rifle-ak.obj --map ak47_Body_LOD0=main.png ak47_Barrel_LOD0=barrel.png \
      ak47_MagGrip_LOD0=maggrip.png ak47_stock_LOD0=stock.png --pattern topo \
      --base "#1b2030" --line "#ff8f2b" --out out/ --prefix ak_topo_

Patterns:
  topo    contour lines of a smooth 3D noise field (every 5th line thicker, like a topographic map)
  bands   parallel stripes along the item's length axis (--axis z), e.g. racing stripes that wrap the item
  camo    3-colour blotch camo from 3D noise (--colors "#..,#..,#..")
Options: --scale (feature size), --levels (lines per unit), --width (line half-width, model units),
         --seed. The original texture's wear/grain is kept as relative detail (--detail 0..1).
Output: <prefix><texture name>.png for every mapped texture (alpha copied from the input).
"""
import argparse, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import load_obj, parse_map, uv_position_map, texel_size


def hexrgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Noise3:
    def __init__(self, seed=7):
        r = np.random.default_rng(seed)
        self.G = r.normal(size=(256, 3)); self.G /= np.linalg.norm(self.G, axis=1, keepdims=True)
        self.P = r.permutation(256)

    def _h(self, i, j, k):
        P = self.P; return P[(P[(P[i & 255] + j) & 255] + k) & 255]

    def __call__(self, p):
        pi = np.floor(p).astype(np.int64); pf = p - pi
        w = pf ** 3 * (pf * (pf * 6 - 15) + 10); out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    g = self.G[self._h(pi[..., 0] + dx, pi[..., 1] + dy, pi[..., 2] + dz)]
                    val = (g * (pf - np.array([dx, dy, dz]))).sum(-1)
                    out = out + val * (w[..., 0] if dx else 1 - w[..., 0]) * (w[..., 1] if dy else 1 - w[..., 1]) * (w[..., 2] if dz else 1 - w[..., 2])
        return out

    def fbm(self, p):
        return self(p) + 0.45 * self(p * 2.1 + 3.7) + 0.2 * self(p * 4.3 + 9.1)


def aa_line(dist, half, texel):
    aa = max(texel, 1e-6) * 0.8
    return np.clip((half + aa - dist) / (2 * aa), 0, 1)


def pattern_topo(pos, a, nz, texel):
    stretch = np.array([1.0, 1.0, 0.6]) if a.axis == 'z' else np.array([0.6, 1.0, 1.0])
    f = lambda p: nz.fbm(p * a.scale * stretch) * a.levels
    v = f(pos); e = 1e-4 * (1 / a.scale) * 7
    g = np.sqrt(sum(((f(pos + d) - v) / e) ** 2 for d in (np.array([e, 0, 0]), np.array([0, e, 0]), np.array([0, 0, e])))) + 1e-9
    fr = v - np.floor(v); dist = np.minimum(fr, 1 - fr) / g
    major = (np.round(v).astype(int) % 5) == 0
    line = aa_line(dist, np.where(major, a.width * 1.9, a.width), texel) * np.where(major, 1.0, 0.8)
    return line


def pattern_bands(pos, a, nz, texel):
    ax = {'x': 0, 'y': 1, 'z': 2}[a.across]
    v = pos[..., ax] * a.levels
    fr = v - np.floor(v); dist = np.minimum(fr, 1 - fr) / a.levels
    return aa_line(dist, a.width, texel)


def build(a):
    V, T, O = load_obj(a.obj); nz = Noise3(a.seed)
    base = hexrgb(a.base); line = hexrgb(a.line)
    camo = [hexrgb(c) for c in a.colors.split(',')] if a.colors else None
    os.makedirs(a.out, exist_ok=True)
    for obj, tex in parse_map(a.map):
        o = np.asarray(Image.open(tex).convert('RGBA')).astype(np.float32) / 255
        H, W = o.shape[:2]
        pos, nrm, mask = uv_position_map(V, T, O[obj], W, H)
        ts = texel_size(pos, mask)
        lum = o[..., :3] @ np.array([.299, .587, .114], np.float32)
        det = np.clip((lum / (ndi.gaussian_filter(lum, 6) + 1e-3)) ** 0.5, 0.8, 1.15)
        det = 1 + (det - 1) * a.detail
        top = 0.92 + 0.12 * np.clip(nrm[..., 1] * 0.5 + 0.5, 0, 1)
        if a.pattern == 'camo':
            v1 = nz.fbm(pos * a.scale); v2 = nz.fbm(pos * a.scale * 1.7 + 11)
            col = np.where((v1 > 0.08)[..., None], camo[1], camo[0])
            col = np.where((v2 > 0.18)[..., None], camo[2], col)
            col = col * (det * top)[..., None]
        else:
            m = pattern_topo(pos, a, nz, ts) if a.pattern == 'topo' else pattern_bands(pos, a, nz, ts)
            col = base * (det * top)[..., None]
            glow = ndi.gaussian_filter(m, 2.0) * 0.35 * a.glow
            col = col * (1 - m[..., None]) + line * (0.85 + 0.15 * det)[..., None] * m[..., None] + line * glow[..., None] * 0.25
        rgba = np.dstack([np.clip(col, 0, 1), o[..., 3]])
        name = a.prefix + os.path.splitext(os.path.basename(tex))[0] + '.png'
        Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(a.out, name))
        print(f'{obj} -> {name}  ({W}x{H}, texel {ts * 1000:.2f} mm)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obj', required=True); ap.add_argument('--map', nargs='+', required=True)
    ap.add_argument('--pattern', choices=['topo', 'bands', 'camo'], default='topo')
    ap.add_argument('--base', default='#1b2030'); ap.add_argument('--line', default='#ff8f2b'); ap.add_argument('--colors')
    ap.add_argument('--scale', type=float, default=7.0); ap.add_argument('--levels', type=float, default=9.0)
    ap.add_argument('--width', type=float, default=0.0005); ap.add_argument('--glow', type=float, default=1.0)
    ap.add_argument('--axis', default='z'); ap.add_argument('--across', default='z')
    ap.add_argument('--detail', type=float, default=1.0); ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--out', default='out'); ap.add_argument('--prefix', default='')
    build(ap.parse_args())


if __name__ == '__main__':
    main()
