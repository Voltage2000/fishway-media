"""FISHWAY - THE FISHING SKILL TREE, Episode 01      14 s, 1080x1920, 30 fps

An angler's life as an RPG level-up run. Same pixel art, same engine (fwworld, poc02, episode,
expanded, fwcycles); the game HUD is the new reusable kit tools/fwui.py.

 01  0.0- 2.0  LV 1    Young Cal lands a tiny fish from the bank, celebrates far too hard.   front, push-in
 02  2.0- 4.0  LV 5    Close-up: Cal's hands fight a bird's nest; Brody watches and laughs.  close-up
 03  4.0- 6.0  LV 15   Tackle shop: inventory fills, money drains.                            front, dolly
 04  6.0- 8.0  LV 30   Fishing through heavy rain, float drifting with the current.          side-tracking
 05  8.0-10.0  LV 50   Fish on: rod loaded, steelhead jumps at the camera, then the net.     low, shake; close-up
 06 10.0-12.5  LV 100  Cal helps a new angler land a first small fish (mirrors scene 01).    front
 07 12.5-14.0          "Your fishing journey is just beginning." / "Follow to unlock the next chapter."
                        CHAPTER 02 locked; the HUD resets to LV 1, which loops into the first frame.

python3 reels/skilltree/skilltree.py [--still t1,t2,...] [--sheet]
"""
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "reels", "feels_anim"))
import expanded as X                                   # brings in fwworld, poc02 (P2), episode (E) and helpers
from expanded import V, F, C, P2, E, Camera, W, H, PPM, ease, lerp, grade
import actlib as A
import fwui as U

FPS = 30
DUR = 14.0
OUT = os.path.join(ROOT, "library", "reels", "skilltree")
S = E.S
SHOTS = [(0.0, 2.0), (2.0, 4.0), (4.0, 6.0), (6.0, 8.0), (8.0, 10.0), (10.0, 12.5), (12.5, 14.0)]
LEVELS = [1, 5, 15, 30, 50, 100, 100]


# ================================================================== characters seen from the front
def _no_pack(spr):
    """A beginner has no hip pack yet: paint the waist pack over with the hoodie (rows of the belt only)."""
    a = np.array(spr).astype(np.int32)
    h = a.shape[0]
    r0, r1 = int(h * 0.62), int(h * 0.79)
    out = a.copy()
    for x in range(a.shape[1]):
        col = a[:, x]
        donor = None
        for y in range(r0 - 1, int(h * 0.5), -1):                       # hoodie colour just above the belt
            p = col[y]
            if p[3] > 0 and 95 < p[:3].mean() < 160 and abs(p[0] - p[2]) < 25:
                donor = p.copy()
                break
        if donor is None:
            continue
        for y in range(r0, r1):
            p = col[y]
            if p[3] == 0:
                continue
            dark = p[:3].mean() < 70
            orange = p[0] > 180 and 90 < p[1] < 190 and p[2] < 100
            if dark or orange:
                k = 0.86 if (y - r0) % 7 == 0 else 1.0
                out[y, x, :3] = (donor[:3] * k).astype(np.int32)
    # keep the outline where the pack's lower edge met the trousers
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def _recolor_rows(spr, spans):
    a = np.array(spr).astype(np.float32)
    rgb = a[..., :3]
    h = a.shape[0]
    grey = (np.abs(rgb[..., 0] - rgb[..., 1]) < 24) & (np.abs(rgb[..., 1] - rgb[..., 2]) < 24) & (rgb.mean(-1) > 80) & (a[..., 3] > 0)
    rows = np.arange(h)[:, None]
    lum = rgb.mean(-1, keepdims=True) / 130
    for (f0, f1), col in spans:
        m = grey & (rows >= int(h * f0)) & (rows < int(h * f1))
        rgb[m] = np.clip(np.array(col) * lum[m], 0, 255)
    a[..., :3] = rgb
    return Image.fromarray(a.astype(np.uint8))


@lru_cache(None)
def pose(name, kind="cal"):
    spr = A.clean(name) if name == "cal_excited" else A.sprite(name)
    if kind == "young":
        spr = _no_pack(spr)
    elif kind == "rookie":                                              # the new angler: own cap and hoodie
        spr = _recolor_rows(_no_pack(spr), [((0.0, 0.33), (64, 96, 70)), ((0.40, 0.80), (176, 60, 48))])
    return spr


def front(img, cam, name, X_, Z, t, kind="cal", scale=1.0, lift=0.0, rot=0.0, key=(255, 220, 170), wet=False, flip=False):
    """Draw a front-facing pose standing at world (X_, Z); returns the hand point on screen (or None)."""
    spr = pose(name, kind)
    dist = Z - cam.z
    k = S * (cam.f / 340) * (2.6 / dist) * scale
    im = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot:
        im = im.rotate(rot, resample=Image.NEAREST, expand=False, center=(im.width / 2, im.height))
    im = P2.light_char(im, t, "cal", key=key, dapple=False)
    if wet:
        a = np.array(im).astype(np.float32)
        a[..., :3] *= np.array([0.78, 0.82, 0.88])
        al = a[..., 3] > 0
        top = al & ~np.roll(al, 2, 0)
        a[top, :3] = a[top, :3] * 0.5 + np.array([214, 224, 234]) * 0.5
        im = V.to_img(a)
    sx, gy = cam.sx(X_, Z), cam.sy(0, Z)
    d = ImageDraw.Draw(img, "RGBA")
    sw = im.width * 0.42 * (1 - min(0.4, lift / 60))
    d.ellipse([sx - sw, gy - 4, sx + sw, gy + 5], fill=(16, 16, 20, 120))
    ox, oy = int(sx - im.width / 2), int(gy - im.height - lift)
    img.alpha_composite(im, (ox, oy))
    if name in A.HAND_GUESS:
        hx, hy = A.hand(name)
        if flip:
            hx = spr.width - 1 - hx
        return ox + hx * k, oy + hy * k, k
    return None


def rod2d(img, hand, tip, bend=0.0, line_to=None, sag=0.0, reel=True, k=1.0, line_alpha=200):
    """Front-view rod: a tapered curve from the hand to the tip; bend > 0 loads it toward the line."""
    d = ImageDraw.Draw(img, "RGBA")
    hx, hy = hand
    tx, ty = tip
    if line_to is not None and bend:
        lx, ly = line_to
        mx, my = (hx + tx) / 2, (hy + ty) / 2
        n = np.hypot(lx - mx, ly - my) + 1e-6
        cx, cy = mx + (lx - mx) / n * bend * np.hypot(tx - hx, ty - hy) * 0.45, my + (ly - my) / n * bend * np.hypot(tx - hx, ty - hy) * 0.45
        tx, ty = tx + (lx - tx) * bend * 0.25, ty + (ly - ty) * bend * 0.25
    else:
        cx, cy = (hx + tx) / 2, (hy + ty) / 2 - 4
    pts = [((1 - u) ** 2 * hx + 2 * (1 - u) * u * cx + u * u * tx, (1 - u) ** 2 * hy + 2 * (1 - u) * u * cy + u * u * ty)
           for u in np.linspace(0, 1, 24)]
    for i in range(len(pts) - 1):
        w = max(2, int(round((4.6 - 3.0 * i / 23) * k)))
        d.line([pts[i], pts[i + 1]], fill=(18, 16, 18, 255), width=w)
    d.line(pts[1:16], fill=(150, 140, 132, 255))
    d.line(pts[0:4], fill=(120, 84, 60, 255), width=max(2, int(3 * k)))        # cork grip                                    # highlight on the blank
    if reel:
        rx, ry = pts[2][0], pts[2][1] + 5 * k
        d.ellipse([rx - 4 * k, ry - 4 * k, rx + 4 * k, ry + 4 * k], fill=(70, 72, 80, 255), outline=(20, 20, 24, 255))
        d.point((rx, ry), fill=(200, 200, 206, 255))
    if line_to is not None:
        lx, ly = line_to
        lp = [((1 - u) * tx + u * lx, (1 - u) * ty + u * ly + np.sin(np.pi * u) * sag) for u in np.linspace(0, 1, 18)]
        d.line(lp, fill=(250, 246, 236, line_alpha))
    return (tx, ty)


# ================================================================== the front-facing riverbank world
EDGE_B = 2.25                                                            # water nearer than this, bank beyond


def paint_bank_far(style):
    def paint(w, h):
        Xg = (np.arange(w) / 40 - 16)[None, :]
        Zg = (np.arange(h) / 40)[:, None]
        n1 = V.noise2d(w, h, 201 if style == "summer" else 202, cell=26, octaves=3)
        n2 = V.noise2d(w, h, 203, cell=6, octaves=2)
        if style == "rain":
            grass = np.stack([54 + 18 * n1, 70 + 22 * n1, 52 + 14 * n1], -1)
            grav = np.stack([84 + 18 * n2, 86 + 18 * n2, 84 + 16 * n2], -1)
        else:
            grass = np.stack([96 + 40 * n1, 132 + 40 * n1, 62 + 18 * n1], -1)
            grav = np.stack([164 + 24 * n2, 150 + 22 * n2, 122 + 18 * n2], -1)
            fl = (n2 > 0.86) & (Zg > EDGE_B + 1.6)
            grass = np.where(fl[..., None], np.array([236, 220, 120], np.float32), grass)
        bed = np.stack([110 + 30 * n2, 104 + 26 * n2, 84 + 18 * n2], -1)
        edge = EDGE_B + 0.85 + 0.25 * np.sin(Xg * 0.9) + 0.15 * n1
        g = np.where((Zg < edge)[..., None], grav, grass)
        return np.where((Zg < EDGE_B)[..., None], bed, g)
    return paint


def paint_bank_near(style):
    def paint(gr):
        P_ = gr.nppm
        w, h = int((gr.nx1 - gr.nx0) * P_), int(gr.nz1 * P_)
        xs = ((np.arange(w) / P_ + gr.nx0 - gr.x0) * 40).astype(int)
        zs = (np.arange(h) / P_ * 40).astype(int)
        base = gr.far[zs][:, xs].copy()
        img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(204)
        for i in range(9000):
            z0, x0 = rng.uniform(0, gr.nz1), rng.uniform(gr.nx0, gr.nx1)
            cx, cy = (x0 - gr.nx0) * P_, z0 * P_
            if z0 < EDGE_B + 1.1:                                        # pebbles: bed and gravel bank
                r = rng.uniform(1.5, 5)
                c = np.array([(150, 140, 118), (120, 112, 98), (176, 164, 140), (98, 96, 90)][i % 4], np.float32)
                if style == "rain":
                    c = c * 0.62
                d.ellipse([cx - r, cy - r * 0.65, cx + r, cy + r * 0.65], fill=tuple(int(v * 0.78) for v in c))
                d.ellipse([cx - r, cy - r * 0.65, cx + r * 0.5, cy - r * 0.1], fill=tuple(int(v) for v in c))
            elif i % 3 == 0:                                             # grass blades
                c = (70, 110, 50) if style != "rain" else (44, 66, 44)
                d.line([(cx, cy), (cx + rng.uniform(-2, 2), cy - rng.uniform(4, 9))], fill=c)
        return np.asarray(img).astype(np.float32)
    return paint


GR_SUMMER = F.Ground(paint_bank_far("summer"), paint_bank_near("summer"), -16, 16, 60, 8, nx=(-5, 5), nppm=140)
GR_RAINB = F.Ground(paint_bank_far("rain"), paint_bank_near("rain"), -16, 16, 60, 8, nx=(-5, 5), nppm=140)
WTEX = V.aniso_noise(1280, 640, 211, cx=8, cy=30)                       # current runs across the frame


def bank_water(backdrop, rain=False, tint=(46, 96, 104)):
    def water(row, X_, Zw, z, y, t):
        if Zw >= EDGE_B:
            return row
        dpt = float(np.clip((EDGE_B - Zw) * 0.45, 0.05, 0.75))
        u = ((X_ + t * 0.7 + 16) * 40).astype(int) % 1280
        v = int(Zw * 40 * 3) % 640
        n = WTEX[v, u]
        out = row * (1 - dpt) + np.array(tint) * dpt
        ym = int(np.clip(2 * backdrop["hor"] - y, 0, H - 1))
        fr = float(np.clip(0.18 + (1 - Zw / EDGE_B) * 0.25, 0.1, 0.45))
        out = out * (1 - fr) + backdrop["a"][ym] * fr
        out = out * (0.9 + 0.18 * n[:, None])
        thr = 0.77 if z > 1.8 else 0.77 + (1.8 - z) * 0.12
        g = n > thr
        out[g] = out[g] * 0.35 + np.array([240, 244, 236]) * 0.65
        if rain:
            rings = C.rain_rings(X_, Zw * 3, z, t, cell=0.5, speed=0.3) * 0.7
            out = out + (np.array([220, 228, 232]) - out) * rings[:, None]
        if abs(Zw - EDGE_B) < 0.03:
            out = out * 0.6 + np.array([240, 244, 236]) * 0.4                  # lapping line at the edge
        return out
    return water


def bank_trees(seed, kinds, n=90):
    rng = np.random.default_rng(seed)
    return [("tree", rng.uniform(7.5, 34), rng.uniform(-20, 20), kinds[i % len(kinds)], int(rng.integers(0, 14)), rng.random() < 0.5)
            for i in range(n)]


TREES_SUM = bank_trees(221, ["maple", "birch", "pine", "spruce", "maple"])
TREES_RAIN = bank_trees(222, ["spruce", "spruce", "spruce", "birch"], 120)


def summer_sky(cam, golden=False):
    if golden:
        a = V.grad(W, H, [(0, (120, 150, 196)), (0.32, (236, 196, 150)), (0.5, (255, 200, 140)), (1, (255, 200, 140))])
        V.glow(a, 400, cam.hor - 80, 280, (255, 214, 150), 0.7, 1.5)
    else:
        a = V.grad(W, H, [(0, (84, 144, 212)), (0.35, (150, 196, 228)), (0.52, (214, 226, 220)), (1, (214, 226, 220))])
        V.glow(a, 140, cam.hor - 200, 200, (255, 250, 230), 0.4, 1.6)
    for base, amp, sd, top, bot in [(cam.hor - 60, 16, 231, (140, 160, 170), (128, 150, 160)), (cam.hor - 24, 8, 232, (96, 124, 104), (86, 114, 94))]:
        V.ridge(a, base, amp, sd, top, bot)
    return a


def bank_scene(cam, t, style="summer"):
    if style == "rain":
        bd = X.rain_sky(cam)
        fog, gr, trees, st = X.FOG_RAIN, GR_RAINB, TREES_RAIN, "rain"
        a = bd.copy()
        X.render_ground_fog(a, cam, gr, t, bank_water({"a": bd, "hor": cam.hor}, rain=True, tint=(30, 48, 52)), fogcol=fog, start=3, span=26, cap=0.88)
    else:
        golden = style == "golden"
        bd = summer_sky(cam, golden)
        fog = (255, 210, 160) if golden else (214, 226, 220)
        gr, trees, st = GR_SUMMER, TREES_SUM, "gold" if golden else "summer"
        a = bd.copy()
        X.render_ground_fog(a, cam, gr, t, bank_water({"a": bd, "hor": cam.hor}), fogcol=fog, start=6, span=50)
        if golden:
            a = a * 0.86 + np.array([255, 190, 120]) * 0.14
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    for o in sorted(trees, key=lambda q: -q[1]):
        if st == "rain":
            X.draw_tree(img, o, cam, "rain", fog, start=3, span=26, cap=0.88)
        else:
            X.draw_tree(img, o, cam, st, fog)
    return img


def bushes(img, cam, t, seed, Zs=(4.2, 5.0), dark=False):
    """Bank-side bushes behind the anglers, swaying a little."""
    rng = np.random.default_rng(seed)
    for k in range(7):
        Xb, Zb = rng.uniform(-4, 4), rng.uniform(*Zs)
        m = F.bush(int(rng.integers(0, 6)), rng.uniform(0.7, 1.2), 110)
        s = cam.f / (Zb - cam.z) / 110 * 0.9
        im = m.resize((max(1, int(m.width * s)), max(1, int(m.height * s))), Image.NEAREST)
        if dark:
            a = np.array(im).astype(np.float32)
            a[..., :3] *= 0.55
            im = V.to_img(a)
        img.alpha_composite(im, (int(cam.sx(Xb, Zb) - im.width / 2 + np.sin(t * 1.5 + k) * 1), int(cam.sy(0, Zb) - im.height + 2)))


def tiny_fish(L=13, phase=0.0, col=None):
    fish, _, _ = C.steelhead(max(24, L * 2), phase=phase, amp=0.12)
    fish = fish.resize((int(fish.width * L / max(24, L * 2)) + 1, int(fish.height * L / max(24, L * 2)) + 1), Image.NEAREST)
    if col:
        fish = C.recolor(fish, [(X.C.BACK, col, 0.08)])
    return fish


def splash_burst(d, x, y, age, seed, n=16, spread=50, up=140, life=0.45):
    if not (0 <= age < life):
        return
    rr = np.random.default_rng(seed)
    for k in range(n):
        vx, vy = rr.uniform(-spread, spread), rr.uniform(-up, -up * 0.4)
        px, py = x + vx * age, y + vy * age + 420 * age * age
        if py <= y + 2:
            d.rectangle([px, py, px + 1, py + 1], fill=(244, 250, 250, int(240 * (1 - age / life))))


# ================================================================== 01  LV 1: the first fish
def catch_shot(img, cam, t, who="young", X_=-0.25, Z=3.05, t_lift=0.55):
    """An angler on the bank lifts a tiny fish out (t < t_lift), then celebrates with it held high."""
    d = ImageDraw.Draw(img, "RGBA")
    fwX, fwZ = X_ - 0.4, 1.6
    if t < t_lift:
        u = t / t_lift
        h = front(img, cam, "cal_idle", X_, Z, t, kind=who, flip=True)
        hx, hy, k = h
        tip = (hx - 70 * k + 30 * k * u, hy - 60 * k - 50 * k * u)
        fx, fy = cam.sx(fwX, fwZ), cam.sy(0, fwZ)
        if u > 0.45:                                                      # out of the water, swinging up
            q = (u - 0.45) / 0.55
            fx, fy = fx + (tip[0] - fx) * q * 0.7, fy + (tip[1] + 30 * k - fy) * q
        rod2d(img, (hx, hy), tip, bend=0.25 if u < 0.45 else 0.1, line_to=(fx, fy), k=k)
        fish = tiny_fish(int(11 * k), phase=t * 4).rotate(80 if u > 0.45 else 0, expand=True, resample=Image.NEAREST)
        img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - (0 if u > 0.45 else fish.height * 0.3))))
        if u <= 0.45:
            d.ellipse([fx - 10, fy - 3, fx + 10, fy + 3], outline=(240, 246, 244, 200))
        splash_burst(d, cam.sx(fwX, fwZ), cam.sy(0, fwZ), t - t_lift * 0.45, 5, n=14, spread=30, up=100)
        return None
    tc = t - t_lift
    lift = abs(np.sin(tc * 10.5)) * 16 * max(0.35, 1 - tc / 2.2)            # bouncing with joy
    h = front(img, cam, "cal_excited", X_, Z, t, kind=who, lift=lift, flip=True)
    hx, hy, k = h
    tip = (hx - 22 * k, hy - 78 * k)
    sw = np.sin(tc * 9) * 10 * k
    fx, fy = tip[0] + sw, tip[1] + 34 * k
    rod2d(img, (hx, hy + 6 * k), tip, line_to=(fx, fy - 4 * k), reel=True, k=k)
    fish = tiny_fish(int(11 * k), phase=tc * 5).rotate(90 + sw * 2, expand=True, resample=Image.NEAREST)
    img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - 4 * k)))
    for j in range(10):                                                    # sparkle burst round the "trophy"
        age = (tc * 1.4 + j / 10) % 1
        ang = j * 0.63 + tc
        r = 10 + age * 40 * k
        px, py = fx + np.cos(ang) * r, fy + np.sin(ang) * r * 0.8
        d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=(255, 236, 150, int(255 * (1 - age))))
    return (fx, fy, tc)


def s01(t):
    cam = Camera(x=0.05, z=0.15 + 0.18 * ease(t / 2.0), h=1.2, f=400, hor=520)
    img = bank_scene(cam, t)
    bushes(img, cam, t, 31)
    catch_shot(img, cam, t)
    return img


def ui01(img, t):
    U.badge(img, 1, 9, xp=0.06 + 0.28 * ease((t - 0.7) / 0.5))
    U.caption(img, "Every angler starts\nat Level 1.", 150, 1 - ease((t - 1.8) / 0.2), size=30)
    U.floater(img, "+1 XP", 330, 360, t - 0.75, life=0.9)


# ================================================================== 02  LV 5: the bird's nest (close-up, 3x)
LW, LH = X.LW, X.LH
BRO_BUSTS = {k: A.sprite(f"brody_bust_{k}") for k in ("neutral", "laugh", "excited")}


@lru_cache(None)
def soft_bank():
    a = V.grad(LW, LH, [(0, (150, 190, 220)), (0.28, (196, 214, 210)), (0.3, (88, 120, 80)), (0.5, (96, 128, 84)), (0.52, (70, 120, 124)),
                        (1, (60, 104, 108))])
    rng = np.random.default_rng(3)
    img = V.to_img(a).convert("RGBA")
    d = ImageDraw.Draw(img)
    for i in range(40):                                                    # out-of-focus foliage blobs
        x, y, r = rng.uniform(0, LW), rng.uniform(40, 150), rng.uniform(8, 22)
        d.ellipse([x - r, y - r, x + r, y + r], fill=[(82, 118, 72), (104, 140, 80), (70, 104, 64)][i % 3])
    return img


def s02(t):
    img = soft_bank().copy()
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(8):                                                     # glints on the soft river behind
        gx = (k * 29 + t * 18) % (LW + 20) - 10
        d.line([(gx, 190 + k * 13), (gx + 8, 190 + k * 13)], fill=(220, 236, 230, 150))
    # Brody, beside him, watching it go wrong
    face = "laugh" if (t > 0.6 and int(t * 5) % 2 == 0) else ("neutral" if t < 0.6 else "excited")
    b = BRO_BUSTS[face]
    bob = int(round(np.sin(t * 9) * 1)) if t > 0.6 else 0
    img.alpha_composite(b, (104, 246 + bob))
    # rod blank across the frame with the reel, line spilling off the spool into the nest
    d.line([(-10, 270), (190, 104)], fill=(26, 22, 22, 255), width=4)
    d.line([(-10, 268), (190, 102)], fill=(110, 100, 96, 255))
    rx, ry = 22, 236
    d.rectangle([rx - 2, ry - 2, rx + 3, ry + 12], fill=(40, 40, 46, 255))
    d.ellipse([rx - 12, ry + 8, rx + 14, ry + 30], fill=(70, 72, 80, 255), outline=(20, 20, 24, 255))
    d.ellipse([rx - 6, ry + 13, rx + 8, ry + 25], fill=(214, 220, 222, 255), outline=(20, 20, 24, 255))
    # hands pulling the nest apart, then trying again
    spread = 14 * np.sin(t * 3.2) ** 2
    lh = (50 - spread, 176 + np.sin(t * 7) * 1.5)
    rh = (106 + spread, 168 - np.sin(t * 6) * 1.5)
    cx, cy = (lh[0] + rh[0]) / 2, (lh[1] + rh[1]) / 2 + 4
    rng = np.random.default_rng(7)
    lay = Image.new("RGBA", img.size)
    ld = ImageDraw.Draw(lay)
    for k in range(26):                                                    # the bird's nest: loops of line
        r0 = rng.uniform(6, 22)
        ox, oy = rng.normal(0, 9), rng.normal(0, 7)
        ph = rng.uniform(0, 6.28)
        jig = np.sin(t * 8 + ph) * 1.5
        pts = [(cx + ox + np.cos(a) * r0 * (1 + 0.3 * np.sin(3 * a + ph)) + jig, cy + oy + np.sin(a) * r0 * 0.6 + jig * 0.5)
               for a in np.linspace(ph, ph + 2 * np.pi * rng.uniform(0.6, 1.2), 16)]
        ld.line(pts, fill=(246, 242, 230, 230))
    ld.line([(rx + 2, ry + 18), (cx - 18, cy + 6), (cx - 6, cy)], fill=(246, 242, 230, 230))      # off the spool
    ld.line([(lh[0] + 10, lh[1] - 4), (rh[0] - 8, rh[1] - 6)], fill=(255, 250, 240, 255))       # the one strand he pulls tight
    img.alpha_composite(lay)
    X.hand_lr(d, lh[0], lh[1], side=1, pinch=1.0, from_xy=(lh[0] - 30, 336), k=1.5)
    X.hand_lr(d, rh[0], rh[1], side=-1, pinch=1.0, from_xy=(rh[0] - 18, 336), k=1.5)
    return X.up3(img)


def ui02(img, t):
    U.badge(img, 5, t, xp=0.12 + 0.2 * ease((t - 0.6) / 0.6), prev=1)
    U.toast(img, "NEW SKILL UNLOCKED", "Untangling knots", t - 0.45, life=1.5, ic="spool", col=U.GOLD)


# ================================================================== 03  LV 15: the tackle shop
@lru_cache(None)
def shop_layers():
    """Back wall (far) and the rod rack / hanging lures (near), drawn once; a dolly slides them apart."""
    back = Image.new("RGBA", (W + 80, H))
    d = ImageDraw.Draw(back)
    a = V.grad(W + 80, H, [(0, (70, 52, 40)), (0.5, (96, 72, 52)), (0.62, (110, 84, 60)), (1, (80, 60, 44))])
    back.paste(V.to_img(a), (0, 0))
    rng = np.random.default_rng(41)
    for x in range(0, W + 80, 26):                                           # wall boards
        d.line([(x, 0), (x, 560)], fill=(70, 52, 38))
    d.rectangle([20, 90, W + 60, 420], fill=(112, 86, 62), outline=(54, 40, 30))  # pegboard
    for yy in range(96, 416, 12):
        for xx in range(26, W + 56, 12):
            d.point((xx, yy), fill=(78, 58, 42))
    pack_cols = [(214, 70, 60), (240, 200, 70), (90, 150, 200), (236, 236, 226), (230, 120, 50), (120, 170, 90)]
    for row, yy in enumerate((104, 182, 260, 338)):                             # blister packs on pegs
        for k in range(12):
            xx = 34 + k * 46 + (row % 2) * 12
            c = pack_cols[(k + row * 3) % 6]
            d.line([(xx + 14, yy - 6), (xx + 14, yy)], fill=(200, 200, 206))
            d.rectangle([xx, yy, xx + 30, yy + 52], fill=(236, 232, 220), outline=(60, 50, 40))
            d.rectangle([xx + 3, yy + 3, xx + 27, yy + 14], fill=c)
            if row == 0:                                                   # floats
                d.rectangle([xx + 12, yy + 20, xx + 17, yy + 44], fill=(243, 233, 210), outline=(40, 30, 30))
                d.rectangle([xx + 12, yy + 20, xx + 17, yy + 26], fill=(236, 86, 58))
            elif row == 1:                                                 # beads
                for j in range(6):
                    d.ellipse([xx + 4 + (j % 3) * 8, yy + 20 + (j // 3) * 12, xx + 10 + (j % 3) * 8, yy + 26 + (j // 3) * 12],
                              fill=pack_cols[(j + k) % 6], outline=(60, 40, 40))
            elif row == 2:                                                 # hooks / split shot
                for j in range(3):
                    d.arc([xx + 6 + j * 7, yy + 22, xx + 12 + j * 7, yy + 34], 0, 200, fill=(80, 80, 90), width=2)
            else:                                                          # spools of line
                d.ellipse([xx + 6, yy + 20, xx + 24, yy + 40], fill=c, outline=(40, 40, 46))
                d.ellipse([xx + 12, yy + 26, xx + 18, yy + 34], fill=(40, 40, 46))
    d.rectangle([0, 430, W + 80, 470], fill=(64, 46, 34))                     # shelf with reel boxes
    for k in range(10):
        xx = 20 + k * 58
        d.rectangle([xx, 438 - 34, xx + 44, 438], fill=[(40, 44, 52), (180, 60, 50), (60, 90, 130)][k % 3], outline=(20, 20, 24))
        d.rectangle([xx + 6, 410, xx + 22, 426], fill=(200, 200, 206))
    d.rectangle([0, 560, W + 80, H], fill=(124, 96, 70))                       # floor planks
    for yy in range(570, H, 34):
        d.line([(0, yy), (W + 80, yy + 4)], fill=(100, 76, 54))
    for k in range(4):                                                     # ceiling lights
        xx = 60 + k * 150
        d.rectangle([xx, 0, xx + 70, 10], fill=(255, 246, 214))
    near = Image.new("RGBA", (W + 240, H))
    d = ImageDraw.Draw(near)
    for k in range(9):                                                     # rod rack, left
        xx = 6 + k * 13
        d.line([(xx, 60), (xx + 6, 640)], fill=(30, 24, 24), width=3)
        d.rectangle([xx + 3, 520, xx + 8, 600], fill=(110, 80, 58))
        d.ellipse([xx - 1, 470, xx + 9, 480], fill=(90, 90, 98))
    d.rectangle([0, 600, 150, 650], fill=(70, 50, 36), outline=(36, 26, 20))
    d.rectangle([W + 40, 560, W + 240, H], fill=(96, 70, 50), outline=(40, 30, 22))   # counter, right
    d.rectangle([W + 60, 520, W + 130, 562], fill=(50, 54, 60), outline=(20, 20, 24))  # register
    d.rectangle([W + 68, 528, W + 122, 544], fill=(120, 200, 140))
    for k in range(7):                                                     # hanging lures, foreground top
        xx = 40 + k * 90
        L = 30 + (k % 3) * 20
        d.line([(xx, 0), (xx, L)], fill=(30, 30, 34))
        d.rectangle([xx - 4, L, xx + 4, L + 16], fill=[(236, 86, 58), (240, 200, 70), (90, 150, 200)][k % 3], outline=(20, 20, 24))
    return back, near


MONEY0 = 927
PRICES = [189, 149, 12, 9, 24, 89, 19, 34, 229, 12, 9, 149]           # the money runs out on the last reel


def shop_state(t):
    n = int(np.clip((t - 0.25) / 0.11, 0, 12))
    spent = sum(PRICES[:n])
    money = max(3, MONEY0 - spent)
    return n, money


def s03(t):
    back, near = shop_layers()
    img = Image.new("RGBA", (W, H))
    dx = ease(t / 2.0)
    img.alpha_composite(back.crop((int(40 * dx), 0, int(40 * dx) + W, H)))
    cam = Camera(x=0.0, z=0.0, h=0.5, f=420, hor=470)
    n, money = shop_state(t)
    broke = n >= 12
    name = "cal_react" if broke else "cal_excited"
    lift = abs(np.sin(t * 11)) * 10 if not broke else 0
    front(img, cam, name, -0.05 - 0.04 * dx, 2.0, t, lift=lift, key=(255, 226, 180))
    img.alpha_composite(near.crop((int(140 * dx), 0, int(140 * dx) + W, H)))
    return img


def ui03(img, t):
    U.badge(img, 15, t, xp=0.5, prev=5)
    n, money = shop_state(t)
    k = ease(t / 0.2)
    box = (40, int(566 + (1 - k) * 300), 500, int(800 + (1 - k) * 300))
    age = (t - 0.25) % 0.11 if 0 < n < 12 else None
    U.inventory(img, n, money, t, box=box, delta_age=age, delta=PRICES[n - 1] if n else 0)
    U.toast(img, "STAT DOWN", "Financial stability decreased.", t - 1.6, life=0.95, ic="coin", col=U.RED, y=130)


# ================================================================== 04  LV 30: rain (side-tracking)
REEDS = [(float(x), float(h), float(p)) for x, h, p in zip(np.sort(np.random.default_rng(8).uniform(-60, 1300, 20)),
                                                           np.random.default_rng(9).uniform(50, 170, 20), np.random.default_rng(10).uniform(0, 6.28, 20))]


def s04(t):
    u = t / 2.0
    cam = Camera(x=-1.4 + 2.6 * u, z=0.2, h=1.25, f=380, hor=520)
    img = bank_scene(cam, t, "rain")
    bushes(img, cam, t, 41, dark=True)
    h = front(img, cam, "cal_idle", 0.0, 3.05, t, key=(190, 200, 214), wet=True, flip=True)
    hx, hy, k = h
    fX = 1.6 - 2.9 * u                                                     # the float rides the current across
    fZ = 1.2
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ) + np.sin(t * 4) * 1.2
    tip = (min(hx - 14 * k, hx + (fx - hx) * 0.5), hy - 92 * k)
    rod2d(img, (hx, hy), tip, bend=0.05, line_to=(fx, fy - 3), sag=10, k=k, line_alpha=150)
    E.float_sprite(img, fx, fy, 9)
    d = ImageDraw.Draw(img, "RGBA")
    age = (t * 1.1) % 1
    r = 6 + age * 16
    d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(230, 236, 240, int(150 * (1 - age))))
    for j in range(6):                                                     # drips off the cap brim
        a2 = (t * 2.2 + j / 6) % 1
        px = hx - 10 * k + j * 5 * k
        py = hy - 70 * k + a2 * 60
        d.line([(px, py), (px, py + 3)], fill=(220, 230, 240, int(200 * (1 - a2))))
    X.RAIN.draw(img, t, col=(206, 214, 222))
    for x, hh, ph in REEDS:                                                # foreground reeds race past: side-tracking parallax
        sx = x - 600 * u
        if -20 < sx < W + 20:
            sw = np.sin(t * 2.5 + ph) * 5
            lean = 18 * np.sin(ph * 3)
            for j, dx_ in enumerate((-6, 0, 5)):                            # a clump of three blades, tapering, wet edge
                tipx = sx + dx_ * 2 + lean * (0.6 + 0.2 * j) + sw
                tipy = H - hh * (0.75 + 0.15 * j)
                d.polygon([(sx + dx_ - 3, H + 4), (sx + dx_ + 3, H + 4), (tipx, tipy)], fill=(22, 32, 26, 255))
                d.line([(sx + dx_ + 2, H), (tipx, tipy)], fill=(130, 150, 156, 170))
    return img


def ui04(img, t):
    U.badge(img, 30, t, xp=0.62, prev=15)
    U.toast(img, "STAT UP", "Weather resistance increased.", t - 0.5, life=1.4, ic="drop", col=U.BLUE)


# ================================================================== 05  LV 50: the fight, then the net
def s05(t):
    if t >= 1.15:
        X.YELLOW = X.SLEEVE                                                 # Cal holds the net himself
        return X.s10(0.55 + (t - 1.15) * 1.05)
    hk = max(0.0, 1 - abs(t - 0.1) / 0.3) + max(0.0, 1 - abs(t - 0.6) / 0.35)
    shake = hk * 3
    cam = Camera(x=0.25 + 0.02 * shake * np.sin(t * 57), z=0.1 + 0.25 * ease(t / 1.15), h=0.85 + 0.01 * shake * np.sin(t * 49), f=400, hor=560)
    img = bank_scene(cam, t + 3)
    bushes(img, cam, t, 51)
    h = front(img, cam, "cal_react", 0.55, 3.0, t, rot=6, flip=True)        # leaning back against the fish
    hx, hy, k = h
    run = np.sin(t * 3.1) * 0.35
    fX, fZ = -0.3 + run, 1.6
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ)
    jt = t - 0.35
    jumping = 0 <= jt < 0.55
    if jumping:
        q = jt / 0.55
        fy -= np.sin(np.pi * q) * 150
        fx += (q - 0.5) * 60
    tip = (hx + (fx - hx) * 0.42, hy - 100 * k)
    rod2d(img, (hx, hy), tip, bend=0.55, line_to=(fx, fy), sag=-2, k=k, line_alpha=230)
    d = ImageDraw.Draw(img, "RGBA")
    if jumping:
        L = 150
        fish, _, _ = C.steelhead(L, phase=jt * 3.5, amp=0.12)
        fish = fish.transpose(Image.FLIP_LEFT_RIGHT).rotate((0.5 - q) * 60, expand=True, resample=Image.NEAREST)
        img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - fish.height / 2)))
    else:                                                                  # thrashing at the surface, back and tail showing
        L = 130
        fish, _, _ = C.steelhead(L, phase=t * 4.5, amp=0.12)
        fish = fish.transpose(Image.FLIP_LEFT_RIGHT)
        a = np.array(fish)
        cut = int(a.shape[0] * 0.42)
        a[cut:, 3] = 0
        a[: cut, :3] = (a[: cut, :3] * 0.85).astype(np.uint8)
        img.alpha_composite(Image.fromarray(a), (int(fx - fish.width / 2), int(fy - cut)))
        d.line([(fx - L * 0.5, fy), (fx + L * 0.5, fy)], fill=(244, 250, 250, 210), width=2)
        rr = np.random.default_rng(int(t * 15))
        for kk in range(40):                                                    # white water churned up by the tail
            px, py = fx + rr.normal(0, L * 0.35), fy + rr.normal(0, 4)
            d.rectangle([px, py - rr.uniform(0, 8), px + 2, py], fill=(244, 250, 250, 200))
    for b0 in (0.32, 0.9):
        splash_burst(d, fx, cam.sy(0, fZ), t - b0, int(b0 * 100), n=40, spread=120, up=260, life=0.5)
        a_ = t - b0
        if 0 <= a_ < 0.5:
            r = 20 + a_ * 160
            d.ellipse([fx - r, cam.sy(0, fZ) - r * 0.2, fx + r, cam.sy(0, fZ) + r * 0.2], outline=(244, 250, 250, int(200 * (1 - a_ / 0.5))))
    if t < 0.35:                                                           # spray off the line as it comes tight
        rr = np.random.default_rng(int(t * 30))
        for kk in range(22):
            q2 = rr.random()
            d.point((tip[0] + (fx - tip[0]) * q2 + rr.normal(0, 2), tip[1] + (fy - tip[1]) * q2 + rr.normal(0, 2)), fill=(250, 252, 252, 200))
    return img


def ui05(img, t):
    U.badge(img, 50, t, xp=0.8, prev=30)
    U.toast(img, "ACHIEVEMENT", "Rare encounter completed", t - 1.2, life=0.8, ic="fish", col=U.GOLD)


# ================================================================== 06 + 07  LV 100: passing it on
def s06(t, tail=False):
    T = t if not tail else 2.5 + t
    pull = 0 if not tail else ease(t / 1.5)
    cam = Camera(x=0.25, z=0.15 + 0.15 * ease(min(T, 2.5) / 2.5) - 0.2 * pull, h=1.2 + 0.25 * pull, f=400, hor=520 - int(10 * pull))
    img = bank_scene(cam, T, "golden")
    bushes(img, cam, T, 61)
    # Cal stands just behind, smiling; a quiet nod when the fish comes up
    cal_pose = "cal_nod" if 0.4 < T < 0.8 else "cal_laugh" if T > 0.8 else "cal_idle"
    h = front(img, cam, cal_pose, 0.75, 3.45, T, key=(255, 200, 140))
    if h and cal_pose != "cal_laugh":
        hx, hy, k = h
        rod2d(img, (hx, hy), (hx + 20 * k, hy - 110 * k), k=k, reel=True)
    else:                                                                  # cal_laugh: rod leaning on his shoulder
        k = S * (cam.f / 340) * (2.6 / (3.45 - cam.z))
        sx, gy = cam.sx(0.75, 3.45), cam.sy(0, 3.45)
        rod2d(img, (sx + 22 * k, gy - 40 * k), (sx + 46 * k, gy - 170 * k), k=k, reel=True)
    catch_shot(img, cam, T, who="rookie", X_=-0.3, Z=3.0, t_lift=0.55)
    return img


def ui06(img, t):
    U.badge(img, 100, t, xp=1.0, prev=50)
    U.toast(img, "NEW SKILL UNLOCKED", "Passing it on", t - 0.75, life=1.6, ic="heart", col=U.SALMON)


LOGO = X.LOGO


def s07(t):
    return s06(t, tail=True)


def ui07(img, t):
    if t < 1.12:
        U.badge(img, 100, 9, xp=1.0)
    else:                                                                  # the HUD resets to LV 1 for the next run (loops to frame 1)
        U.badge(img, 1, t - 1.12, xp=0.06, prev=None)
    k1 = ease(t / 0.2) * (1 - ease((t - 0.75) / 0.15))
    U.caption(img, "Your fishing journey\nis just beginning.", 170, k1, size=28)
    k2 = ease((t - 0.8) / 0.2)
    U.caption(img, "Follow to unlock\nthe next chapter.", 170, k2, size=28, col=U.GOLD)
    U.chapter_lock(img, k2, t, logo=LOGO, y=258)


# ================================================================== frame assembly
DRAW = [s01, s02, s03, s04, s05, s06, s07]
UI = [ui01, ui02, ui03, ui04, ui05, ui06, ui07]
GRADE = [dict(sat=0.95, shadow=(24, 30, 34), light=(255, 236, 200), amt=0.12, levels=40),
         dict(sat=0.95, shadow=(24, 30, 34), light=(255, 236, 200), amt=0.10, levels=40),
         dict(sat=0.95, shadow=(30, 22, 18), light=(255, 220, 170), amt=0.14, levels=40),
         dict(sat=0.75, shadow=(20, 26, 32), light=(210, 222, 232), amt=0.16, levels=40),
         dict(sat=0.95, shadow=(16, 30, 36), light=(236, 244, 236), amt=0.10, levels=40),
         dict(sat=0.92, shadow=(34, 22, 16), light=(255, 210, 150), amt=0.14, levels=40),
         dict(sat=0.92, shadow=(34, 22, 16), light=(255, 210, 150), amt=0.14, levels=40)]


def vignette(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 1.5)) ** 2 + ((yy - H / 2) / (H / 1.5)) ** 2)
    a *= (1 - np.clip(r - 0.62, 0, 1) * 0.5)[..., None]
    a += (V.bayer(H, W)[..., None] - 0.5) * 5
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def frame(T):
    i = max(k for k, (a, b) in enumerate(SHOTS) if T >= a)
    t = T - SHOTS[i][0]
    img = DRAW[i](t)
    img = grade(img, **GRADE[i]).convert("RGBA")
    img = vignette(img)
    UI[i](img, t)                                                          # the HUD sits on top, ungraded and crisp
    return img.convert("RGB")


def big(img):
    return img.resize((W * 2, H * 2), Image.NEAREST)


# ================================================================== sound
def chiptune(n, sr):
    """Original light chiptune bed: triangle bass, soft pulse arpeggio, at 120 bpm; key change at LV 100."""
    out = np.zeros(n, np.float32)
    beat = 0.5
    prog = [(45, [57, 61, 64]), (50, [57, 62, 66]), (52, [56, 59, 64]), (45, [57, 61, 64])]
    tt = 0.0
    k = 0
    while tt < n / sr:
        bass, ch = prog[k % 4]
        if tt >= 10.0:
            bass, ch = bass + 2, [c + 2 for c in ch]
        m = int(beat * 2 * sr)
        t = np.arange(m) / sr
        f = 440 * 2 ** ((bass - 69) / 12)
        tri = 2 * np.abs(2 * ((t * f) % 1) - 1) - 1
        seg = tri * 0.05 * np.exp(-t * 1.2)
        for j in range(8):
            note = ch[j % 3] + (12 if j % 4 == 3 else 0)
            fa = 440 * 2 ** ((note - 69) / 12)
            i0 = int(j * beat / 4 * sr)
            mm = int(beat / 4 * sr)
            ta = np.arange(mm) / sr
            seg[i0:i0 + mm] += np.where((ta * fa) % 1 < 0.25, 1, -1) * 0.018 * np.exp(-ta * 14)
        i = int(tt * sr)
        e = min(n, i + m)
        out[i:e] += seg[: e - i]
        tt += beat * 2
        k += 1
    ts = np.arange(n) / sr
    out *= np.clip(ts / 0.05, 0, 1) * np.where((ts > 12.4) & (ts < 12.6), 0.5, 1.0)
    return out


def sound(n, sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    au = np.zeros(n, np.float32)
    nz, lp = V1._noise, V1.fast_lp

    def put(clip, at, vol=1.0):
        V1.place(au, np.asarray(clip, np.float32) * vol, at)

    def seg(a, b, clip):
        i0, i1 = int(a * sr), int(b * sr)
        c = np.asarray(clip[: i1 - i0], np.float32).copy()
        m = int(0.05 * sr)
        c[:m] *= np.linspace(0, 1, m); c[-m:] *= np.linspace(1, 0, m)
        au[i0:i0 + len(c)] += c

    def hit(at, dur, seed, k, decay, hp=False, vol=1.0):
        m = int(dur * sr)
        x = nz(m, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        put(x * np.exp(-np.arange(m) / sr * decay), at, vol)

    # beds
    seg(0.0, 2.0, V1.river(int(2 * sr), 1, 0.7) * 0.14)
    seg(2.0, 4.0, V1.river(int(2 * sr), 2, 0.5) * 0.08)
    seg(4.0, 6.0, lp(nz(int(2 * sr), 3), 2) * 0.05)                         # shop room tone
    seg(6.0, 8.0, (nz(int(2 * sr), 4) - lp(nz(int(2 * sr), 4), 4)) * 0.18 + V1.river(int(2 * sr), 5, 0.8) * 0.1)
    seg(8.0, 10.0, V1.river(int(2 * sr), 6, 1.0) * 0.2)
    seg(10.0, 14.0, V1.river(int(4 * sr), 7, 0.6) * 0.12 + V1.crickets(int(4 * sr), 2, 0.008))
    for at, sd in [(0.4, 11), (11.2, 12)]:
        put(V1.songbird(sd, 0.04), at)
    # 01: the tiny fish
    hit(0.26, 0.2, 13, 6, 18, hp=True, vol=0.25)
    hit(0.6, 0.05, 14, 8, 60, vol=0.15)
    # level-ups + toasts
    for at in (2.0, 4.0, 6.0, 8.0, 10.0):
        put(U.sfx_levelup(), at)
    for at in (2.45, 6.5, 9.2, 10.75):
        put(U.sfx_toast(), at)
    put(U.sfx_down(), 5.6)
    put(U.sfx_pop(520), 12.5 + 1.12)
    put(U.sfx_toast(), 12.5 + 0.8)
    # 02: line through fingers, squeaks
    for k in range(10):
        hit(2.2 + k * 0.17, 0.06, 20 + k, 7, 40, hp=True, vol=0.12)
    # 03: inventory pops + coins
    for k in range(12):
        at = 4.0 + 0.25 + k * 0.11
        put(U.sfx_pop(520 + k * 30), at)
        put(U.sfx_coin(), at + 0.04)
    # 04: float rings, line
    for k in range(3):
        hit(6.2 + k * 0.6, 0.15, 40 + k, 6, 25, vol=0.08)
    # 05: hookset, splashes, drag, net
    hit(8.05, 0.3, 50, 3, 7, hp=True, vol=0.3)
    for k in range(int(1.1 * 20)):
        put(nz(int(0.012 * sr), 60 + k) * 0.1, 8.1 + k / 20)
    for b in (8.32, 8.9):
        hit(b, 0.5, int(b * 10), 5, 7, hp=True, vol=0.45)
    hit(9.2, 0.5, 70, 5, 8, hp=True, vol=0.3)
    # 06: the rookie's fish + a happy splash
    hit(10.26, 0.2, 80, 6, 18, hp=True, vol=0.25)
    return au


# ================================================================== main
def sheet(path_):
    ts = [1.2, 3.0, 5.3, 7.0, 8.6, 11.6, 13.7]
    th = [frame(T).resize((180, 320), Image.NEAREST) for T in ts]
    sh = Image.new("RGB", (7 * 184 + 4, 324 + 4), (20, 18, 20))
    for k, im in enumerate(th):
        sh.paste(im, (4 + k * 184, 4))
    sh.save(path_)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        os.makedirs("/tmp/st", exist_ok=True)
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            frame(T).save(f"/tmp/st/s_{T:05.2f}.png")
        sys.exit()
    if "--sheet" in sys.argv:
        sheet(os.path.join(OUT, "SKILL_TREE_EP01_CONTACT_SHEET.png"))
        sys.exit()
    base = os.path.join(OUT, "_video.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(big(frame(k / FPS)).tobytes())
        if k % 60 == 0:
            print("frame", k, flush=True)
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    sr = V1.SR
    n = int(sr * DUR)
    fx = sound(n, sr)
    mus = chiptune(n, sr)
    for name, mix, lufs in [("FISHWAY_SKILL_TREE_EP01", fx + mus, -14), ("FISHWAY_SKILL_TREE_EP01_NO_MUSIC", fx, -16)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(base, wav, os.path.join(OUT, f"{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    big(frame(1.25)).save(os.path.join(OUT, "FISHWAY_SKILL_TREE_EP01_COVER.png"))
    sheet(os.path.join(OUT, "SKILL_TREE_EP01_CONTACT_SHEET.png"))
    print("done")
