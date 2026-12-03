"""Builds a NEW character in the same style as the engine's bundled ones (classic Roblox R6 avatars), from a short
description, with no Roblox install and no internet.

    python gh/make_character.py spec.json            (spec = one character, or {"characters": [..]})

The body meshes, joints and face decals come from a bundled character (`like`); a new clothing atlas (body.png) is
painted onto the exact same UV layout, the skin colour is set, and hair / hats / facial hair are added: hair is borrowed
from a bundled character and re-coloured, hats and moustaches are made here. Result: assets/avatars_classic/<name>/.

Spec fields (all optional except name):
  name, like (default "dad"), height (default from `like`), skin "#rrggbb",
  shirt  {style: tee|long|polo|hoodie|vest|suit|apron|sweater, color, under, trim, pattern: none|stripes|checks, pattern_color, tie}
  pants  {style: long|shorts, color, pattern: none|stripes, trim}      shoes "#rrggbb"
  hair   {from: <bundled avatar name>, index: 0, color, keep: true to wear it under a hat}   or  "bald"
  hat    {type: flatcap|beret|beanie|fez|cap|bucket, color}
  face_hair {type: moustache|goatee|beard, color}
"""
import copy, glob, hashlib, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV = os.path.join(ROOT, 'assets', 'avatars_classic')


def rgb(h, default=(128, 128, 128)):
    if h is None: return np.array(default, float)
    h = h.lstrip('#')
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# ---------------------------------------------------------------------------------------------- painting
def smooth(a, lo, hi): t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)


def make_color_fn(spec):
    skin = rgb(spec.get('skin'), (245, 205, 176))
    sh = spec.get('shirt', {}); pa = spec.get('pants', {})
    style = sh.get('style', 'tee'); shirt = rgb(sh.get('color'), (60, 110, 190)); under = rgb(sh.get('under'), (240, 240, 240))
    trim = rgb(sh.get('trim'), tuple(shirt * 0.7)); pcol2 = rgb(sh.get('pattern_color'), (240, 240, 240)); pattern = sh.get('pattern', 'none')
    tie = rgb(sh.get('tie'), (150, 30, 40))
    pants = rgb(pa.get('color'), (50, 70, 110)); pstyle = pa.get('style', 'long'); ptrim = rgb(pa.get('trim'), tuple(pants * 0.75))
    ppattern = pa.get('pattern', 'none')
    shoes = rgb(spec.get('shoes'), (40, 40, 44))
    long_sleeve = style in ('long', 'hoodie', 'suit', 'sweater', 'vest') or (style == 'apron' and sh.get('sleeves', 'long') == 'long')

    def pattern_mix(base, y, x, z):
        if pattern == 'stripes':
            m = (np.floor((y + 3) / 0.32) % 2) == 0
            return np.where(m[:, None], pcol2, base)
        if pattern == 'checks':
            m = ((np.floor((y + 3) / 0.28) + np.floor((x + z + 3) / 0.28)) % 2) == 0
            return np.where(m[:, None], pcol2, base)
        return base

    def fn(part, P, Nv):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        n = len(P); col = np.tile(skin, (n, 1))
        front = Nv[:, 2] < -0.5                         # Roblox characters face -Z
        if part == 'Torso':
            c = np.tile(shirt, (n, 1)); c = pattern_mix(c, y, x, z)
            if style in ('tee', 'long', 'polo', 'sweater', 'hoodie'):
                c = np.where((y < -0.88)[:, None], trim, c)                       # hem band
                neck = front & (y > 0.78) & (np.abs(x) < 0.36 - (y < 0.9) * 0.0)
                if style == 'polo':
                    c = np.where((front & (y > 0.8) & (np.abs(x) < 0.5))[:, None], under * 0.0 + shirt * 1.15, c)
                    c = np.where((front & (np.abs(x) < 0.05) & (y > 0.1))[:, None], trim, c)         # placket
                    c = np.where((front & (np.abs(x) < 0.07) & (np.abs(((y + 3) % 0.4) - 0.2) < 0.05) & (y > 0.2))[:, None], under, c)  # buttons
                elif style == 'hoodie':
                    c = np.where((front & (y < -0.25) & (y > -0.8) & (np.abs(x) < 0.7))[:, None], c * 0.82, c)   # kangaroo pocket
                    c = np.where((front & (y > 0.7) & (np.abs(x) < 0.5))[:, None], c * 0.85, c)                  # hood opening
                    c = np.where((front & (np.abs(np.abs(x) - 0.22) < 0.03) & (y > 0.0) & (y < 0.7))[:, None], pcol2 * 0.9, c)  # drawstrings
                else:
                    c = np.where(neck[:, None], skin, c)
                if style == 'sweater':
                    c = np.where(((np.floor((y + 3) / 0.12) % 2) == 0)[:, None], c * 0.93, c)
            elif style == 'vest':
                c = np.tile(under, (n, 1)); c = np.where((front & (y > 0.8) & (np.abs(x) < 0.3))[:, None], skin, c)
                vest = (np.abs(x) > 0.32 + (np.abs(y) < 2) * 0.0) | ~front
                c = np.where((front & (np.abs(x) > 0.3))[:, None], shirt, c)
                c = np.where((~front)[:, None], shirt, c)
                c = np.where((front & (np.abs(x) < 0.02))[:, None], trim, c)
                c = np.where((front & (np.abs(x) < 0.3) & (np.abs(x) > 0.27))[:, None], trim, c)
                c = np.where((front & (np.abs(x) < 0.06) & (np.abs(((y + 3) % 0.42) - 0.21) < 0.045))[:, None], pcol2 * 0.0 + (30, 30, 30), c)
                c = np.where((~front & (np.abs(Nv[:, 0]) > 0.5))[:, None], shirt, c)
            elif style == 'suit':
                c = np.tile(shirt, (n, 1))
                c = np.where((front & (np.abs(x) < 0.34) & (y > -0.95))[:, None], under, c)                      # shirt front
                c = np.where((front & (np.abs(x) < 0.1) & (y > -0.6))[:, None], tie, c)                          # tie
                c = np.where((front & (np.abs(x) < 0.34) & (np.abs(x) > 0.3))[:, None], trim, c)                 # lapel edge
                c = np.where((front & (y > 0.78) & (np.abs(x) < 0.2))[:, None], skin, c)
            elif style == 'apron':
                base = np.tile(under, (n, 1)); base = np.where((front & (y > 0.78) & (np.abs(x) < 0.36))[:, None], skin, base)
                ap = (np.abs(x) < 0.82) & (y < 0.45) & front
                strap = front & (y >= 0.45) & (np.abs(np.abs(x) - 0.55) < 0.12)
                c = np.where((ap | strap)[:, None], shirt, base)
                c = np.where((front & (y > -0.75) & (y < -0.25) & (np.abs(x) < 0.5))[:, None], trim, c)           # big pocket
                c = np.where(((~front) & (y > 0.2))[:, None], under, c)
                c = np.where(((~front) & (y <= 0.2))[:, None], shirt, c)
            col = c
        elif part in ('Left Arm', 'Right Arm'):
            c = np.tile(shirt if style != 'apron' and style != 'vest' else under, (n, 1))
            if style == 'suit': c = np.tile(shirt, (n, 1))
            c = pattern_mix(c, y, x, z) if style not in ('vest', 'apron', 'suit') else c
            hand = y < -0.78
            cuff = (y >= -0.78) & (y < -0.62)
            if not long_sleeve:
                c = np.where((y < 0.3)[:, None], skin, c)
            else:
                c = np.where(cuff[:, None], trim if style != 'suit' else under, c)
                c = np.where(hand[:, None], skin, c)
            col = c
        elif part in ('Left Leg', 'Right Leg'):
            c = np.tile(pants, (n, 1))
            if ppattern == 'stripes': c = np.where((np.floor((x + 3) / 0.25) % 2 == 0)[:, None], pants * 1.2, c)
            c = np.where((np.abs(y - 0.0) < 0.012)[:, None], c * 0.9, c)
            if pstyle == 'shorts': c = np.where((y < 0.15)[:, None], skin, c)
            c = np.where(((y > 0.85))[:, None], ptrim, c)
            c = np.where((y < -0.72)[:, None], shoes, c)
            c = np.where(((y < -0.62) & (y >= -0.72))[:, None], np.where(pstyle == 'shorts', skin, ptrim * 1.1), c)
            col = c
        # --- baked "light": darker toward box edges, faint weave, gentle noise
        hx, hy, hz = (1.0, 1.0, 0.5) if part == 'Torso' else (0.5, 1.0, 0.5)
        ex = np.where(np.abs(Nv[:, 0]) < 0.5, hx - np.abs(x), 9); ey = np.where(np.abs(Nv[:, 1]) < 0.5, hy - np.abs(y), 9); ez = np.where(np.abs(Nv[:, 2]) < 0.5, hz - np.abs(z), 9)
        d = np.minimum(np.minimum(ex, ey), ez)
        ao = 1.0 - 0.20 * (1 - smooth(d, 0.0, 0.22))
        weave = 1.0 + 0.020 * np.sin(x * 70) * np.sin(y * 70 + z * 30) + 0.012 * np.sin((x + y) * 140)
        rng = np.random.default_rng(int((np.abs(P).sum() * 1000) % 2 ** 31))
        noise = 1.0 + rng.normal(0, 0.008, n)
        return np.clip(col * (ao * weave * noise)[:, None], 0, 255)
    return fn


def paint_atlas(avatar, fn, W, H, skin):
    img = np.zeros((H, W, 3), float); mask = np.zeros((H, W), bool)
    for pname, part in avatar['parts'].items():
        if part.get('texture') != 'body.png': continue
        V = np.array(part['verts'], float); N = np.array(part['normals'], float); U = np.array(part['uvs'], float)
        for tri in part['faces']:
            uv = U[tri] * [W - 1, 0]; uv[:, 1] = U[tri][:, 1] * (H - 1)      # the engine reads the atlas with V pointing up (row 0 = v 0)
            x0, x1 = int(np.floor(uv[:, 0].min())) - 1, int(np.ceil(uv[:, 0].max())) + 1
            y0, y1 = int(np.floor(uv[:, 1].min())) - 1, int(np.ceil(uv[:, 1].max())) + 1
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.0, np.arange(y0, y1 + 1) + 0.0)
            (ax, ay), (bx, by), (cx, cy) = uv
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9: continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            l3 = 1 - l1 - l2
            ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
            if not ins.any(): continue
            w = np.stack([l1[ins], l2[ins], l3[ins]], 1)
            P = w @ V[tri]; Nv = w @ N[tri]; Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-9)
            col = fn(pname, P, Nv)
            yy, xx = gy[ins].astype(int), gx[ins].astype(int)
            img[yy, xx] = col; mask[yy, xx] = True
    idx = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    img = img[idx[0], idx[1]]                         # bleed painted colours into the gaps (no seams)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')


# ---------------------------------------------------------------------------------------------- accessories
def sphere(center, radii, nu=20, nv=12, top_only=False, rot=None):
    """UV-sphere (or its upper half) as triangles. All UVs point at one pixel of a solid-colour texture."""
    V, N = [], []
    v_max = np.pi / 2 if top_only else np.pi
    for j in range(nv + 1):
        th = v_max * j / nv
        for i in range(nu + 1):
            ph = 2 * np.pi * i / nu
            p = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)])
            n = p / np.array(radii); n /= np.linalg.norm(n)
            V.append(p * np.array(radii) + np.array(center)); N.append(n)
    F = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + 1; c = a + nu + 1; d = c + 1
            F += [[a, c, b], [b, c, d]]
    V = np.array(V); N = np.array(N)
    if rot is not None:
        R = np.array(rot).reshape(3, 3); c0 = np.array(center); V = (V - c0) @ R.T + c0; N = N @ R.T
    return V.tolist(), N.tolist(), [[0.5, 0.5]] * len(V), F


def cylinder(center, r_bot, r_top, h, nu=24, cap=True):
    V, N, F = [], [], []
    for k, (y, r) in enumerate(((-h / 2, r_bot), (h / 2, r_top))):
        for i in range(nu + 1):
            ph = 2 * np.pi * i / nu; V.append([center[0] + r * np.cos(ph), center[1] + y, center[2] + r * np.sin(ph)]); N.append([np.cos(ph), 0.3, np.sin(ph)])
    for i in range(nu):
        a, b, c, d = i, i + 1, i + nu + 1, i + nu + 2
        F += [[a, c, b], [b, c, d]]
    if cap:
        base = len(V); V.append([center[0], center[1] + h / 2, center[2]]); N.append([0, 1, 0])
        for i in range(nu + 1): ph = 2 * np.pi * i / nu; V.append([center[0] + r_top * np.cos(ph), center[1] + h / 2, center[2] + r_top * np.sin(ph)]); N.append([0, 1, 0])
        for i in range(nu): F.append([base, base + 1 + i, base + 2 + i])
    return V, N, [[0.5, 0.5]] * len(V), F


def box(center, size, tilt=0.0):
    cx, cy, cz = center; sx, sy, sz = [s / 2 for s in size]
    V, N, F = [], [], []
    faces = [((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]), ((0, 0, -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)]),
             ((1, 0, 0), [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]), ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
             ((0, 1, 0), [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]), ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)])]
    ct, st = np.cos(tilt), np.sin(tilt)
    for n, quad in faces:
        b = len(V)
        for q in quad:
            y, z = q[1] * sy, q[2] * sz
            V.append([cx + q[0] * sx, cy + y * ct - z * st, cz + y * st + z * ct]); N.append(list(n))
        F += [[b, b + 1, b + 2], [b, b + 2, b + 3]]
    return V, N, [[0.5, 0.5]] * len(V), F


def merge(*meshes):
    V, N, U, F = [], [], [], []
    for v, n, u, f in meshes:
        o = len(V); V += v; N += n; U += u; F += [[a + o for a in t] for t in f]
    return V, N, U, F


def solid_png(path, color):
    c = np.clip(color, 0, 255).astype(np.uint8)
    Image.fromarray(np.tile(np.array([c[0], c[1], c[2], 255], np.uint8), (16, 16, 1)), 'RGBA').save(path)


def hat_mesh(kind):
    if kind == 'flatcap':       # flat "kasket": low dome, round brim in front
        dome = sphere((0, 0.5, -0.06), (0.70, 0.30, 0.74), top_only=True)
        crown = sphere((0, 0.58, -0.02), (0.64, 0.20, 0.66), top_only=True)
        brim = box((0, 0.52, -0.80), (0.74, 0.05, 0.40), tilt=0.12)
        return merge(dome, crown, brim)
    if kind == 'beret':
        return merge(sphere((0.05, 0.55, 0), (0.78, 0.26, 0.76), top_only=True), sphere((0.05, 0.50, 0), (0.70, 0.08, 0.68), top_only=True), box((0.05, 0.86, 0), (0.08, 0.10, 0.08)))
    if kind == 'beanie':
        return merge(sphere((0, 0.35, 0), (0.68, 0.62, 0.68), top_only=True), cylinder((0, 0.40, 0), 0.69, 0.69, 0.30, cap=False), sphere((0, 0.97, 0), (0.12, 0.12, 0.12)))
    if kind == 'fez':
        return merge(cylinder((0, 0.88, 0), 0.52, 0.42, 0.62), box((0.24, 1.12, 0.14), (0.04, 0.30, 0.04), tilt=0))
    if kind == 'bucket':
        return merge(cylinder((0, 0.80, 0), 0.62, 0.58, 0.46), cylinder((0, 0.57, 0), 0.98, 0.98, 0.05, cap=False))
    if kind == 'scarf':         # basortusu: covers the hair, frames the face, falls over the shoulders at the back
        dome = sphere((0, 0.40, 0.04), (0.70, 0.62, 0.74), top_only=True)
        band = cylinder((0, 0.36, 0.05), 0.70, 0.70, 0.18, cap=False)
        sides = merge(box((-0.62, -0.05, 0.22), (0.24, 1.00, 0.86)), box((0.62, -0.05, 0.22), (0.24, 1.00, 0.86)))
        back = box((0, -0.30, 0.60), (1.40, 1.45, 0.26))
        fall = merge(box((-0.50, -0.95, 0.58), (0.44, 0.36, 0.30)), box((0.50, -0.95, 0.58), (0.44, 0.36, 0.30)))
        return merge(dome, band, sides, back, fall)
    if kind == 'chef':          # tall white chef hat
        return merge(cylinder((0, 0.60, 0), 0.55, 0.55, 0.30), cylinder((0, 0.98, 0), 0.50, 0.62, 0.50), sphere((0, 1.20, 0), (0.66, 0.36, 0.66), top_only=True))
    if kind == 'hardhat':       # construction helmet with a short peak
        return merge(sphere((0, 0.40, 0), (0.70, 0.52, 0.72), top_only=True), cylinder((0, 0.38, 0), 0.74, 0.74, 0.08, cap=False), box((0, 0.42, -0.78), (0.70, 0.06, 0.30), tilt=0.1), box((0, 0.88, 0), (0.12, 0.10, 1.00)))
    if kind == 'police':        # flat-topped cap with a peak
        return merge(cylinder((0, 0.58, 0), 0.62, 0.66, 0.34), box((0, 0.76, 0.0), (1.20, 0.05, 1.20)), box((0, 0.44, -0.80), (0.78, 0.05, 0.42), tilt=0.22), cylinder((0, 0.50, 0), 0.665, 0.665, 0.10, cap=False))
    # cap (baseball): dome + brim
    return merge(sphere((0, 0.45, 0.02), (0.68, 0.46, 0.70), top_only=True), box((0, 0.56, -0.86), (0.66, 0.05, 0.50), tilt=0.28))


def face_hair_mesh(kind):
    z = -0.64
    if kind == 'moustache':
        L = sphere((-0.17, -0.20, z), (0.20, 0.07, 0.07), rot=_rotz(0.35)); R = sphere((0.17, -0.20, z), (0.20, 0.07, 0.07), rot=_rotz(-0.35))
        return merge(L, R, box((0, -0.17, z + 0.01), (0.12, 0.08, 0.07)))
    if kind == 'bigmoustache':      # thick Turkish biyik
        L = sphere((-0.20, -0.19, z), (0.27, 0.10, 0.09), rot=_rotz(0.42)); R = sphere((0.20, -0.19, z), (0.27, 0.10, 0.09), rot=_rotz(-0.42))
        return merge(L, R, box((0, -0.16, z + 0.01), (0.16, 0.10, 0.09)))
    if kind == 'goatee':
        return merge(sphere((0, -0.45, z + 0.04), (0.17, 0.17, 0.09)), sphere((0, -0.20, z), (0.22, 0.05, 0.06)))
    # beard: jaw + chin, leaves the mouth free
    return merge(sphere((0, -0.50, -0.26), (0.64, 0.20, 0.44)), sphere((0, -0.24, z), (0.30, 0.055, 0.06)), sphere((0, -0.62, -0.50), (0.28, 0.14, 0.16)))


def _rotz(a):
    c, s = np.cos(a), np.sin(a); return [c, -s, 0, s, c, 0, 0, 0, 1]


def tint_texture(src, dst, color):
    """Re-colour a hair texture: keep its light/dark detail, replace its colour."""
    im = np.array(Image.open(src).convert('RGBA')).astype(float)
    a = im[..., 3]; L = im[..., :3].mean(-1)
    ref = max(1.0, L[a > 128].mean()) if (a > 128).any() else 128.0
    out = np.clip(np.clip(L / ref, 0, 1.18)[..., None] * color[None, None, :] * 0.92, 0, 255)
    Image.fromarray(np.dstack([out, a]).astype(np.uint8), 'RGBA').save(dst)


# ---------------------------------------------------------------------------------------------- build
def build(spec, out_root=None):
    name = spec['name']; like = spec.get('like', 'dad')
    T = json.load(open(os.path.join(AV, like, 'avatar.json')))
    out = os.path.join(out_root or AV, name); os.makedirs(out, exist_ok=True)
    av = copy.deepcopy(T); av['name'] = name
    if spec.get('height'): av['height'] = float(spec['height'])
    skin = rgb(spec.get('skin'), tuple(np.array(T['parts']['Head']['color']) * 255))
    av['parts']['Head']['color'] = [float(c) / 255 for c in skin]
    spec = dict(spec, skin='#%02x%02x%02x' % tuple(int(c) for c in skin))
    ref = Image.open(os.path.join(AV, like, 'body.png')); W, H = ref.size
    paint_atlas(av, make_color_fn(spec), W, H, skin).save(os.path.join(out, 'body.png'))
    Image.open(os.path.join(AV, like, 'face.png')).save(os.path.join(out, 'face.png'))
    accs = []
    seed = int(hashlib.md5(name.encode()).hexdigest()[:6], 16)

    def add(mesh, color, label, base):
        aid = 9000000000 + seed * 10 + base; fn = 'acc_%d.png' % aid
        solid_png(os.path.join(out, fn), color)
        V, N, U, F = mesh
        accs.append(dict(id=aid, name=label, part='Head', texture=fn, tint=[1.0, 1.0, 1.0], verts=[[round(x, 4) for x in v] for v in V],
                         normals=[[round(x, 4) for x in n] for n in N], uvs=U, faces=F))
    hair = spec.get('hair')
    if hair and hair != 'bald' and not (spec.get('hat') and not (isinstance(hair, dict) and hair.get('keep'))):   # a hat replaces the hair (it would poke through)
        src = json.load(open(os.path.join(AV, hair.get('from', 'dad'), 'avatar.json')))['accessories'][hair.get('index', 0)]
        aid = 9000000000 + seed * 10; fn = 'acc_%d.png' % aid
        tint_texture(os.path.join(AV, hair.get('from', 'dad'), src['texture']), os.path.join(out, fn), rgb(hair.get('color'), (60, 40, 30)))
        a = copy.deepcopy(src); a.update(id=aid, texture=fn, tint=[1.0, 1.0, 1.0]); accs.append(a)
    if spec.get('hat'):
        h = spec['hat']; add(hat_mesh(h.get('type', 'cap')), rgb(h.get('color'), (80, 80, 90)), 'hat', 1)
    if spec.get('face_hair'):
        f = spec['face_hair']; add(face_hair_mesh(f.get('type', 'moustache')), rgb(f.get('color'), (40, 28, 20)), 'face hair', 2)
    av['accessories'] = accs
    json.dump(av, open(os.path.join(out, 'avatar.json'), 'w'), separators=(',', ':'))
    return out


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    for c in (spec['characters'] if 'characters' in spec else [spec]):
        print('built', build(c))
