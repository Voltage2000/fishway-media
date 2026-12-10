"""Grassy shoreline as a real heightfield (gentle slopes down to the lake), drawn with a column ray-march
(the classic 'voxel space' technique): for every screen column we step outward from the camera, look up the ground
height, and fill the rows that height covers. The ground colour comes from one smooth, hand-tuned golden-hour
grass ramp lit by the slope - no noisy texture.

Map: 1 px = 1 world unit. X across, d away from the camera (d = 0 where the anglers stand).
"""
import math

import cv2
import numpy as np

from world import fbm1, fbm2, rng0, quant, dither, W, H, F

X0, X1 = -1100, 1100
D0, D1 = -900, 1700
MW, MH = X1 - X0, D1 - D0

# shoreline (X, d): the land runs out of the left distance (under the forest and the headland), curves toward us,
# makes a soft grassy point where the two anglers stand, then falls back to the right so the lake opens up wide.
SHORE = [(-1100, 1650), (-900, 1450), (-700, 1180), (-560, 900), (-470, 640), (-380, 420), (-300, 250), (-220, 130),
         (-150, 62), (-90, 34), (-30, 26), (30, 30), (90, 20), (150, -6), (220, -46), (300, -96), (400, -150),
         (540, -210), (720, -270), (1100, -360)]

GRASS = [(0.00, (30, 44, 42)), (0.18, (46, 66, 46)), (0.36, (70, 98, 54)), (0.54, (110, 136, 62)),
         (0.72, (172, 160, 82)), (0.88, (222, 188, 112)), (1.00, (250, 222, 150))]


def build(seed):
    pts = []
    for (xa, da), (xb, db) in zip(SHORE[:-1], SHORE[1:]):
        n = max(2, int(math.hypot(xb - xa, db - da) / 8))
        for i in range(n):
            u = i / n
            pts.append((xa + (xb - xa) * u, da + (db - da) * u))
    pts.append(SHORE[-1])
    pts = np.array(pts, np.float32)
    seg = np.gradient(pts, axis=0)
    nrm = np.stack([seg[:, 1], -seg[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-6
    pts = pts + nrm * (fbm1(len(pts), seed, 4, 14) * 9)[:, None]       # gentle, natural irregularity
    poly = np.vstack([pts, [[X1 + 50, pts[-1][1]], [X1 + 50, D0 - 50], [X0 - 50, D0 - 50], [X0 - 50, D1 + 50]]])
    mask = np.zeros((MH, MW), np.uint8)
    cv2.fillPoly(mask, [np.stack([poly[:, 0] - X0, poly[:, 1] - D0], 1).astype(np.int32)], 1)
    d_in = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    d_out = cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5)
    small = lambda s, sc: cv2.resize(fbm2(MH // 8, MW // 8, s, scale=sc, octaves=3), (MW, MH),
                                     interpolation=cv2.INTER_CUBIC)
    hills = small(seed + 1, 26) * 9
    rise = 3 + 20 * np.clip(d_in / 70, 0, 1) ** 0.8 + np.clip(d_in - 70, 0, None) * 0.045
    hgt = np.where(mask > 0, rise + hills * np.clip(d_in / 60, 0, 1), -np.minimum(d_out * 0.35, 12))
    hgt = cv2.GaussianBlur(hgt.astype(np.float32), (0, 0), 5)
    # light: the sun is ahead and a little right, low in the sky
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=5) / 32
    gd = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=5) / 32
    nx, nd, ny = -gx, -gd, np.ones_like(gx)
    ln = np.sqrt(nx * nx + nd * nd + ny * ny)
    sun = np.array([0.18, 0.62, 0.36])
    sun /= np.linalg.norm(sun)
    lam = (nx * sun[0] + nd * sun[1] + ny * sun[2]) / ln
    lit = np.clip(0.50 + 0.55 * (lam - 0.45), 0.15, 1)
    tint = small(seed + 3, 16) * 0.08                                   # very soft colour drift, big and slow
    v = np.clip(lit + tint, 0, 1)
    v = quant(v, 10, dither(MH, MW) * 0.35)
    stops = GRASS
    rgb = np.zeros((MH, MW, 3), np.float32)
    for c in range(3):
        rgb[..., c] = np.interp(v, [p for p, _ in stops], [col[c] for _, col in stops])
    # a thin beach of pale pebbles at the waterline, wet and dark right at the edge
    beach = (mask > 0) & (d_in < 6)
    rgb[beach] = np.array((196, 156, 128)) * (0.7 + 0.3 * lit[beach, None])
    wet = (mask > 0) & (d_in < 2.2)
    rgb[wet] = (104, 80, 84)
    rgb[mask == 0] = (40, 36, 60)
    return dict(mask=mask.astype(bool), h=hgt, col=np.clip(rgb, 0, 255).astype(np.uint8), d_in=d_in, d_out=d_out,
                lit=lit)


class Terrain:
    def __init__(self, seed):
        t = build(seed)
        self.mask, self.h, self.col = t["mask"], t["h"], t["col"]
        self.d_in, self.d_out, self.lit = t["d_in"], t["d_out"], t["lit"]
        self.h_land = np.where(self.mask, self.h, -1e4).astype(np.float32)

    def height(self, X, d):
        mx = np.clip(np.asarray(X, np.float32) - X0, 0, MW - 1.001)
        md = np.clip(np.asarray(d, np.float32) - D0, 0, MH - 1.001)
        return cv2.remap(self.h, mx.reshape(-1, 1).astype(np.float32), md.reshape(-1, 1).astype(np.float32),
                         cv2.INTER_LINEAR).reshape(np.shape(X))

    def is_land(self, X, d):
        X, d = np.asarray(X), np.asarray(d)
        inside = (X >= X0) & (X < X1) & (d >= D0) & (d < D1)
        mx = np.clip((X - X0).astype(np.int32), 0, MW - 1)
        md = np.clip((d - D0).astype(np.int32), 0, MH - 1)
        return self.mask[md, mx] & inside

    def dist_out(self, X, d):
        mx = np.clip(X - X0, 0, MW - 1).astype(np.float32)
        md = np.clip(d - D0, 0, MH - 1).astype(np.float32)
        out = cv2.remap(self.d_out, mx, md, cv2.INTER_LINEAR)
        inside = (X >= X0) & (X < X1) & (d >= D0) & (d < D1)
        return np.where(inside, out, 1e4)

    def render(self, cam, hor):
        """Ray-march every column. Returns (rgb HxWx3 uint8, covered HxW bool, depth HxW float)."""
        zs = np.exp(np.arange(math.log(25.0), math.log(2600.0), 0.005)).astype(np.float32)
        xs = (np.arange(W, dtype=np.float32) - W / 2) / F
        Xg = cam.X + zs[:, None] * xs[None, :]                         # (S, W)
        dg = (zs - cam.Z)[:, None] + 0 * Xg
        mx = np.clip(Xg - X0, 0, MW - 1.001).astype(np.float32)
        md = np.clip(dg - D0, 0, MH - 1.001).astype(np.float32)
        hh = cv2.remap(self.h_land, mx, md, cv2.INTER_LINEAR)
        out_map = (Xg < X0) | (Xg >= X1) | (dg < D0) | (dg >= D1)
        hh[out_map] = -1e4
        y = hor - (hh - cam.Y) * F / zs[:, None]                         # screen row of the ground top
        y = np.where(hh < -1e3, 1e9, y)
        cols = cv2.remap(self.col, mx, md, cv2.INTER_NEAREST)          # (S, W, 3)
        ymin = np.minimum.accumulate(y, axis=0)                         # nearest-first occlusion
        rows = np.arange(H, dtype=np.float32)
        idx = np.zeros((H, W), np.int32)
        cover = np.zeros((H, W), bool)
        neg = -ymin
        for c in range(W):
            # first step whose running top edge has reached this row: that sample is what this pixel sees
            k = np.searchsorted(neg[:, c], -rows - 0.5, side="left")
            ok = k < len(zs)
            idx[:, c] = np.minimum(k, len(zs) - 1)
            cover[:, c] = ok
        rgb = cols[idx, np.arange(W)[None, :]]
        depth = zs[idx]
        return rgb, cover, depth
