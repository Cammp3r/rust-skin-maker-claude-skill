#!/usr/bin/env python3
"""Clothing skin builder: recolour fabric keeping folds, then add details from a JSON recipe.

Usage:
  python3 clothing.py --diffuse shirt_bc.png --normal shirt_nrm.png --recipe recipe.json --out out/

Writes out/<name>_diffuse.png and out/<name>_normal.png (the default normal map plus relief of
pockets, patches, stitches, buttons). Coordinates in recipes are in the default texture's pixels.

Recipe keys (all optional except "color"):
  name, color, dark_color, seed
  shading: {"strength": 0.45, "lo": 0.8, "hi": 1.18, "fine_abs": 1.4}  # fold contrast from the original
  trims:   [{"islands": [3,4]} | {"rect": [x0,y0,x1,y1]} | {"rows": [y0,y1]}, "amount": 0.45]
  fade:    {"top": 1.06, "bottom": 0.94}                # vertical fade (sun-bleached top)
  pockets: [{"rect": [x0,y0,x1,y1], "flap_y": 622, "button": true}]
  patches: [{"poly": [[x,y],...], "stitch": true}]
  tapes:   [{"rect": [x0,y0,x1,y1], "text": "07-341", "size": 19}]
  stencils:[{"text": "DOC", "center": [x,y], "size": 130, "rotate": 0}]
  buttons: [{"at": [[x,y],...], "r": 7}]
  rivets:  [{"at": [[x,y],...], "r": 4.5}]
  dirt:    [{"rows": [y0,y1]} | {"spot": [x,y,rx,ry]} | {"islands": [..]}, "amount": 0.6]
  bleach:  {"threshold": 0.8, "amount": 0.32}
  fray:    {"rows": [y0,y1]}
  belt:    {"rows": [y0,y1], "color": "#2b2b2b"}
Text on clothes can come out mirrored depending on the UV: always ask for a screenshot of it.
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skinlib import load_rgb, save_rgba, fnoise, hex_rgb

S = 4  # supersampling for drawn shapes
FONT_CANDIDATES = ['/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 'DejaVuSansMono-Bold.ttf',
                   'C:/Windows/Fonts/consolab.ttf', '/System/Library/Fonts/Menlo.ttc']
INK = np.array([0.08, 0.06, 0.05], np.float32)
THREAD = np.array([0.30, 0.16, 0.07], np.float32)
DIRT = np.array([0.32, 0.24, 0.16], np.float32)
BUTTON = np.array([0.18, 0.11, 0.07], np.float32)


def font(size):
    for f in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def normal_islands(nrm):
    """Label UV islands using the flat background colour of the normal map."""
    n = nrm.astype(np.float32)
    m = np.abs(n - n[2, 2]).sum(2) > 12 / 255
    m = ndi.binary_opening(m, iterations=2)
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=4))
    lab, _ = ndi.label(m)
    return lab


class Builder:
    def __init__(self, diffuse, normal, recipe):
        self.r = recipe
        self.o = load_rgb(diffuse)
        self.H, self.W, _ = self.o.shape
        self.nrm = np.asarray(Image.open(normal).convert('RGB')).astype(np.float32) / 255 if normal else None
        self.lab = normal_islands(self.nrm) if self.nrm is not None else np.ones((self.H, self.W), int)
        self.yy, self.xx = np.mgrid[0:self.H, 0:self.W]
        self.seed = recipe.get('seed', 1)
        self.height = np.zeros((self.H, self.W), np.float32)
        lum = self.o @ np.array([.299, .587, .114], np.float32)
        sh = recipe.get('shading', {})
        blur = ndi.gaussian_filter(lum, 18) + 1e-3
        det = np.clip((lum / blur) ** sh.get('strength', 0.45), sh.get('lo', 0.8), sh.get('hi', 1.18))
        if 'fine_abs' in sh:   # for bright originals (e.g. grey pants): absolute fine grain
            fine = np.clip(1 + (lum - ndi.gaussian_filter(lum, 2)) * sh['fine_abs'], 0.85, 1.15)
        else:                  # relative grain, works for dark originals too
            fine = np.clip(1 + (lum - ndi.gaussian_filter(lum, 2)) / blur * 0.4, 0.92, 1.08)
        self.shade = det * fine
        self.color = hex_rgb(recipe['color'])
        self.dark = hex_rgb(recipe.get('dark_color', '#000000')) if 'dark_color' in recipe else self.color * 0.78

    # ---------- helpers ----------
    def layer(self):
        m = Image.new('L', (self.W * S, self.H * S), 0)
        return m, ImageDraw.Draw(m)

    def done(self, m):
        return np.asarray(m.resize((self.W, self.H), Image.LANCZOS)).astype(np.float32) / 255

    def region(self, spec):
        m = np.zeros((self.H, self.W), np.float32)
        if 'islands' in spec: m = np.isin(self.lab, spec['islands']).astype(np.float32)
        if 'rect' in spec:
            x0, y0, x1, y1 = spec['rect']; m[y0:y1, x0:x1] = 1
        if 'rows' in spec:
            y0, y1 = spec['rows']; m = np.maximum(m, np.clip((self.yy - y0) / max(1, (y1 - y0)), 0, 1))
        if 'spot' in spec:
            cx, cy, rx, ry = spec['spot']
            m = np.maximum(m, np.exp(-(((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2)))
        if 'within_islands' in spec: m *= np.isin(self.lab, spec['within_islands'])
        return m

    def paint(self, mask, col, k=1.0):
        self.img = self.img * (1 - mask[..., None] * k) + col * mask[..., None] * k

    def stitch(self, d, p0, p1, gap=8, width=5):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        n = max(1, int(np.linalg.norm(p1 - p0) // gap))
        for k in range(n):
            a = p0 + (p1 - p0) * (k / n); b = p0 + (p1 - p0) * ((k + 0.55) / n)
            d.line([tuple(a * S), tuple(b * S)], fill=255, width=width)

    def disc(self, cx, cy, r, col, bump=0.8):
        rr = np.sqrt((self.xx - cx) ** 2 + (self.yy - cy) ** 2)
        m = np.clip(r - rr, 0, 1)
        hl = np.clip(1 - np.sqrt((self.xx - cx + r * .3) ** 2 + (self.yy - cy + r * .3) ** 2) / (r * .65), 0, 1)
        self.paint(m, col * (0.8 + 0.8 * hl[..., None]), 1)
        self.height += np.clip(1 - rr / (r + 1), 0, 1) * bump

    def text_mask(self, txt, xy, size, rotate=0):
        if rotate:
            tw = int(size * len(txt) * 0.7 * S) + 40; th = int(size * 1.6 * S)
            t = Image.new('L', (tw, th), 0)
            ImageDraw.Draw(t).text((tw / 2, th / 2), txt, font=font(size * S), fill=255, anchor='mm')
            t = t.rotate(rotate, expand=True)
            m, _ = self.layer(); m.paste(t, (int(xy[0] * S - t.width / 2), int(xy[1] * S - t.height / 2)))
        else:
            m, d = self.layer(); d.text((xy[0] * S, xy[1] * S), txt, font=font(size * S), fill=255, anchor='mm')
        return self.done(m)

    # ---------- build ----------
    def build(self):
        r, H, W = self.r, self.H, self.W
        base = np.broadcast_to(self.color, self.o.shape).copy()
        base *= (0.94 + 0.12 * fnoise(H, W, (256, 96, 32), self.seed + 2))[..., None]
        fd = r.get('fade')
        if fd: base *= (fd['top'] + (fd['bottom'] - fd['top']) * self.yy / H)[..., None]
        for t in r.get('trims', []):
            m = np.clip(ndi.gaussian_filter(self.region(t), 1.2), 0, 1)[..., None]
            a = t.get('amount', 0.45)
            base = base * (1 - m * a) + self.dark * m * a
        self.img = base * self.shade[..., None]

        for p in r.get('pockets', []):
            x0, y0, x1, y1 = p['rect']; fy = p.get('flap_y', y0 + (y1 - y0) // 3)
            m, d = self.layer(); d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], 6 * S, fill=255); body = self.done(m)
            self.paint(body, self.dark * self.shade[..., None], 0.6)
            m, d = self.layer()
            d.polygon([(x0 * S, (y0 - 6) * S), (x1 * S, (y0 - 6) * S), (x1 * S, fy * S), ((x0 + x1) / 2 * S, (fy + 10) * S), (x0 * S, fy * S)], fill=255)
            flap = self.done(m)
            sh = np.roll(np.clip(ndi.gaussian_filter(flap, 3) - flap, 0, 1), 3, axis=0)
            self.img *= (1 - 0.5 * sh)[..., None]
            self.paint(flap, self.color * self.shade[..., None] * 0.92, 0.9)
            m, d = self.layer()
            for a, b in [((x0 + 4, fy + 4), (x0 + 4, y1 - 4)), ((x0 + 4, y1 - 4), (x1 - 4, y1 - 4)), ((x1 - 4, y1 - 4), (x1 - 4, fy + 4)),
                         ((x0 + 4, y0 - 2), (x1 - 4, y0 - 2)), ((x0 + 5, fy - 3), ((x0 + x1) / 2, fy + 6)), (((x0 + x1) / 2, fy + 6), (x1 - 5, fy - 3))]:
                self.stitch(d, a, b)
            st = self.done(m); self.paint(st, THREAD, 0.8)
            self.height += flap * 0.5 + body * 0.25 - st * 0.35
            if p.get('button', True): self.disc((x0 + x1) / 2, fy - 2, 6.5, BUTTON)

        for p in r.get('patches', []):
            poly = p['poly']
            m, d = self.layer(); d.polygon([(x * S, y * S) for x, y in poly], fill=255); pm = self.done(m)
            self.paint(pm, self.dark * 0.95 * self.shade[..., None] * (0.95 + 0.1 * fnoise(H, W, (16, 4), self.seed + 9))[..., None], 1)
            self.height += pm * 0.6
            if p.get('stitch', True):
                c = np.mean(poly, axis=0); inset = [tuple(c + (np.array(q) - c) * 0.9) for q in poly]
                m, d = self.layer()
                for i in range(len(inset)): self.stitch(d, inset[i], inset[(i + 1) % len(inset)], gap=10, width=6)
                st = self.done(m); self.paint(st, np.array([0.12, 0.08, 0.06]), 0.85); self.height -= st * 0.5

        for t in r.get('tapes', []):
            x0, y0, x1, y1 = t['rect']
            m, d = self.layer(); d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=255); tape = self.done(m)
            self.paint(tape, np.array([0.86, 0.84, 0.78]) * self.shade[..., None] * (0.93 + 0.1 * fnoise(H, W, (12, 4), self.seed + 13))[..., None], 1)
            if t.get('text'): self.paint(self.text_mask(t['text'], ((x0 + x1) / 2, (y0 + y1) / 2), t.get('size', 19)), INK, 0.9)
            m, d = self.layer()
            for yv in (y0 + 3, y1 - 3): self.stitch(d, (x0 + 3, yv), (x1 - 3, yv), gap=6, width=4)
            st = self.done(m); self.paint(st, np.array([0.3, 0.25, 0.2]), 0.6); self.height += tape * 0.3 - st * 0.25

        for i, s in enumerate(r.get('stencils', [])):
            cx, cy = s['center']; rot = s.get('rotate', 0)
            m = self.text_mask(s['text'], (cx, cy), s['size'], rot)
            # stencil bridge through the middle of the letters
            if rot in (90, -90, 270): m *= np.clip(1 - np.exp(-((self.xx - cx) / 1.8) ** 2) * 0.9, 0, 1)
            else: m *= np.clip(1 - np.exp(-((self.yy - cy) / 2.0) ** 2) * 0.9, 0, 1)
            spray = np.clip(ndi.gaussian_filter(m, 2.3) * 0.35 + m, 0, 1) * (0.72 + 0.28 * fnoise(H, W, (8, 3), self.seed + 30 + i))
            self.paint(spray, INK, s.get('opacity', 0.85))

        for b in r.get('buttons', []):
            for cx, cy in b['at']:
                self.disc(cx, cy, b.get('r', 7), BUTTON, 0.9)
                holes = sum(np.clip(1.6 - np.sqrt((self.xx - cx - dx) ** 2 + (self.yy - cy - dy) ** 2), 0, 1) for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2)])
                self.img *= (1 - 0.6 * np.clip(holes, 0, 1))[..., None]
        for b in r.get('rivets', []):
            for cx, cy in b['at']: self.disc(cx, cy, b.get('r', 4.5), np.array([0.55, 0.32, 0.16]))

        g = np.zeros((H, W), np.float32)
        for d_ in r.get('dirt', []): g = np.maximum(g, self.region(d_) * d_.get('amount', 0.6))
        g = np.clip(g, 0, 1) * np.clip(fnoise(H, W, (64, 24, 8), self.seed + 7) * 1.6 - 0.3, 0, 1)
        self.img = self.img * (1 - 0.6 * g[..., None]) + DIRT * self.shade[..., None] * 0.6 * g[..., None]

        bl = r.get('bleach')
        if bl:
            m = np.clip((fnoise(H, W, (48, 16), self.seed + 21) - bl.get('threshold', 0.8)) * 8, 0, 1) * (self.lab > 0)
            self.paint(m, np.array([0.98, 0.80, 0.60]) * self.shade[..., None], bl.get('amount', 0.32))
        fr = r.get('fray')
        if fr:
            y0, y1 = fr['rows']
            m = np.clip((self.yy - y0) / max(1, y1 - y0), 0, 1) * (fnoise(H, W, (6, 2), self.seed + 31) > 0.45)
            self.paint(m, np.array([0.95, 0.72, 0.5]) * self.shade[..., None], 0.5)
        bt = r.get('belt')
        if bt:
            y0, y1 = bt['rows']; lum = self.o @ np.array([.299, .587, .114], np.float32)
            bsh = np.clip(lum / (ndi.gaussian_filter(lum, 10) + 1e-3), 0.6, 1.5)
            band = (self.yy >= y0) & (self.yy <= y1)
            self.img[band] = (hex_rgb(bt.get('color', '#2b2b2b')) * bsh[..., None])[band]
        return np.clip(self.img, 0, 1)

    def normal(self):
        if self.nrm is None: return None
        gy, gx = np.gradient(ndi.gaussian_filter(self.height, 0.8))
        n = self.nrm * 2 - 1
        n[..., 0] += -gx * 3.0; n[..., 1] += gy * 3.0     # if relief looks sunken in game, flip this sign
        n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
        return np.clip(n * 0.5 + 0.5, 0, 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--diffuse', required=True); ap.add_argument('--normal')
    ap.add_argument('--recipe', required=True); ap.add_argument('--out', default='out')
    ap.add_argument('--islands', action='store_true', help='also write an island-number map to pick island ids')
    a = ap.parse_args()
    r = json.load(open(a.recipe)); os.makedirs(a.out, exist_ok=True)
    b = Builder(a.diffuse, a.normal, r); name = r.get('name', 'clothing')
    save_rgba(b.build(), f'{a.out}/{name}_diffuse.png')
    n = b.normal()
    if n is not None: Image.fromarray((n * 255).astype(np.uint8)).save(f'{a.out}/{name}_normal.png')
    if a.islands:
        im = Image.fromarray((np.stack([b.lab * 47 % 256, b.lab * 97 % 256, b.lab * 151 % 256], 2) * (b.lab[..., None] > 0)).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for i, s in enumerate(ndi.find_objects(b.lab), 1):
            if s is not None and (s[0].stop - s[0].start) * (s[1].stop - s[1].start) > 400:
                d.text(((s[1].start + s[1].stop) / 2, (s[0].start + s[0].stop) / 2), str(i), fill=(255, 255, 255), font=font(28), anchor='mm')
        im.save(f'{a.out}/{name}_islands.png')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
