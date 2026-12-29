"""Shared helpers for Rust skin textures (numpy + Pillow + scipy)."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


# ---------- io ----------
def load_rgb(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255.0


def load_rgba(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0


def save_rgba(rgb, path, alpha=None):
    """Always clip to 0..1 before converting - values > 1 would wrap around in uint8
    (that bug turned bright yellow pixels green)."""
    h, w = rgb.shape[:2]
    a = np.ones((h, w), np.float32) if alpha is None else alpha.astype(np.float32)
    arr = np.clip(np.dstack([rgb[..., :3], a]), 0, 1)
    Image.fromarray((arr * 255).round().astype(np.uint8), 'RGBA').save(path)


def hex_rgb(s):
    s = s.strip().lstrip('#')
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def parse_colors(s):
    return np.stack([hex_rgb(c) for c in s.split(',') if c.strip()])


# ---------- noise ----------
def fnoise(h, w, scales=(128, 32, 8), seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    for s in scales:
        sm = r.random((max(2, h // s), max(2, w // s))).astype(np.float32)
        out += amp * ndi.zoom(sm, (h / sm.shape[0], w / sm.shape[1]), order=3)[:h, :w]
        amp *= 0.5
    out -= out.min()
    return out / max(out.max(), 1e-6)


# ---------- islands ----------
def background_mask(rgb, tol=0.06):
    """Unused UV space = the flat, uniform region that touches the texture border most.
    Grows from the border colour with a tolerance, so slight gradients in the background
    don't break it."""
    h, w, _ = rgb.shape
    lum = rgb.mean(2)
    mean = ndi.uniform_filter(lum, 3)
    std = np.sqrt(np.clip(ndi.uniform_filter(lum ** 2, 3) - mean ** 2, 0, None))
    flat = std < 0.015
    lab, n = ndi.label(flat)
    border = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    border = border[border > 0]
    if border.size == 0:
        return np.zeros((h, w), bool)
    ids, counts = np.unique(border, return_counts=True)
    comp = lab == ids[counts.argmax()]
    ref = np.median(rgb[comp], axis=0)
    near = np.abs(rgb - ref).sum(2) < tol * 3
    lab2, _ = ndi.label(near)
    keep = np.unique(lab2[comp]); keep = keep[keep > 0]
    return np.isin(lab2, keep)


def background_color(rgb):
    return np.median(rgb[background_mask(rgb)], axis=0)


def islands(rgb, thresh=None, min_px=30):
    """Label connected UV islands (everything that is not unused background)."""
    mask = ~background_mask(rgb)
    mask = ndi.binary_opening(mask, iterations=1)
    lab, n = ndi.label(mask)
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s >= min_px]
    return lab, keep


def island_at(lab, x, y):
    """Mask of the island containing pixel (x, y)."""
    v = lab[int(y), int(x)]
    return lab == v if v else np.zeros_like(lab, bool)


# ---------- base recolour ----------
def recolor_base(rgb, color=(0.155, 0.165, 0.175), seed=1, kill=None, wear=0.12, variation=0.16):
    """Flat base colour that keeps the original's fine detail (scratches, grain, seams)
    but ignores big tone steps at island borders, so no bright halos appear on seams.
    kill: optional bool mask whose detail is dropped (e.g. an old sticker)."""
    h, w, _ = rgb.shape
    lum = rgb @ np.array([.299, .587, .114], np.float32)
    hp = lum - ndi.gaussian_filter(lum, 3)
    g = ndi.gaussian_filter(lum, 1.5)
    grad = np.hypot(np.gradient(g, axis=0), np.gradient(g, axis=1))
    seam = ndi.gaussian_filter((grad > 0.02).astype(np.float32), 2) > 0.05
    if kill is not None:
        seam |= kill
    hp = np.where(seam, 0, hp)
    det = 1 + np.clip(hp * 3, -0.18, 0.18)
    n = fnoise(h, w, (128, 32, 8), seed)
    base = np.asarray(color, np.float32)[None, None] * (1 - variation / 2 + variation * n)[..., None] * det[..., None]
    base += np.clip(hp * 2.0, 0, wear)[..., None] * np.array([0.8, 0.82, 0.85], np.float32)
    return np.clip(base, 0, 1), det


# ---------- stripe band ----------
def stripe_band(img, colors, xc, y0, y1, w0, w1, xc1=None, first_at_high_x=True, det=None, ss=4):
    """Multi-colour band running along texture Y (y0 -> y1), centred on x = xc (-> xc1),
    width w0 -> w1. Supersampled for clean edges. first_at_high_x: which side colour[0] is on
    (use it to handle mirrored panels)."""
    h, w, _ = img.shape
    yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32)
    yy = (yy + 0.5) / ss - 0.5
    xx = (xx + 0.5) / ss - 0.5
    t = np.clip((yy - y0) / (y1 - y0), 0, 1)
    width = w0 + (w1 - w0) * t
    c = xc + ((xc1 if xc1 is not None else xc) - xc) * t
    rel = (xx - (c - width / 2)) / width
    inside = ((rel >= 0) & (rel < 1) & (yy >= y0) & (yy <= y1)).astype(np.float32)
    k = len(colors)
    idx = np.clip(np.floor(rel * k), 0, k - 1).astype(int)
    if first_at_high_x:
        idx = k - 1 - idx
    col = colors[idx] * inside[..., None]
    col = col.reshape(h, ss, w, ss, 3).mean((1, 3))
    a = inside.reshape(h, ss, w, ss).mean((1, 3))
    colp = np.where(a[..., None] > 0, col / np.maximum(a[..., None], 1e-6), 0)
    shade = 1.0 if det is None else np.clip(det, 0.92, 1.08)[..., None]
    return np.clip(img * (1 - a[..., None]) + colp * shade * a[..., None], 0, 1)


# ---------- alpha ----------
def rect_mask(shape, x0, y0, x1, y1):
    m = np.zeros(shape[:2], bool)
    m[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = True
    return m


def grow(mask, px=2):
    return ndi.binary_dilation(mask, iterations=px) if px > 0 else mask


def color_mask(rgb, rule):
    """Simple colour masks on the ORIGINAL texture, e.g. 'blue' for tape."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if rule == 'blue':
        return (b - r) > 0.14
    if rule == 'red':
        return (r - b) > 0.16
    raise ValueError(rule)
