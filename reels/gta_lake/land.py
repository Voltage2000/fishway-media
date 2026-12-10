"""The shoreline as a real ground surface (seen from above, then projected by the camera like the lake).

The land is painted once as a top-down map ("plan"): 1 map pixel = 1 world unit. X runs across, d runs away from
the camera (d = 0 is where Cal and Brody stand). The shoreline is one continuous, irregular line: it runs out of
the far left (under the cliffs), comes toward us, forms the granite point the two anglers fish from, and runs
back out along the right-hand shore. Everything outside it is land.
"""
import math

import cv2
import numpy as np

from world import fbm1, fbm2, rng0, quant, dither

X0, X1 = -1500, 1500         # map extent (world units)
D0, D1 = -900, 2900
YG = 24.0                    # height of the granite shelf above the lake
MW, MH = X1 - X0, D1 - D0

# shoreline (X, d), from the far left, past the anglers' point, out to the far right
SHORE = [(-1150, 2900), (-1000, 2700), (-760, 2050), (-560, 1350), (-500, 1050), (-470, 760), (-400, 520),
         (-300, 330), (-220, 180), (-170, 90), (-128, 46), (-92, 28), (-66, 34), (-36, 44), (-6, 42), (24, 50),
         (52, 58), (78, 44), (100, 22), (128, 4), (170, 30), (240, 120), (330, 260), (420, 470), (500, 760),
         (560, 1100), (640, 1900), (860, 2400), (1050, 2900)]


def to_map(X, d):
    return (np.asarray(X) - X0), (np.asarray(d) - D0)


def shoreline(seed):
    """Densify the shoreline and give it a naturally ragged edge (bigger rag up close, where we can see it)."""
    pts = []
    for (xa, da), (xb, db) in zip(SHORE[:-1], SHORE[1:]):
        n = max(2, int(math.hypot(xb - xa, db - da) / 6))
        for i in range(n):
            u = i / n
            pts.append((xa + (xb - xa) * u, da + (db - da) * u))
    pts.append(SHORE[-1])
    pts = np.array(pts, np.float32)
    seg = np.diff(pts, axis=0, append=pts[-1:] + (pts[-1:] - pts[-2:-1]))
    nrm = np.stack([seg[:, 1], -seg[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-6
    rag = fbm1(len(pts), seed, 5, 10) * 14 + fbm1(len(pts), seed + 1, 3, 3) * 4
    scale = np.clip(1.0 - (pts[:, 1] - 200) / 1600, 0.3, 1.0)[:, None]
    return pts + nrm * rag[:, None] * scale


def paint(seed, look):
    """Returns (rgb uint8 map, land mask bool, distance-to-shore map for water, props list)."""
    r = rng0(seed)
    line = shoreline(seed)
    poly = np.vstack([line, [[X1 + 50, D1 + 50], [X1 + 50, D0 - 50], [X0 - 50, D0 - 50], [X0 - 50, D1 + 50]]])
    mask = np.zeros((MH, MW), np.uint8)
    mx, md = to_map(poly[:, 0], poly[:, 1])
    cv2.fillPoly(mask, [np.stack([mx, md], 1).astype(np.int32)], 1)
    land = mask.astype(bool)
    # distance from the waterline, both ways
    d_in = cv2.distanceTransform(mask, cv2.DIST_L2, 3)               # how far inland
    d_out = cv2.distanceTransform(1 - mask, cv2.DIST_L2, 3)          # how far out on the water

    # ---- granite slabs (plates, joints, cracks)
    lowres = lambda s, sc, o=3: cv2.resize(fbm2(MH // 4, MW // 4, s, scale=sc, octaves=o), (MW, MH),
                                            interpolation=cv2.INTER_CUBIC)
    n = lowres(seed + 1, 18)
    n2 = lowres(seed + 2, 5, 2)
    lev = np.floor((n + 1) * 4.0 + n2 * 0.5).astype(np.int16)
    hsh = (lev * 0.7548776662) % 1.0
    v = 0.40 + 0.34 * hsh + 0.06 * n2
    # each plate's far edge (toward the low sun) catches a bright rim; its near edge falls into shadow
    up = np.zeros_like(lev, bool)
    up[1:] = lev[1:] != lev[:-1]
    up2 = np.zeros_like(up)
    up2[2:] = up[:-2] | up[1:-1]
    v = np.where(up2 & ~up, v + 0.16, v)
    bnd = np.zeros_like(land)
    bnd[:, 1:] |= lev[:, 1:] != lev[:, :-1]
    bnd[1:] |= lev[1:] != lev[:-1]
    v = np.where(bnd, v - 0.16, v)
    stops = [(0.0, (46, 34, 50)), (0.30, (92, 66, 80)), (0.50, (140, 102, 104)), (0.66, (186, 136, 120)),
             (0.82, (222, 168, 134)), (1.0, (248, 204, 150))]
    v = quant(np.clip(v, 0, 1), 9, None)
    rgb = np.zeros((MH, MW, 3), np.float32)
    for c in range(3):
        rgb[..., c] = np.interp(v, [p for p, _ in stops], [col[c] for _, col in stops])
    tint = np.stack([1 + 0.10 * (hsh - 0.5), 1 - 0.03 * (hsh - 0.5), 1 - 0.10 * (hsh - 0.5)], -1)
    rgb *= tint

    # ---- soil pockets: moss, sedge/grass, blueberry and juniper, pine-needle duff
    veg_n = lowres(seed + 3, 9)
    veg_f = lowres(seed + 4, 3, 2)
    inland = np.clip((d_in - 12) / 80, 0, 1)                          # bare rock along the water, more life inland
    crack_moss = cv2.dilate(bnd.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (veg_f > -0.1) & (inland > 0.2)
    soil = ((veg_n + veg_f * 0.3) > (0.70 - 0.30 * inland)) | crack_moss
    moss = soil & (veg_f > 0.12)
    grass = soil & ~moss & (veg_f > -0.18)
    duff = soil & ~moss & ~grass                                       # pale reindeer lichen, classic Shield ground
    mossc = np.array([(46, 70, 40), (66, 92, 50), (96, 116, 60)], np.float32)
    grassc = np.array([(150, 128, 74), (180, 152, 90), (206, 176, 106)], np.float32)
    duffc = np.array([(150, 146, 118), (176, 170, 136), (200, 192, 152)], np.float32)
    k = np.clip(((veg_f * 0.5 + 0.5) * 3).astype(int), 0, 2)
    rgb[moss] = mossc[k[moss]]
    rgb[grass] = grassc[k[grass]]
    rgb[duff] = duffc[k[duff]]
    # sparse sedge strokes and shrub dots so the patches read as plants, not paint
    rs = r.random((MH, MW))
    blue = soil & (rs < 0.020)
    jun = soil & (rs > 0.985)
    rgb[blue] = (150, 46, 44)
    rgb[jun] = (30, 56, 46)
    straw = grass & (rs > 0.55) & (rs < 0.60)
    rgb[straw] = (232, 204, 120)
    # lichen and cracks on bare rock
    bare = land & ~soil
    rgb[bare & (rs > 0.40) & (rs < 0.404)] = (222, 140, 62)
    rgb[bare & (rs > 0.50) & (rs < 0.508)] = (40, 46, 40)
    for _ in range(9000):
        x, y = int(r.integers(0, MW)), int(r.integers(0, MH))
        if not bare[y, x]:
            continue
        dx, dy = (1, 0) if r.random() < 0.6 else (0, 1)
        for i in range(int(r.integers(6, 30))):
            if 0 <= y < MH and 0 <= x < MW and bare[y, x]:
                rgb[y, x] *= 0.6
            x += dx + (r.integers(-1, 2) if dx == 0 else 0)
            y += dy + (r.integers(-1, 2) if dy == 0 else 0)
    # wet rock and a pale rim right at the water
    wet = land & (d_in < 5)
    rgb[wet] *= 0.62
    rim = land & (d_in >= 5) & (d_in < 7)
    rgb[rim] = rgb[rim] * 0.7 + np.array((236, 170, 130)) * 0.3
    # evening light: warm, slightly brighter toward the lake
    glow = np.clip(1.0 - d_in / 300, 0.75, 1.0)[..., None]
    rgb = rgb * glow * np.array((1.04, 0.95, 0.90))
    rgb[~land] = (40, 36, 60)
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return rgb, land, d_in, d_out


class Ground:
    def __init__(self, seed, look):
        rgb, land, d_in, d_out = paint(seed, look)
        self.levels = [rgb]
        for _ in range(6):                                           # mip levels: no shimmer far away
            self.levels.append(cv2.pyrDown(self.levels[-1]))
        self.land = land.astype(np.uint8)
        self.d_out = d_out.astype(np.float32)
        self.d_in = d_in.astype(np.float32)

    def is_land(self, X, d):
        inside = (X >= X0) & (X < X1) & (d >= D0) & (d < D1)
        mx = np.clip((X - X0).astype(np.int32), 0, MW - 1)
        md = np.clip((d - D0).astype(np.int32), 0, MH - 1)
        return self.land[md, mx].astype(bool) & inside

    def sample(self, X, d, footprint):
        """Colour at world (X, d) arrays; footprint = world units covered by one screen pixel (per row)."""
        out = np.zeros(X.shape + (3,), np.uint8)
        lev = np.clip(np.floor(np.log2(np.maximum(footprint, 1e-3) * 1.4)), 0, 6).astype(int)
        for L in np.unique(lev):
            rows = np.nonzero(lev == L)[0]
            s = 2 ** L
            mx = ((X[rows] - X0) / s).astype(np.float32)
            md = ((d[rows] - D0) / s).astype(np.float32)
            interp = cv2.INTER_NEAREST if L == 0 else cv2.INTER_LINEAR
            out[rows] = cv2.remap(self.levels[L], mx, md, interp, borderMode=cv2.BORDER_REPLICATE)
        return out

    def dist_out(self, X, d):
        mx = np.clip((X - X0), 0, MW - 1).astype(np.float32)
        md = np.clip((d - D0), 0, MH - 1).astype(np.float32)
        return cv2.remap(self.d_out, mx, md, cv2.INTER_LINEAR)
