"""ontario3.py - FISHWAY 'digital Toronto' V3: Humber River at Old Mill, one world, cameras that can turn.

Geography (text-verified, see library/environments/ontario/V3_REFERENCE_BOARD.md):
  * Old Mill Bridge carries Old Mill Rd (west side) / Catherine St (east side) east-west across the Humber.
  * The river flows south. Etienne Brule Park lies NORTH of the bridge on the east bank.
  * Old Mill Dr runs north from Bloor St W (~500 m) to Catherine St; Catherine St runs west to the bridge.
  * The park lot entrance is on the north side of Catherine St, ~40 m west of Old Mill Dr ("10 Catherine St",
    "parking lot on the north east side of the Old Mill bridge").
  * The Humber River Recreational Trail starts beside the lot and runs north along the river (two parallel paths).
  * The Old Mill Dam: a ~1.5 m concrete weir north of the bridge "at a bend in the river".
  * The Old Mill (hotel) is on the west bank by the bridge. Home Smith Park runs along the west bank north of it.
  * Riverside Dr on the high east bank (Carrying Place Trail; old oak grove).
  * South: the TTC Line 2 bridge over the Humber (Old Mill station's east half is on a viaduct), then Bloor St.
UNVERIFIED (placeholders, flagged on the board): lot shape/size/stall layout; Catherine St length and Old Mill Dr
curvature; weir distance and the bend direction; deck width; which side of Old Mill Rd the hotel stands; distances to
the TTC/Bloor bridges; valley wall positions; exact vegetation.

World units: metres. X east, Z north, Y up. Origin: centre of the bridge's south face at water level.
Camera: Cam(x, z, h, yaw, f, hor) - yaw 0 looks north, +pi/2 east, pi south, -pi/2 west.
"""
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import vista as V
import fwworld as F
import ontario as O1                       # tree species, bridge face texture, inn texture, time-of-day palettes

W, H = 540, 960
CACHE = "/tmp/e2/o3cache"

# ------------------------------------------------------------------ the map (all placeholders marked)
RIVER_HW = 13.0                            # ~26 m channel                                        [unverified width]
BRIDGE_Z0, BRIDGE_D = 0.0, 9.0             # south face, deck width                                [deck unverified]
CATH_Z = (0.5, 8.5)                        # Catherine St / Old Mill Rd carriageway on the bridge line
OMD_X = (148.0, 156.0)                     # Old Mill Dr, running north-south                     [position unverified]
CATH_X = (30.0, OMD_X[1])                  # Catherine St from the bridge's east end to Old Mill Dr [length unverified]
LOT = (42.0, 112.0, 12.0, 48.0)            # parking lot x0, x1, z0, z1                           [SHAPE UNVERIFIED]
LOT_ENTRY_X = (108.0, 115.0)               # entrance on the north side of Catherine, ~40 m west of Old Mill Dr
TRAILS = [(19.5, 21.5), (24.0, 26.5)]      # two parallel paths (pedestrian / bike) along the east bank, north of lot
TRAIL_Z0 = 14.0
BAR_E = (13.0, 18.0)                       # cobble/shale edge on the east bank
BAR_W = (-17.0, -13.0)
WEIR_Z = 140.0                             # the Old Mill Dam                                     [distance unverified]
TTC_Z, BLOOR_Z = -260.0, -300.0            # subway bridge and Bloor St bridge                     [distances unverified]
SLOPE_E, SLOPE_W = 175.0, -48.0            # valley walls                                          [unverified]
X0, X1, Z0, Z1 = -90.0, 200.0, -340.0, 260.0
FOG = O1.FOG
TOD = O1.TOD
SUN_AZ = {"dawn": 85, "morning": 120, "midday": 180, "afternoon": 235, "golden": 260, "sunset": 275}   # degrees from north
SUN_EL = {"dawn": 2, "morning": 25, "midday": 45, "afternoon": 30, "golden": 10, "sunset": 1}


def depth(X):
    X = np.asarray(X, np.float32)
    return np.clip((RIVER_HW - np.abs(X)) * 0.1, 0, 0.95)


# ------------------------------------------------------------------ camera with heading
class Cam:
    def __init__(self, x, z, h=1.6, yaw=0.0, f=340.0, hor=480, cx=W / 2):
        self.x, self.z, self.h, self.yaw, self.f, self.hor, self.cx = x, z, h, yaw, f, hor, cx
        self.fx, self.fz = np.sin(yaw), np.cos(yaw)
        self.rx, self.rz = np.cos(yaw), -np.sin(yaw)

    def dl(self, X, Z):
        dx, dz = np.asarray(X, float) - self.x, np.asarray(Z, float) - self.z
        return dx * self.fx + dz * self.fz, dx * self.rx + dz * self.rz

    def proj(self, X, Y, Z):
        d, l = self.dl(X, Z)
        d = np.maximum(d, 1e-3)
        return self.cx + self.f * l / d, self.hor + self.f * (self.h - np.asarray(Y, float)) / d, d

    def sx(self, X, Z):
        return float(self.proj(X, 0, Z)[0])

    def sy(self, Y, Z, X=None):
        X = self.x + self.fx * 10 if X is None else X
        return float(self.proj(X, Y, Z)[1])


def clip_poly(pts3, cam, near=0.4):
    """Sutherland-Hodgman against the near plane, then project. pts3: [(X, Y, Z)]."""
    ds = [cam.dl(p[0], p[2])[0] for p in pts3]
    out = []
    n = len(pts3)
    for i in range(n):
        a, b = pts3[i], pts3[(i + 1) % n]
        da, db = ds[i], ds[(i + 1) % n]
        if da >= near:
            out.append(a)
        if (da >= near) != (db >= near):
            u = (near - da) / (db - da)
            out.append(tuple(a[k] + (b[k] - a[k]) * u for k in range(3)))
    if len(out) < 3:
        return None
    return [(float(cam.proj(*p)[0]), float(cam.proj(*p)[1])) for p in out]


# ------------------------------------------------------------------ sky that knows where the sun is
def sky(cam, tod):
    top, mid, hor, _, sy_, scol, gk = TOD[tod]
    a = V.grad(W, H, [(0, top), (0.32, mid), (min(0.95, cam.hor / H), hor), (1, hor)])
    rel = np.radians(SUN_AZ[tod]) - cam.yaw
    rel = (rel + np.pi) % (2 * np.pi) - np.pi
    if abs(rel) < np.radians(80):
        sx = cam.cx + cam.f * np.tan(rel)
        sy = cam.hor - cam.f * np.tan(np.radians(SUN_EL[tod]))
        V.glow(a, sx, sy, 300, scol, gk, 1.4)
        V.glow(a, sx, sy, 22, (255, 250, 230), 1.0 if tod in ("dawn", "sunset", "golden") else 0.5, 1.0)
    else:                                                               # sun behind the camera: gentle even sky
        V.glow(a, W / 2, cam.hor, 400, hor, 0.25, 1.6)
    return a


def light_side(cam, tod):
    """+1 if the sun is to the camera's right, -1 left (for rim light on sprites)."""
    rel = (np.radians(SUN_AZ[tod]) - cam.yaw + np.pi) % (2 * np.pi) - np.pi
    return 1 if rel > 0 else -1


# ------------------------------------------------------------------ ground classes and painted maps
# 0 water, 1 east edge cobbles, 2 west edge, 3 grass, 4 trail, 5 forest floor/slope, 6 road/lot asphalt, 7 sidewalk
def classify(X, Z):
    c = np.full(np.broadcast(X, Z).shape, 3, np.int8)
    wob = 0.7 * np.sin(Z / 9.0) + 0.4 * np.sin(Z / 2.7 + 1)
    Xe = X - wob
    c[np.abs(Xe) < RIVER_HW] = 0
    c[(Xe >= BAR_E[0]) & (Xe < BAR_E[1])] = 1
    c[(Xe >= BAR_W[0]) & (Xe < BAR_W[1])] = 2
    for a, b in TRAILS:
        c[(X >= a) & (X < b) & (Z > TRAIL_Z0)] = 4
    road_ew = (Z >= CATH_Z[0]) & (Z < CATH_Z[1]) & (np.abs(X) > RIVER_HW + 4)              # Catherine St / Old Mill Rd
    road_ew &= (X < CATH_X[1]) & (X > -90)
    omd = (X >= OMD_X[0]) & (X < OMD_X[1]) & (Z < CATH_Z[1])
    lot = (X >= LOT[0]) & (X < LOT[1]) & (Z >= LOT[2]) & (Z < LOT[3])
    entry = (X >= LOT_ENTRY_X[0]) & (X < LOT_ENTRY_X[1]) & (Z >= CATH_Z[1]) & (Z < LOT[2] + 2)
    c[road_ew | omd | lot | entry] = 6
    side = ((np.abs(Z - CATH_Z[0] + 1.0) < 1.0) | (np.abs(Z - CATH_Z[1] - 1.0) < 1.0)) & (X > 30) & (X < CATH_X[1]) & ~entry
    c[side] = 7
    c[(X > SLOPE_E) | (X < SLOPE_W)] = 5
    return c


def paint(w, h, ppm, x0, z0, seed, detail):
    X = (np.arange(w) / ppm + x0)[None, :].repeat(h, 0)
    Z = (np.arange(h) / ppm + z0)[:, None].repeat(w, 1)
    cls = classify(X, Z)
    n1 = V.noise2d(w, h, seed, cell=max(4, int(ppm * 1.5)), octaves=3)
    n2 = V.noise2d(w, h, seed + 1, cell=max(2, int(ppm * 0.25)), octaves=2)
    out = np.zeros((h, w, 3), np.float32)
    pal = {0: np.stack([96 + 30 * n1, 92 + 26 * n1, 70 + 20 * n1], -1),
           1: np.stack([142 + 34 * n1, 136 + 30 * n1, 124 + 26 * n1], -1),
           2: np.stack([142 + 34 * n1, 136 + 30 * n1, 124 + 26 * n1], -1),
           3: np.stack([74 + 30 * n1 + 10 * n2, 102 + 32 * n1 + 8 * n2, 46 + 14 * n1], -1),
           4: np.stack([90 + 10 * n2, 90 + 10 * n2, 94 + 10 * n2], -1),
           5: np.stack([60 + 20 * n1, 56 + 18 * n1, 40 + 12 * n1], -1),
           6: np.stack([74 + 12 * n2 + 6 * n1, 74 + 12 * n2 + 6 * n1, 78 + 12 * n2 + 6 * n1], -1),
           7: np.stack([150 + 8 * n2, 148 + 8 * n2, 140 + 8 * n2], -1)}
    for k, c in pal.items():
        out[cls == k] = c[cls == k]
    # road paint: yellow centre line on Catherine/Old Mill Rd and Old Mill Dr (common in Toronto; exact markings unverified)
    cl1 = (cls == 6) & (np.abs(Z - (CATH_Z[0] + CATH_Z[1]) / 2) < 0.08) & (X > 30) & (X < OMD_X[0]) & ((X % 6) < 3)
    cl2 = (cls == 6) & (np.abs(X - (OMD_X[0] + OMD_X[1]) / 2) < 0.08) & (Z < CATH_Z[0]) & ((Z % 6) < 3)
    out[cl1 | cl2] = np.array([214, 180, 60])
    stall = (cls == 6) & (X > LOT[0] + 2) & (X < LOT[1] - 8) & (((Z > LOT[2] + 1) & (Z < LOT[2] + 6.5)) | ((Z > LOT[3] - 6.5) & (Z < LOT[3] - 1))) \
        & ((np.abs((X - LOT[0]) % 2.7)) < 0.07)
    out[stall] = np.array([206, 206, 198])
    img = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    if detail:
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(seed + 9)
        SH = [(150, 144, 132), (124, 120, 112), (170, 164, 150), (108, 104, 98), (156, 140, 118), (94, 90, 86), (184, 178, 164)]
        n = int(w * h / 26)
        xs, zs = rng.uniform(0, w, n), rng.uniform(0, h, n)
        for i in range(n):
            kk = cls[int(zs[i]), int(xs[i])]
            if kk not in (0, 1, 2):
                continue
            r = rng.uniform(0.025, 0.085) * ppm
            c = np.array(SH[i % len(SH)], np.float32) * (0.7 if kk == 0 else 1.0)
            d.ellipse([xs[i] - r, zs[i] - r * 0.6, xs[i] + r, zs[i] + r * 0.6], fill=tuple(int(v * 0.74) for v in c))
            d.ellipse([xs[i] - r, zs[i] - r * 0.6, xs[i] + r * 0.5, zs[i] - r * 0.05], fill=tuple(int(v) for v in c))
        for i in range(int(w * h / 80)):
            cx, cy = rng.uniform(0, w), rng.uniform(0, h)
            if cls[int(cy), int(cx)] == 3:
                d.line([(cx, cy), (cx + rng.uniform(-2, 2), cy - rng.uniform(2, 5))], fill=(58, 90, 40))
        img = img.filter(ImageFilter.BoxBlur(0.6))
    return np.asarray(img).astype(np.uint8), cls.astype(np.uint8)


class Patch:
    def __init__(self, name, x0, x1, z0, z1, ppm, detail):
        self.x0, self.z0, self.ppm = x0, z0, ppm
        w, h = int((x1 - x0) * ppm), int((z1 - z0) * ppm)
        fn = os.path.join(CACHE, f"{name}_{ppm}.npz")
        if os.path.exists(fn):
            z = np.load(fn)
            self.img, self.cls = z["img"], z["cls"]
        else:
            os.makedirs(CACHE, exist_ok=True)
            parts = []
            step = max(1, int(4e6 // max(1, w)))
            for r0 in range(0, h, step):
                parts.append(paint(w, min(step, h - r0), ppm, x0, z0 + r0 / ppm, hash(name) % 1000 + r0, detail))
            self.img = np.concatenate([p[0] for p in parts], 0)
            self.cls = np.concatenate([p[1] for p in parts], 0)
            np.savez(fn, img=self.img, cls=self.cls)
        self.h, self.w = self.cls.shape
        self.mips = [self.img.astype(np.float32)]
        if not detail:
            for _ in range(3):
                m = self.mips[-1]
                hh, ww = m.shape[0] // 2 * 2, m.shape[1] // 2 * 2
                self.mips.append(m[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).mean((1, 3)))

    def sample(self, X, Z, lvl=0):
        m = self.mips[min(lvl, len(self.mips) - 1)]
        s = self.ppm / 2 ** min(lvl, len(self.mips) - 1)
        u = ((X - self.x0) * s).astype(int)
        v = ((Z - self.z0) * s).astype(int)
        ok = (u >= 0) & (u < m.shape[1]) & (v >= 0) & (v < m.shape[0])
        uu, vv = u.clip(0, m.shape[1] - 1), v.clip(0, m.shape[0] - 1)
        cu = ((X - self.x0) * self.ppm).astype(int).clip(0, self.w - 1)
        cv = ((Z - self.z0) * self.ppm).astype(int).clip(0, self.h - 1)
        return m[vv, uu], self.cls[cv, cu], ok


_G = None


def ground():
    global _G
    if _G is None:
        _G = dict(far=Patch("far", X0, X1, Z0, Z1, 6, False),
                  det=[Patch("arrive", 28, 170, -60, 60, 24, True),       # Old Mill Dr / Catherine / lot
                       Patch("bank", 2, 32, -40, 160, 60, True),          # east bank fishing reach + trail
                       Patch("bankU", 6, 22, 20, 120, 140, True)])        # ultra detail where people stand and wade
    return _G


def ground_row(X, Z, dist, f):
    g = ground()
    far = g["far"]
    lvl = int(np.clip(np.round(np.log2(max(1e-6, far.ppm * dist / f))), 0, 3))
    col, cls, _ = far.sample(X, Z, lvl)
    col = col.astype(np.float32).copy()
    cls = cls.copy()
    for p in g["det"]:
        zt = f / p.ppm * 1.15
        if dist > zt * 1.4:
            continue
        c2, k2, ok = p.sample(X, Z)
        if not ok.any():
            continue
        wgt = float(np.clip((zt * 1.4 - dist) / (zt * 0.6), 0, 1))
        col[ok] = col[ok] * (1 - wgt) + c2[ok] * wgt
        if wgt > 0.5:
            cls[ok] = k2[ok]
    return col, cls


# ------------------------------------------------------------------ vegetation: urban river valley mix
def _trees():
    rng = np.random.default_rng(3303)
    out = []
    def ok(X, Z):
        c = classify(np.array([X]), np.array([Z]))[0]
        return c in (3, 5) and not (abs(Z - 4.5) < 9 and X > -60)
    for i in range(2600):                                              # slopes: oak, maple, beech-like broadleaf, white pine
        X = rng.uniform(SLOPE_E - 2, SLOPE_E + 30) if i % 2 else rng.uniform(SLOPE_W - 34, SLOPE_W + 2)
        Z = rng.uniform(Z0 + 5, Z1)
        if not ok(X, Z):
            continue
        r = rng.random()
        kind = "oak" if r < 0.42 else "maple" if r < 0.78 else "pine" if r < 0.9 else "birch"
        y = min(28.0, (X - SLOPE_E) * 0.8) if X > SLOPE_E else min(26.0, (SLOPE_W - X) * 0.75) if X < SLOPE_W else 0.0
        out.append((Z, X, max(0.0, y), kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    for i in range(900):                                               # park flats: scattered big trees, clumps by the river
        X = rng.uniform(SLOPE_W + 2, SLOPE_E - 2)
        Z = rng.uniform(Z0 + 5, Z1)
        if not ok(X, Z):
            continue
        near = abs(abs(X) - 20) < 6
        if not near and rng.random() < 0.55:
            continue
        r = rng.random()
        kind = ("willow" if r < 0.35 else "maple" if r < 0.7 else "oak") if near else ("maple" if r < 0.5 else "oak" if r < 0.8 else "birch")
        out.append((Z, X, 0.0, kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    return out


TREES = _trees()


@lru_cache(8192)
def tree_img(kind, seed, w, h, flip, fk, tint):
    return O1._scaled(kind, seed, w, h, flip, fk, tint)


# ------------------------------------------------------------------ planar objects drawn by ray casting (any view angle)
def ray_plane_pixels(cam, bbox, axis, value):
    """For screen pixels in bbox, intersect view rays with the plane axis(=X or Z)=value. Returns grid coords and
    world (Xw, Yw, Zw) plus depth, only where the plane is in front of the camera."""
    x0, y0, x1, y1 = [int(v) for v in bbox]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    px, py = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    a = (px - cam.cx) / cam.f
    b = (cam.hor - py) / cam.f
    dX = cam.fx + a * cam.rx
    dZ = cam.fz + a * cam.rz
    if axis == "Z":
        s = (value - cam.z) / np.where(np.abs(dZ) < 1e-6, 1e-6, dZ)
    else:
        s = (value - cam.x) / np.where(np.abs(dX) < 1e-6, 1e-6, dX)
    Xw, Zw, Yw = cam.x + s * dX, cam.z + s * dZ, cam.h + s * b
    return (x0, y0, x1, y1), Xw, Yw, Zw, s


def draw_plane_texture(img, cam, tex, axis, value, u0, v_top, ppm, u_axis_sign=1, tint=None, mask_fn=None):
    """Paint an RGBA texture lying in a vertical plane (axis=value). Texture u runs along the other horizontal axis
    from u0 (metres), v runs down from v_top (metres). Returns the alpha mask actually painted (for the barrel test)."""
    tw, th = tex.size
    span_u, span_v = tw / ppm, th / ppm
    if axis == "Z":
        corners = [(u0, v_top, value), (u0 + span_u * u_axis_sign, v_top, value), (u0 + span_u * u_axis_sign, v_top - span_v, value),
                   (u0, v_top - span_v, value)]
    else:
        corners = [(value, v_top, u0), (value, v_top, u0 + span_u * u_axis_sign), (value, v_top - span_v, u0 + span_u * u_axis_sign),
                   (value, v_top - span_v, u0)]
    pts = clip_poly(corners, cam)
    if pts is None:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    r = ray_plane_pixels(cam, (min(xs) - 1, min(ys) - 1, max(xs) + 2, max(ys) + 2), axis, value)
    if r is None:
        return None
    (x0, y0, x1, y1), Xw, Yw, Zw, s = r
    u = ((Xw if axis == "Z" else Zw) - u0) * u_axis_sign * ppm
    v = (v_top - Yw) * ppm
    ok = (s > 0.3) & (u >= 0) & (u < tw) & (v >= 0) & (v < th)
    ta = np.asarray(tex)
    uu, vv = u.clip(0, tw - 1).astype(int), v.clip(0, th - 1).astype(int)
    samp = ta[vv, uu].astype(np.float32)
    al = ok & (samp[..., 3] > 128)
    if mask_fn is not None:
        al &= mask_fn(Xw, Yw, Zw)
    if tint is not None:
        samp[..., :3] = samp[..., :3] * (1 - tint[1]) + np.array(tint[0]) * tint[1]
    base = np.asarray(img)[y0:y1, x0:x1].astype(np.float32)
    base[al] = samp[al]
    out = np.asarray(img).copy()
    out[y0:y1, x0:x1] = base.clip(0, 255).astype(np.uint8)
    img.paste(Image.fromarray(out))
    return (x0, y0, x1, y1), Xw, Yw, Zw, s, al


# ------------------------------------------------------------------ Old Mill Bridge (three stone-faced arches), both faces
ARCHES = O1.ARCHES


def in_arch(Xw, Yw):
    Xw, Yw = np.broadcast_arrays(Xw, Yw)
    m = np.zeros(Xw.shape, bool)
    for cx, hs in ARCHES:
        e = ((Xw - cx) / hs) ** 2 + ((Yw - O1.SPRING) / O1.RISE) ** 2 < 1
        m |= (e & (Yw >= O1.SPRING)) | ((np.abs(Xw - cx) < hs) & (Yw < O1.SPRING))
    return m


def draw_bridge(img, cam, tod, refl=None):
    face, x0, ytop = O1.bridge_face(24)
    kt, ka = O1.light_tint(tod)
    south = cam.z < BRIDGE_Z0 + BRIDGE_D / 2
    zn = BRIDGE_Z0 if south else BRIDGE_Z0 + BRIDGE_D
    zf = BRIDGE_Z0 + BRIDGE_D if south else BRIDGE_Z0
    shade = 1.0 if south else 0.82                                     # north face sits in shade most of the day
    tex = face if south else face.transpose(Image.FLIP_LEFT_RIGHT)
    u0 = x0 if south else -x0
    sign = 1 if south else -1
    res = draw_plane_texture(img, cam, tex, "Z", zn, u0, ytop, 24, u_axis_sign=sign,
                             tint=((tuple(int(c * shade) for c in kt)), min(0.6, ka + (1 - shade))))
    if res is None:
        return
    (bx0, by0, bx1, by1), Xw, Yw, Zw, s, al = res
    # through each arch: barrel shadow unless the ray also exits through the far arch
    hole = in_arch(Xw, Yw) & (s > 0.3) & (np.abs(Xw) < 14) & (Yw > -0.3)
    a = (np.arange(bx0, bx1)[None, :] + 0.5 - cam.cx) / cam.f
    b = (cam.hor - (np.arange(by0, by1)[:, None] + 0.5)) / cam.f
    dZ = cam.fz + a * cam.rz
    dX = cam.fx + a * cam.rx
    s2 = (zf - cam.z) / np.where(np.abs(dZ) < 1e-6, 1e-6, dZ)
    X2, Y2 = cam.x + s2 * dX, cam.h + s2 * b
    through = in_arch(X2, Y2) & (Y2 > -0.3)
    barrel = hole & ~through
    arr = np.asarray(img).copy()
    sub = arr[by0:by1, bx0:bx1].astype(np.float32)
    shadecol = np.array([44, 40, 38, 255], np.float32)
    depthk = np.clip((Yw - O1.SPRING) / O1.RISE, 0, 1)[..., None]
    sub[barrel] = (shadecol * (0.8 + 0.4 * depthk))[barrel]
    arr[by0:by1, bx0:bx1] = sub.clip(0, 255).astype(np.uint8)
    img.paste(Image.fromarray(arr))
    if refl is not None:                                               # mirror image for the water
        r = Image.new("RGBA", img.size)
        r.paste(img.crop((bx0, by0, bx1, by1)), (bx0, by0))
        m = np.zeros((H, W), bool)
        m[by0:by1, bx0:bx1] = al | barrel
        ra = np.asarray(r).copy()
        ra[..., 3] = np.where(m, 255, 0)
        r = Image.fromarray(ra)
        wl = int(round(cam.proj(0, 0, zn)[1]))
        top = by0
        fl = r.crop((0, top, W, wl)).transpose(Image.FLIP_TOP_BOTTOM)
        refl.alpha_composite(fl, (0, wl))


# ------------------------------------------------------------------ Old Mill (hotel) facade, weir, TTC viaduct
INN_X, INN_Z0, INN_Y = -34.0, -30.0, 5.0                              # facade facing east     [placement unverified]


def draw_inn(img, cam, tod):
    if cam.x < INN_X + 1:
        return
    m = O1.tudor_inn(24, tod in ("sunset", "dawn"))
    kt, ka = O1.light_tint(tod)
    draw_plane_texture(img, cam, m, "X", INN_X, INN_Z0, INN_Y + 16, 24, u_axis_sign=1, tint=(kt, ka))


def draw_weir(img, cam, t, tod):
    pts = clip_poly([(-RIVER_HW, 1.5, WEIR_Z), (RIVER_HW, 1.5, WEIR_Z), (RIVER_HW, 0, WEIR_Z), (-RIVER_HW, 0, WEIR_Z)], cam)
    if pts is None:
        return
    d = ImageDraw.Draw(img)
    d.polygon(pts, fill=(214, 222, 218, 255))
    pts2 = clip_poly([(-RIVER_HW, 0.05, WEIR_Z - 0.2), (RIVER_HW, 0.05, WEIR_Z - 0.2), (RIVER_HW, 0.0, WEIR_Z - 4), (-RIVER_HW, 0.0, WEIR_Z - 4)], cam)
    if pts2:
        d.polygon(pts2, fill=(232, 238, 236, 255))                        # white water below the drop
    rng = np.random.default_rng(int(t * 12))
    for k in range(60):
        X = rng.uniform(-RIVER_HW, RIVER_HW)
        p = cam.proj(X, rng.uniform(0, 0.4), WEIR_Z - rng.uniform(0.2, 3))
        if p[2] > 0.5:
            d.point((float(p[0]), float(p[1])), fill=(250, 252, 250, 255))


def draw_ttc(img, cam, tod):
    """Subway bridge: long concrete deck on tall piers across the valley.                    [distances unverified]"""
    if cam.z < TTC_Z:
        return
    d = ImageDraw.Draw(img)
    for z_, top, col in ((BLOOR_Z, 14.0, (150, 146, 140)), (TTC_Z, 18.0, (170, 166, 160))):
        deck = clip_poly([(-120, top, z_), (220, top, z_), (220, top - 2.2, z_), (-120, top - 2.2, z_)], cam)
        if deck:
            d.polygon(deck, fill=col + (255,))
        for X in np.arange(-100, 210, 28):
            pier = clip_poly([(X - 1.2, top - 2.2, z_), (X + 1.2, top - 2.2, z_), (X + 1.2, 0, z_), (X - 1.2, 0, z_)], cam)
            if pier:
                d.polygon(pier, fill=tuple(int(c * 0.86) for c in col) + (255,))


# ------------------------------------------------------------------ the world renderer
RW1 = O1.RW1
RW2 = O1.RW2
WCOL = O1.WCOL


class World:
    def render(self, cam, t, tod, actors=()):
        bd = sky(cam, tod)
        fogc = FOG[tod]
        a = bd.copy()
        for base, amp, sd, k in ((cam.hor - 24, 12, 601, 0.55), (cam.hor - 9, 7, 602, 0.35)):
            col = tuple(int(v * (1 - k) + c * k) for v, c in zip((60, 82, 50), fogc))
            V.ridge(a, base, amp, sd, col, col)
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # valley walls as long strips (clipped at the near plane)
        zs = np.linspace(Z0, Z1, 40)
        for xb, xt, yt, col in ((SLOPE_E, SLOPE_E + 40, 28, (54, 66, 40)), (SLOPE_W, SLOPE_W - 40, 26, (50, 62, 38))):
            for z0_, z1_ in zip(zs[:-1], zs[1:]):
                p = clip_poly([(xb, 0, z0_), (xt, yt, z0_), (xt, yt, z1_), (xb, 0, z1_)], cam)
                if p:
                    dmid = cam.dl((xb + xt) / 2, (z0_ + z1_) / 2)[0]
                    k = float(np.clip((dmid - 10) / 220, 0, 0.75))
                    d.polygon(p, fill=tuple(int(v * (1 - k) + fc * k) for v, fc in zip(col, fogc)) + (255,))
        # reflections of the bridge and nearby trees, for the water
        refl = Image.new("RGBA", (W, H))
        tmp = img.copy()
        draw_bridge(tmp, cam, tod, refl=refl)
        for o in TREES:
            Z, X, Y, kind, seed, flip = o
            if kind == "willow" or abs(abs(X) - RIVER_HW) < 6:
                self._tree(refl, cam, o, tod, mirror=True)
        ra = np.asarray(refl).astype(np.float32)
        ga = np.asarray(img.convert("RGB")).astype(np.float32).copy()
        xs = np.arange(W) + 0.5 - cam.cx
        for y in range(cam.hor + 1, H):
            dist = cam.f * cam.h / (y + 0.5 - cam.hor)
            if dist > 600:
                continue
            l = xs * dist / cam.f
            X = cam.x + dist * cam.fx + l * cam.rx
            Z = cam.z + dist * cam.fz + l * cam.rz
            inside = (X > X0) & (X < X1) & (Z > Z0) & (Z < Z1)
            row, cl = ground_row(X, Z, dist, cam.f)
            row = row.copy()
            water = (cl == 0) & inside
            if water.any():
                Xw_, Zw_ = X[water], Z[water]
                dp = depth(Xw_)
                sc_ = float(np.clip(0.7 * cam.f / max(dist, 0.5), 5, 40))
                u = ((Xw_ + 100) * sc_).astype(int) % 1024
                v = ((Zw_ + 400 + t * 0.9) * sc_ * 1.2).astype(int) % 2048          # ripples travel south (downstream)
                n = RW1[v, u]
                n2 = RW2[((Zw_ + 400 + t * 0.45) * sc_).astype(int) % 2048, u]
                kd = np.clip(0.5 + dp * 0.6 + dist * 0.004, 0, 0.88)[:, None]
                c = row[water] * (1 - kd) + WCOL * kd
                fr = float(np.clip(0.15 + (dist - 2) / 14, 0.1, 0.85))
                xi = np.clip(np.nonzero(water)[0] + ((n2 - 0.5) * 4).astype(int), 0, W - 1)
                yj = int(np.clip(y + np.sin(y * 0.8 + t * 4) * 1.2 * min(1.0, 30 / max(dist, 1)), 0, H - 1))
                rr = ra[yj, xi]
                sky_r = bd[int(np.clip(2 * cam.hor - yj, 0, H - 1)), xi]
                ka_ = float(np.clip((dist - 4) / 4, 0, 1))
                al_ = rr[:, 3:4] / 255 * ka_
                c = c * (1 - fr) + (sky_r * (1 - al_) + rr[:, :3] * al_ * 0.82) * fr
                c = c * (0.92 + 0.16 * n[:, None])
                gl = (n > 0.86) & (n2 > 0.6) & (dist > 6)
                c[gl] = c[gl] * 0.4 + np.array(TOD[tod][5]) * 0.6
                row[water] = c
            k = float(np.clip((dist - 10) / 220, 0, 0.75))
            row = row * (1 - k) + np.array(fogc, np.float32) * k
            keep = (cl == 5) | ~inside
            row[keep] = ga[y][keep]
            ga[y] = row
        img = V.to_img(V.quant(ga, 4)).convert("RGBA")
        # depth-sorted objects
        items = []
        for o in TREES:
            dd = cam.dl(o[1], o[0])[0]
            if 0.8 < dd < 420:
                items.append((dd, "t", o))
        for name, X_, Z_ in (("bridge", 0.0, BRIDGE_Z0 + BRIDGE_D / 2), ("weir", 0.0, WEIR_Z), ("inn", INN_X, INN_Z0 + 11), ("ttc", 0.0, TTC_Z)):
            dd = cam.dl(X_, Z_)[0]
            items.append((dd if dd > 0 else -1, name, None))
        for z_, fn in actors:                                          # actors give their world (X, Z)
            dd = cam.dl(z_[0], z_[1])[0]
            items.append((dd, "a", fn))
        for dd, k, o in sorted(items, key=lambda q: -q[0]):
            if k == "t":
                self._tree(img, cam, o, tod)
            elif k == "bridge":
                draw_bridge(img, cam, tod)
            elif k == "weir":
                draw_weir(img, cam, t, tod)
            elif k == "inn":
                draw_inn(img, cam, tod)
            elif k == "ttc":
                draw_ttc(img, cam, tod)
            elif dd > 0:
                o(img)
        return img

    def _tree(self, img, cam, o, tod, mirror=False):
        Z, X, Y, kind, seed, flip = o
        sx, sy, dd = cam.proj(X, Y, Z)
        if dd < 0.8:
            return
        m, bx, hm = O1.tree_master(kind, seed)
        s = cam.f / dd / F.PPM
        w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
        sx, sy = float(sx), float(sy)
        if sx + w < -20 or sx - w > W + 20 or w * h > 2.5e6:
            return
        fk = int(np.clip((dd - 10) / 220, 0, 0.7) * 20)
        lt = O1.light_tint(tod)
        im = tree_img(kind, seed, w, h, flip, fk, (FOG[tod], lt[0], round(lt[1], 2)))
        left = sx - (w - bx * s) if flip else sx - bx * s
        if mirror:
            img.alpha_composite(im.transpose(Image.FLIP_TOP_BOTTOM), (int(left), int(sy - 3 * s)))
        else:
            img.alpha_composite(im, (int(left), int(sy - h + 3 * s)))


def layout_png(path, scale=2.0):
    """Top-down schematic of the V3 world with verified / unverified labels."""
    from PIL import ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    xa, xb, za, zb = -90, 200, -320, 220
    Wd, Hd = int((xb - xa) * scale), int((zb - za) * scale)
    img = Image.new("RGB", (Wd + 360, Hd), (244, 242, 236))
    d = ImageDraw.Draw(img)
    P = lambda X, Z: ((X - xa) * scale, (zb - Z) * scale)
    step = 1.0
    Xs = np.arange(xa, xb, step)
    for Z in np.arange(za, zb, step):
        cls = classify(Xs, np.full_like(Xs, Z))
        for X, c in zip(Xs, cls):
            col = {0: (120, 170, 200), 1: (200, 196, 180), 2: (200, 196, 180), 3: (190, 214, 170), 4: (160, 150, 140),
                   5: (150, 176, 130), 6: (110, 110, 116), 7: (210, 208, 200)}[int(c)]
            x, y = P(X, Z)
            d.rectangle([x, y - scale, x + scale, y], fill=col)
    def box(X0_, X1_, Z0_, Z1_, col, w=3):
        d.rectangle([P(X0_, Z1_), P(X1_, Z0_)], outline=col, width=w)
    box(-30, 30, BRIDGE_Z0, BRIDGE_Z0 + BRIDGE_D, (120, 80, 40))
    d.line([P(-RIVER_HW, WEIR_Z), P(RIVER_HW, WEIR_Z)], fill=(255, 255, 255), width=4)
    d.line([P(-RIVER_HW, WEIR_Z), P(RIVER_HW, WEIR_Z)], fill=(40, 90, 140), width=1)
    d.line([P(-120, TTC_Z), P(200, TTC_Z)], fill=(90, 90, 90), width=5)
    d.line([P(-120, BLOOR_Z), P(200, BLOOR_Z)], fill=(130, 130, 130), width=5)
    d.rectangle([P(INN_X - 14, INN_Z0 + 22), P(INN_X, INN_Z0)], fill=(230, 200, 170), outline=(120, 80, 60))
    labels = [((0, -12), "OLD MILL BRIDGE (1916, 3 spans) - verified", (90, 50, 20)),
              ((40, 4.5), "Catherine St - verified name; length ?", (30, 30, 30)),
              ((-88, 12), "Old Mill Rd - verified", (30, 30, 30)),
              ((OMD_X[1] + 2, -120), "Old Mill Dr - verified;\ncurvature/position ?", (30, 30, 30)),
              ((LOT[0] + 2, LOT[3] + 10), "PARK LOT - location verified\n(N side of Catherine, NE of bridge);\nSHAPE/SIZE/STALLS UNVERIFIED", (160, 30, 30)),
              ((28, 120), "Humber River Rec. Trail\n(2 parallel paths) - verified", (30, 30, 30)),
              ((-60, WEIR_Z + 6), "Old Mill Dam ~1.5 m weir\nat a bend - verified;\ndistance/bend dir ?", (20, 60, 120)),
              ((-88, INN_Z0 + 30), "The Old Mill (hotel)\nwest bank - verified;\nexact footprint ?", (120, 60, 40)),
              ((-88, TTC_Z + 6), "TTC Line 2 bridge - verified; distance ?", (60, 60, 60)),
              ((-88, BLOOR_Z - 4), "Bloor St W bridge - verified; distance ?", (60, 60, 60)),
              ((-88, 200), "Home Smith Park (west bank, N) - verified", (40, 90, 40)),
              ((SLOPE_E - 70, 200), "Riverside Dr / high east bank - verified", (40, 90, 40)),
              ((-6, 60), "N\n^", (0, 0, 0))]
    for (X, Z), txt, col in labels:
        d.multiline_text(P(X, Z), txt, fill=col, font=font)
    lx = Wd + 16
    d.text((lx, 16), "V3 WORLD LAYOUT (schematic)", fill=(0, 0, 0), font=fb)
    lines = ["Units: metres. X east, Z north.", "Origin: bridge south face, centre.", "",
             "verified  = confirmed in a cited", "            text source", "?         = placeholder pending", "            imagery / your photos", "",
             "Fishing reach (proposed):", " east bank, inside Etienne Brule", " Park between the bridge and", " the weir - posted signs NOT", " yet checked.", "",
             "Arrival route (verified text):", " Bloor St W -> N on Old Mill Dr", " (~500 m) -> W on Catherine St", " -> lot entrance on the right", " (~40 m).", "",
             "Scale bar: 50 m"]
    d.multiline_text((lx, 46), "\n".join(lines), fill=(30, 30, 30), font=font)
    d.line([(lx, 46 + 22 * 16), (lx + 50 * scale, 46 + 22 * 16)], fill=(0, 0, 0), width=3)
    img.save(path)
