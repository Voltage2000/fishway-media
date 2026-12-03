"""vista - painterly landscape toolkit for FISHWAY environment pieces (native 540x960 canvas).

Everything is drawn on the pixel grid (no resampling of finished art): dithered gradients,
ridge lines with atmospheric perspective, hand-shaded conifers and broadleaf trees, reflective
water, drifting mist, wind-bent grass, particles (leaves, snow, motes, stars), birds, clouds,
light shafts. Static layers are built once; animated layers are drawn per frame.
"""
import numpy as np
from PIL import Image, ImageDraw

BAYER8 = (np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                    [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                    [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                    [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) + 0.5) / 64.0


def bayer(h, w):
    return np.tile(BAYER8, (h // 8 + 1, w // 8 + 1))[:h, :w]


def quant(a, step=6.0):
    """Ordered-dither quantisation: smooth float art -> banded pixel-art tones."""
    h, w = a.shape[:2]
    thr = bayer(h, w)[..., None] if a.ndim == 3 else bayer(h, w)
    return (np.floor(a / step + thr) * step).clip(0, 255)


def lerp(a, b, k):
    return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))


def grad(w, h, stops):
    ys = np.linspace(0, 1, h)[:, None]
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], np.float32)
    return np.stack([np.interp(ys, pos, cols[:, c]).repeat(w, 1) for c in range(3)], -1)


def glow(a, cx, cy, r, col, k=1.0, power=2.0):
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    g = (np.clip(1 - d, 0, 1) ** power * k)[..., None]
    a[...] = a * (1 - g) + np.array(col, np.float32) * g
    return a


def noise1d(n, seed, octaves=((90, 1.0), (34, 0.5), (12, 0.22), (4, 0.08))):
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for period, amp in octaves:
        k = n // period + 3
        pts = rng.uniform(-1, 1, k)
        xs = np.arange(n) / period
        i = xs.astype(int)
        f = xs - i
        f = f * f * (3 - 2 * f)
        out += (pts[i] * (1 - f) + pts[i + 1] * f) * amp
    return out


def noise2d(w, h, seed, cell=24, octaves=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, cell // (2 ** o))
        small = Image.fromarray((rng.uniform(0, 255, (h // c + 3, w // c + 3))).astype(np.uint8))
        big = np.asarray(small.resize(((w // c + 3) * c, (h // c + 3) * c), Image.BICUBIC), np.float32)[:h, :w] / 255
        out += big * amp
        tot += amp
        amp *= 0.5
    return out / tot


def to_img(a):
    return Image.fromarray(np.asarray(a).clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ terrain
def ridge(img_a, base, amp, seed, top, bottom, sky=None, haze=0.0, rim=None, rim_k=0.5, octaves=None,
          y_fade=60):
    """Fill everything below a noisy ridge line. top/bottom: colours at the ridge and y_fade px below.
    haze blends toward `sky` (atmospheric perspective). rim: lit edge colour along the crest."""
    h, w = img_a.shape[:2]
    line = base + noise1d(w, seed, octaves or ((140, 1.0), (50, 0.45), (16, 0.16), (5, 0.06))) * amp
    yy = np.arange(h)[:, None]
    below = yy >= line[None, :]
    k = np.clip((yy - line[None, :]) / y_fade, 0, 1)[..., None]
    col = np.array(top, np.float32) * (1 - k) + np.array(bottom, np.float32) * k
    if sky is not None and haze:
        col = col * (1 - haze) + np.array(sky, np.float32) * haze
    img_a[below] = col[below]
    if rim is not None:
        edge = below & ~np.roll(below, 1, axis=0)
        r = np.array(rim, np.float32)
        img_a[edge] = img_a[edge] * (1 - rim_k) + r * rim_k
    return line


# ------------------------------------------------------------------ trees
def conifer(h, dark, mid, light, seed=0, lit_right=True, snow=None, rim=None):
    """Spruce: drooping tiers of uneven length with ragged tips, needle texture, a lit side and a
    shade side, optional snow on the top of each tier, optional rim light on the lit edge."""
    rng = np.random.default_rng(seed)
    w = int(h * 0.48) + 6
    a = np.zeros((h + 5, w, 4), np.uint8)
    cx = w // 2 + int(rng.integers(-1, 2))
    tiers = max(4, int(h / (6 + h * 0.035)))
    tl = rng.uniform(0.72, 1.12, tiers + 2)
    snowy_t = rng.uniform(0, 1, tiers + 2)
    lean = rng.uniform(-0.04, 0.04)
    jit = max(1.0, h / 80)
    for y in range(h):
        u = y / h
        tf = y * tiers / h
        ti = int(tf)
        tier_u = tf % 1.0
        half = (0.08 + 0.92 * u) * (w / 2 - 3) * (0.40 + 0.60 * tier_u ** 0.65) * tl[ti]
        half += rng.uniform(-jit, jit) * (0.3 + tier_u)
        c0 = cx + lean * y
        for x in range(int(c0 - half), int(c0 + half) + 1):
            if not 0 <= x < w:
                continue
            side = (x - c0) / max(1.0, half)
            s = side if lit_right else -side
            v = s * 0.55 + (0.45 - tier_u) * 0.6 + rng.uniform(-0.3, 0.3)
            c = light if v > 0.40 else mid if v > -0.22 else dark
            if snow is not None and tier_u < 0.22 + 0.25 * snowy_t[ti] and rng.random() < 0.55 + 0.4 * snowy_t[ti] and v > -0.5:
                c = snow if v > -0.15 else lerp(snow, (120, 140, 170), 0.45)
            a[y, x] = tuple(int(q) for q in c) + (255,)
        if rim is not None and half > 1:
            xr = int(c0 + half) if lit_right else int(c0 - half)
            if 0 <= xr < w and a[y, xr, 3] and (tier_u > 0.35 or rng.random() < 0.4):
                a[y, xr, :3] = rim
    tw = max(1, h // 60)
    for y in range(h, h + 5):
        a[y, cx - tw:cx + tw + 1] = (48, 34, 28, 255)
    return Image.fromarray(a)


def populate(layer, mask, n, make, size_fn, seed, haze_fn=None):
    """Scatter trees (or rocks, bushes) over a ground mask, sized by depth (size_fn(y)), back to front."""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return layer
    idx = rng.integers(0, len(ys), n)
    pts = sorted(zip(ys[idx], xs[idx]))
    for y, x in pts:
        t = make(size_fn(y) * rng.uniform(0.75, 1.25), int(rng.integers(1 << 30)))
        if haze_fn is not None:
            col, k = haze_fn(y)
            t = tint_img(t, col, k)
        layer.alpha_composite(t, (int(x - t.width / 2), int(y - t.height + 3)))
    return layer


def broadleaf(r, pal, seed=0, light=(-0.6, -0.8), trunk=(70, 50, 40), clumps=16, gaps=True, squash=0.85):
    """Rounded canopy built from overlapping leaf clumps, shaded per clump toward the light, with
    a ragged leafy edge, sky gaps and a trunk. pal: 4 tones dark -> light."""
    rng = np.random.default_rng(seed)
    W, H = int(r * 2.4), int(r * 2.6)
    a = np.zeros((H, W, 4), np.uint8)
    cx, cy = W / 2, r * 1.05
    yy, xx = np.mgrid[0:H, 0:W]
    shade = np.full((H, W), -9.0)
    lx, ly = light
    cl = []
    for i in range(clumps):
        ang = rng.uniform(0, 2 * np.pi)
        dist = rng.uniform(0, 0.62) * r
        cl.append((cy + np.sin(ang) * dist * squash, cx + np.cos(ang) * dist, rng.uniform(0.30, 0.52) * r))
    cl.sort()                                                          # upper / back clumps first
    for ccy, ccx, cr in cl:
        dx, dy = (xx - ccx) / cr, (yy - ccy) / (cr * 0.92)
        d2 = dx * dx + dy * dy
        inside = d2 < 1 + rng.uniform(-0.05, 0.05)
        s = (dx * lx + dy * ly) * 0.9 + (1 - d2) * 0.25 + (ccy - cy) / r * -0.25
        shade = np.where(inside, s, shade)                            # each puff keeps its own light
    leafy = shade > -9
    noise = rng.uniform(-0.16, 0.16, (H, W))
    edge = leafy & ~(np.roll(leafy, 1, 0) & np.roll(leafy, -1, 0) & np.roll(leafy, 1, 1) & np.roll(leafy, -1, 1))
    leafy &= ~(edge & (rng.random((H, W)) < 0.45))                     # ragged rim
    if gaps:
        holes = leafy & (rng.random((H, W)) < 0.012)
        for y, x in zip(*np.nonzero(holes)):
            leafy[y:y + 2, x:x + 2] = False
    v = shade + noise
    tone = np.digitize(v, [-0.25, 0.15, 0.55])
    cols = np.array(pal, np.uint8)
    # trunk + limbs (behind the leaves, visible through gaps and below)
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    tw = max(2, int(r * 0.16))
    if trunk is None:
        a = np.array(img)
        a[leafy, :3] = np.array(pal, np.uint8)[tone[leafy]]
        a[leafy, 3] = 255
        return Image.fromarray(a)
    d.polygon([(cx - tw, H - 1), (cx + tw, H - 1), (cx + tw * 0.5, cy), (cx - tw * 0.5, cy)], fill=trunk + (255,))
    for k in range(4):
        ang = -np.pi / 2 + rng.uniform(-1.1, 1.1)
        L = rng.uniform(0.4, 0.75) * r
        d.line([(cx, cy + r * 0.3), (cx + np.cos(ang) * L, cy + r * 0.3 + np.sin(ang) * L)],
               fill=trunk + (255,), width=max(1, tw // 2))
    d.line([(cx + tw * 0.5, H - 1), (cx + tw * 0.3, cy)], fill=tuple(min(255, c + 30) for c in trunk) + (255,))
    a = np.array(img)
    a[leafy, :3] = cols[tone[leafy]]
    a[leafy, 3] = 255
    return Image.fromarray(a)


def tint_img(img, col, k):
    a = np.array(img).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - k) + np.array(col, np.float32) * k
    return to_img(a)


def forest(w, h, baseline, n, make, seed, size=(40, 60), haze_col=None, haze=0.0, ydepth=10, xr=None):
    """A band of trees along a baseline (array of y per x, or a number), back to front."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (w, h))
    items = []
    x0, x1 = xr or (-20, w + 20)
    for i in range(n):
        x = rng.uniform(x0, x1)
        dy = rng.uniform(0, ydepth)
        s = rng.uniform(*size)
        items.append((dy, x, s, int(rng.integers(1 << 30))))
    for dy, x, s, sd in sorted(items):
        t = make(s, sd)
        if haze_col is not None and haze:
            t = tint_img(t, haze_col, haze * (1 - dy / max(1, ydepth) * 0.5))
        by = baseline[int(np.clip(x, 0, w - 1))] if hasattr(baseline, "__len__") else baseline
        layer.alpha_composite(t, (int(x - t.width / 2), int(by + dy - t.height)))
    return layer


# ------------------------------------------------------------------ water
def reflect(frame_a, y0, y1, t, src_top=None, amp=(0.5, 4.0), freq=0.55, speed=2.2, dark=0.78,
            tint=None, tint_k=0.0, stretch=1.0, flow=0.0):
    """Mirror everything above y0 into rows y0..y1, with ripple wobble that grows toward the
    viewer, ripple bands of light/dark that travel, and a water tint."""
    h, w = frame_a.shape[:2]
    out = frame_a
    n = y1 - y0
    for i in range(n):
        y = y0 + i
        u = i / max(1, n - 1)
        sy = int(y0 - 1 - i / stretch)
        if src_top is not None:
            sy = max(src_top, sy)
        sy = max(0, sy)
        a = amp[0] + (amp[1] - amp[0]) * u ** 1.3
        off = int(round(a * np.sin(y * freq * (1.4 - u * 0.8) + t * speed) + a * 0.5 * np.sin(y * 0.21 + t * 1.3)))
        row = np.roll(frame_a[sy].copy(), off + int(flow * t * (0.3 + u)), axis=0)
        band = 1.0 + 0.10 * np.sin(y * 0.9 + t * 3.0) * (0.3 + u)
        out[y] = row * dark * band
    if tint is not None:
        out[y0:y1] = out[y0:y1] * (1 - tint_k) + np.array(tint, np.float32) * tint_k
    return out


def glints(img, rects, t, col=(255, 240, 210), density=0.004, seed=3, life=0.5):
    """Twinkling sun glints on water: short horizontal dashes inside rects [(x0,y0,x1,y1,weight)]."""
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for x0, y0, x1, y1, wgt in rects:
        n = int((x1 - x0) * (y1 - y0) * density * wgt)
        xs = rng.uniform(x0, x1, n)
        ys = rng.uniform(y0, y1, n)
        ph = rng.uniform(0, 1, n)
        ln = rng.integers(1, 5, n)
        for x, y, p, L in zip(xs, ys, ph, ln):
            k = np.sin(np.pi * ((t / life + p) % 1.0))
            if k > 0.55:
                d.line([(x, y), (x + L * (0.5 + (y - y0) / max(1, y1 - y0)), y)], fill=col + (int(255 * k),))


# ------------------------------------------------------------------ atmosphere
class Mist:
    def __init__(self, w, h, seed, col, alpha, band, cell=40, speed=6.0):
        self.tex = aniso_noise(w * 2, h, seed, cx=cell * 2, cy=max(4, cell // 4), octaves=3)
        self.w, self.h, self.col, self.alpha, self.band, self.speed = w, h, col, alpha, band, speed
        yy = np.arange(h)
        y0, y1 = band
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2
        self.vmask = np.clip(1 - np.abs(yy - mid) / half, 0, 1) ** 1.2

    def layer(self, t):
        off = int(t * self.speed) % self.w
        n = self.tex[:, off:off + self.w]
        al = np.clip((n - 0.42) * 2.6, 0, 1) * self.vmask[:, None] * self.alpha
        al = np.floor(al * 255 / 24 + bayer(self.h, self.w)) * 24
        a = np.zeros((self.h, self.w, 4), np.uint8)
        a[..., :3] = self.col
        a[..., 3] = al.clip(0, 255)
        return Image.fromarray(a)


def rays(img, src, angles, length, width, col, alpha, t, pulse=0.25):
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    sx, sy = src
    for i, ang in enumerate(angles):
        a = np.radians(ang)
        wv = width * (1 + 0.3 * np.sin(i * 2.1))
        k = alpha * (1 - pulse + pulse * np.sin(t * 0.9 + i * 1.7))
        p1 = (sx + np.cos(a - wv) * length, sy + np.sin(a - wv) * length)
        p2 = (sx + np.cos(a + wv) * length, sy + np.sin(a + wv) * length)
        d.polygon([(sx, sy), p1, p2], fill=col + (int(k),))
    a = np.array(ov)
    al = a[..., 3].astype(np.float32)
    a[..., 3] = (np.floor(al / 10 + bayer(*al.shape)) * 10).clip(0, 255)
    img.alpha_composite(Image.fromarray(a))


def cloud(w, h, seed, lit, mid, shade, rim=None, puffs=12, flat=0.55):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool)
    sh = np.full((h, w), -9.0)
    for i in range(puffs):
        cx = rng.uniform(0.15, 0.85) * w
        r = rng.uniform(0.12, 0.26) * w
        cy = h * (0.75 - rng.uniform(0, 0.4)) - r * 0.2
        dx, dy = (xx - cx) / r, (yy - cy) / (r * flat)
        d2 = dx * dx + dy * dy
        ins = (d2 < 1) & (yy < h * 0.86)
        s = -dy * 0.7 + (1 - d2) * 0.3
        sh = np.where(ins, np.maximum(sh, s), sh)
        m |= ins
    v = sh + rng.uniform(-0.12, 0.12, (h, w))
    a = np.zeros((h, w, 4), np.uint8)
    cols = np.array([shade, mid, lit], np.uint8)
    tone = np.digitize(v, [0.05, 0.45])
    a[m, :3] = cols[tone[m]]
    a[m, 3] = 255
    if rim is not None:
        top = m & ~np.roll(m, 1, 0)
        a[top, :3] = rim
    return Image.fromarray(a)


# ------------------------------------------------------------------ life
class Grass:
    """Wind-bent blades rooted along the bottom edge of a region."""

    def __init__(self, seed, roots, hmin, hmax, cols, n, lean=0.0, wind=1.0):
        rng = np.random.default_rng(seed)
        self.blades = []
        for i in range(n):
            x, y = roots(rng)
            h = rng.uniform(hmin, hmax)
            self.blades.append((x, y, h, cols[int(rng.integers(len(cols)))], rng.uniform(0, 6.28),
                                lean + rng.uniform(-0.25, 0.25), rng.uniform(0.7, 1.3)))
        self.blades.sort(key=lambda b: b[1])
        self.wind = wind

    def draw(self, img, t, seed_heads=None):
        d = ImageDraw.Draw(img)
        for x, y, h, c, ph, lean, stiff in self.blades:
            bend = (np.sin(t * 1.6 * stiff + ph + x * 0.02) * 0.35 + 0.25) * self.wind / stiff + lean
            pts = []
            for k in range(6):
                u = k / 5
                pts.append((x + bend * h * 0.45 * u * u, y - h * u))
            d.line(pts, fill=c, width=1)
            if h > 24 and seed_heads and int(ph * 10) % 3 == 0:
                d.line([pts[-2], pts[-1]], fill=seed_heads, width=2)


class Particles:
    def __init__(self, seed, n, box, vel, sway, size, cols, life=None, kinds=("dot",)):
        rng = np.random.default_rng(seed)
        self.p = [dict(x=rng.uniform(box[0], box[2]), y=rng.uniform(box[1], box[3]), ph=rng.uniform(0, 6.28),
                       s=size[int(rng.integers(len(size)))], c=cols[int(rng.integers(len(cols)))],
                       v=rng.uniform(0.7, 1.3), k=kinds[int(rng.integers(len(kinds)))]) for _ in range(n)]
        self.box, self.vel, self.sway = box, vel, sway

    def draw(self, img, t):
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = self.box
        for q in self.p:
            x = x0 + (q["x"] - x0 + self.vel[0] * q["v"] * t + self.sway * np.sin(t * 1.3 + q["ph"])) % (x1 - x0)
            y = y0 + (q["y"] - y0 + self.vel[1] * q["v"] * t) % (y1 - y0)
            s, c = q["s"], q["c"]
            if q["k"] == "leaf":                                         # tumbling leaf: 3 shapes
                f = int((t * 6 * q["v"] + q["ph"]) % 3)
                shape = [[(0, 0), (s, 0), (s, 1), (0, 1)], [(0, 0), (1, 0), (1, s), (0, s)],
                         [(0, 0), (s - 1, 1), (s, 2), (1, 1)]][f]
                d.polygon([(x + a, y + b) for a, b in shape], fill=c)
                d.point((x, y), fill=tuple(int(v * 0.7) for v in c[:3]))
            elif s <= 1:
                d.point((x, y), fill=c)
            else:
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=c)


def birds(img, t, flock, col):
    """flock: list of (x0, y0, vx, vy, size, phase)."""
    d = ImageDraw.Draw(img)
    for x0, y0, vx, vy, s, ph in flock:
        x, y = x0 + vx * t, y0 + vy * t + np.sin(t * 2 + ph) * 1.5
        up = np.sin(t * 11 + ph) > 0
        if up:
            d.line([(x - s, y - s * 0.6), (x, y), (x + s, y - s * 0.6)], fill=col)
        else:
            d.line([(x - s, y + s * 0.3), (x, y), (x + s, y + s * 0.3)], fill=col)


# ------------------------------------------------------------------ characters in the light
def light_figure(spr, key, key_k, rim_col=None, rim_side=1, rim_k=0.6, dark=1.0):
    """Grade a sprite into a scene: multiply, tint toward the key light, and a 1-px rim on the
    side facing the light (rim_side=+1 right, -1 left, 0 top)."""
    a = np.array(spr).astype(np.float32)
    a[..., :3] = a[..., :3] * dark
    a[..., :3] = a[..., :3] * (1 - key_k) + np.array(key, np.float32) * key_k * (a[..., :3] / 255 + 0.35)
    if rim_col is not None:
        al = a[..., 3] > 0
        if rim_side == 0:
            edge = al & ~np.roll(al, 1, 0)
            edge2 = al & ~np.roll(al, 2, 0)
        else:
            edge = al & ~np.roll(al, -rim_side, 1)
            edge2 = al & ~np.roll(al, -2 * rim_side, 1)
        r = np.array(rim_col, np.float32)
        a[edge2, :3] = a[edge2, :3] * (1 - rim_k * 0.45) + r * rim_k * 0.45
        a[edge, :3] = a[edge, :3] * (1 - rim_k) + r * rim_k
    return to_img(a)


def breathe(spr, t, period=3.2, amp=1):
    """Breathing: the torso rows lift one pixel on the in-breath (feet stay planted)."""
    if np.sin(2 * np.pi * t / period) < 0.3:
        return spr
    a = np.array(spr)
    h = a.shape[0]
    cut = int(h * 0.62)
    out = a.copy()
    out[: cut - amp] = a[amp:cut]
    return Image.fromarray(out)


def flutter(spr, t, rows, side=1, period=0.9):
    """Hoodie / jacket hem stirring in the wind: shift a few rows by one pixel."""
    if np.sin(2 * np.pi * t / period) < 0.2:
        return spr
    a = np.array(spr)
    y0, y1 = rows
    a[y0:y1] = np.roll(a[y0:y1], side, axis=1)
    return Image.fromarray(a)


def rod_and_line(img, butt, tip, flt, col=(30, 26, 26), line=(220, 220, 214, 200), sag=10, float_col=(236, 70, 40),
                 float_scale=1, under=False):
    d = ImageDraw.Draw(img)
    bx, by = butt
    tx, ty = tip
    n = 14
    for k in range(n):                                               # tapered blank
        u0, u1 = k / n, (k + 1) / n
        p0 = (bx + (tx - bx) * u0, by + (ty - by) * u0)
        p1 = (bx + (tx - bx) * u1, by + (ty - by) * u1)
        d.line([p0, p1], fill=col, width=2 if u0 < 0.45 else 1)
    if flt is not None:
        fx, fy = flt
        pts = []
        for k in range(17):
            u = k / 16
            pts.append((tx + (fx - tx) * u, ty + (fy - ty) * u + sag * 4 * u * (1 - u)))
        d.line(pts, fill=line)
        s = float_scale
        if not under:
            d.rectangle([fx - s, fy - 3 * s, fx, fy - s], fill=float_col)
            d.rectangle([fx - s, fy - s + 1, fx, fy], fill=(250, 246, 236))
        return pts
    return None


def aniso_noise(w, h, seed, cx=80, cy=10, octaves=3):
    """Value noise stretched horizontally (for stratus cloud banks, water streaks, mist)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        fx, fy = max(2, cx >> o), max(2, cy >> o)
        gw, gh = w // fx + 3, h // fy + 3
        small = Image.fromarray(rng.uniform(0, 255, (gh, gw)).astype(np.uint8))
        big = np.asarray(small.resize((gw * fx, gh * fy), Image.BICUBIC), np.float32)[:h, :w] / 255
        out += big * amp
        tot += amp
        amp *= 0.5
    return out / tot


def stratus(w, h, seed, lit, mid, shade, cover=0.55, cx=90, cy=9, fade_top=True):
    """Bands of streaky cloud, lit along the underside (sun below the cloud deck)."""
    n = aniso_noise(w, h, seed, cx, cy)
    yy = np.arange(h)[:, None] / h
    env = np.sin(np.pi * yy) ** 0.8
    v = n * env
    m = v > (1 - cover) * 0.75
    below = np.roll(v, -2, axis=0)
    under = m & (below < v)                                           # bottom edges catch the light
    a = np.zeros((h, w, 4), np.float32)
    k = np.clip((v - 0.3) * 2.2, 0, 1)
    col = np.array(shade, np.float32) * (1 - k[..., None]) + np.array(mid, np.float32) * k[..., None]
    a[..., :3] = col
    a[under, :3] = lit
    al = np.clip((v - (1 - cover) * 0.75) * 9, 0, 1)
    a[..., 3] = np.floor(al * 255 / 64 + bayer(h, w)) * 64
    return to_img(quant(a, 4))


def mask_noise_edge(mask, seed, amt=3):
    """Roughen a boolean mask's boundary by a few pixels."""
    h, w = mask.shape
    n = noise2d(w, h, seed, cell=6, octaves=2)
    out = mask.copy()
    for k in range(1, amt + 1):
        out |= np.roll(mask, k, 1) & (n > 0.5 + k * 0.08)
        out &= ~(np.roll(~mask, -k, 1) & (n < 0.5 - k * 0.08))
    return out


def birch(h, crown_pal, seed=0):
    """Paper birch: white trunk with black lenticels, a thin golden crown."""
    rng = np.random.default_rng(seed)
    r = max(4, int(h * 0.28))
    crown = broadleaf(r, crown_pal, seed=seed, light=(-0.7, -0.6), trunk=None, clumps=9)
    W_, H_ = crown.width, int(h + r * 0.6)
    img = Image.new("RGBA", (W_, H_))
    d = ImageDraw.Draw(img)
    cx = W_ // 2
    tw = max(1, h // 40)
    d.rectangle([cx - tw, int(r * 0.8), cx + tw, H_ - 1], fill=(236, 232, 222, 255))
    for y in range(int(r * 0.8), H_, 3):
        if rng.random() < 0.5:
            d.line([(cx - tw, y), (cx - tw + int(rng.integers(0, tw + 1)), y)], fill=(30, 26, 26, 255))
    img.alpha_composite(crown, (0, 0))
    return img


def twig_bush(h, col=(70, 56, 50), seed=0, snow=None):
    """Bare winter shrub: forked twigs, optional snow along the upper twigs."""
    rng = np.random.default_rng(seed)
    w = int(h * 1.2) + 4
    img = Image.new("RGBA", (w, h + 2))
    d = ImageDraw.Draw(img)

    def branch(x, y, ang, L, depth):
        x2, y2 = x + np.cos(ang) * L, y + np.sin(ang) * L
        d.line([(x, y), (x2, y2)], fill=col + (255,))
        if snow is not None and depth < 2 and rng.random() < 0.6:
            d.point((x2, y2 - 1), fill=snow + (255,))
        if depth > 0:
            for k in range(2):
                branch(x2, y2, ang + rng.uniform(-0.6, 0.6), L * rng.uniform(0.55, 0.75), depth - 1)

    for k in range(5):
        branch(w / 2 + rng.uniform(-2, 2), h + 1, -np.pi / 2 + rng.uniform(-0.8, 0.8), h * rng.uniform(0.35, 0.5), 3)
    return img
