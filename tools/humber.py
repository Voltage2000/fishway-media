"""humber.py - FISHWAY EP02 V3 final look for the shared Humber / Old Mill map (tools/ontario3.py).

Builds on ontario3 (same map, same camera with heading) and replaces the look:
  * mature Ontario deciduous trees: thick trunks, one irregular overlapping crown, self-shadowed underside,
    varied heights; understory shrubs and saplings; groves dense enough to read as woodland
  * riverbank materials drawn per screen pixel (no stretched textures): gravel, irregular rocks, exposed soil,
    wet mud at the waterline, fallen leaves, roots, grass - mixed by noise so no large area repeats
  * a gently bending river with irregular shorelines, rocks in the water, white dash glints like EP01
  * EP01 finishing: the same grade() settings and P2.finish (vignette, ordered dither, 2x nearest upscale)

Nothing in ontario3.py, ontario.py or any earlier episode file is changed.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import vista as V
import fwworld as F
import ontario as O1
import ontario3 as O3

W, H = O3.W, O3.H
Cam = O3.Cam

# ------------------------------------------------------------------ river course: gentle bend + irregular edges
def centre(Z):
    """River centreline X (m). ~0 under the bridge, easing east then back west upstream (a soft bend)."""
    Z = np.asarray(Z, np.float32)
    return 3.2 * np.sin(Z / 46.0) + 1.4 * np.sin(Z / 19.0 + 0.6) - 1.4 * np.sin(0.6)


def edge_e(Z):
    Z = np.asarray(Z, np.float32)
    return O3.RIVER_HW + 0.9 * np.sin(Z / 6.1) + 0.5 * np.sin(Z / 2.3 + 1.7) + 0.3 * np.sin(Z / 0.9 + 0.4)


def edge_w(Z):
    Z = np.asarray(Z, np.float32)
    return O3.RIVER_HW + 0.9 * np.sin(Z / 5.3 + 2.0) + 0.5 * np.sin(Z / 2.7 + 0.3) + 0.3 * np.sin(Z / 1.1 + 2.2)


def rel(X, Z):
    """Signed distance from the river edge (m): <0 in the water, >0 on land; and side (+1 east, -1 west)."""
    u = np.asarray(X, np.float32) - centre(Z)
    side = np.where(u >= 0, 1.0, -1.0)
    e = np.where(u >= 0, edge_e(Z), edge_w(Z))
    return np.abs(u) - e, side


def depth(X, Z):
    d, _ = rel(X, Z)
    return np.clip(-d * 0.1, 0, 0.95)


def classify(X, Z):
    """Same classes as ontario3, with the bending river and ragged edges."""
    X = np.asarray(X, np.float32)
    Z = np.asarray(Z, np.float32)
    c = O3_classify(X, Z)
    d, side = rel(X, Z)
    land_old = c == 0
    c[land_old] = 3                                                    # re-decide the water/bank band from scratch
    c[(c == 1) | (c == 2)] = 3
    bank_w = 4.0 + 1.5 * np.sin(Z / 9.0 + side) + 0.8 * np.sin(Z / 3.1)
    c[d < 0] = 0
    c[(d >= 0) & (d < bank_w) & (side > 0) & (c != 6) & (c != 4)] = 1
    c[(d >= 0) & (d < bank_w * 0.8) & (side < 0) & (c != 6)] = 2
    return c


O3_classify = O3.classify


# ------------------------------------------------------------------ mature deciduous trees (EP01 clump style, fuller)
PAL = {"oak": [(36, 48, 30), (56, 70, 38), (84, 96, 50), (124, 128, 74)],
       "maple": [(44, 58, 32), (68, 86, 42), (100, 114, 58), (146, 148, 88)],
       "ash": [(50, 62, 32), (78, 94, 44), (114, 126, 62), (160, 160, 96)],
       "cottonwood": [(34, 46, 30), (52, 68, 38), (80, 94, 52), (118, 126, 80)],
       "silvermaple": [(56, 70, 44), (84, 100, 58), (120, 134, 80), (168, 172, 120)],
       "basswood": [(48, 64, 34), (72, 92, 44), (108, 124, 62), (152, 156, 92)],
       "birch": [(64, 78, 36), (98, 112, 50), (140, 148, 72), (190, 186, 112)]}
BARK = {"oak": (82, 70, 58), "maple": (96, 86, 74), "ash": (104, 96, 84), "cottonwood": (110, 104, 94),
        "silvermaple": (124, 120, 112), "basswood": (96, 88, 78), "birch": (222, 216, 202)}
HEIGHT = {"oak": (17, 25), "maple": (15, 22), "ash": (15, 22), "cottonwood": (21, 29), "silvermaple": (14, 20),
          "basswood": (15, 21), "birch": (11, 16), "sapling": (4, 7)}


def _shade(im, k, warm=False):
    a = np.array(im).astype(np.float32)
    a[..., :3] *= k
    if warm:
        a[..., 0] *= 1.04
    return V.to_img(a)


@lru_cache(None)
def mtree(kind, seed):
    """Returns (RGBA master at F.PPM px/m, base x px, height m)."""
    rng = np.random.default_rng(seed * 101 + len(kind) * 7)
    P = F.PPM
    k2 = "maple" if kind == "sapling" else kind
    hm = rng.uniform(*HEIGHT[kind])
    pal = PAL[k2]
    cw = hm * rng.uniform(0.62, 0.86) * (0.8 if kind in ("cottonwood", "birch") else 1.0)
    w, h = int((cw + 4) * P), int((hm + 2) * P)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    cx, base = w / 2, h - 3
    lean = rng.uniform(-0.05, 0.05)
    tw = {"oak": 1.35, "cottonwood": 1.45, "sapling": 0.22, "birch": 0.5}.get(kind, 1.05) * rng.uniform(0.85, 1.15)
    crown_lo = rng.uniform(0.2, 0.3) if kind != "sapling" else 0.2
    top_tr = base - hm * (crown_lo + 0.2) * P
    F.bark(d, cx, top_tr, base, tw * 0.55 * P, tw * P, BARK[k2], rng, lean, birch=(kind == "birch"))
    for side in (-1, 1):                                               # root flare into the ground
        d.polygon([(cx + side * tw * P * 0.45, base - tw * P * 0.6), (cx + side * tw * P * 1.05, base + 1),
                   (cx + side * tw * P * 0.2, base + 1)], fill=tuple(int(c * 0.72) for c in BARK[k2]) + (255,))
    tx = cx + lean * hm * crown_lo * P
    ty = base - hm * crown_lo * P
    # crown: many overlapping clumps inside a noisy envelope; back/low clumps darker, front/high lighter
    n = int(rng.integers(22, 32)) if kind != "sapling" else 6
    ccx, ccy = tx, base - hm * (crown_lo + (1 - crown_lo) * 0.5) * P
    rx, ry = cw * P / 2, hm * (1 - crown_lo) * P / 2
    pts = []
    for i in range(n):
        th = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.0, 1.0) ** 0.7 * (0.85 + 0.15 * math.sin(3 * th + seed))
        pts.append((ccx + math.cos(th) * rx * rr * 0.9, ccy + math.sin(th) * ry * rr * 0.85, rng.random()))
    pts.sort(key=lambda p: (p[2], p[1]))                              # back layer first
    for x, y, layer in pts:
        s = rng.uniform(0.36, 0.56) * cw * (1.0 if kind != "sapling" else 1.3)
        m = F.tufted_crown(s, s * rng.uniform(0.7, 0.9), int(rng.integers(0, 1 << 20)), pal)
        vert = (y - (ccy - ry)) / (2 * ry)                             # 0 top .. 1 bottom
        k = 1.0 - 0.32 * vert - 0.16 * (1 - layer)
        img.alpha_composite(_shade(m, k), (int(x - m.width / 2), int(y - m.height / 2)))
    bb = img.getbbox()
    return img.crop(bb), cx - bb[0], hm


@lru_cache(None)
def mshrub(seed, kind="shrub"):
    """Dense understory clump (dogwood/buckthorn/young maple): 1.2-3 m, dark, overlapping."""
    rng = np.random.default_rng(seed * 13 + 5)
    P = F.PPM
    hm = rng.uniform(1.2, 3.0)
    w, h = int(hm * 2.4 * P), int((hm + 0.6) * P)
    img = Image.new("RGBA", (w, h))
    cx, base = w / 2, h - 2
    pal = [(30, 42, 26), (48, 62, 34), (74, 88, 46), (112, 118, 70)] if kind == "shrub" else PAL["maple"]
    for i in range(int(rng.integers(7, 11))):
        s = rng.uniform(0.45, 0.8) * hm
        m = F.tufted_crown(s, s * 0.8, int(rng.integers(0, 1 << 20)), pal)
        x = cx + rng.uniform(-0.55, 0.55) * hm * P
        y = base - rng.uniform(0.25, 0.7) * hm * P
        img.alpha_composite(_shade(m, 0.8 + 0.2 * (1 - (y - (base - hm * P)) / (hm * P))), (int(x - m.width / 2), int(y - m.height / 2)))
    bb = img.getbbox()
    return img.crop(bb), cx - bb[0], hm


ROCK_RES = 4


@lru_cache(None)
def mrock(seed, big=False):
    """Irregular rock sprite (bank boulder / stone in the water)."""
    rng = np.random.default_rng(seed * 29 + (7 if big else 0))
    P = F.PPM * ROCK_RES
    wm = rng.uniform(0.6, 1.4) if big else rng.uniform(0.25, 0.6)
    hm = wm * rng.uniform(0.5, 0.8)
    w, h = int(wm * P) + 4, int(hm * P) + 4
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    n = 9
    pts = []
    for i in range(n):
        a = math.pi + i / (n - 1) * math.pi
        r = rng.uniform(0.8, 1.0)
        pts.append((w / 2 + math.cos(a) * (w / 2 - 2) * r, h - 2 + math.sin(a) * (h - 4) * r))
    base = np.array([118, 112, 104]) * rng.uniform(0.75, 1.1)
    d.polygon(pts, fill=tuple(int(c) for c in base) + (255,))
    d.polygon(pts[3:8] + [(w * 0.6, h * 0.55), (w * 0.35, h * 0.55)], fill=tuple(int(min(255, c * 1.25)) for c in base) + (255,))
    for k in range(int(w * h / 60)):                                   # lichen / grain speckle
        x, y = rng.uniform(0, w), rng.uniform(h * 0.2, h - 2)
        if img.getpixel((int(x), int(y)))[3]:
            d.point((x, y), fill=tuple(int(c * rng.uniform(0.75, 1.15)) for c in base) + (255,))
    d.line([(pts[1][0], h - 3), (pts[-2][0], h - 3)], fill=tuple(int(c * 0.55) for c in base) + (255,), width=max(2, h // 10))
    return img, w / 2, hm


def master(kind, seed):
    if kind in PAL or kind == "sapling":
        return mtree(kind, seed)
    if kind == "shrub":
        return mshrub(seed)
    if kind == "willow":
        return O1.willow(seed)
    if kind == "pine":
        return F.tree("pine", seed)
    if kind in ("grass", "goldenrod", "reed"):
        return O3.forb(kind, seed)
    return mtree("maple", seed)


# ------------------------------------------------------------------ where things grow (woodland, not lawn)
def _free(X, Z, margin=1.6):
    c = classify(np.array([X]), np.array([Z]))[0]
    if c not in (3, 5):
        return False
    if O3.CATH_Z[0] - 3 < Z < O3.CATH_Z[1] + 3 and X > -95:
        return False
    if O3.OMD_X[0] - 3 < X < O3.OMD_X[1] + 3 and Z < O3.CATH_Z[1] + 3:
        return False
    if O3.LOT[0] - 2 < X < O3.LOT[1] + 2 and O3.LOT[2] - 2 < Z < O3.LOT[3] + 2:
        return False
    if O3.LOT_ENTRY_X[0] - 2 < X < O3.LOT_ENTRY_X[1] + 2 and Z < O3.LOT[2] + 2:
        return False
    for a, b in O3.TRAILS:
        if a - margin < X < b + margin and Z > O3.TRAIL_Z0 - 2:
            return False
    if abs(X - O3.FIREPIT[0]) < 5 and abs(Z - O3.FIREPIT[1]) < 5:
        return False
    if 0 < X - 12 < 8 and 36 < Z < 54:                                 # clearing for the sunset seats
        return False
    return True


def _grow():
    rng = np.random.default_rng(5150)
    trees, under = [], []
    def density(X, Z):                                                 # groves + glades, never uniform
        g = (math.sin(X * 0.052 + 1.3) + math.sin(Z * 0.041) + 0.7 * math.sin((X - Z) * 0.027 + 2.1)) / 2.7
        return 0.35 + 0.65 * max(0.0, g + 0.35)
    for i in range(16000):
        X = rng.uniform(O3.SLOPE_W - 40, O3.SLOPE_E + 36)
        Z = rng.uniform(-120, 240)
        if not _free(X, Z):
            continue
        slope = X > O3.SLOPE_E or X < O3.SLOPE_W
        near_cam_zone = -20 < X < 60 and -10 < Z < 140
        p = density(X, Z) * (0.45 if not (slope or near_cam_zone) else 1.0) * (0.35 if not near_cam_zone and not slope else 1.0)
        if rng.random() > p * 0.6:
            continue
        r = rng.random()
        d, side = rel(X, Z)
        if d < 7:
            kind = "willow" if r < 0.18 else "cottonwood" if r < 0.38 else "silvermaple" if r < 0.6 else "ash" if r < 0.72 else "basswood"
        elif slope:
            kind = "oak" if r < 0.4 else "maple" if r < 0.65 else "basswood" if r < 0.78 else "ash" if r < 0.88 else "pine" if r < 0.95 else "birch"
        else:
            kind = "maple" if r < 0.26 else "oak" if r < 0.44 else "ash" if r < 0.58 else "basswood" if r < 0.7 else "cottonwood" if r < 0.82 else "silvermaple" if r < 0.92 else "birch"
        y = min(28.0, (X - O3.SLOPE_E) * 0.8) if X > O3.SLOPE_E else min(26.0, (O3.SLOPE_W - X) * 0.75) if X < O3.SLOPE_W else 0.0
        trees.append((Z, X, max(0.0, y), kind, int(rng.integers(0, 40)), bool(rng.random() < 0.5)))
        for k in range(int(rng.integers(0, 3))):                       # understory under the canopy
            ux, uz = X + rng.uniform(-5, 5), Z + rng.uniform(-5, 5)
            if _free(ux, uz, margin=0.9):
                under.append((uz, ux, y, "shrub" if rng.random() < 0.75 else "sapling", int(rng.integers(0, 40)), bool(rng.random() < 0.5)))
    rocks = []
    for i in range(900):                                               # boulders on the bank, stones in the shallows
        Z = rng.uniform(-30, 120)
        side = 1 if rng.random() < 0.7 else -1
        dd = rng.uniform(-1.4, 2.5)
        X = centre(Z) + side * ((edge_e(Z) if side > 0 else edge_w(Z)) + dd)
        if dd > 0 and not (classify(np.array([X]), np.array([Z]))[0] in (1, 2)):
            continue
        rocks.append((Z, X, float(dd), int(rng.integers(0, 60)), bool(rng.random() < 0.15)))
    for i in range(14):                                                # a few mid-river stones
        Z = rng.uniform(-10, 90)
        X = centre(Z) + rng.uniform(-8, 8)
        rocks.append((Z, X, -6.0, int(rng.integers(0, 60)), False))
    return trees, under, rocks


TREES, UNDER, ROCKS = _grow()
HERO = [(27.0, 21.0, 0.0, "oak", 7, False),          # leans over the bank north of the bridge
        (33.5, 24.5, 0.0, "maple", 11, True),
        (40.5, 19.2, 0.0, "basswood", 5, False),         # behind the sunset seats
        (52.0, 22.0, 0.0, "cottonwood", 3, True),
        (70.0, 17.0, 0.0, "oak", 21, True),              # trail arch, west side of the path
        (81.0, 23.9, 0.0, "maple", 17, False),           # trail arch, east side of the path
        (86.0, 17.6, 0.0, "ash", 9, False),
        (92.0, 23.6, 0.0, "basswood", 13, True),
        (59.5, 66.0, 0.0, "maple", 4, False),            # north edge of the lot, behind the truck
        (61.5, 72.5, 0.0, "oak", 12, True),
        (60.0, 77.0, 0.0, "basswood", 23, False)]
FORBS = []
_rngf = np.random.default_rng(5151)
for _i in range(14000):
    _Z = _rngf.uniform(-20, 140)
    _X = _rngf.uniform(-30, 45)
    _d, _s = rel(_X, _Z)
    if abs(_d - 0.1) < 0.7:
        FORBS.append((_Z, _X, 0.0, "reed" if _rngf.random() < 0.5 else "grass", int(_rngf.integers(0, 12)), bool(_rngf.random() < 0.5)))
    elif _d > 2.5 and _rngf.random() < 0.35 and _free(_X, _Z, margin=0.4):
        FORBS.append((_Z, _X, 0.0, "goldenrod" if _rngf.random() < 0.25 else "grass", int(_rngf.integers(0, 12)), bool(_rngf.random() < 0.5)))


# keep the sunset seats' view of the water open (no tall reeds or boulders in that corridor)
FORBS = [o for o in FORBS if not (40.5 < o[0] < 50.5 and o[1] > 10 and o[3] == "reed")]
ROCKS = [r for r in ROCKS if not (41.5 < r[0] < 49 and 14 < r[1] < 22 and r[2] >= 0)]


@lru_cache(2500)
def sprite_img(kind, seed, w, h, flip, fk, tint):
    m, bx, hm = master(kind, seed)
    im = m.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.array(im).astype(np.float32)
    if fk:
        k = fk / 20
        a[..., :3] = a[..., :3] * (1 - k) + np.array(tint[0], np.float32) * k
    if tint[2]:
        a[..., :3] = a[..., :3] * (1 - tint[2]) + np.array(tint[1], np.float32) * tint[2]
    return V.to_img(a)


# ------------------------------------------------------------------ the far ground patch, repainted for the new river
O3.classify = classify                                                # ontario3.paint() uses its module-level classify
O3.CACHE = "/tmp/e2/humbercache"
O3._G = None


# ------------------------------------------------------------------ per-pixel riverbank materials
def _noise(seed, cell):
    n = V.noise2d(1024, 1024, seed, cell=cell, octaves=4).astype(np.float32)
    return (n - n.min()) / (n.max() - n.min() + 1e-6)


NA, NB, NC, ND = _noise(901, 48), _noise(902, 96), _noise(903, 32), _noise(904, 64)


def ns(tex, X, Z, s):
    return tex[(np.asarray(Z) * s).astype(np.int64) % 1024, (np.asarray(X) * s).astype(np.int64) % 1024]


def _h(ix, iz, seed):
    x = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    x = x ^ (x >> 16)
    return x.astype(np.float64) / 4294967296.0


def stamp(X, Z, cs, dens, rmin, rmax, seed, fwd, irregular=False):
    """Scatter of pebbles/stones/leaves on a world grid, evaluated per pixel. Returns (inside, lit, dark, pick)."""
    ix, iz = np.floor(X / cs), np.floor(Z / cs)
    u1, u2, u3, u4, u5 = (_h(ix, iz, seed + k) for k in range(5))
    r = rmin + (rmax - rmin) * u3
    mg = np.maximum(0, cs / 2 - r)
    cx = (ix + 0.5) * cs + (u4 - 0.5) * 2 * mg
    cz = (iz + 0.5) * cs + (u5 - 0.5) * 2 * mg
    dx, dz = (X - cx) / r, (Z - cz) / (r * 0.85)
    d2 = dx * dx + dz * dz
    if irregular:
        ang = np.arctan2(dz, dx)
        rr = 1 + 0.22 * np.sin(3 * ang + u2 * 6.3) + 0.1 * np.sin(5 * ang + u3 * 6.3)
        d2 = d2 / (rr * rr)
    inside = (u1 < dens) & (d2 < 1)
    proj = dx * fwd[0] + dz * fwd[1]
    return inside, inside & (proj > 0.3), inside & (proj < -0.55), u2


GRAVEL = np.array([[132, 124, 112], [116, 110, 100], [150, 142, 128], [100, 96, 90], [140, 126, 106]], np.float32)
LEAF = np.array([[150, 100, 50], [176, 132, 62], [122, 72, 42], [160, 150, 70]], np.float32)


def materials(X, Z, cls, dist, f, fwd, base):
    """Colour for land pixels near the camera. base = far-patch colour (used where detail would alias)."""
    out = base.copy()
    fp = dist / f                                                     # metres per pixel across
    d, side = rel(X, Z)
    a, b, c, e = ns(NA, X, Z, 9), ns(NB, X, Z, 3), ns(NC, X, Z, 22), ns(ND, X, Z, 1.6)
    bank = (cls == 1) | (cls == 2)
    grass = cls == 3
    trail = cls == 4
    asph = cls == 6
    if bank.any():
        col = GRAVEL[(a * 4.99).astype(int)] * (0.9 + 0.2 * c[:, None])
        soil = (b > 0.6) & (d > 1.0)
        col[soil] = (np.array([106, 86, 66]) * (0.85 + 0.3 * a[soil, None]))
        wet = d < (0.7 + 0.6 * e)
        col[wet] = col[wet] * 0.62 + np.array([60, 54, 46]) * 0.38          # damp, then mud at the waterline
        mud = d < (0.06 + 0.3 * b * e + 0.12 * a)                     # ragged strip of wet silt between the stones
        col[mud] = col[mud] * 0.45 + np.array([66, 58, 48]) * 0.55 * (0.8 + 0.4 * c[mud, None])
        sheen = mud & (c > 0.82) & (a > 0.5)                           # little puddle glints
        col[sheen] = col[sheen] * 0.5 + np.array([150, 160, 160]) * 0.5
        bank_w = 4.0 + 1.5 * np.sin(Z / 9.0 + side) + 0.8 * np.sin(Z / 3.1)
        gr = (d > bank_w - 1.2 - 1.2 * e) | ((a > 0.78) & (d > 1.6))
        col[gr] = np.array([82, 98, 54]) * (0.8 + 0.35 * c[gr, None])
        root = (np.abs(e - 0.5) < 0.012) & (d > bank_w * 0.55) & (b > 0.45)  # roots creeping out of the soil
        col[root] = np.array([66, 50, 38])
        if fp < 0.03:
            for cs, dens, r0, r1, sd, irr in ((0.07, 0.75, 0.014, 0.03, 11, False), (0.22, 0.45, 0.04, 0.09, 21, True), (0.75, 0.14, 0.12, 0.28, 31, True)):
                if r1 < fp * 0.9:
                    continue
                ins, lit, dark, pick = stamp(X, Z, cs, dens, r0, r1, sd, fwd, irr)
                ins &= bank & ~gr
                if not ins.any():
                    continue
                pc = GRAVEL[(pick * 4.99).astype(int)] * (1.12 if cs > 0.2 else 1.0)
                pc[wet] *= 0.72                                         # wet stones are darker
                col[ins] = pc[ins]
                col[lit & ins] = np.minimum(255, pc[lit & ins] * 1.22)
                col[dark & ins] = pc[dark & ins] * 0.55
        out[bank] = col[bank]
    if grass.any():
        g = np.array([74, 94, 48]) * (0.78 + 0.25 * b[:, None] + 0.15 * c[:, None])
        g[(a > 0.72)] *= 0.86
        out[grass] = g[grass]
    if trail.any():
        t_ = np.array([98, 98, 100]) * (0.92 + 0.08 * c[:, None] + 0.05 * a[:, None])
        out[trail] = t_[trail]
    if asph.any():
        t_ = np.array([72, 72, 76]) * (0.9 + 0.1 * c[:, None] + 0.06 * b[:, None])
        out[asph] = t_[asph]
    if fp < 0.025:                                                    # fallen leaves everywhere on land, thicker on soil
        for cs, dens, sd in ((0.1, 0.22, 41), (0.16, 0.12, 51)):
            ins, lit, dark, pick = stamp(X, Z, cs, dens, 0.012, 0.024, sd, fwd)
            ins &= (cls != 0) & ~((cls == 1) & (d < 0.5))
            if ins.any():
                out[ins] = LEAF[(pick[ins] * 3.99).astype(int)] * (0.85 + 0.2 * b[ins, None])
    if fp < 0.03:                                                     # grass blades / clover flecks
        ins, lit, dark, pick = stamp(X, Z, 0.05, 0.4, 0.008, 0.016, 61, fwd)
        ins &= grass
        out[ins] = out[ins] * (1.18 if True else 1) + 4
    return out


# ------------------------------------------------------------------ world
FOG = O3.FOG
TOD = O3.TOD


class World(O3.World):
    def render(self, cam, t, tod, actors=()):
        bd = O3.sky(cam, tod)
        fogc = FOG[tod]
        a = bd.copy()
        scroll = int(cam.yaw * cam.f * 0.15)                           # far bands drift with the heading
        hill = tuple(int(v * 0.55 + fc * 0.45) for v, fc in zip((96, 112, 120), fogc))
        V.ridge(a, cam.hor - 46, 22, 600 + scroll % 97, hill, hill)    # distant hills, as in EP01
        for base, amp, sd, k in ((cam.hor - 26, 13, 601, 0.5), (cam.hor - 10, 8, 602, 0.32)):
            col = tuple(int(v * (1 - k) + c * k) for v, c in zip((58, 74, 46), fogc))
            V.ridge(a, base, amp, sd + scroll % 89, col, col)
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        d = ImageDraw.Draw(img)
        zs = np.linspace(O3.Z0, O3.Z1, 40)
        for xb, xt, yt, col in ((O3.SLOPE_E, O3.SLOPE_E + 40, 28, (52, 62, 40)), (O3.SLOPE_W, O3.SLOPE_W - 40, 26, (48, 58, 38))):
            for z0_, z1_ in zip(zs[:-1], zs[1:]):
                p = O3.clip_poly([(xb, 0, z0_), (xt, yt, z0_), (xt, yt, z1_), (xb, 0, z1_)], cam)
                if p:
                    dmid = cam.dl((xb + xt) / 2, (z0_ + z1_) / 2)[0]
                    k = float(np.clip((dmid - 10) / 220, 0, 0.75))
                    d.polygon(p, fill=tuple(int(v * (1 - k) + fc * k) for v, fc in zip(col, fogc)) + (255,))
        refl = Image.new("RGBA", (W, H))
        tmp = img.copy()
        O3.draw_bridge(tmp, cam, tod, refl=refl)
        for o in TREES:
            dd_, _ = rel(o[1], o[0])
            if dd_ < 9:
                self._tree(refl, cam, o, tod, mirror=True)
        ra = np.asarray(refl).astype(np.float32)
        ga = np.asarray(img.convert("RGB")).astype(np.float32).copy()
        xs = np.arange(W) + 0.5 - cam.cx
        fwd = (cam.fx, cam.fz)
        RW1, RW2, WCOL = O3.RW1, O3.RW2, np.array([62, 84, 84], np.float32)
        for y in range(cam.hor + 1, H):
            dist = cam.f * cam.h / (y + 0.5 - cam.hor)
            if dist > 600:
                continue
            l = xs * dist / cam.f
            X = cam.x + dist * cam.fx + l * cam.rx
            Z = cam.z + dist * cam.fz + l * cam.rz
            inside = (X > O3.X0) & (X < O3.X1) & (Z > O3.Z0) & (Z < O3.Z1)
            row, cl = O3.ground_row(X, Z, dist, cam.f)
            row = row.astype(np.float32).copy()
            if dist < 70:                                             # near: exact classes + drawn materials
                cl = classify(X, Z)
                row = materials(X, Z, cl, dist, cam.f, fwd, row)
            water = (cl == 0) & inside
            if water.any():
                Xw_, Zw_ = X[water], Z[water]
                dp = depth(Xw_, Zw_)
                sc_ = float(np.clip(0.7 * cam.f / max(dist, 0.5), 5, 40))
                u = ((Xw_ + 100) * sc_).astype(int) % 1024
                v = ((Zw_ + 400 + t * 0.9) * sc_ * 1.2).astype(int) % 2048
                n = RW1[v, u]
                n2 = RW2[((Zw_ + 400 + t * 0.45) * sc_).astype(int) % 2048, u]
                bed = np.array([96, 90, 70], np.float32) * (0.85 + 0.2 * ns(NA, Xw_, Zw_, 4)[:, None])
                kd = np.clip(0.45 + dp[:, None] * 0.6 + dist * 0.004, 0, 0.9)
                c = bed * (1 - kd) + WCOL * kd
                fr = float(np.clip(0.15 + (dist - 2) / 14, 0.1, 0.8))
                fr *= float(np.clip(1 - (cam.h - 2.5) / 22, 0.3, 1))      # steep views from above reflect less
                xi = np.clip(np.nonzero(water)[0] + ((n2 - 0.5) * 4).astype(int), 0, W - 1)
                yj = int(np.clip(y + np.sin(y * 0.8 + t * 4) * 1.2 * min(1.0, 30 / max(dist, 1)), 0, H - 1))
                rr = ra[yj, xi]
                sky_r = bd[int(np.clip(2 * cam.hor - yj, 0, H - 1)), xi]
                ka_ = float(np.clip((dist - 4) / 4, 0, 1))
                al_ = rr[:, 3:4] / 255 * ka_
                c = c * (1 - fr) + (sky_r * (1 - al_) + rr[:, :3] * al_ * 0.8) * fr
                c = c * (0.93 + 0.14 * n[:, None])
                gl = (n > 0.84) & (n2 > 0.55)                          # EP01 white dash glints
                c[gl] = c[gl] * 0.25 + np.array([236, 238, 230]) * 0.75
                edge = rel(Xw_, Zw_)[0] > -max(0.015, 1.2 * dist / cam.f)   # one-pixel lap line at the bank
                c[edge] = c[edge] * 0.7 + np.array([200, 204, 196]) * 0.3
                row[water] = c
            k = float(np.clip((dist - 10) / 220, 0, 0.75))
            row = row * (1 - k) + np.array(fogc, np.float32) * k
            keep = (cl == 5) | ~inside
            row[keep] = ga[y][keep]
            ga[y] = row
        img = V.to_img(V.quant(ga, 3)).convert("RGBA")
        items = []
        for lst, lim, near in ((TREES, 420, 0.8), (UNDER, 160, 1.5), (FORBS, 45, 3.5), (HERO, 200, 0.8)):
            for o in lst:
                dd = cam.dl(o[1], o[0])[0]
                if near < dd < lim:
                    items.append((dd, "t", o))
        for o in ROCKS:
            dd = cam.dl(o[1], o[0])[0]
            if 0.8 < dd < 70:
                items.append((dd, "r", o))
        for X_, Z_, q in O3.ROADS:
            dd = cam.dl(X_, Z_)[0]
            if dd > -8:
                items.append((max(dd, 0.05) + 0.5, "q", q))
        for pts3, col in O3.LANDMARKS:
            if cam.h < O1.DECK - 0.3 and abs(pts3[0][2] - 4.5) < 5 and min(p[1] for p in pts3) >= O1.DECK - 0.01:
                continue                                               # deck/parapets: the arch face already shows them
            dd = cam.dl(sum(p[0] for p in pts3) / 4, sum(p[2] for p in pts3) / 4)[0]
            if dd > 0.3:
                items.append((dd, "q", [(pts3, col)]))
        for name, X_, Z_ in (("bridge", 0.0, O3.BRIDGE_Z0 + O3.BRIDGE_D / 2), ("weir", 0.0, O3.WEIR_Z), ("inn", O3.INN_X, O3.INN_Z0 + 11), ("ttc", 0.0, O3.TTC_Z)):
            dd = cam.dl(X_, Z_)[0]
            items.append((dd if dd > 0 else -1, name, None))
        for z_, fn in actors:
            dd = cam.dl(z_[0], z_[1])[0]
            items.append((dd, "a", fn))
        for dd, k, o in sorted(items, key=lambda q: -q[0]):
            if k == "t":
                self._tree(img, cam, o, tod)
            elif k == "r":
                self._rock(img, cam, o, t, tod)
            elif k == "q":
                O3.draw_quads(img, cam, o, tod)
            elif k == "bridge":
                O3.draw_bridge(img, cam, tod)
            elif k == "weir":
                O3.draw_weir(img, cam, t, tod)
            elif k == "inn":
                O3.draw_inn(img, cam, tod)
            elif k == "ttc":
                O3.draw_ttc(img, cam, tod)
            elif dd > 0:
                o(img)
        return img

    def _tree(self, img, cam, o, tod, mirror=False):
        Z, X, Y, kind, seed, flip = o
        sx, sy, dd = cam.proj(X, Y, Z)
        if dd < 0.8:
            return
        m, bx, hm = master(kind, seed)
        s = cam.f / dd / F.PPM
        w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
        sx, sy = float(sx), float(sy)
        if sx + w < -20 or sx - w > W + 20 or w * h > 3.5e6:
            return
        fk = int(np.clip((dd - 10) / 220, 0, 0.7) * 20)
        lt = O1.light_tint(tod)
        im = sprite_img(kind, seed, w, h, flip, fk, (FOG[tod], lt[0], round(lt[1], 2)))
        left = sx - (w - bx * s) if flip else sx - bx * s
        if mirror:
            img.alpha_composite(im.transpose(Image.FLIP_TOP_BOTTOM), (int(left), int(sy - 3 * s)))
            return
        if dd < 90 and kind not in ("grass", "goldenrod", "reed"):     # soft contact shadow at the base
            sw = max(2.0, w * (0.28 if kind in ("shrub", "sapling") else 0.22))
            lay = Image.new("RGBA", img.size)
            ImageDraw.Draw(lay).ellipse([sx - sw, sy - sw * 0.18, sx + sw, sy + sw * 0.22], fill=(18, 16, 14, 70))
            img.alpha_composite(lay)
        img.alpha_composite(im, (int(left), int(sy - h + 3 * s)))

    def _rock(self, img, cam, o, t, tod):
        Z, X, dd_edge, seed, big = o
        sx, sy, dd = cam.proj(X, 0, Z)
        m, bx, hm = mrock(seed, big)
        s = cam.f / dd / (F.PPM * ROCK_RES)
        w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
        if w < 2 or sx + w < 0 or sx - w > W:
            return
        im = m.resize((w, h), Image.NEAREST)
        kt, ka = O1.light_tint(tod)
        a = np.array(im).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - ka) + np.array(kt) * ka
        im = V.to_img(a)
        x0, y0 = int(sx - w / 2), int(sy - h + max(1, h * 0.12))
        d = ImageDraw.Draw(img, "RGBA")
        if dd_edge < 0:                                                # sits in the water: cut the base, ripple ring
            keep = max(1, int(h * 0.65))
            img.alpha_composite(im.crop((0, 0, w, keep)), (x0, y0))
            ph = (t * 1.3 + seed * 0.37) % 1
            d.line([(x0 - 2 - ph * 3, y0 + keep), (x0 + w + 2 + ph * 3, y0 + keep)], fill=(226, 230, 222, int(200 * (1 - ph * 0.6))))
        else:
            d.ellipse([x0 + w * 0.1, sy - h * 0.1, x0 + w * 1.05, sy + h * 0.12], fill=(20, 18, 16, 60))
            img.alpha_composite(im, (x0, y0))


# ------------------------------------------------------------------ EP01 finish
def finish(img, tod):
    import sys
    from crewlook import grade
    from skilltree import P2 as P2f
    if tod == "sunset":
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        a = a * np.array([1.0, 0.9, 0.82]) + np.array([18, 4, 0])
        img = V.to_img(a).convert("RGBA")
    light = (255, 196, 140) if tod == "sunset" else (255, 222, 170)
    img = grade(img, sat=0.9, shadow=(30, 24, 22), light=light, amt=0.14, levels=40)
    return P2f.finish(img)
