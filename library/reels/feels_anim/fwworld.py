"""fwworld - FISHWAY 2.5D pixel-art world engine (POC 02 onward).

One world in metres (X across, Z forward, Y up), one pinhole camera. Everything is placed and
scaled through the same projection: the scanline ground (with water), depth-sorted billboard
trees, rocks, logs, stumps and bushes, ferns drawn as geometry, and the characters. So depth,
parallax and ground contact always agree.

    cam = Camera(x, z, h, f, hor)              # position, height, focal length, horizon row
    world = ForestWorld(...) / RiverWorld25(...)
    img = world.render(cam, t, actors)         # actors: [(z_world, draw_fn)] depth-sorted in

Trees are grown, not arranged: Poisson-style scatter with density noise (clearings and
thickets), several species (white pine, spruce, birch, maple), every one with its own height,
trunk thickness and lean. Crowns hang off branches drawn from the trunk, so nothing floats.
Spruces are built tier by tier from jagged polygons, so there is no row-noise streaking when
they are scaled.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import vista as V

W, H = 540, 960


@dataclass
class Camera:
    x: float
    z: float
    h: float = 2.0
    f: float = 340.0
    hor: int = 560
    cx: float = W / 2

    def sx(self, X, Z):
        return self.cx + self.f * (X - self.x) / (Z - self.z)

    def sy(self, Y, Z):
        return self.hor + self.f * (self.h - Y) / (Z - self.z)

    def depth_of_row(self, y):
        return self.f * self.h / (y - self.hor)


# ------------------------------------------------------------------ tree species (master sprites, 40 px/m)
PPM = 40
WARM = (255, 214, 150)


def spruce_crown(hm, wm, seed, pal, rim=WARM):
    """Spruce from tiers of jagged drooping boughs (polygons), lit from above/behind."""
    rng = np.random.default_rng(seed)
    w, h = int(wm * PPM) + 6, int(hm * PPM) + 4
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    cx = w / 2
    tiers = max(5, int(hm * 1.6))
    for k in range(tiers):
        u0 = k / tiers
        u1 = (k + 1.25) / tiers
        y0, y1 = u0 * h, min(h - 2, u1 * h)
        half = (0.12 + 0.88 * u1) * (w / 2 - 3) * rng.uniform(0.82, 1.05)
        pts = [(cx + rng.uniform(-1, 1), y0)]
        n = 7
        for i in range(n + 1):                                         # jagged bough tips along the bottom edge
            xx = cx - half + 2 * half * i / n
            pts.append((xx, y1 - rng.uniform(0, (y1 - y0) * 0.35) - (abs(xx - cx) / half) ** 2 * -(y1 - y0) * 0.12))
        pts.append((cx + rng.uniform(-1, 1), y0))
        d.polygon(pts, fill=pal[1] + (255,))
        d.polygon([(cx, y0)] + [p for p in pts[1:-1] if p[0] <= cx + 1] + [(cx, y1 - 2)], fill=pal[0] + (255,))   # shade side
        d.line([(cx, y0 + 1), (cx + half * 0.8, y1 - (y1 - y0) * 0.45)], fill=pal[2] + (255,))                    # lit bough tops
        d.line([(cx, y0), (cx + half * 0.35, y0 + (y1 - y0) * 0.3)], fill=rim + (255,))
    return img


def tufted_crown(wm, hm, seed, pal, rim=WARM):
    """Leafy masses (pine tufts / maple / birch) for the ends of branches."""
    r = int(max(wm, hm) * PPM / 2)
    c = V.broadleaf(max(6, r), pal, seed=seed, light=(0.2, -1.0), trunk=None, clumps=12, squash=hm / max(wm, 0.1), gaps=False)
    a = np.array(c)
    al = a[..., 3] > 0
    top = al & ~np.roll(al, 1, 0) & ~np.roll(al, 2, 0) & np.roll(al, -2, 0)
    a[top, :3] = (a[top, :3] * 0.5 + np.array(rim) * 0.5).astype(np.uint8)     # warm light on the tops
    return Image.fromarray(a)


def bark(d, cx, y_top, y_bot, w_top, w_bot, col, rng, lean=0.0, birch=False):
    """Tapered trunk with rounded shading and bark marks (or birch lenticels)."""
    hgt = int(y_bot - y_top)
    for i in range(hgt):
        y = y_top + i
        u = i / max(1, hgt)
        ww = w_top + (w_bot - w_top) * u
        x0 = cx + lean * (hgt - i) - ww / 2
        for j in range(int(ww) + 1):
            v = j / max(1, ww)
            k = 0.62 + 0.45 * np.sin(np.pi * v) ** 0.6 - 0.25 * (v > 0.72)
            c = tuple(int(min(255, ch * k)) for ch in col)
            d.point((x0 + j, y), fill=c + (255,))
    for k in range(int(hgt / (3 if birch else 5))):
        y = y_top + rng.uniform(0, hgt)
        u = (y - y_top) / max(1, hgt)
        ww = w_top + (w_bot - w_top) * u
        x = cx + lean * (y_bot - y) + rng.uniform(-ww / 2, ww / 2.5)
        if birch:
            d.line([(x, y), (x + rng.uniform(2, 5), y)], fill=(34, 30, 30, 255))
        else:
            d.line([(x, y), (x, y + rng.uniform(3, 8))], fill=tuple(int(c * 0.55) for c in col) + (255,))


@lru_cache(None)
def tree(kind, seed):
    """Returns (RGBA master at 40 px/m, base x in px, height m)."""
    rng = np.random.default_rng(seed)
    if kind == "pine":                                                 # eastern white pine: tall, tufted, open
        hm, tw = rng.uniform(16, 24), rng.uniform(0.35, 0.6)
        pal = [(28, 42, 32), (42, 62, 40), (66, 90, 50), (120, 136, 70)]
        col = (112, 86, 66)
    elif kind == "spruce":
        hm, tw = rng.uniform(11, 19), rng.uniform(0.3, 0.45)
        pal = [(24, 38, 34), (36, 56, 44), (64, 86, 58)]
        col = (90, 72, 58)
    elif kind == "birch":
        hm, tw = rng.uniform(10, 15), rng.uniform(0.18, 0.28)
        pal = [(70, 90, 34), (110, 132, 46), (160, 174, 70), (212, 206, 110)]
        col = (226, 220, 206)
    else:                                                              # maple / broadleaf
        hm, tw = rng.uniform(11, 16), rng.uniform(0.35, 0.55)
        pal = [(40, 62, 30), (62, 92, 38), (98, 128, 52), (166, 172, 80)]
        col = (104, 84, 66)
    Wm = 26
    w, h = int(Wm * PPM), int((hm + 9) * PPM) + 6
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    cx = w / 2
    lean = rng.uniform(-0.04, 0.04)
    base_y = h - 3
    if kind == "spruce":
        bark(d, cx, base_y - hm * 0.35 * PPM, base_y, tw * PPM * 0.8, tw * PPM, col, rng, lean)
        cr = spruce_crown(hm * 0.92, rng.uniform(3.4, 4.6), seed, pal)
        img.alpha_composite(cr, (int(cx - cr.width / 2), int(base_y - hm * PPM)))
        bb = img.getbbox()
        return img.crop(bb), cx - bb[0], hm
    top = base_y - hm * PPM
    bark(d, cx, top + 10, base_y, tw * PPM * 0.35, tw * PPM, col, rng, lean, birch=(kind == "birch"))
    for side in (-1, 1):                                               # root flare
        d.line([(cx + side * tw * PPM / 2, base_y - 5), (cx + side * (tw * PPM / 2 + 7), base_y + 2)],
               fill=tuple(int(c * 0.7) for c in col) + (255,), width=3)
    # branches from the trunk, a leafy mass at each end
    nb = {"pine": rng.integers(5, 8), "birch": rng.integers(4, 7), "maple": rng.integers(4, 6)}[kind]
    crown_lo = {"pine": 0.48, "birch": 0.42, "maple": 0.38}[kind]
    masses = []
    for k in range(nb):
        u = crown_lo + (1 - crown_lo) * (k + rng.uniform(0, 0.8)) / nb
        by = base_y - u * hm * PPM
        bx = cx + lean * (base_y - by)
        side = -1 if k % 2 else 1
        L = (1 - u) * hm * PPM * rng.uniform(0.35, 0.6) * (1.2 if kind == "pine" else 1.0)
        ang = np.radians(rng.uniform(10, 35) if kind == "pine" else rng.uniform(30, 60))
        ex, ey = bx + side * np.cos(ang) * L, by - np.sin(ang) * L
        d.line([(bx, by), ((bx + ex) / 2, (by + ey) / 2 + 3), (ex, ey)], fill=tuple(int(c * 0.7) for c in col) + (255,),
               width=max(2, int(tw * PPM * 0.28)))
        masses.append((ex, ey, L))
    masses.append((cx + lean * hm * PPM, top + 20, hm * PPM * 0.2))
    for i, (ex, ey, L) in enumerate(masses):
        wm_ = (L / PPM) * (1.4 if kind == "pine" else 1.2) + rng.uniform(1.2, 2.2)
        hm_ = wm_ * (0.45 if kind == "pine" else 0.75)
        m = tufted_crown(wm_, hm_, seed * 31 + i, pal)
        img.alpha_composite(m, (int(ex - m.width / 2), int(ey - m.height * 0.6)))
    bb = img.getbbox()
    return img.crop(bb), cx - bb[0], hm


# ------------------------------------------------------------------ small props (billboards)
@lru_cache(None)
def rock(seed, size, ppm=PPM):
    rng = np.random.default_rng(seed)
    w, h = int(size * ppm * 1.4) + 4, int(size * ppm) + 4
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    pts = [(w / 2 + np.cos(a) * w * 0.46 * rng.uniform(0.8, 1.0), h * 0.62 + np.sin(a) * h * 0.55 * rng.uniform(0.75, 1.0))
           for a in np.linspace(np.pi, 2 * np.pi, 9)] + [(w - 2, h - 2), (2, h - 2)]
    d.polygon(pts, fill=(96, 92, 86, 255))
    d.polygon(pts[:5] + [(w / 2, h * 0.6)], fill=(124, 118, 106, 255))
    d.line(pts[:7], fill=(236, 206, 150, 255))                          # warm light along the top
    for i in range(int(w * h / 30)):                                    # moss
        x, y = rng.uniform(4, w - 4), rng.uniform(h * 0.15, h * 0.6)
        d.point((x, y), fill=(74, 100, 46, 255))
    return img


@lru_cache(None)
def log(seed, length, ppm=PPM):
    rng = np.random.default_rng(seed)
    w, h = int(length * ppm), int(0.38 * ppm)
    img = Image.new("RGBA", (w + 8, h + 4))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 2, w, h], 5, fill=(92, 70, 54, 255))
    d.line([(4, 3), (w - 4, 3)], fill=(220, 180, 130, 255))
    for i in range(int(w / 6)):
        x = rng.uniform(4, w - 4)
        d.line([(x, 5), (x + rng.uniform(4, 10), 5 + rng.uniform(-1, 1))], fill=(60, 44, 36, 255))
    for i in range(int(w / 4)):
        d.point((rng.uniform(2, w - 2), rng.uniform(2, 6)), fill=(84, 110, 50, 255))
    d.ellipse([w - 6, 2, w + 6, h], fill=(160, 130, 96, 255), outline=(70, 52, 40, 255))
    d.ellipse([w - 3, 6, w + 3, h - 4], outline=(120, 92, 66, 255))
    return img


@lru_cache(None)
def bush(seed, size, ppm=PPM):
    pal = [(34, 56, 30), (54, 84, 38), (86, 116, 50), (150, 160, 74)]
    return tufted_crown(size * 1.6 * ppm / PPM, size * ppm / PPM, seed, pal)


# ------------------------------------------------------------------ ground map
class Ground:
    """Top-down ground in two maps: a 120 px/m near map and a 40 px/m far map (mip-mapped)."""

    def __init__(self, paint_far, paint_near, x0, x1, z1, nz1, nx=(-6, 6), nppm=120):
        self.x0, self.x1, self.z1, self.nppm = x0, x1, z1, nppm
        self.far = paint_far(int((x1 - x0) * 40), int(z1 * 40))
        self.mips = [self.far]
        for _ in range(3):
            m = self.mips[-1]
            hh, ww = m.shape[0] // 2 * 2, m.shape[1] // 2 * 2
            self.mips.append(m[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).mean((1, 3)))
        self.nx0, self.nx1, self.nz1 = nx[0], nx[1], nz1
        self.near = paint_near(self)

    def sample_row(self, X, Zw, z, f):
        if z < 7.0 and Zw < self.nz1:
            u = ((X - self.nx0) * self.nppm).astype(int).clip(0, self.near.shape[1] - 1)
            v = int(np.clip(Zw * self.nppm, 0, self.near.shape[0] - 1))
            return self.near[v, u]
        lvl = int(np.clip(np.floor(np.log2(max(1e-6, 40 * z / f))), 0, 3))
        m = self.mips[lvl]
        u = ((X - self.x0) * 40 / 2 ** lvl).astype(int).clip(0, m.shape[1] - 1)
        v = int(np.clip(Zw * 40 / 2 ** lvl, 0, m.shape[0] - 1))
        return m[v, u]


def fog(rgb, z, col, start=8, span=55, cap=0.8):
    k = float(np.clip((z - start) / span, 0, cap))
    return rgb * (1 - k) + np.array(col, np.float32) * k, k


def draw_billboard(img, master, base_x_px, height_m_px_ratio, X, Z, cam, fogcol, flip=False, sink=3):
    """Place a 40 px/m master sprite at world (X, 0, Z): scaled by distance, fogged, base on the ground."""
    z = Z - cam.z
    if z < 0.6:
        return
    s = cam.f / z / PPM
    w, h = max(1, int(master.width * s)), max(1, int(master.height * s))
    sx = cam.sx(X, Z)
    if sx + w < -10 or sx - w > W + 10:
        return
    gy = cam.sy(0, Z)
    im = master.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    k = float(np.clip((z - 8) / 55, 0, 0.8))
    if k > 0.02:
        a = np.array(im).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - k) + np.array(fogcol, np.float32) * k
        im = V.to_img(a)
    bx = base_x_px * s
    img.alpha_composite(im, (int(sx - (w - bx) if flip else sx - bx), int(gy - h + sink * s)))


def scatter(rng, n, zmin, zmax, xfun, minsep=1.4, density=None):
    """Grown, not planted: random points with a minimum spacing and a density field."""
    pts = []
    tries = 0
    while len(pts) < n and tries < n * 40:
        tries += 1
        z = rng.uniform(zmin, zmax)
        x = xfun(rng, z)
        if x is None:
            continue
        if density is not None and rng.random() > density(x, z):
            continue
        if any((x - px) ** 2 + (z - pz) ** 2 < minsep ** 2 for px, pz in pts[-80:]):
            continue
        pts.append((x, z))
    return pts
