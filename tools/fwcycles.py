"""FISHWAY reusable animation cycles and props for the pixel-art game-cinematic engine.

Everything here is drawn from code (no generated imagery), in the same chunky pixel style as the
master sprites. Each function is small and self-contained so later episodes can reuse it:

  steelhead(L, phase, ...)      side-view steelhead with a swimming tail-beat cycle (anatomy: adipose,
                                dorsal, pectoral, pelvic, anal and caudal fins, rosy band and cheek, spots)
  landing_net(...)              rubber-mesh landing net (hoop, mesh bag, handle)
  truck_rear(...)               the crew's pickup seen from the chase camera (wheels, bounce, heads in the cab)
  Rain / Leaves / Steam / Motes particle systems (seeded, so every render is identical)
  rain_rings(...)               raindrop rings on a water row (vectorised, world-space)
  recolor(spr, mapping)         palette swap used for strangers on the river and autumn foliage
  autumn(img)                   turns a green crown into red / orange / gold foliage
  bough(...)                    near-camera spruce bough silhouette for reveal shots
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

OUT = (16, 18, 22)


def _c(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


# ------------------------------------------------------------------ steelhead
BACK, CHROME, BELLY, ROSE, FIN = (78, 98, 96), (196, 206, 210), (236, 238, 234), (214, 122, 136), (112, 124, 122)


def steelhead(L, phase=0.0, amp=0.07, flare=0.0, seed=4):
    """A steelhead facing right, L px long (snout to tail tip). phase drives the tail beat (0..1 is one
    beat); amp is the swing as a fraction of L. Returns (RGBA image, snout point, mouth point)."""
    L = max(24, int(L))
    Wd, Ht = int(L * 1.12) + 6, int(L * 0.56) + 6
    a = np.zeros((Ht, Wd, 4), np.uint8)
    snout_x, mid = Wd - 3, Ht * 0.5
    Lb = L * 0.84
    rng = np.random.default_rng(seed)

    def spine(u):
        return mid + amp * L * np.sin(2 * np.pi * phase - u * 3.2) * u ** 2 - amp * L * np.sin(2 * np.pi * phase) * 0.0

    def half(u):
        if u < 0.24:
            f = (u / 0.24) ** 0.5
        elif u < 0.56:
            f = 1.0
        else:
            f = 1 - (u - 0.56) / 0.44 * 0.70
        return 0.118 * L * f, 0.100 * L * f

    spots = [(rng.uniform(0.18, 0.98), rng.uniform(0.04, 0.36)) for _ in range(int(L * 0.5))]
    cols = int(Lb)
    tops, bots = [], []
    for i in range(cols + 1):
        u = i / Lb
        x = int(round(snout_x - i))
        yc = spine(u)
        tp, bt = half(u)
        y0, y1 = int(round(yc - tp)), int(round(yc + bt))
        tops.append((x, y0)); bots.append((x, y1))
        for y in range(y0, y1 + 1):
            v = (y - y0) / max(1, y1 - y0)
            if v < 0.36:
                c = BACK
                k = 0.85 + 0.25 * v / 0.36
                c = _c(c, k)
            elif v < 0.46:
                c = tuple(int(BACK[j] * (0.46 - v) / 0.1 + CHROME[j] * (v - 0.36) / 0.1) for j in range(3))
            elif v < 0.60:
                c = tuple(int(CHROME[j] * 0.45 + ROSE[j] * 0.55) for j in range(3)) if u > 0.2 else CHROME
            elif v < 0.84:
                c = CHROME
            else:
                c = BELLY
            if 0 <= y < Ht and 0 <= x < Wd:
                a[y, x] = c + (255,)
        if 0 <= x < Wd:
            for y, cc in ((y0, OUT), (y1, (60, 66, 70))):
                if 0 <= y < Ht:
                    a[y, x] = cc + (255,)
    for u, v in spots:                                              # black spots on the back
        i = int(u * Lb)
        if i > cols:
            continue
        x = int(round(snout_x - i))
        tp, bt = half(u)
        y = int(round(spine(u) - tp + v * (tp + bt)))
        if 0 <= y < Ht and 0 <= x < Wd and a[y, x, 3]:
            a[y, x, :3] = (30, 34, 34)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)

    def P(u, off):                                                  # point at body station u, offset (+ up)
        return (snout_x - u * Lb, spine(u) - off)

    # caudal fin: square-ish, slightly forked, it swings past the peduncle
    swing = amp * L * 1.4 * np.sin(2 * np.pi * phase - 3.6)
    base_u = 1.0
    bx, by = P(base_u, 0)
    tail = [P(0.96, 0.035 * L), (bx - 0.17 * L, by - 0.14 * L + swing), (bx - 0.13 * L, by + swing * 0.9),
            (bx - 0.17 * L, by + 0.13 * L + swing), P(0.96, -0.032 * L)]
    d.polygon(tail, fill=FIN + (255,), outline=OUT + (255,))
    for k in range(4):                                              # rays + spots on the tail
        q = (k + 1) / 5
        d.line([(bx, by), (bx - 0.15 * L, by + (q - 0.5) * 0.26 * L + swing)], fill=_c(FIN, 0.8) + (255,))
    for k in range(int(L * 0.08)):
        q = rng.uniform(0.2, 0.9)
        d.point((bx - q * 0.15 * L, by + rng.uniform(-0.1, 0.1) * L + swing * q), fill=(30, 34, 34, 255))
    # dorsal fin
    d.polygon([P(0.40, 0.112 * L), P(0.47, 0.215 * L + flare), P(0.56, 0.17 * L), P(0.57, 0.11 * L)],
              fill=FIN + (255,), outline=OUT + (255,))
    for k in range(3):
        q = rng.uniform(0.44, 0.55)
        x, y = P(q, 0.15 * L)
        d.point((x, y), fill=(30, 34, 34, 255))
    # adipose: small fleshy fin, a steelhead (trout) trait
    d.polygon([P(0.80, 0.07 * L), P(0.83, 0.115 * L), P(0.865, 0.064 * L)], fill=_c(FIN, 0.9) + (255,), outline=OUT + (255,))
    # anal and pelvic fins (ventral)
    d.polygon([P(0.68, -0.085 * L), P(0.74, -0.16 * L), P(0.78, -0.07 * L)], fill=_c(FIN, 1.1) + (255,), outline=OUT + (255,))
    d.polygon([P(0.50, -0.098 * L), P(0.56, -0.155 * L), P(0.58, -0.092 * L)], fill=_c(FIN, 1.1) + (255,), outline=OUT + (255,))
    # pectoral, fluttering just behind the gill plate
    fl = np.sin(2 * np.pi * phase * 2) * 0.02 * L
    d.polygon([P(0.21, -0.06 * L), P(0.33, -0.12 * L + fl), P(0.30, -0.06 * L)], fill=_c(FIN, 1.15) + (255,), outline=OUT + (255,))
    # head: gill plate line, rosy cheek, eye, mouth
    gx, gy = P(0.215, 0)
    d.arc([gx - 0.06 * L, gy - 0.1 * L, gx + 0.05 * L, gy + 0.09 * L], 300, 60, fill=(70, 76, 80, 255))
    cx, cy = P(0.15, -0.01 * L)
    d.ellipse([cx - 0.05 * L, cy - 0.03 * L, cx + 0.04 * L, cy + 0.04 * L], fill=ROSE + (255,))
    ex, ey = P(0.075, 0.035 * L)
    r = max(1.5, 0.022 * L)
    d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(236, 214, 150, 255), outline=OUT + (255,))
    d.point((ex, ey), fill=(10, 10, 12, 255))
    mx, my = P(0.0, -0.02 * L)
    d.line([(mx, my), P(0.10, -0.035 * L)], fill=(40, 44, 48, 255))
    return img, (snout_x, spine(0)), (mx, my)


# ------------------------------------------------------------------ landing net
def landing_net(img, hoop_c, rx, ry, handle_end, sag=1.0, t=0.0, alpha=255):
    """Rubber landing net: dark hoop (ellipse, centre hoop_c), clear rubber mesh bag hanging below it
    (sag scales the depth of the bag), handle from the hoop to handle_end."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    cx, cy = hoop_c
    depth = ry * 2.6 * sag
    bag = [(cx + np.cos(a) * rx * (1 - 0.35 * s), cy + np.sin(a) * ry + depth * s)
           for s in np.linspace(0, 1, 6) for a in np.linspace(0, np.pi, 9)]
    pts = [(cx - rx, cy)] + [(cx + np.cos(a) * rx * 0.62, cy + depth * (0.85 + 0.15 * np.sin(a)) + np.sin(t * 3 + a) * 1.5)
                             for a in np.linspace(np.pi, 0, 12)] + [(cx + rx, cy)]
    d.polygon(pts, fill=(170, 190, 180, 70))
    for k in range(7):                                              # mesh lines
        q = k / 6
        x0 = cx - rx + 2 * rx * q
        d.line([(x0, cy), (cx + (x0 - cx) * 0.62, cy + depth * (0.9 + 0.1 * np.sin(np.pi * q)))], fill=(210, 224, 216, 120))
    for k in range(1, 5):
        q = k / 5
        d.arc([cx - rx * (1 - 0.38 * q), cy - ry + depth * q - 2, cx + rx * (1 - 0.38 * q), cy + ry + depth * q + 2], 0, 180,
              fill=(210, 224, 216, 110))
    d.line([hoop_c[0] + rx * 0.9, hoop_c[1], handle_end[0], handle_end[1]], fill=(28, 26, 26, alpha), width=4)
    d.line([hoop_c[0] + rx * 0.9, hoop_c[1] - 1, handle_end[0], handle_end[1] - 1], fill=(90, 84, 80, alpha))
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(22, 22, 24, alpha), width=3)
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 190, 330, fill=(120, 116, 110, alpha))
    img.alpha_composite(lay)


# ------------------------------------------------------------------ the crew's truck (chase cam)
TRUCK = (58, 62, 70)


def truck_rear(w, t, heads, lean=0.0, side=0.0, speed=1.0):
    """The pickup from behind at width w (px). heads = [(rgba head sprite, x fraction)].
    side (-1..1) shows a sliver of the side panel when the road curves. Returns (img, ground y)."""
    w = int(w)
    h = int(w * 0.92)
    im = Image.new("RGBA", (w + int(abs(side) * w * 0.25) + 4, h + 6))
    d = ImageDraw.Draw(im)
    ox = int(max(0, side) * w * 0.25) + 2
    body_top, cab_top = int(h * 0.42), int(h * 0.06)
    # side panel sliver (perspective on the curve)
    if abs(side) > 0.05:
        sw = int(abs(side) * w * 0.25)
        x0 = ox - sw if side > 0 else ox + w
        x1 = ox if side > 0 else ox + w + sw
        d.polygon([(x0, body_top + 6), (x1, body_top), (x1, int(h * 0.86)), (x0, int(h * 0.82))], fill=_c(TRUCK, 0.7) + (255,))
    # cab + rear window with the crew inside
    cx0, cx1 = ox + int(w * 0.12), ox + int(w * 0.88)
    d.rounded_rectangle([cx0, cab_top, cx1, body_top + 4], 6, fill=_c(TRUCK, 0.9) + (255,), outline=OUT + (255,))
    wx0, wy0, wx1, wy1 = cx0 + 6, cab_top + 6, cx1 - 6, body_top - 6
    d.rectangle([wx0, wy0, wx1, wy1], fill=(70, 86, 100, 255))
    for spr, fx in heads:                                           # heads seen through the rear glass
        hx = int(wx0 + (wx1 - wx0) * fx - spr.width / 2)
        hy = wy1 - spr.height + 2
        im.alpha_composite(spr, (hx, hy))
    win = Image.new("RGBA", im.size)                                # glass: sky reflection streak
    wd = ImageDraw.Draw(win)
    wd.polygon([(wx0 + 6, wy0), (wx0 + 22, wy0), (wx0 + 6, wy1), (wx0 - 10, wy1)], fill=(255, 220, 180, 60))
    wd.rectangle([wx0, wy0, wx1, wy1], outline=(30, 34, 40, 255))
    im.alpha_composite(win)
    d.line([(cx0 + 4, cab_top + 2), (cx1 - 4, cab_top + 2)], fill=(214, 170, 130, 255))   # dawn light on the roof
    # bed walls, tailgate, gear poking up
    d.rectangle([ox + 6, body_top - 4, ox + w - 6, body_top + 2], fill=_c(TRUCK, 0.6) + (255,))
    d.line([(ox + w * 0.2, body_top - 4), (ox + w * 0.28, cab_top + 16)], fill=(40, 30, 26, 255), width=2)        # rod tube
    d.rectangle([ox + int(w * 0.62), body_top - 14, ox + int(w * 0.8), body_top - 3], fill=(206, 210, 204, 255), outline=OUT + (255,))  # cooler
    d.rectangle([ox + int(w * 0.62), body_top - 14, ox + int(w * 0.8), body_top - 11], fill=(60, 110, 150, 255))
    d.rounded_rectangle([ox, body_top, ox + w, int(h * 0.78)], 4, fill=TRUCK + (255,), outline=OUT + (255,))
    d.line([(ox + 3, body_top + 2), (ox + w - 3, body_top + 2)], fill=(150, 150, 156, 255))
    d.rectangle([ox + 3, body_top + 6, ox + int(w * 0.11), body_top + int(h * 0.14)], fill=(190, 40, 40, 255), outline=OUT + (255,))
    d.rectangle([ox + w - int(w * 0.11), body_top + 6, ox + w - 3, body_top + int(h * 0.14)], fill=(190, 40, 40, 255), outline=OUT + (255,))
    for xl in (ox + 4, ox + w - int(w * 0.1)):
        d.point((xl + 2, body_top + 8), fill=(255, 150, 120, 255))
    d.rectangle([ox + w / 2 - w * 0.08, int(h * 0.6), ox + w / 2 + w * 0.08, int(h * 0.69)], fill=(232, 234, 236, 255), outline=OUT + (255,))
    d.rectangle([ox + w / 2 - w * 0.08, int(h * 0.6), ox + w / 2 + w * 0.08, int(h * 0.62)], fill=(40, 70, 150, 255))
    d.rectangle([ox - 2, int(h * 0.78), ox + w + 2, int(h * 0.84)], fill=(36, 36, 40, 255), outline=OUT + (255,))   # bumper
    # wheels: tread scrolls with the speed
    for xw in (ox + 2, ox + w - int(w * 0.17)):
        ww, y0 = int(w * 0.15), int(h * 0.74)
        d.rounded_rectangle([xw, y0, xw + ww, h + 2], 3, fill=(22, 22, 24, 255))
        for k in range(5):
            yy = y0 + ((k * 6 + t * 160 * speed) % (h + 2 - y0))
            d.line([(xw + 1, yy), (xw + ww - 1, yy)], fill=(48, 48, 52, 255))
    return im, h + 2, ox


# ------------------------------------------------------------------ particles
class Rain:
    """Wind-slanted rain streaks over the frame, three depth layers."""

    def __init__(self, w, h, n=520, seed=5, slant=0.18):
        r = np.random.default_rng(seed)
        self.p = r.random((n, 3))
        self.w, self.h, self.slant = w, h, slant

    def draw(self, img, t, col=(200, 214, 224)):
        lay = Image.new("RGBA", img.size)
        d = ImageDraw.Draw(lay)
        for x0, y0, z in self.p:
            sp = 900 + 900 * z
            L = 8 + 18 * z
            y = (y0 * (self.h + 60) + t * sp) % (self.h + 60) - 30
            x = (x0 * (self.w + 80) + y * self.slant) % (self.w + 80) - 40
            d.line([(x, y), (x - L * self.slant, y - L)], fill=col + (int(60 + 90 * z),), width=1 if z < 0.75 else 2)
        img.alpha_composite(lay)


def rain_rings(X, Zw, z, t, cell=0.45, speed=0.35, life=0.55):
    """Brightness mask (0..1) of expanding raindrop rings on a water row (world coords)."""
    out = np.zeros_like(X)
    cz = np.floor(Zw / cell)
    for dz in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ix = np.floor(X / cell) + dx
            iz = cz + dz
            hsh = np.sin(ix * 127.1 + iz * 311.7) * 43758.5453
            hsh = hsh - np.floor(hsh)
            hz = np.sin(ix * 269.5 + iz * 183.3) * 12345.678
            hz = hz - np.floor(hz)
            age = (t / life + hsh * 7.0) % 1.0
            px = (ix + 0.2 + 0.6 * hsh) * cell
            pz = (iz + 0.2 + 0.6 * hz) * cell
            r = np.sqrt((X - px) ** 2 + ((Zw - pz) * 1.0) ** 2)
            wth = 0.012 + z * 0.004
            ring = np.abs(r - age * speed * life) < wth
            out = np.maximum(out, ring * (1 - age))
    return out


class Leaves:
    """Falling maple leaves: tumbling, drifting, screen space with a depth for size and speed."""

    COLS = [(214, 70, 40), (236, 130, 40), (246, 188, 60), (180, 50, 36), (226, 104, 50)]

    def __init__(self, w, h, n=60, seed=8):
        r = np.random.default_rng(seed)
        self.p = r.random((n, 5))
        self.w, self.h = w, h

    def draw(self, img, t, wind=40, near=1.0):
        d = ImageDraw.Draw(img)
        for x0, y0, z, ph, c in self.p:
            s = (1.5 + 4.5 * z) * near
            y = (y0 * (self.h + 40) + t * (40 + 70 * z)) % (self.h + 40) - 20
            x = (x0 * self.w + t * wind * (0.5 + z) + np.sin(t * 2.2 + ph * 9) * 14 * (0.4 + z)) % (self.w + 20) - 10
            flip = abs(np.sin(t * 5 + ph * 12))
            col = self.COLS[int(c * len(self.COLS)) % len(self.COLS)]
            lw, lh = s * (0.3 + 0.7 * flip), s * 0.8
            d.polygon([(x - lw, y), (x, y - lh), (x + lw, y), (x, y + lh * 0.8)], fill=col if flip > 0.4 else _c(col, 0.7))
            if s > 4:
                d.line([(x, y - lh * 0.6), (x, y + lh)], fill=_c(col, 0.55))


class Steam:
    """Coffee steam: soft wisps rising and curling from a point."""

    def __init__(self, n=26, seed=11):
        self.p = np.random.default_rng(seed).random((n, 3))

    def draw(self, img, src, t, scale=1.0, drift=14):
        lay = Image.new("RGBA", img.size)
        d = ImageDraw.Draw(lay)
        for a, b, c in self.p:
            age = (t * 0.55 + a) % 1.0
            x = src[0] + (np.sin(age * 6 + b * 9) * 6 + age * drift) * scale
            y = src[1] - age * 90 * scale
            r = (2 + age * 9) * scale
            d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=(244, 240, 232, int(115 * (1 - age) * min(1, age * 5))))
        img.alpha_composite(lay)


class Motes:
    """Dust motes in a light cone, or sediment particles underwater."""

    def __init__(self, w, h, n=60, seed=13):
        self.p = np.random.default_rng(seed).random((n, 4))
        self.w, self.h = w, h

    def draw(self, img, t, col=(255, 236, 190), alpha=150, flow=(4, -3), box=None):
        d = ImageDraw.Draw(img, "RGBA")
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        for a, b, c, e in self.p:
            x = x0 + ((a * (x1 - x0) + t * flow[0] * (0.5 + c) + np.sin(t * 1.3 + e * 9) * 3) % (x1 - x0))
            y = y0 + ((b * (y1 - y0) + t * flow[1] * (0.5 + c)) % (y1 - y0))
            tw = 0.5 + 0.5 * np.sin(t * 3 + e * 20)
            d.point((x, y), fill=col + (int(alpha * tw),))
            if c > 0.8:
                d.point((x + 1, y), fill=col + (int(alpha * tw * 0.6),))


# ------------------------------------------------------------------ recolours
def _hue(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    return mx, mn


def recolor(spr, mapping):
    """mapping: list of ((r,g,b) source, (r,g,b) target, tolerance). Shading is kept by scaling the
    target by each pixel's brightness relative to the source colour."""
    a = np.array(spr).astype(np.float32)
    rgb = a[..., :3]
    out = rgb.copy()
    for src, dst, tol in mapping:
        src, dst = np.array(src, np.float32), np.array(dst, np.float32)
        ch = rgb / np.maximum(1, rgb.sum(-1, keepdims=True))
        cs = src / src.sum()
        m = (np.abs(ch - cs).sum(-1) < tol) & (a[..., 3] > 0)
        k = rgb[m].sum(-1, keepdims=True) / src.sum()
        out[m] = np.clip(dst * k, 0, 255)
    a[..., :3] = out
    return Image.fromarray(a.astype(np.uint8))


def autumn(img, seed=0):
    """Green foliage to autumn: each crown turns red, orange or gold (trunks and shadows unchanged)."""
    a = np.array(img).astype(np.float32)
    rgb = a[..., :3]
    green = (rgb[..., 1] > rgb[..., 0] * 1.05) & (rgb[..., 1] > rgb[..., 2] * 1.05) & (a[..., 3] > 0)
    pal = [np.array(c, np.float32) for c in [(200, 60, 36), (232, 120, 38), (240, 180, 56), (176, 46, 34)]]
    rng = np.random.default_rng(seed)
    base = pal[int(rng.integers(0, 4))]
    lum = rgb[green].mean(-1, keepdims=True) / 110
    rgb[green] = np.clip(base * lum * 1.05, 0, 255)
    a[..., :3] = rgb
    return Image.fromarray(a.astype(np.uint8))


@lru_cache(None)
def bough(length, seed, col=(14, 22, 18), rim=(255, 210, 150)):
    """A near-camera spruce bough silhouette (RGBA), length px, branch running left to right."""
    rng = np.random.default_rng(seed)
    h = int(length * 0.5)
    im = Image.new("RGBA", (length, h))
    d = ImageDraw.Draw(im)
    pts = [(u * length, h * 0.3 + u * u * h * 0.25 + np.sin(u * 5 + seed) * 4) for u in np.linspace(0, 1, 30)]
    d.line(pts, fill=col + (255,), width=max(3, length // 60))
    for i, (x, y) in enumerate(pts[1:], 1):
        for k in range(6):
            a = np.radians(rng.uniform(40, 140)) * (1 if k % 2 else -1)
            L = rng.uniform(0.04, 0.1) * length * (1 - i / 40)
            ex, ey = x + np.cos(a) * L * 0.6 + L * 0.4, y + abs(np.sin(a)) * L * (0.9 if k % 2 else -0.5)
            d.line([(x, y), (ex, ey)], fill=col + (255,), width=2)
            if k % 2 == 0 and rng.random() < 0.4:
                d.point((ex, ey), fill=rim + (255,))
    return im
