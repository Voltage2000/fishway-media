"""FISHWAY - WHAT FISHING FEELS LIKE   (13.0 s emotional landscape montage, 540x960 native -> 1080x1920)

Six environments, each built from separate sky / far / mid / water / near / foreground layers
(tools/vista.py) with its own animation. Cal is seen from behind (tools/backview.py, derived from
Master Sprite Sheet V2) at the same screen position in every scene, so the cuts match.

 S1 0.0-2.0  sunrise, mist on the river          S4 6.0-8.0   winter river, snowfall, breath
 S2 2.0-4.0  summer, wading, the perfect drift   S5 8.0-10.0  sunset lake, Cal & Brody on a log
 S3 4.0-6.0  autumn maples, steelhead water      S6 10.0-13.0 Milky Way over a still lake (loops to S1)

python3 reels/feels/feels.py [--stills] [--frames t1,t2,...]
"""
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import vista as V
from backview import cal_back, brody_back

W, H = 540, 960
FPS = 30
OUT = os.path.join(ROOT, "library", "reels", "feels")
os.makedirs(OUT, exist_ok=True)
CAL_X, CAL_FEET = 182, 902                      # shared screen position (match cuts)
CAL = cal_back()
CAL_SEAT = cal_back(True)
BRODY_SEAT = brody_back(True)


def para(t, dur, px):
    """Restrained parallax: integer pixel drift of a layer over the shot."""
    return int(round(px * (t / dur - 0.5)))


def put(img, layer, dx=0, dy=0):
    img.alpha_composite(layer, (dx, dy))


def cal_at(img, t, key, key_k, rim, rim_side, dark, x=CAL_X, feet=CAL_FEET, spr=None, clip_y=None, flutter=True):
    s = spr or CAL
    s = V.breathe(s, t + 0.7)
    if flutter:
        s = V.flutter(s, t, (86, 96), side=1, period=1.1)
    s = V.light_figure(s, key, key_k, rim, rim_side, 0.65, dark)
    if clip_y is not None:
        a = np.array(s)
        cut = clip_y - (feet - s.height)
        if 0 < cut < s.height:
            a[cut:, 3] = 0
        s = Image.fromarray(a)
    img.alpha_composite(s, (x - s.width // 2, feet - s.height))
    return x - s.width // 2, feet - s.height     # top-left of the sprite


# hands: in the back view the right hand hangs at sprite (60,104); the rod butt sits at his right hip
def rod_butt(ox, oy):
    return ox + 58, oy + 98


# ================================================================== shared river shape
def river_mask(y0, cx_fn, hw_fn, seed, h=H, w=W):
    yy, xx = np.mgrid[0:h, 0:w]
    ys = np.arange(h)
    cx = np.array([cx_fn(y) for y in ys])[:, None]
    hw = np.array([hw_fn(y) for y in ys])[:, None]
    wob = (V.noise1d(h, seed, ((40, 1.0), (12, 0.5), (4, 0.25))) * (2 + (ys - y0).clip(0) * 0.03))[:, None]
    wob2 = (V.noise1d(h, seed + 1, ((40, 1.0), (12, 0.5), (4, 0.25))) * (2 + (ys - y0).clip(0) * 0.03))[:, None]
    m = (yy >= y0) & (xx - cx > -hw + wob) & (xx - cx < hw + wob2)
    return V.mask_noise_edge(m, seed, 2)


def land_fill(mask, top_col, bot_col, y0, y1, seed, tex=0.25, step=4):
    a = np.zeros((H, W, 4), np.float32)
    k = np.clip((np.arange(H)[:, None] - y0) / max(1, y1 - y0), 0, 1)
    col = np.array(top_col, np.float32) * (1 - k[..., None]) + np.array(bot_col, np.float32) * k[..., None]
    n = V.noise2d(W, H, seed, cell=5, octaves=2)
    col = col * (1 - tex / 2 + n[..., None] * tex)
    a[..., :3] = col
    a[..., 3] = mask * 255
    return V.to_img(V.quant(a, step))


def rim_mask_top(mask, col, img, k=1.0, depth=1):
    a = np.array(img).astype(np.float32)
    e = mask & ~np.roll(mask, depth, 0)
    a[e, :3] = a[e, :3] * (1 - k) + np.array(col, np.float32) * k
    return V.to_img(a)


# ================================================================== S1 THE EARLY MORNING
class Sunrise:
    dur = 2.0
    WL = 440                                          # far waterline / mirror axis
    SUN = (340, 404)

    def __init__(self):
        sky = V.grad(W, H, [(0.0, (34, 36, 88)), (0.14, (70, 58, 124)), (0.27, (160, 96, 138)),
                            (0.37, (236, 146, 120)), (0.43, (255, 196, 136)), (0.47, (255, 226, 170)), (1, (255, 226, 170))])
        V.glow(sky, *self.SUN, 380, (255, 180, 120), 0.50, 1.5)
        V.glow(sky, *self.SUN, 120, (255, 228, 176), 0.85, 1.6)
        V.glow(sky, *self.SUN, 34, (255, 250, 228), 1.0, 1.2)
        self.sky = sky
        self.cloud_hi = V.stratus(W + 40, 160, 41, lit=(255, 190, 150), mid=(170, 104, 150), shade=(110, 80, 136), cover=0.45, cx=110, cy=10)
        self.cloud_lo = V.stratus(W + 40, 90, 42, lit=(255, 222, 170), mid=(232, 150, 132), shade=(190, 112, 132), cover=0.40, cx=80, cy=7)
        # far: two hazy ridges + the backlit spruce line the sun breaks through
        far = Image.new("RGBA", (W + 20, H))
        for base, amp, sd, top, bot, hz in [(388, 22, 11, (176, 120, 150), (160, 110, 146), 0.55),
                                            (410, 14, 12, (136, 90, 126), (120, 80, 118), 0.35)]:
            a = np.zeros((H, W + 20, 4), np.float32)
            line = V.ridge(a[..., :3], base, amp, sd, top, bot, sky=(240, 168, 140), haze=hz, rim=(255, 210, 160), rim_k=0.45)
            a[..., 3] = (np.arange(H)[:, None] >= line[None, :]) * 255
            a[self.WL + 2:, :, 3] = 0
            far.alpha_composite(V.to_img(V.quant(a, 5)))

        def mk(s, sd):
            return V.conifer(int(s), (60, 38, 66), (78, 48, 76), (104, 66, 88), seed=sd, lit_right=False, rim=(255, 204, 150))
        tl = V.forest(W + 20, H, self.WL + 2, 170, mk, 21, size=(12, 40), ydepth=4)
        al = np.array(tl)
        gap = np.exp(-((np.arange(W + 20) - self.SUN[0] - 10) / 26.0) ** 2)
        holes = np.random.default_rng(3).random(al.shape[:2]) < gap[None, :] * 0.6
        al[holes, 3] = 0
        far.alpha_composite(Image.fromarray(al))
        self.far = far
        # the river: winding out of the trees toward the viewer
        rcx = lambda y: 330 - (y - 440) * 0.42 + 40 * np.sin((y - 440) / 70)
        rhw = lambda y: 8 + (max(0, y - 440) / 380) ** 1.25 * 300
        self.river = river_mask(self.WL, rcx, rhw, 51)
        land = ~self.river & (np.arange(H)[:, None] >= self.WL)
        yy, xx = np.mgrid[0:H, 0:W]
        ys = np.arange(H)
        cxa = np.array([rcx(y) for y in ys])[:, None]
        hwa = np.array([rhw(y) for y in ys])[:, None]
        strip = np.abs(np.abs(xx - cxa) - hwa) < (4 + (yy - 440).clip(0) * 0.16)
        self.land = land_fill(land, (132, 88, 98), (66, 46, 50), self.WL, 800, 52, tex=0.35)
        shore = land & np.roll(self.river, 1, 1) | land & np.roll(self.river, -1, 1)
        la = np.array(self.land)
        la[shore, :3] = (236, 170, 130)
        self.land = Image.fromarray(la)
        # far bank forests receding into the haze, meadow kept along the water
        def mkf(s, sd):
            return V.conifer(max(8, int(s)), (52, 32, 52), (70, 44, 64), (96, 60, 78), seed=sd, lit_right=False, rim=(176, 112, 110))
        haze = lambda y: ((220, 150, 140), float(np.clip(1 - (y - 440) / 160, 0, 1) * 0.55))
        fm = land & ~strip & (yy < 760)
        self.forest = V.populate(Image.new("RGBA", (W, H)), fm & (yy > 446), 260, mkf, lambda y: 10 + (y - 440) * 0.55, 61, haze)
        # meadow trees on the far banks, rim lit from the sun side
        def mk2(s, sd):
            return V.conifer(int(s), (52, 32, 52), (68, 44, 62), (92, 58, 74), seed=sd, lit_right=False, rim=(255, 190, 130))
        def mk3(s, sd):
            return V.broadleaf(s, [(48, 32, 48), (64, 42, 60), (84, 56, 72), (120, 80, 90)], seed=sd, light=(0.7, -0.6), trunk=(40, 28, 34), clumps=10)
        self.mid = Image.new("RGBA", (W + 30, H))
        # left framing spruce wall (dark, near)
        def mk4(s, sd):
            return V.conifer(int(s), (28, 20, 30), (36, 26, 36), (50, 34, 44), seed=sd, lit_right=True, rim=(220, 150, 110))
        self.frame_l = V.forest(W, H, 840, 4, mk4, 34, size=(330, 480), ydepth=30, xr=(-70, 30))
        self.mist = V.Mist(W, H, 7, (255, 228, 204), 0.70, (404, 540), cell=44, speed=8)
        self.mist2 = V.Mist(W, H, 8, (255, 214, 190), 0.45, (520, 700), cell=34, speed=-5)
        # near bluff where Cal stands
        yy, xx = np.mgrid[0:H, 0:W + 40]
        top = 828 + (xx / (W + 40)) * 30 + V.noise1d(W + 40, 9, ((60, 1.0), (14, 0.35), (4, 0.15)))[None, :] * 9
        g = yy >= top
        a = np.zeros((H, W + 40, 4), np.float32)
        k = np.clip((yy - top) / 110, 0, 1)
        n2 = V.noise2d(W + 40, H, 4, cell=6, octaves=2)
        a[..., 0] = (62 - 36 * k) * (0.85 + n2 * 0.3)
        a[..., 1] = (48 - 30 * k) * (0.85 + n2 * 0.3)
        a[..., 2] = (42 - 22 * k) * (0.85 + n2 * 0.3)
        a[..., 3] = g * 255
        near = V.to_img(V.quant(a, 4))
        near = rim_mask_top(g, (255, 186, 120), near, 1.0)
        d = ImageDraw.Draw(near)
        for rx, ry, rw, rh in [(330, 852, 34, 14), (372, 860, 18, 9), (452, 864, 40, 16)]:
            d.ellipse([rx, ry, rx + rw, ry + rh], fill=(46, 36, 38, 255))
            d.arc([rx, ry, rx + rw, ry + rh], 200, 330, fill=(255, 190, 120, 255))
        self.near = near
        self.grass = V.Grass(12, lambda r: (r.uniform(-10, 150), r.uniform(905, 975)), 30, 100,
                             [(34, 26, 26), (44, 34, 30), (58, 42, 34)], 160, lean=0.15)
        self.grass_r = V.Grass(13, lambda r: (r.uniform(420, 560), r.uniform(915, 975)), 20, 76,
                               [(34, 26, 26), (50, 38, 30)], 90, lean=-0.1)
        self.reeds = V.Grass(14, lambda r: (r.uniform(240, 540), r.uniform(842, 880)), 12, 40,
                             [(58, 42, 38), (76, 54, 42)], 80, lean=0.1)
        self.flock = [(360 + i * 9, 300 + (i % 2) * 5 + i * 2, -24, -3, 2.5, i * 0.7) for i in range(5)] + \
                     [(120 + i * 8, 250 + (i % 2) * 4, 14, -2, 2, i) for i in range(3)]
        self.motes = V.Particles(17, 50, (0, 360, W, 860), (3, -4), 3, [1], [(255, 230, 180, 170)])

    def background(self, t):
        img = V.to_img(V.quant(self.sky.copy(), 5)).convert("RGBA")
        put(img, self.cloud_hi, int(-20 + 3 * t), 150)
        put(img, self.cloud_lo, int(-20 + 5 * t), 300)
        put(img, self.far, para(t, self.dur, -2) - 10, 0)
        a = np.asarray(img.convert("RGB")).astype(np.float32)          # light wrap: the sun eats the treeline
        V.glow(a, *self.SUN, 46, (255, 240, 205), 0.75, 1.4)
        V.glow(a, *self.SUN, 14, (255, 252, 236), 1.0, 0.8)
        return V.to_img(V.quant(a, 4)).convert("RGBA")

    def frame(self, t, chars=True):
        img = self.background(t)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        refl = a.copy()
        V.reflect(refl, self.WL, H, t, amp=(0.3, 4), speed=2.0, dark=0.86, tint=(120, 76, 96), tint_k=0.15)
        a[self.river] = refl[self.river]
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        V.glints(img, [(self.SUN[0] - 14, self.WL + 2, self.SUN[0] + 16, 520, 1.0), (self.SUN[0] - 60, 520, self.SUN[0] + 30, 830, 0.5)],
                 t, (255, 238, 200), density=0.025)
        put(img, self.land)
        put(img, self.forest)
        put(img, self.mid, para(t, self.dur, -4) - 15, 0)
        V.rays(img, self.SUN, [96, 108, 122, 136, 152, 74, 60, 40], 620, 0.03, (255, 220, 170), 22, t)
        put(img, self.mist.layer(t))
        put(img, self.mist2.layer(t))
        V.birds(img, t, self.flock, (82, 50, 76, 255))
        self.reeds.draw(img, t)
        put(img, self.frame_l, para(t, self.dur, -8), 0)
        put(img, self.near, para(t, self.dur, -10) - 20, 0)
        if chars:
            ox, oy = cal_at(img, t, (255, 170, 110), 0.22, (255, 214, 150), 1, 0.62)
            bx, by = rod_butt(ox, oy)
            V.rod_and_line(img, (bx, by), (bx + 46, by - 250), (bx + 44, by - 196), sag=2, col=(26, 20, 24))
        self.motes.draw(img, t)
        self.grass.draw(img, t, seed_heads=(84, 60, 42))
        self.grass_r.draw(img, t + 0.6, seed_heads=(84, 60, 42))
        return img


# ================================================================== water helpers (clear rivers)
def pebble_bed(y0, y1, seed, pal, size=(1.5, 11), density=1.0):
    """River bed: a mosaic of shaded stones that grow toward the viewer."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (W + 60, H), tuple(int(c * 0.6) for c in pal[0]) + (255,))
    d = ImageDraw.Draw(img)
    y = y0
    while y < y1:
        u = (y - y0) / (y1 - y0)
        r = size[0] + (size[1] - size[0]) * u ** 1.4
        n = int((W + 60) / (r * 1.6) * density)
        for i in range(n):
            x = rng.uniform(0, W + 60)
            rr = r * rng.uniform(0.6, 1.3)
            c = np.array(pal[int(rng.integers(len(pal)))], np.float32) * rng.uniform(0.8, 1.1)
            ry = rr * 0.55
            d.ellipse([x - rr, y - ry, x + rr, y + ry], fill=tuple(int(v) for v in c * 0.7) + (255,))
            d.ellipse([x - rr, y - ry, x + rr * 0.7, y + ry * 0.5], fill=tuple(int(v) for v in c) + (255,))
            if rr > 3:
                d.point((x - rr * 0.4, y - ry * 0.5), fill=tuple(int(min(255, v * 1.3)) for v in c) + (255,))
        y += max(1.0, r * 0.7)
    return np.asarray(img.convert("RGB")).astype(np.float32)


class Caustics:
    def __init__(self, seed, w=W, h=H):
        self.a = V.noise2d(w + 80, h, seed, cell=18, octaves=2)
        self.b = V.noise2d(w + 80, h, seed + 1, cell=14, octaves=2)

    def mask(self, t, sp=(10, -7)):
        ox = int(t * sp[0]) % 80
        oy = int(t * sp[1]) % 80
        a = self.a[:, ox:ox + W]
        b = np.roll(self.b, oy, 0)[:, 40:40 + W]
        return np.abs(a - b) < 0.022


def flow_streaks(img, t, y0, y1, seed, n, speed, col, length=(4, 14), mask=None):
    """Surface streaks carried by the current (left -> right), faster and longer toward the viewer."""
    target = img
    if mask is not None:
        img = Image.new("RGBA", target.size)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for i in range(n):
        y = rng.uniform(y0, y1)
        u = (y - y0) / (y1 - y0)
        sp = speed * (0.35 + u)
        L = length[0] + (length[1] - length[0]) * u
        x = (rng.uniform(0, W + 60) + t * sp) % (W + 60) - 30
        al = int(col[3] * (0.4 + 0.6 * np.sin(np.pi * ((t * 0.8 + rng.uniform()) % 1.0))))
        d.line([(x, y), (x + L, y + rng.choice([-1, 0, 0, 1]) * 0)], fill=col[:3] + (al,))
    if mask is not None:
        a = np.array(img)
        a[~mask, 3] = 0
        target.alpha_composite(Image.fromarray(a))


def wade_wake(img, t, x, wl, col=(240, 250, 250)):
    """Water piling against the legs upstream (left) and a V-wake trailing downstream (right)."""
    d = ImageDraw.Draw(img)
    for k in range(4):
        u = ((t * 1.6 + k / 4) % 1.0)
        L = 10 + u * 46
        al = int(200 * (1 - u))
        d.line([(x + 8 + u * 30, wl + 1 - u * 2), (x + 8 + L, wl - 1 - u * 6)], fill=col + (al,))
        d.line([(x + 8 + u * 30, wl + 3 + u * 2), (x + 8 + L, wl + 6 + u * 9)], fill=col + (al,))
    for xx in range(x - 22, x + 18, 2):                                  # foam pile on the upstream side
        if (xx + int(t * 20)) % 6 < 4:
            d.point((xx, wl - 1 + (1 if xx < x - 10 else 0)), fill=col + (220,))


# ================================================================== S2 THE PERFECT DRIFT
class Summer:
    dur = 2.0
    BANK = 470                                       # far bank waterline

    def __init__(self):
        sky = V.grad(W, H, [(0, (196, 228, 236)), (0.5, (226, 244, 236)), (1, (226, 244, 236))])
        self.sky = sky
        greens = [[(26, 62, 40), (40, 92, 48), (72, 132, 58), (130, 180, 84)],
                  [(30, 70, 44), (50, 104, 52), (92, 150, 64), (160, 200, 96)],
                  [(22, 54, 38), (36, 82, 46), (60, 118, 54), (110, 164, 76)]]
        def leafy(s, sd):
            return V.broadleaf(s, greens[sd % 3], seed=sd, light=(-0.7, -0.7), trunk=(60, 52, 40), clumps=14)
        def spruce(s, sd):
            return V.conifer(int(s * 2.2), (16, 44, 34), (26, 62, 44), (44, 90, 56), seed=sd, lit_right=False)
        def crown(s, sd):
            return V.broadleaf(s, greens[sd % 3], seed=sd, light=(-0.7, -0.7), trunk=None, clumps=16)
        back = Image.new("RGBA", (W + 30, H))
        bd = ImageDraw.Draw(back)
        bd.rectangle([0, 300, W + 30, self.BANK + 2], fill=(22, 48, 36, 255))          # shadowed understory
        for i in range(40):                                                         # trunks in the gloom
            x = (i * 37 + 11) % (W + 30)
            bd.rectangle([x, 330, x + 2 + i % 3, self.BANK], fill=(36, 44, 34, 255))
        back.alpha_composite(V.forest(W + 30, H, 330, 30, crown, 71, size=(30, 50), ydepth=60,
                                      haze_col=(150, 196, 180), haze=0.5))
        back.alpha_composite(V.forest(W + 30, H, 380, 10, spruce, 72, size=(44, 70), ydepth=30,
                                      haze_col=(150, 196, 180), haze=0.35))
        back.alpha_composite(V.forest(W + 30, H, 420, 26, crown, 73, size=(40, 64), ydepth=30,
                                      haze_col=(150, 196, 180), haze=0.2))
        back.alpha_composite(V.forest(W + 30, H, self.BANK - 6, 18, leafy, 70, size=(30, 50), ydepth=10,
                                      haze_col=(120, 170, 140), haze=0.08))
        d = ImageDraw.Draw(back)
        rng = np.random.default_rng(74)
        for i in range(60):                                         # bank: mossy stones and ferns
            x = rng.uniform(0, W + 30)
            r = rng.uniform(3, 9)
            y = self.BANK + rng.uniform(-6, 4)
            d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.5], fill=(92, 96, 84, 255))
            d.ellipse([x - r, y - r * 0.6, x + r * 0.6, y - r * 0.1], fill=(120, 150, 80, 255))
        self.back = back
        self.ferns = V.Grass(75, lambda r: (r.uniform(0, W), self.BANK + r.uniform(-8, 2)), 6, 18,
                             [(54, 110, 50), (80, 140, 60), (40, 90, 44)], 160, lean=0.2)
        self.bed = pebble_bed(self.BANK + 4, H, 76, [(150, 128, 92), (120, 112, 88), (170, 150, 110), (110, 120, 96),
                                                     (176, 120, 80), (96, 96, 88), (190, 172, 130)])
        self.caus = Caustics(77)
        # canopy overhang at the top + leaves on the right edge
        can = Image.new("RGBA", (W + 40, H))
        cl = [(18, 46, 28), (32, 74, 38), (58, 112, 48), (104, 156, 68)]
        for i, (x, y, r) in enumerate([(30, 30, 100), (150, -10, 90), (280, 10, 80), (400, 0, 100), (520, 40, 96),
                                       (570, 230, 80), (-30, 200, 70), (470, 140, 64), (210, 60, 50)]):
            can.alpha_composite(V.broadleaf(r, cl, seed=80 + i, light=(-0.6, -0.4), trunk=None, clumps=22, gaps=False),
                                (int(x - r * 1.2), int(y - r * 1.05)))
        self.canopy = can
        self.motes = V.Particles(78, 70, (0, 120, W, 760), (6, 3), 4, [1, 1, 2], [(255, 250, 200, 200), (240, 255, 210, 150)])

    def frame(self, t, chars=True):
        a = self.sky.copy()
        img = V.to_img(V.quant(a, 5)).convert("RGBA")
        put(img, self.back, para(t, self.dur, -3) - 15, 0)
        self.ferns.draw(img, t)
        top = np.asarray(img.convert("RGB")).astype(np.float32)
        # water: bed seen through it (refraction wobble) + depth colour + reflection near the far bank
        bed = self.bed[:, 30 + para(t, self.dur, -8):30 + para(t, self.dur, -8) + W].copy()
        rows = np.arange(H)
        wob = (np.sin(rows * 0.35 + t * 5) * 1.2).astype(int)
        for y in range(self.BANK, H, 1):
            bed[y] = np.roll(bed[y], wob[y], axis=0)
        cm = self.caus.mask(t)
        bed[cm] = bed[cm] * 0.6 + np.array([255, 250, 220]) * 0.4
        refl = top.copy()
        V.reflect(refl, self.BANK, H, t, amp=(0.4, 3), speed=2.6, dark=0.85, flow=20)
        y = rows[:, None]
        u = np.clip((y - self.BANK) / (H - self.BANK), 0, 1)
        depth = np.clip(0.78 - 0.42 * u + 0.18 * np.exp(-((u - 0.25) / 0.14) ** 2), 0, 1)[..., None]
        fres = np.clip(0.85 - u * 2.2, 0, 1)[..., None]
        water = bed * (1 - depth) + np.array([34, 104, 100], np.float32) * depth
        water = water * 0.92 + np.array([20, 40, 36]) * 0.08
        water = water * (1 - fres) + refl * fres
        out = top.copy()
        out[self.BANK:] = water[self.BANK:]
        img = V.to_img(V.quant(out, 4)).convert("RGBA")
        flow_streaks(img, t, self.BANK + 4, H, 79, 140, 60, (236, 250, 244, 200))
        V.rays(img, (40, -60), [58, 64, 70, 76], 1100, 0.028, (255, 250, 200), 34, t, pulse=0.2)
        if chars:
            wl = CAL_FEET - 24
            ox, oy = cal_at(img, t, (255, 246, 210), 0.06, (255, 252, 220), -1, 0.95, clip_y=wl)
            # legs under the surface: the sprite's lower legs, tinted and wobbling
            legs = np.array(CAL)[CAL.height - 24:].copy()
            la = legs.astype(np.float32)
            la[..., :3] = la[..., :3] * 0.55 + np.array([40, 110, 104]) * 0.45
            for r in range(la.shape[0]):
                la[r] = np.roll(la[r], int(np.sin(r * 0.8 + t * 6) * 1), axis=0)
            la[..., 3] *= 0.85
            img.alpha_composite(V.to_img(la), (ox, wl))
            wade_wake(img, t, CAL_X, wl)
            # the drift: float carried downstream at the surface speed, the rod tip following it
            fx = 372 + 30 * t                                         # float moves with the surface current
            fy = 640 + np.sin(t * 3) * 0.8
            bx, by = rod_butt(ox, oy)
            tip = (bx + 92 + 16 * t, by - 250)                        # he follows the float with the tip
            V.rod_and_line(img, (bx, by), tip, (fx, fy), sag=6, line=(250, 250, 244, 170), float_scale=2)
            d = ImageDraw.Draw(img)
            d.arc([fx - 7, fy - 1, fx + 4, fy + 3], 0, 180, fill=(236, 250, 244, 170))
        self.motes.draw(img, t)
        put(img, self.canopy, para(t, self.dur, 6) - 20, int(np.sin(t * 1.1) * 1))
        return img


# ================================================================== S3 AUTUMN STEELHEAD
AUTUMN = [[(120, 30, 22), (176, 44, 28), (222, 82, 36), (250, 140, 60)],       # red maple
          [(150, 60, 18), (206, 104, 24), (240, 150, 40), (255, 200, 90)],     # orange / sugar maple
          [(150, 112, 26), (204, 160, 36), (238, 204, 70), (255, 236, 140)],   # gold (birch, poplar)
          [(110, 40, 30), (156, 64, 36), (200, 96, 46), (236, 140, 80)],       # rust oak
          [(26, 56, 40), (36, 74, 48), (52, 96, 56), (76, 120, 66)]]           # evergreen


class Autumn:
    dur = 2.0
    WL = 430

    def __init__(self):
        sky = V.grad(W, H, [(0, (92, 140, 196)), (0.3, (150, 186, 220)), (0.45, (206, 220, 226)), (1, (206, 220, 226))])
        self.sky = sky
        self.cloud = V.stratus(W + 40, 120, 91, lit=(250, 250, 246), mid=(226, 232, 238), shade=(176, 190, 210), cover=0.5, cx=100, cy=12)
        far = Image.new("RGBA", (W + 20, H))
        yy, xx = np.mgrid[0:H, 0:W + 20]
        def autumn_tree(s, sd, k=0):
            pal = AUTUMN[[0, 1, 1, 2, 3, 4, 2, 1][sd % 8]]
            if pal is AUTUMN[4]:
                return V.conifer(int(s * 2.0), *pal[:3], seed=sd, lit_right=False)
            return V.broadleaf(s, pal, seed=sd, light=(-0.7, -0.6), trunk=(70, 56, 50), clumps=10)
        # three rolling hills, each carpeted with autumn crowns, bluer with distance
        for i, (base, amp, sd, n, sz, hz) in enumerate([(330, 30, 92, 260, 6, 0.55), (372, 26, 93, 260, 9, 0.35),
                                                         (414, 18, 94, 220, 13, 0.16)]):
            a = np.zeros((H, W + 20, 4), np.float32)
            hcol = V.lerp((120, 70, 40), (160, 180, 200), hz)
            line = V.ridge(a[..., :3], base, amp, sd, hcol, V.lerp(hcol, (60, 40, 30), 0.3))
            m = yy >= line[None, :]
            a[..., 3] = m * 255
            a[self.WL + 2:, :, 3] = 0
            lay = V.to_img(a)
            band = m & (yy < line[None, :] + 40) & (yy < self.WL)
            V.populate(lay, band, n, lambda s, sd: autumn_tree(s, sd), lambda y: sz, 95 + i,
                       lambda y, hz=hz: ((168, 186, 206), hz))
            far.alpha_composite(lay)
        self.far = far
        # river: enters from the left distance, sweeps to bottom right
        rcx = lambda y: 236 + (y - self.WL) * 0.5 + 46 * np.sin((y - self.WL) / 95)
        rhw = lambda y: 18 + (max(0, y - self.WL) / 530) ** 1.2 * 210
        self.river = river_mask(self.WL, rcx, rhw, 96)
        land = ~self.river & (yy[:, :W] >= self.WL)
        self.land = land_fill(land, (150, 120, 64), (100, 78, 44), self.WL, 900, 97, tex=0.35)
        la = np.array(self.land).astype(np.float32)
        pat = V.aniso_noise(W, H, 141, cx=40, cy=10)                         # patches: gold grass / leaf litter
        lit = land & (pat > 0.56)
        la[lit, :3] = la[lit, :3] * 0.6 + np.array([170, 84, 34]) * 0.4
        dk = land & (pat < 0.36)
        la[dk, :3] = la[dk, :3] * 0.8 + np.array([90, 96, 50]) * 0.2
        la = la.astype(np.uint8)
        rng = np.random.default_rng(98)                                   # leaf litter
        ly, lx = np.nonzero(land & (rng.random(land.shape) < 0.035))
        cols = np.array([(206, 104, 24), (176, 44, 28), (238, 204, 70), (150, 60, 18), (120, 80, 40)], np.uint8)
        la[ly, lx, :3] = cols[rng.integers(0, len(cols), len(ly))]
        shore = land & (np.roll(self.river, 2, 1) | np.roll(self.river, -2, 1))
        la[shore, :3] = (120, 112, 100)
        self.land = Image.fromarray(la)
        d = ImageDraw.Draw(self.land)
        sy, sx = np.nonzero(shore & (rng.random(shore.shape) < 0.05))
        for y, x in zip(sy, sx):                                          # shoreline stones
            r = 1 + (y - self.WL) * 0.018 * rng.uniform(0.6, 1.4)
            d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.5], fill=(104, 98, 92, 255))
            d.point((x - r * 0.3, y - r * 0.3), fill=(170, 162, 150, 255))
        # banks: big maples on the right, birches + maples behind Cal on the left
        trees = Image.new("RGBA", (W + 30, H))
        V.populate(trees, land & (yy[:, :W] < 600) & (xx[:, :W] > 330), 26, lambda s, sd: autumn_tree(s, sd),
                   lambda y: 10 + (y - self.WL) * 0.42, 99, lambda y: ((168, 186, 206), float(np.clip(0.3 - (y - 430) / 600, 0, 1))))
        V.populate(trees, land & (yy[:, :W] < 560) & (xx[:, :W] < 150), 16, lambda s, sd: autumn_tree(s, sd),
                   lambda y: 10 + (y - self.WL) * 0.42, 100, lambda y: ((168, 186, 206), float(np.clip(0.3 - (y - 430) / 600, 0, 1))))
        V.populate(trees, land & (yy[:, :W] > 440) & (yy[:, :W] < 640) & (xx[:, :W] < 170), 22, lambda s, sd: autumn_tree(s, sd),
                   lambda y: 14 + (y - self.WL) * 0.4, 145)
        V.populate(trees, land & (yy[:, :W] > 470) & (yy[:, :W] < 720) & (xx[:, :W] < 190), 14,
                   lambda s, sd: V.birch(int(s), AUTUMN[2], sd), lambda y: 30 + (y - self.WL) * 0.9, 142)
        V.populate(trees, land & (yy[:, :W] > 600) & (yy[:, :W] < 940), 26,
                   lambda s, sd: V.broadleaf(s, AUTUMN[[0, 1, 3][sd % 3]], seed=sd, light=(-0.7, -0.6), trunk=None, clumps=7),
                   lambda y: 3 + (y - 600) * 0.03, 143)
        self.trees = trees
        big = Image.new("RGBA", (W + 40, H))
        for i, (x, y, r, k) in enumerate([(520, 600, 120, 0), (430, 560, 80, 1), (40, 520, 90, 1), (-10, 420, 100, 0)]):
            t = V.broadleaf(r, AUTUMN[k], seed=110 + i, light=(-0.7, -0.6), trunk=(64, 44, 36), clumps=20)
            big.alpha_composite(t, (int(x - t.width / 2), int(y - t.height)))
        self.big = big
        self.leaves = V.Particles(101, 46, (-20, -20, W + 20, H), (14, 46), 10, [3, 4, 5],
                                  [(222, 82, 36, 255), (240, 150, 40, 255), (238, 204, 70, 255), (176, 44, 28, 255)], kinds=("leaf",))
        self.leaves_far = V.Particles(102, 30, (0, 300, W, 700), (8, 22), 5, [2],
                                      [(222, 82, 36, 230), (240, 150, 40, 230)], kinds=("leaf",))
        rng = np.random.default_rng(103)
        self.floaters = [(rng.uniform(-60, W), rng.uniform(470, 940), rng.choice([0, 1, 2, 3])) for _ in range(26)]
        self.grass = V.Grass(104, lambda r: (r.uniform(-10, 170), r.uniform(905, 970)), 16, 50,
                             [(120, 96, 46), (150, 120, 60), (96, 76, 40)], 90, lean=0.2)

    def frame(self, t, chars=True):
        img = V.to_img(V.quant(self.sky.copy(), 5)).convert("RGBA")
        put(img, self.cloud, int(-20 + 4 * t), 120)
        put(img, self.far, para(t, self.dur, -2) - 10, 0)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        refl = a.copy()
        V.reflect(refl, self.WL, H, t, amp=(0.6, 4), speed=2.4, dark=0.80, tint=(50, 60, 60), tint_k=0.25, flow=14)
        # the bank trees mirrored in the water (each layer about its own shoreline)
        for lay, axis, dx in [(self.trees, 560, para(t, self.dur, -4) - 15), (self.big, 600, para(t, self.dur, -9) - 20)]:
            la = np.asarray(lay).astype(np.float32)[:, -dx:-dx + W] if dx < 0 else np.asarray(lay).astype(np.float32)[:, :W]
            ys = np.clip(2 * axis - np.arange(H), 0, H - 1)
            fl = la[ys]
            for y in range(axis, H):
                fl[y] = np.roll(fl[y], int(np.sin(y * 0.5 + t * 2.4) * (1 + (y - axis) * 0.012)), axis=0)
            al = (fl[..., 3:4] / 255) * 0.78
            al[:axis] = 0
            refl = refl * (1 - al) + fl[..., :3] * 0.72 * al
        a[self.river] = refl[self.river]
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        put(img, self.land)
        put(img, self.trees, para(t, self.dur, -4) - 15, 0)
        # trees' reflections on the near water (mirror of the bank layer, wobbling)
        flow_streaks(img, t, self.WL + 30, H, 105, 110, 40, (230, 236, 236, 170), mask=self.river)
        d = ImageDraw.Draw(img)
        rv = self.river
        for x0, y0, k in self.floaters:                                   # leaves riding the current
            u = (y0 - 470) / 470
            x = (x0 + t * 26 * (0.4 + u)) % (W + 60) - 30
            yv = y0 + t * 10 * (0.4 + u)
            if 0 <= int(x) < W and 0 <= int(yv) < H and rv[int(yv), int(x)]:
                c = [(222, 82, 36), (240, 150, 40), (238, 204, 70), (176, 44, 28)][k]
                s = 1 + int(u * 3)
                d.rectangle([x, yv, x + s, yv + max(1, s // 2)], fill=c + (255,))
        self.leaves_far.draw(img, t)
        put(img, self.big, para(t, self.dur, -9) - 20, 0)
        if chars:
            ox, oy = cal_at(img, t, (255, 220, 170), 0.10, (255, 230, 190), -1, 0.92)
            bx, by = rod_butt(ox, oy)
            fx, fy = 322 + 22 * t, 660 + np.sin(t * 2.6) * 0.8
            tip = (bx + 96 + 10 * t, by - 230)
            V.rod_and_line(img, (bx, by), tip, (fx, fy), sag=6, line=(250, 250, 244, 160), float_scale=2)
            ImageDraw.Draw(img).arc([fx - 7, fy - 1, fx + 4, fy + 3], 0, 180, fill=(236, 240, 240, 160))
        self.grass.draw(img, t)
        self.leaves.draw(img, t)
        return img


# ================================================================== S4 THE WINTER RIVER
class Winter:
    dur = 2.0
    WL = 452

    def __init__(self):
        self.sky = V.grad(W, H, [(0, (120, 136, 160)), (0.3, (170, 182, 198)), (0.47, (214, 220, 228)), (1, (214, 220, 228))])
        self.cloud = V.stratus(W + 40, 200, 121, lit=(232, 236, 242), mid=(196, 204, 216), shade=(160, 172, 190), cover=0.6, cx=120, cy=14)
        yy, xx = np.mgrid[0:H, 0:W + 20]
        far = Image.new("RGBA", (W + 20, H))
        def snowy(s, sd):
            return V.conifer(int(s), (34, 52, 56), (48, 70, 72), (70, 92, 92), seed=sd, lit_right=False, snow=(236, 240, 246))
        for i, (base, amp, sd, n, sz, hz) in enumerate([(360, 40, 122, 200, 8, 0.6), (400, 26, 123, 220, 12, 0.4),
                                                         (440, 14, 124, 200, 18, 0.2)]):
            a = np.zeros((H, W + 20, 4), np.float32)
            hcol = V.lerp((232, 236, 242), (190, 200, 214), hz)
            line = V.ridge(a[..., :3], base, amp, sd, hcol, V.lerp(hcol, (170, 182, 200), 0.4), rim=(250, 252, 255), rim_k=0.5)
            m = yy >= line[None, :]
            a[..., 3] = m * 255
            a[self.WL + 2:, :, 3] = 0
            lay = V.to_img(a)
            band = m & (yy < line[None, :] + 34) & (yy < self.WL)
            V.populate(lay, band, n, snowy, lambda y: sz, 125 + i, lambda y, hz=hz: ((196, 206, 220), hz))
            far.alpha_composite(lay)
        self.far = far
        rcx = lambda y: 300 + (y - self.WL) * 0.25 - 26 * np.sin((y - self.WL) / 80)
        rhw = lambda y: 20 + (max(0, y - self.WL) / 500) ** 1.15 * 230
        self.river = river_mask(self.WL, rcx, rhw, 126)
        land = ~self.river & (yy[:, :W] >= self.WL)
        sn = land_fill(land, (226, 232, 240), (206, 214, 228), self.WL, 960, 127, tex=0.12, step=3)
        sa = np.array(sn).astype(np.float32)
        dr = V.aniso_noise(W, H, 140, cx=60, cy=14)                       # wind-carved drifts: blue shadows
        sh = land & (dr > 0.55)
        sa[sh, :3] = sa[sh, :3] * 0.86 + np.array([150, 170, 210]) * 0.14
        hi = land & (dr < 0.32)
        sa[hi, :3] = np.minimum(255, sa[hi, :3] * 1.03)
        sa = sa.astype(np.uint8)
        ice = land & (np.roll(self.river, 3, 1) | np.roll(self.river, -3, 1))
        sa[ice, :3] = (180, 206, 222)                                     # shelf ice along the edges
        edge = land & (np.roll(self.river, 1, 1) | np.roll(self.river, -1, 1))
        sa[edge, :3] = (120, 150, 170)
        self.snow = Image.fromarray(sa)
        d = ImageDraw.Draw(self.snow)
        for i in range(9):                                               # footprints leading to Cal
            fy = 960 - i * 9
            fx = 120 + i * 6 + (i % 2) * 6
            d.ellipse([fx, fy, fx + 4, fy + 2], fill=(170, 184, 206, 255))
        trees = Image.new("RGBA", (W + 30, H))
        V.populate(trees, land & (yy[:, :W] < 640) & ((xx[:, :W] > 360) | (xx[:, :W] < 120)), 30, snowy,
                   lambda y: 14 + (y - self.WL) * 0.9, 128, lambda y: ((196, 206, 220), float(np.clip(0.35 - (y - 452) / 500, 0, 1))))
        V.populate(trees, land & (yy[:, :W] > 470) & (yy[:, :W] < 940), 34,
                   lambda s, sd: V.twig_bush(int(s), seed=sd, snow=(240, 244, 250)), lambda y: 4 + (y - self.WL) * 0.05, 144)
        self.trees = trees
        big = Image.new("RGBA", (W + 40, H))
        for i, (x, y, s) in enumerate([(500, 820, 420), (440, 700, 260), (40, 640, 300)]):
            t = snowy(s, 130 + i)
            big.alpha_composite(t, (int(x - t.width / 2), int(y - t.height)))
        self.big = big
        rocks = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(rocks)
        rng = np.random.default_rng(131)
        for i in range(12):                                              # snow-capped boulders in the current
            y = rng.uniform(500, 900)
            x = rcx(y) + rng.uniform(-0.8, 0.8) * rhw(y)
            r = 3 + (y - 452) * 0.04
            pts = [(x + np.cos(q) * r * rng.uniform(0.75, 1.15), y + np.sin(q) * r * 0.55 * rng.uniform(0.8, 1.1))
                   for q in np.linspace(0, 2 * np.pi, 9)[:-1]]
            d.polygon(pts, fill=(64, 74, 84, 255))
            d.polygon([p for p in pts if p[1] <= y + 1] + [(x + r * 0.9, y - 1), (x - r * 0.9, y - 1)], fill=(236, 240, 248, 255))
            d.line([(x - r * 0.9, y), (x + r * 0.9, y)], fill=(170, 190, 210, 255))
            d.arc([x - r * 1.6, y + r * 0.2, x + r * 1.8, y + r * 0.9], 0, 180, fill=(220, 236, 244, 200))
        self.rocks = rocks
        self.rock_pts = []
        self.snow_far = V.Particles(132, 160, (0, 0, W, H), (-4, 22), 4, [1], [(236, 240, 248, 180)])
        self.snow_mid = V.Particles(133, 90, (0, 0, W, H), (-8, 44), 8, [2], [(246, 248, 252, 220)])
        self.snow_near = V.Particles(134, 26, (0, 0, W, H), (-14, 80), 14, [3, 4], [(255, 255, 255, 235)])
        self.grass = V.Grass(135, lambda r: (r.uniform(-10, 150), r.uniform(880, 975)), 8, 30,
                             [(150, 130, 100), (120, 104, 84), (96, 84, 70)], 70, lean=0.1)
        self.reeds = V.Grass(137, lambda r: (r.uniform(380, 540), r.uniform(700, 760)), 10, 26,
                             [(140, 120, 96), (110, 96, 80)], 40, lean=-0.1)

    def frame(self, t, chars=True):
        img = V.to_img(V.quant(self.sky.copy(), 4)).convert("RGBA")
        put(img, self.cloud, int(-20 + 3 * t), 60)
        self.snow_far.draw(img, t)
        put(img, self.far, para(t, self.dur, -2) - 10, 0)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        refl = a.copy()
        V.reflect(refl, self.WL, H, t, amp=(0.8, 4), speed=2.8, dark=0.55, tint=(30, 60, 70), tint_k=0.45, flow=18)
        a[self.river] = refl[self.river]
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        flow_streaks(img, t, self.WL + 10, H, 136, 150, 56, (200, 220, 228, 170), mask=self.river)
        put(img, self.rocks)
        put(img, self.snow)
        self.reeds.draw(img, t)
        put(img, self.trees, para(t, self.dur, -4) - 15, 0)
        self.snow_mid.draw(img, t)
        put(img, self.big, para(t, self.dur, -9) - 20, 0)
        if chars:
            ox, oy = cal_at(img, t, (210, 222, 240), 0.12, (255, 255, 255), -1, 0.92)
            bx, by = rod_butt(ox, oy)
            fx, fy = 300 + 24 * t, 690 + np.sin(t * 2.6) * 0.8
            tip = (bx + 90 + 10 * t, by - 236)
            V.rod_and_line(img, (bx, by), tip, (fx, fy), sag=6, line=(240, 244, 248, 170), float_scale=2)
            ImageDraw.Draw(img).arc([fx - 7, fy - 1, fx + 4, fy + 3], 0, 180, fill=(220, 232, 240, 160))
            breath(img, t, ox + 52, oy + 40)
        self.grass.draw(img, t)
        self.snow_near.draw(img, t)
        return img


def breath(img, t, x, y, period=2.2):
    """A cold breath: a small cloud that leaves his mouth (in front of him, past his right cheek),
    swells, rises and thins out."""
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    for k in range(2):
        u = ((t + k * period / 2) % period) / period
        if u > 0.75:
            continue
        r = 2 + u * 9
        al = int(150 * (1 - u / 0.75))
        cx, cy = x + 4 + u * 14, y - u * 16
        d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(246, 250, 255, al))
    a = np.array(ov)
    a[..., 3] = (np.floor(a[..., 3] / 40 + V.bayer(*a.shape[:2])) * 40).clip(0, 255)
    img.alpha_composite(Image.fromarray(a))


# ================================================================== S5 THE GOOD DAYS
class Sunset:
    dur = 2.0
    WL = 556
    SUN = (318, 520)

    def __init__(self):
        sky = V.grad(W, H, [(0, (52, 36, 104)), (0.17, (120, 60, 136)), (0.32, (214, 92, 120)), (0.45, (252, 138, 84)),
                            (0.53, (255, 192, 104)), (0.58, (255, 214, 130)), (1, (255, 214, 130))])
        V.glow(sky, *self.SUN, 380, (255, 150, 90), 0.5, 1.5)
        V.glow(sky, *self.SUN, 110, (255, 214, 150), 0.85, 1.5)
        yy, xx = np.mgrid[0:H, 0:W]
        disc = (xx - self.SUN[0]) ** 2 + (yy - (self.SUN[1] - 4)) ** 2 < 26 ** 2           # the setting sun, half down
        sky[disc] = sky[disc] * 0.1 + np.array([255, 230, 164]) * 0.9
        self.sky = sky
        self.c1 = V.stratus(W + 40, 170, 151, lit=(255, 170, 120), mid=(176, 80, 130), shade=(112, 56, 116), cover=0.5, cx=110, cy=12)
        self.c2 = V.stratus(W + 40, 110, 152, lit=(255, 214, 140), mid=(240, 120, 100), shade=(186, 80, 110), cover=0.45, cx=90, cy=9)
        far = Image.new("RGBA", (W + 20, H))
        for base, amp, sd, top, bot in [(534, 10, 153, (150, 70, 110), (130, 60, 100)), (546, 6, 154, (96, 46, 86), (86, 40, 80))]:
            a = np.zeros((H, W + 20, 4), np.float32)
            line = V.ridge(a[..., :3], base, amp, sd, top, bot, rim=(255, 170, 120), rim_k=0.35)
            a[..., 3] = (np.arange(H)[:, None] >= line[None, :]) * 255
            a[self.WL:, :, 3] = 0
            far.alpha_composite(V.to_img(V.quant(a, 5)))
        def mk(s, sd):
            return V.conifer(int(s), (54, 26, 56), (66, 32, 62), (84, 42, 70), seed=sd, lit_right=False, rim=(150, 70, 90))
        far.alpha_composite(V.forest(W + 20, H, self.WL, 90, mk, 155, size=(8, 26), ydepth=3, xr=(-20, 220)))
        far.alpha_composite(V.forest(W + 20, H, self.WL, 70, mk, 156, size=(8, 22), ydepth=3, xr=(380, W + 20)))
        self.far = far
        yy, xx = np.mgrid[0:H, 0:W + 40]
        top = 868 + V.noise1d(W + 40, 157, ((80, 1.0), (16, 0.4), (5, 0.15)))[None, :] * 7 - (xx / (W + 40)) * 10
        g = yy >= top
        a = np.zeros((H, W + 40, 4), np.float32)
        n = V.noise2d(W + 40, H, 158, cell=6, octaves=2)
        k = np.clip((yy - top) / 90, 0, 1)
        a[..., 0] = (70 - 40 * k) * (0.85 + n * 0.3)
        a[..., 1] = (40 - 22 * k) * (0.85 + n * 0.3)
        a[..., 2] = (52 - 26 * k) * (0.85 + n * 0.3)
        a[..., 3] = g * 255
        shore = rim_mask_top(g, (255, 170, 110), V.to_img(V.quant(a, 4)), 0.9)
        d = ImageDraw.Draw(shore)
        # the log they sit on, and a forked rod holder with both rods resting in it
        d.rounded_rectangle([96, 876, 372, 900], 10, fill=(64, 38, 36, 255), outline=(26, 14, 18, 255))
        d.line([(104, 879), (362, 879)], fill=(255, 160, 100, 255))
        d.line([(110, 890), (350, 891)], fill=(48, 28, 30, 255))
        d.ellipse([360, 876, 384, 900], fill=(120, 76, 60, 255), outline=(26, 14, 18, 255))
        d.ellipse([366, 882, 378, 894], outline=(80, 50, 44, 255))
        self.shore = shore
        self.reeds_l = V.Grass(159, lambda r: (r.uniform(-10, 80), r.uniform(860, 975)), 40, 140,
                               [(40, 20, 30), (50, 26, 36)], 70, lean=0.1)
        self.reeds_r = V.Grass(160, lambda r: (r.uniform(440, 560), r.uniform(870, 975)), 30, 120,
                               [(40, 20, 30), (50, 26, 36)], 60, lean=-0.05)
        rng = np.random.default_rng(161)
        self.cattails = [(rng.uniform(0, 70), rng.uniform(780, 830)) for _ in range(5)] + \
                        [(rng.uniform(470, 540), rng.uniform(800, 850)) for _ in range(4)]
        self.flock = [(500 + abs(i - 3) * 9, 230 + i * 5, -22, -1, 3, i * 0.6) for i in range(7)]

    def frame(self, t, chars=True):
        img = V.to_img(V.quant(self.sky.copy(), 5)).convert("RGBA")
        put(img, self.c1, int(-20 + 3 * t), 110)
        put(img, self.c2, int(-20 + 5 * t), 330)
        put(img, self.far, para(t, self.dur, -2) - 10, 0)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        V.glow(a, self.SUN[0], self.SUN[1] - 8, 40, (255, 244, 200), 0.5, 1.2)
        a[self.WL:] = a[self.WL - 1]
        V.reflect(a, self.WL, H, t, amp=(0.4, 6), freq=0.5, speed=1.5, dark=0.84, tint=(90, 40, 80), tint_k=0.12)
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        V.glints(img, [(self.SUN[0] - 16, self.WL + 2, self.SUN[0] + 16, 640, 1.0), (self.SUN[0] - 44, 640, self.SUN[0] + 44, 880, 0.55)],
                 t, (255, 230, 170), density=0.03, life=0.8)
        d = ImageDraw.Draw(img)
        lx = 430 - 8 * t                                                # a loon gliding, its wake behind it
        d.polygon([(lx, 640), (lx + 10, 638), (lx + 14, 640), (lx + 10, 642), (lx, 642)], fill=(30, 18, 30, 255))
        d.line([(lx + 2, 640), (lx, 634), (lx - 2, 634)], fill=(30, 18, 30, 255), width=2)
        for k in range(3):
            u = (t * 0.7 + k / 3) % 1
            d.line([(lx + 14 + u * 30, 641 - u * 3), (lx + 16 + u * 36, 641 - u * 4)], fill=(255, 200, 150, int(160 * (1 - u))))
            d.line([(lx + 14 + u * 30, 642 + u * 3), (lx + 16 + u * 36, 642 + u * 4)], fill=(255, 200, 150, int(160 * (1 - u))))
        V.birds(img, t, self.flock, (60, 30, 60, 255))
        put(img, self.shore, para(t, self.dur, -8) - 20, 0)
        dx = para(t, self.dur, -8)
        if chars:
            for butt, tip, flt in [((372 + dx, 886), (486 + dx, 708), (500 + dx, 770)), ((378 + dx, 888), (520 + dx, 724), (526 + dx, 800))]:
                V.rod_and_line(img, butt, tip, flt, col=(24, 14, 20), line=(255, 210, 180, 70), sag=10, float_scale=1)
            for spr, x, k in [(BRODY_SEAT, 286, 0.3), (CAL_SEAT, CAL_X, 0.0)]:
                sp = V.breathe(spr, t + k * 3, period=3.6)
                sp = V.light_figure(sp, (255, 140, 110), 0.25, (255, 200, 140), 0, 0.75, 0.42)
                img.alpha_composite(sp, (x - sp.width // 2 + dx, 884 - sp.height))
        self.reeds_l.draw(img, t)
        self.reeds_r.draw(img, t + 1)
        d = ImageDraw.Draw(img)
        for i, (cx, cy) in enumerate(self.cattails):                      # cattail heads on their stalks
            sway = np.sin(t * 1.4 + i) * 2
            d.line([(cx, 975), (cx + sway, cy)], fill=(40, 20, 30, 255))
            d.rounded_rectangle([cx + sway - 2, cy - 2, cx + sway + 2, cy + 12], 2, fill=(70, 36, 34, 255))
        return img


# ================================================================== S6 NOTHING ELSE MATTERS
class Night:
    dur = 3.0
    WL = 624

    def __init__(self):
        sky = V.grad(W, H, [(0, (4, 6, 18)), (0.35, (10, 16, 40)), (0.58, (22, 34, 68)), (0.65, (34, 56, 84)), (1, (34, 56, 84))])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        # Milky Way: a band from lower left to upper right, glowing core, dark dust lanes
        p0, p1 = np.array([-60, 640.0]), np.array([620, -40.0])
        dvec = (p1 - p0) / np.linalg.norm(p1 - p0)
        nvec = np.array([-dvec[1], dvec[0]])
        dist = (xx - p0[0]) * nvec[0] + (yy - p0[1]) * nvec[1]
        along = (xx - p0[0]) * dvec[0] + (yy - p0[1]) * dvec[1]
        n1 = V.noise2d(W, H, 171, cell=40, octaves=4)
        n2 = V.noise2d(W, H, 172, cell=16, octaves=3)
        width = 70 + 18 * np.sin(along / 120)
        band = np.exp(-(dist / width) ** 2) * (0.55 + 0.6 * n1)
        core = np.exp(-((along - 520) / 260) ** 2)
        dust = np.clip((n2 - 0.52) * 4, 0, 1) * np.exp(-((dist + 8) / 26) ** 2)
        neb = np.clip(band * (1 - 0.85 * dust), 0, 1)
        col = np.array([96, 90, 150], np.float32) * (1 - core[..., None]) + np.array([200, 170, 160], np.float32) * core[..., None]
        sky = sky * (1 - neb[..., None] * 0.55) + col * neb[..., None] * 0.55
        V.glow(sky, 270, 640, 400, (40, 84, 96), 0.25, 1.4)               # faint airglow over the horizon
        self.sky = V.quant(sky, 4)
        rng = np.random.default_rng(173)
        n_band = 2600
        stars = []
        for i in range(n_band):
            q = rng.uniform(-60, 900)
            o = rng.normal(0, 60)
            x, y = p0 + dvec * q + nvec * o
            stars.append((x, y, rng.uniform(0.2, 1.0) ** 2.2))
        for i in range(900):
            stars.append((rng.uniform(0, W), rng.uniform(0, self.WL), rng.uniform(0.2, 1.0) ** 2.6))
        self.stars = [(x, y, b, rng.uniform(0, 6.28), rng.uniform(2, 5)) for x, y, b in stars if 0 <= x < W and 0 <= y < self.WL - 4]
        self.bright = [(rng.uniform(20, 520), rng.uniform(30, 560)) for _ in range(16)]
        far = Image.new("RGBA", (W + 20, H))
        a = np.zeros((H, W + 20, 4), np.float32)
        line = V.ridge(a[..., :3], 600, 16, 174, (10, 14, 26), (8, 10, 20))
        a[..., 3] = (np.arange(H)[:, None] >= line[None, :]) * 255
        a[self.WL:, :, 3] = 0
        far.alpha_composite(V.to_img(a))
        def mk(s, sd):
            return V.conifer(int(s), (6, 8, 16), (8, 10, 20), (12, 16, 28), seed=sd)
        far.alpha_composite(V.forest(W + 20, H, self.WL, 160, mk, 175, size=(10, 34), ydepth=3))
        self.far = far
        fr = Image.new("RGBA", (W + 40, H))
        def mk2(s, sd):
            return V.conifer(int(s), (4, 6, 12), (6, 8, 16), (10, 14, 26), seed=sd, lit_right=True, rim=(60, 80, 130))
        fr.alpha_composite(V.forest(W + 40, H, 900, 3, mk2, 176, size=(420, 560), ydepth=30, xr=(-80, 20)))
        fr.alpha_composite(V.forest(W + 40, H, 900, 2, mk2, 177, size=(240, 300), ydepth=20, xr=(530, 600)))
        g = np.zeros((H, W + 40, 4), np.uint8)
        top = 888 + V.noise1d(W + 40, 178, ((60, 1.0), (12, 0.4), (4, 0.2))) * 8
        m = np.arange(H)[:, None] >= top[None, :]
        g[m] = (8, 10, 18, 255)
        e = m & ~np.roll(m, 1, 0)
        g[e] = (50, 64, 104, 255)
        fr.alpha_composite(Image.fromarray(g))
        d = ImageDraw.Draw(fr)
        for rx, ry, rw, rh in [(250, 880, 60, 22), (300, 892, 40, 14), (420, 884, 70, 26)]:
            d.ellipse([rx, ry, rx + rw, ry + rh], fill=(10, 12, 20, 255))
            d.arc([rx, ry, rx + rw, ry + rh], 200, 320, fill=(60, 76, 120, 255))
        self.front = fr
        self.reeds = V.Grass(179, lambda r: (r.uniform(60, 560), r.uniform(890, 975)), 16, 90,
                             [(6, 8, 14), (10, 12, 20)], 150, lean=0.05, wind=0.8)
        self.flies = [(rng.uniform(80, 520), rng.uniform(760, 900), rng.uniform(0, 6.28)) for _ in range(9)]

    def frame(self, t, chars=True):
        a = self.sky.copy()
        img = V.to_img(a).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x, y, b, ph, sp in self.stars:
            k = b * (0.75 + 0.25 * np.sin(t * sp + ph))
            c = int(120 + 135 * k)
            if k > 0.08:
                d.point((x, y), fill=(c, c, min(255, c + 20), 255))
        for i, (x, y) in enumerate(self.bright):
            k = 0.8 + 0.2 * np.sin(t * 3 + i)
            c = (int(230 * k), int(236 * k), 255, 255)
            d.point((x, y), fill=c)
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                d.point((x + dx, y + dy), fill=(150, 160, 210, 200))
        st = t - 1.3                                                    # one shooting star
        if 0 <= st < 0.45:
            u = st / 0.45
            x0, y0 = 430 - u * 150, 120 + u * 90
            for k in range(14):
                d.point((x0 + k * 2.2, y0 - k * 1.3), fill=(240, 244, 255, int(255 * (1 - k / 14) * (1 - u * 0.5))))
        if t > self.dur - 0.7:                                         # first light coming: loops into the sunrise
            u = (t - (self.dur - 0.7)) / 0.7
            aa = np.asarray(img.convert("RGB")).astype(np.float32)
            V.glow(aa, 340, self.WL, 260, (150, 90, 110), 0.55 * u, 1.6)
            img = V.to_img(aa).convert("RGBA")
        put(img, self.far, para(t, self.dur, -2) - 10, 0)
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        V.reflect(a, self.WL, H, t, amp=(0.3, 3), freq=0.6, speed=1.2, dark=0.62)
        img = V.to_img(a).convert("RGBA")
        put(img, self.front, para(t, self.dur, -8) - 20, 0)
        if chars:
            cal_at(img, t, (80, 100, 160), 0.25, (110, 140, 210), 1, 0.30, feet=892)
        self.reeds.draw(img, t)
        d = ImageDraw.Draw(img)
        for i, (x, y, ph) in enumerate(self.flies):                     # a few fireflies
            k = np.sin(t * 2.2 + ph)
            if k > 0.4:
                fx, fy = x + np.sin(t * 0.8 + ph) * 8, y + np.cos(t * 0.6 + ph) * 5
                d.point((fx, fy), fill=(220, 255, 120, 255))
                d.point((fx + 1, fy), fill=(150, 200, 80, int(200 * k)))
        return img


# ================================================================== timeline
SCENES = [Sunrise, Summer, Autumn, Winter, Sunset, Night]
STARTS = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
DUR = 13.0
HOOK = "what fishing feels like…"
HOOK_FONT = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def hook_layer(t):
    """Lowercase white title, soft shadow, drawn on the pixel grid (no anti-aliasing). Visible from
    the first frame; it thins out (ordered dither) between 2.6 s and 3.1 s."""
    if t >= 3.1:
        return None
    lay = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"
    f = ImageFont.truetype(HOOK_FONT, 26)
    w = d.textlength(HOOK, font=f)
    x, y = int((W - w) / 2), 176
    for dx, dy, al in [(1, 2, 90), (2, 2, 60), (0, 1, 70)]:
        d.text((x + dx, y + dy), HOOK, font=f, fill=(30, 20, 40, al))
    d.text((x, y), HOOK, font=f, fill=(255, 252, 246, 255))
    if t > 2.6:
        k = 1 - (t - 2.6) / 0.5
        a = np.array(lay)
        keep = V.bayer(H, W) < k
        a[~keep, 3] = 0
        lay = Image.fromarray(a)
    return lay


_cache = {}


def scene(i):
    if i not in _cache:
        _cache[i] = SCENES[i]()
    return _cache[i]


def frame_at(T, chars=True, text=True):
    i = max(k for k, s0 in enumerate(STARTS) if T >= s0 - 1e-9)
    img = scene(i).frame(T - STARTS[i], chars=chars)
    if text:
        h = hook_layer(T)
        if h is not None:
            img.alpha_composite(h)
    return img.convert("RGB")


# ================================================================== audio (synthesised; nothing bought)
SR = 44100
N = int(SR * DUR)
tt = np.arange(N) / SR


def _noise(n, seed):
    return np.random.default_rng(seed).normal(0, 1, n).astype(np.float32)


def lowpass(x, k):
    """One-pole low-pass, k in (0,1): smaller = darker."""
    y = np.empty_like(x)
    acc = 0.0
    for i in range(0, len(x), 1):
        acc += k * (x[i] - acc)
        y[i] = acc
    return y


def fast_lp(x, n):
    c = np.cumsum(np.insert(x, 0, 0))
    out = (c[n:] - c[:-n]) / n
    return np.concatenate([out, np.zeros(n - 1)]).astype(np.float32)


def river(n, seed, bright=1.0):
    base = fast_lp(_noise(n, seed), 6) * 0.6
    burble = (fast_lp(_noise(n, seed + 1), 2) - fast_lp(_noise(n, seed + 1), 14)) * bright
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * np.arange(n) / SR * 0.7 + seed)
    return (base + burble * 0.5 * mod).astype(np.float32)


def wind(n, seed, depth=0.5):
    w = fast_lp(fast_lp(_noise(n, seed), 30), 30)
    sw = 0.6 + depth * np.sin(2 * np.pi * np.arange(n) / SR * 0.18 + seed)
    return (w * sw * 6).astype(np.float32)


def chirp(f0, f1, dur, vib=40, vol=0.2):
    n = int(dur * SR)
    x = np.arange(n) / SR
    f = np.linspace(f0, f1, n) + vib * np.sin(2 * np.pi * 28 * x)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.sin(np.pi * x / dur) ** 2
    return (np.sin(ph) * env * vol).astype(np.float32)


def songbird(seed, vol=0.12):
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(int(rng.integers(3, 6))):
        f = rng.uniform(2600, 4200)
        parts.append(chirp(f, f * rng.uniform(0.8, 1.25), rng.uniform(0.05, 0.11), vib=rng.uniform(20, 90), vol=vol))
        parts.append(np.zeros(int(SR * rng.uniform(0.02, 0.06)), np.float32))
    return np.concatenate(parts)


def lap(vol=0.25, seed=0):
    n = int(0.9 * SR)
    x = np.arange(n) / SR
    env = np.clip(x / 0.25, 0, 1) * np.exp(-np.clip(x - 0.25, 0, None) * 5)
    return (fast_lp(_noise(n, seed), 10) * env * vol * 3).astype(np.float32)


def crickets(n, seed, vol=0.05):
    x = np.arange(n) / SR
    car = np.sin(2 * np.pi * 4600 * x)
    pulse = (np.sin(2 * np.pi * 30 * x) > 0.3) * (np.sin(2 * np.pi * 1.6 * x + seed) > -0.2)
    return (car * pulse * vol).astype(np.float32)


def place(track, clip, at):
    i = int(at * SR)
    j = min(len(track), i + len(clip))
    if 0 <= i < len(track):
        track[i:j] += clip[: j - i]


def nature():
    out = np.zeros(N, np.float32)
    xf = int(0.08 * SR)
    beds = []
    for i, (s0, d) in enumerate(zip(STARTS, [2, 2, 2, 2, 2, 3])):
        n = int((d + 0.16) * SR)
        if i == 0:
            b = river(n, 1, 0.6) * 0.10 + wind(n, 2, 0.3) * 0.25
        elif i == 1:
            b = river(n, 3, 1.4) * 0.22 + wind(n, 4, 0.2) * 0.10
        elif i == 2:
            b = river(n, 5, 1.0) * 0.15 + (fast_lp(_noise(n, 6), 2) - fast_lp(_noise(n, 6), 4)) * 0.05 * (0.6 + 0.4 * np.sin(np.arange(n) / SR * 2.2)) + wind(n, 7, 0.5) * 0.25
        elif i == 3:
            b = wind(n, 8, 0.7) * 0.45 + river(n, 9, 0.6) * 0.09
        elif i == 4:
            b = wind(n, 10, 0.3) * 0.15 + fast_lp(_noise(n, 11), 12) * 0.03
        else:
            b = wind(n, 12, 0.2) * 0.10 + crickets(n, 13, 0.018) + fast_lp(_noise(n, 14), 12) * 0.02
        env = np.ones(n, np.float32)
        env[:xf] = np.linspace(0, 1, xf)
        env[-xf:] = np.linspace(1, 0, xf)
        place(out, b * env, max(0, s0 - 0.08))
    for at, sd, v in [(0.4, 21, 0.06), (1.3, 22, 0.05), (2.3, 23, 0.10), (2.9, 24, 0.08), (3.5, 25, 0.09),
                      (4.6, 26, 0.05), (5.4, 27, 0.04)]:
        place(out, songbird(sd, v), at)
    for at in [8.15, 8.95, 9.7, 10.4, 11.4, 12.3]:
        place(out, lap(0.18 if at < 10 else 0.10, int(at * 10)), at)
    return out


def piano(f, dur, vol=0.1):
    n = int(dur * SR)
    x = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * h * x * (1 + 0.0008 * h)) for h, a in [(1, 1), (2, 0.42), (3, 0.18), (4, 0.08)])
    env = np.clip(x / 0.006, 0, 1) * np.exp(-x * 2.2)
    return (s * env * vol).astype(np.float32)


def pad(freqs, dur, vol=0.05):
    n = int(dur * SR)
    x = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) for f in freqs)
    env = np.clip(x / 0.5, 0, 1) * np.clip((dur - x) / 0.5, 0, 1)
    return (s * env * vol).astype(np.float32)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def music():
    """Original cue: slow D-major progression, felt-piano arpeggios over a warm pad, a simple melody.
    It ends on A so the loop resolves back into the opening D."""
    out = np.zeros(N, np.float32)
    beat = 60 / 74
    chords = [(50, [62, 66, 69]), (45, [61, 64, 69]), (47, [62, 66, 71]), (43, [62, 67, 71]),
              (50, [62, 66, 69]), (45, [61, 64, 69]), (43, [62, 67, 71]), (45, [61, 64, 69])]
    melody = [(0, 74), (1.5, 76), (2, 78), (4, 76), (5.5, 74), (6, 73), (8, 71), (9.5, 73), (10, 74),
              (12, 74), (13.5, 76), (14, 78), (16, 79), (17, 78), (18, 76), (20, 73)]
    for c, (bass, tones) in enumerate(chords):
        t0 = c * 2 * beat
        place(out, pad([hz(m) for m in tones], 2 * beat + 0.4, 0.016), t0)
        place(out, piano(hz(bass), 2.4, 0.07), t0)
        for k, m in enumerate(tones + [tones[1] + 12]):
            place(out, piano(hz(m), 1.6, 0.035), t0 + k * beat / 2)
    for b, m in melody:
        place(out, piano(hz(m), 2.0, 0.05), b * beat)
    fade = np.clip((DUR - tt) / 0.6, 0, 1)
    return (out * (0.25 + 0.75 * np.clip(tt / 0.3, 0, 1)) * (0.35 + 0.65 * fade)).astype(np.float32)


def write_wav(path, x):
    import wave
    x = x / max(1e-6, np.abs(x).max()) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def loud_mux(video, wav, out, target=-14):
    import json
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-af", af, "-shortest",
                    "-movflags", "+faststart", out], check=True)


def render_video(path):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    for k in range(int(round(DUR * FPS))):
        T = k / FPS
        p.stdin.write(frame_at(T).resize((1080, 1920), Image.NEAREST).tobytes())
    p.stdin.close()
    p.wait()


if __name__ == "__main__" and "--frames" in sys.argv:
    os.makedirs("/tmp/v2", exist_ok=True)
    for T in [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]:
        frame_at(T).save(f"/tmp/v2/ff_{T:05.2f}.png")
    sys.exit()

if __name__ == "__main__" and "--render" in sys.argv:
    vid = os.path.join(OUT, "_video.mp4")
    render_video(vid)
    nat, mus = nature(), music()
    write_wav(os.path.join(OUT, "_nm.wav"), nat)
    write_wav(os.path.join(OUT, "_full.wav"), nat * 1.0 + mus * 1.0)
    loud_mux(vid, os.path.join(OUT, "_full.wav"), os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_FINAL.mp4"), -14)
    loud_mux(vid, os.path.join(OUT, "_nm.wav"), os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_NO_MUSIC.mp4"), -18)
    for f in ["_video.mp4", "_nm.wav", "_full.wav"]:
        os.remove(os.path.join(OUT, f))
    print("rendered")
    sys.exit()

if __name__ == "__main__" and "--proto" in sys.argv:
    for i, cls in enumerate([c for c in [globals().get(n) for n in ("Sunrise","Summer","Autumn","Winter","Sunset","Night")] if c]):
        if str(i + 1) in sys.argv[-1].split(","):
            cls().frame(1.0).convert("RGB").resize((W * 2, H * 2), Image.NEAREST).save(f"/tmp/v2/feels_s{i + 1}.png")

if __name__ == "__main__" and "--assets" in sys.argv:
    from backview import cal_back, brody_back
    names = ["01_early_morning", "02_perfect_drift", "03_autumn_steelhead", "04_winter_river", "05_good_days", "06_nothing_else_matters"]
    land = os.path.join(OUT, "landscapes"); lay = os.path.join(OUT, "layers"); spr = os.path.join(OUT, "sprites")
    for p in (land, lay, spr):
        os.makedirs(p, exist_ok=True)
    for i, n in enumerate(names):
        sc = scene(i)
        t = sc.dur / 2
        sc.frame(t, chars=False).convert("RGB").resize((1080, 1920), Image.NEAREST).save(os.path.join(land, f"FISHWAY_LANDSCAPE_{n}.png"))
        sc.frame(t, chars=True).convert("RGB").resize((1080, 1920), Image.NEAREST).save(os.path.join(land, f"FISHWAY_LANDSCAPE_{n}_with_characters.png"))
        d = os.path.join(lay, n); os.makedirs(d, exist_ok=True)
        for k, v in vars(sc).items():
            if isinstance(v, Image.Image):
                v.save(os.path.join(d, f"{k}.png"))
            elif isinstance(v, np.ndarray) and v.ndim == 3 and v.shape[2] == 3 and v.shape[0] == H:
                V.to_img(V.quant(v.copy(), 4)).save(os.path.join(d, f"{k}.png"))
    cal_back().save(os.path.join(spr, "cal_back.png")); cal_back(True).save(os.path.join(spr, "cal_back_seated.png"))
    brody_back().save(os.path.join(spr, "brody_back.png")); brody_back(True).save(os.path.join(spr, "brody_back_seated.png"))
    frame_at(1.0).resize((1080, 1920), Image.NEAREST).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_COVER.jpg"), quality=94)
    # storyboard: two frames per scene, labelled
    from PIL import ImageFont as F
    f = F.truetype(HOOK_FONT, 18)
    times = [0.4, 1.6, 2.4, 3.6, 4.4, 5.6, 6.4, 7.6, 8.4, 9.6, 10.6, 12.6]
    tw, th = 270, 480
    sb = Image.new("RGB", (6 * tw, 2 * th + 60), (16, 16, 20))
    dd = ImageDraw.Draw(sb)
    for k, T in enumerate(times):
        im = frame_at(T).resize((tw, th), Image.NEAREST)
        col, row = k // 2, k % 2
        sb.paste(im, (col * tw, row * th + 30))
    for i, n in enumerate(names):
        dd.text((i * tw + 6, 6), f"S{i + 1} {STARTS[i]:.0f}-{STARTS[i] + scene(i).dur:.0f}s {n[3:].replace('_', ' ')}", font=f, fill=(240, 236, 228))
    sb.save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_STORYBOARD.png"))
    print("assets done")
