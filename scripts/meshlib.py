"""Work with the item's 3D model (.obj): UV position maps, face selection, previews.

Needs numpy, numba, pillow (pip install numba). No GPU: a small software rasteriser renders previews.

Why: with the model you know exactly where every texel lands. Patterns can be designed in 3D
(continuous across UV seams), parts like sight ears can be selected by their 3D position, and
previews can be rendered before the person loads anything in game.
"""
import numpy as np
from PIL import Image, ImageDraw
from numba import njit


# ---------------------------------------------------------------- loading
def load_obj(path):
    """Returns V (n,3), T (m,2) and {object_name: faces (k,6) = 3 vertex ids + 3 uv ids} (triangulated)."""
    V, T, objs, cur = [], [], {}, 'default'
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): T.append([float(x) for x in line.split()[1:3]])
        elif line.startswith(('o ', 'g ')): cur = line.split(maxsplit=1)[1].strip(); objs.setdefault(cur, [])
        elif line.startswith('f '):
            idx = [p.split('/') for p in line.split()[1:]]
            vi = [int(p[0]) - 1 for p in idx]
            ti = [int(p[1]) - 1 if len(p) > 1 and p[1] else 0 for p in idx]
            for k in range(1, len(vi) - 1):
                objs.setdefault(cur, []).append((vi[0], vi[k], vi[k + 1], ti[0], ti[k], ti[k + 1]))
    return np.array(V, float), np.array(T, float), {k: np.array(v, np.int64) for k, v in objs.items() if v}


def parse_map(items):
    """['ak47_Body_LOD0=main.png', ...] -> list of (object, texture)."""
    out = []
    for it in items:
        o, t = it.split('=', 1); out.append((o, t))
    return out


# ---------------------------------------------------------------- UV space
@njit(cache=True)
def _uv_raster(uvpx, P, tv, tt, W, H, pos, nrm, mask):
    for i in range(tv.shape[0]):
        a, b, c = tt[i, 0], tt[i, 1], tt[i, 2]
        x0, y0 = uvpx[a, 0], uvpx[a, 1]; x1, y1 = uvpx[b, 0], uvpx[b, 1]; x2, y2 = uvpx[c, 0], uvpx[c, 1]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        xmin = max(int(np.floor(min(x0, x1, x2))) - 1, 0); xmax = min(int(np.ceil(max(x0, x1, x2))) + 1, W - 1)
        ymin = max(int(np.floor(min(y0, y1, y2))) - 1, 0); ymax = min(int(np.ceil(max(y0, y1, y2))) + 1, H - 1)
        pa, pb, pc = P[tv[i, 0]], P[tv[i, 1]], P[tv[i, 2]]
        fn = np.cross(pb - pa, pc - pa); fn = fn / (np.sqrt((fn ** 2).sum()) + 1e-12)
        for y in range(ymin, ymax + 1):
            for x in range(xmin, xmax + 1):
                px, py = x + 0.5, y + 0.5
                w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / den
                w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / den
                w2 = 1 - w0 - w1
                inside = w0 >= -1e-6 and w1 >= -1e-6 and w2 >= -1e-6
                if not inside:
                    if mask[y, x] != 0 or min(w0, w1, w2) < -0.35: continue
                    w0 = max(w0, 0.0); w1 = max(w1, 0.0); w2 = max(w2, 0.0); s = w0 + w1 + w2; w0 /= s; w1 /= s; w2 /= s
                for k in range(3):
                    pos[y, x, k] = w0 * pa[k] + w1 * pb[k] + w2 * pc[k]
                    nrm[y, x, k] = fn[k]
                mask[y, x] = 2 if inside else 1


def uv_position_map(V, T, F, W, H, fill_gutter=True):
    """3D position and face normal for every texel of a WxH texture.
    mask: 2 = texel inside a face, 1 = 1px skirt, 0 = unused. With fill_gutter, unused texels copy the
    nearest used position, so patterns bleed past island edges (no seams with filtering)."""
    uvpx = np.stack([T[:, 0] * W, (1 - T[:, 1]) * H], 1)
    pos = np.zeros((H, W, 3)); nrm = np.zeros((H, W, 3)); mask = np.zeros((H, W), np.uint8)
    _uv_raster(uvpx, V, F[:, :3], F[:, 3:6], W, H, pos, nrm, mask)
    if fill_gutter:
        from scipy import ndimage as ndi
        idx = ndi.distance_transform_edt(mask == 0, return_distances=False, return_indices=True)
        pos = pos[idx[0], idx[1]]; nrm = nrm[idx[0], idx[1]]
    return pos, nrm, mask


def texel_size(pos, mask):
    """Median world size of one texel (for anti-aliasing widths given in model units)."""
    d = np.linalg.norm(np.diff(pos, axis=1), axis=-1)
    ok = (mask[:, 1:] == 2) & (mask[:, :-1] == 2)
    d = d[ok]
    return float(np.median(d[d < np.percentile(d, 95)]))


def footprint(T, F, sel, W, H, S=4):
    """Texture mask of the UV area covered by the selected faces."""
    m = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(m)
    for f in F[sel]:
        d.polygon([(T[t, 0] * W * S, (1 - T[t, 1]) * H * S) for t in f[3:6]], fill=255)
    return np.asarray(m.resize((W, H), Image.BOX)) > 0


def select_faces(V, F, box=None, min_y=None, abs_x_max=None, abs_x_min=None):
    """Faces whose centroid is inside box=(x0,x1,y0,y1,z0,z1); min_y: all 3 vertices above it."""
    P = V[F[:, :3]]; C = P.mean(1); sel = np.ones(len(F), bool)
    if box is not None:
        x0, x1, y0, y1, z0, z1 = box
        sel &= (C[:, 0] >= x0) & (C[:, 0] <= x1) & (C[:, 1] >= y0) & (C[:, 1] <= y1) & (C[:, 2] >= z0) & (C[:, 2] <= z1)
    if min_y is not None: sel &= P[:, :, 1].min(1) > min_y
    if abs_x_max is not None: sel &= np.abs(C[:, 0]) <= abs_x_max
    if abs_x_min is not None: sel &= np.abs(C[:, 0]) > abs_x_min
    return sel


def exclusive_footprint(T, F, sel, W, H):
    """Footprint of the selected faces minus texels shared with any other face (safe to cut)."""
    return footprint(T, F, sel, W, H) & ~footprint(T, F, ~sel, W, H)


# ---------------------------------------------------------------- previews
@njit(cache=True)
def _render(sp, depth, uvs, tv, tt, tid, texs, wh, shade, W, H, img, zb, amb):
    for i in range(tv.shape[0]):
        a, b, c = tv[i, 0], tv[i, 1], tv[i, 2]
        x0, y0 = sp[a, 0], sp[a, 1]; x1, y1 = sp[b, 0], sp[b, 1]; x2, y2 = sp[c, 0], sp[c, 1]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        xmin = max(int(min(x0, x1, x2)), 0); xmax = min(int(max(x0, x1, x2)) + 1, W - 1)
        ymin = max(int(min(y0, y1, y2)), 0); ymax = min(int(max(y0, y1, y2)) + 1, H - 1)
        t = tid[i]; tw, th = wh[t, 0], wh[t, 1]
        for y in range(ymin, ymax + 1):
            for x in range(xmin, xmax + 1):
                px, py = x + 0.5, y + 0.5
                w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / den
                w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / den
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * depth[a] + w1 * depth[b] + w2 * depth[c]
                if z >= zb[y, x]: continue
                u = w0 * uvs[tt[i, 0], 0] + w1 * uvs[tt[i, 1], 0] + w2 * uvs[tt[i, 2], 0]
                v = w0 * uvs[tt[i, 0], 1] + w1 * uvs[tt[i, 1], 1] + w2 * uvs[tt[i, 2], 1]
                tx = min(max(int(u * tw), 0), tw - 1); ty = min(max(int((1 - v) * th), 0), th - 1)
                if texs[t, ty, tx, 3] < 0.5: continue          # alpha cutoff 0.5, like the editor
                zb[y, x] = z
                for k in range(3):
                    img[y, x, k] = texs[t, ty, tx, k] * (amb + (1 - amb) * shade[i])


def camera(V, yaw, pitch, dist, target, fov, W, H):
    cy, sy, cp, spp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    fwd = np.array([sy * cp, spp, cy * cp]); eye = np.asarray(target, float) - fwd * dist
    right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
    R = V - eye
    xc, yc, zc = R @ right, R @ up, R @ fwd
    f = 0.5 * W / np.tan(fov / 2)
    return np.stack([W / 2 + f * xc / zc, H / 2 - f * yc / zc], 1), zc


def render(V, T, parts, textures, view, W=960, H=540, light=(-0.4, 0.7, -0.6), amb=0.38, bg=(0.17, 0.18, 0.2)):
    """parts: [(faces, texture_index)], textures: [float RGBA HxWx4], view: (yaw, pitch, dist, target, fov)."""
    sp, zc = camera(V, *view, W, H)
    F = np.concatenate([p[0] for p in parts]); tid = np.concatenate([np.full(len(p[0]), p[1]) for p in parts])
    keep = zc[F[:, :3]].min(1) > 0.01 * view[2]
    F, tid = F[keep], tid[keep]
    P = V[F[:, :3]]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    L = np.array(light, float); L /= np.linalg.norm(L)
    shade = np.abs(fn @ L)
    mw = max(t.shape[1] for t in textures); mh = max(t.shape[0] for t in textures)
    texs = np.zeros((len(textures), mh, mw, 4), np.float32); wh = np.zeros((len(textures), 2), np.int64)
    for i, t in enumerate(textures): texs[i, :t.shape[0], :t.shape[1]] = t; wh[i] = (t.shape[1], t.shape[0])
    img = np.zeros((H, W, 3)); img[:] = bg; zb = np.full((H, W), 1e18)
    _render(sp, zc, T, F[:, :3], F[:, 3:6], tid.astype(np.int64), texs, wh, shade, W, H, img, zb, amb)
    return np.clip(img, 0, 1)


def auto_views(V):
    """Side views from both sides, a 3/4 view and front/back views, framed on the model bbox.
    Assumes +y up (true for Rust exports); the longest horizontal axis is treated as the item's length."""
    lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; size = hi - lo
    length_axis = 2 if size[2] >= size[0] else 0
    L = size.max(); dist = L * 1.7; fov = 0.6
    side = np.pi / 2 if length_axis == 2 else 0.0
    return [((side, 0.0, dist, c, fov), 'side A'), ((side + np.pi, 0.0, dist, c, fov), 'side B'),
            ((side + 0.6, -0.35, dist * 0.9, c, fov), '3/4'), ((side - np.pi / 2, -0.1, dist, c, fov), 'end A'),
            ((side + np.pi / 2, -0.1, dist, c, fov), 'end B'), ((side + np.pi - 0.6, 0.35, dist * 0.9, c, fov), '3/4 low')]


def load_rgba(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255


# ---------------------------------------------------------------- pretty renders (Workshop previews)
@njit(cache=True)
def _render_pretty(sp, depth, uvs, tv, tt, tid, texs, wh, cn, W, H, img, zb, lights, lcol, amb, spec, gloss, rim):
    for i in range(tv.shape[0]):
        a, b, c = tv[i, 0], tv[i, 1], tv[i, 2]
        x0, y0 = sp[a, 0], sp[a, 1]; x1, y1 = sp[b, 0], sp[b, 1]; x2, y2 = sp[c, 0], sp[c, 1]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        xmin = max(int(min(x0, x1, x2)), 0); xmax = min(int(max(x0, x1, x2)) + 1, W - 1)
        ymin = max(int(min(y0, y1, y2)), 0); ymax = min(int(max(y0, y1, y2)) + 1, H - 1)
        t = tid[i]; tw, th = wh[t, 0], wh[t, 1]
        for y in range(ymin, ymax + 1):
            for x in range(xmin, xmax + 1):
                px, py = x + 0.5, y + 0.5
                w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / den
                w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / den
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * depth[a] + w1 * depth[b] + w2 * depth[c]
                if z >= zb[y, x]: continue
                u = w0 * uvs[tt[i, 0], 0] + w1 * uvs[tt[i, 1], 0] + w2 * uvs[tt[i, 2], 0]
                v = w0 * uvs[tt[i, 0], 1] + w1 * uvs[tt[i, 1], 1] + w2 * uvs[tt[i, 2], 1]
                tx = min(max(int(u * tw), 0), tw - 1); ty = min(max(int((1 - v) * th), 0), th - 1)
                if texs[t, ty, tx, 3] < 0.5: continue
                nx = w0 * cn[i, 0, 0] + w1 * cn[i, 1, 0] + w2 * cn[i, 2, 0]
                ny = w0 * cn[i, 0, 1] + w1 * cn[i, 1, 1] + w2 * cn[i, 2, 1]
                nz = w0 * cn[i, 0, 2] + w1 * cn[i, 1, 2] + w2 * cn[i, 2, 2]
                ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
                nx /= ln; ny /= ln; nz /= ln
                if nz > 0: nx = -nx; ny = -ny; nz = -nz          # two-sided: face the camera (camera looks along +z)
                zb[y, x] = z
                r = amb; g = amb; bl = amb; sr = 0.0
                for k in range(lights.shape[0]):
                    lx, ly, lz = lights[k, 0], lights[k, 1], lights[k, 2]
                    d = nx * lx + ny * ly + nz * lz
                    if d > 0:
                        r += d * lcol[k, 0]; g += d * lcol[k, 1]; bl += d * lcol[k, 2]
                        hx, hy, hz = lx, ly, lz - 1.0                 # half vector with view dir (0,0,-1)
                        hl = np.sqrt(hx * hx + hy * hy + hz * hz) + 1e-9
                        sh = max(nx * hx / hl + ny * hy / hl + nz * hz / hl, 0.0)
                        sr += (sh ** gloss) * lcol[k, 0]
                fr = (1.0 + nz) ** 3 * rim                             # rim light on silhouettes
                img[y, x, 0] = texs[t, ty, tx, 0] * r + spec * sr + fr
                img[y, x, 1] = texs[t, ty, tx, 1] * g + spec * sr + fr
                img[y, x, 2] = texs[t, ty, tx, 2] * bl + spec * sr + fr
                img[y, x, 3] = 1.0


def vertex_normals(V, F):
    P = V[F[:, :3]]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    # merge normals of vertices at the same position (UV seams split vertices)
    key = np.round(V / 1e-5).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, vn)
    vn = acc[inv]
    return vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12)


def render_pretty(V, T, parts, textures, view, W=1024, H=1024, ss=2, spec=0.25, gloss=40.0, rim=0.10, amb=0.3):
    """Smooth-shaded studio render with key/fill/back light, specular and rim. Returns RGBA float (alpha = item)."""
    Ws, Hs = W * ss, H * ss
    yaw, pitch, dist, target, fov = view
    cy, sy, cp, spp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    fwd = np.array([sy * cp, spp, cy * cp]); right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
    sp, zc = camera(V, yaw, pitch, dist, target, fov, Ws, Hs)
    F = np.concatenate([p[0] for p in parts]); tid = np.concatenate([np.full(len(p[0]), p[1]) for p in parts])
    keep = zc[F[:, :3]].min(1) > 0.01 * dist
    F, tid = F[keep], tid[keep]
    vn = vertex_normals(V, F)
    Rm = np.stack([right, up, fwd], 0)                      # world -> camera
    cn = (vn @ Rm.T)[F[:, :3]]                              # per-corner normals in camera space
    cn[..., 1] *= 1                                         # +y up in camera space
    lights = np.array([[-0.55, 0.65, -0.52], [0.7, 0.15, -0.7], [0.1, 0.5, 0.86]])   # key (front-left-top), fill (right), back
    lights /= np.linalg.norm(lights, axis=1, keepdims=True)
    lcol = np.array([[1.0, 0.97, 0.92], [0.35, 0.38, 0.45], [0.55, 0.55, 0.6]])
    mw = max(t.shape[1] for t in textures); mh = max(t.shape[0] for t in textures)
    texs = np.zeros((len(textures), mh, mw, 4), np.float32); wh = np.zeros((len(textures), 2), np.int64)
    for i, t in enumerate(textures): texs[i, :t.shape[0], :t.shape[1]] = t; wh[i] = (t.shape[1], t.shape[0])
    img = np.zeros((Hs, Ws, 4)); zb = np.full((Hs, Ws), 1e18)
    _render_pretty(sp, zc, T, F[:, :3], F[:, 3:6], tid.astype(np.int64), texs, wh, cn, Ws, Hs, img, zb, lights, lcol, amb, spec, gloss, rim)
    img = np.clip(img, 0, 1)
    if ss > 1: img = img.reshape(H, ss, W, ss, 4).mean((1, 3))
    return img


def fit_view(V, yaw, pitch, fov=0.5, fill=0.82, W=1024, H=1024):
    """Camera distance and target so the model fills `fill` of the frame."""
    c = (V.min(0) + V.max(0)) / 2; dist = np.linalg.norm(V.max(0) - V.min(0)) * 2.0
    for _ in range(4):
        sp, zc = camera(V, yaw, pitch, dist, c, fov, W, H)
        ext = max((sp[:, 0].max() - sp[:, 0].min()) / W, (sp[:, 1].max() - sp[:, 1].min()) / H)
        cx, cyy = (sp[:, 0].max() + sp[:, 0].min()) / 2, (sp[:, 1].max() + sp[:, 1].min()) / 2
        # shift target so the projected bbox is centred
        cyw, syw, cpw, spw = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        fwd = np.array([syw * cpw, spw, cyw * cpw]); right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right); up = np.cross(fwd, right)
        f = 0.5 * W / np.tan(fov / 2)
        c = c + right * (cx - W / 2) / f * dist - up * (cyy - H / 2) / f * dist
        dist *= ext / fill
    return (yaw, pitch, dist, c, fov)
