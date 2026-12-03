"""FISHWAY ANIMATION POC 02 (6.0 s): forest walk (0-3 s) -> Cal wading into the river (3-6 s).

Built on the POC 01 architecture (one world in metres, one projection for everything), with the
reusable modules tools/fwworld.py (world engine) and tools/walkrig.py v2 (articulated rigs).

 0-3 s  Forest trail. Cal and Brody walk a gently curving trail through a mixed Ontario forest
        (white pine, spruce, birch, maple), past rocks, logs, roots and ferns. The camera tracks
        about 20% closer than POC 01, offset to their right for a rear three-quarter angle, and
        slowly drifts in. Warm morning sun filters through the canopy. The river shows through
        the trees ahead.
 3-6 s  River edge. A low rear three-quarter tracking camera follows Cal off the gravel into
        shallow water: individual careful steps, boots going under as it deepens, water drawn
        in front of the submerged legs, ripples, a wake downstream, a splash on each foot-fall.
        Current, reflections and sun glitter are on the surface. He holds the rod up.

python3 reels/feels_anim/poc02.py [--still t]
"""
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vista as V
import fwworld as F
from fwworld import Camera, W, H, PPM
from walkrig import WalkRig, Proj, CAL_WALK, BRODY_WALK, CAL_WADE
from crewlook import grade

FPS = 30
OUT = os.path.join(ROOT, "library", "reels", "feels_anim")
os.makedirs(os.path.join(OUT, "frames_poc02"), exist_ok=True)
SCALE = 1.3                                   # characters ~20% closer than POC 01
FOG_F = (232, 206, 160)                       # warm forest haze
SPEED = 2 * CAL_WALK["step"] / CAL_WALK["stride_t"]


def trail_x(z):
    return 1.3 * np.sin(z / 15.0) + 0.25 * np.sin(z / 4.3)


RIVER = (13.0, 20.0)                          # the river crosses ahead of the trail (z range)


# ================================================================== shot 1: forest
def paint_forest_far(w, h):
    X = (np.arange(w) / 40 - 16)[None, :]
    Z = (np.arange(h) / 40)[:, None]
    n1 = V.noise2d(w, h, 11, cell=40, octaves=3)
    n2 = V.noise2d(w, h, 12, cell=8, octaves=2)
    floor = np.stack([92 + 30 * n1, 80 + 30 * n1, 48 + 18 * n1], -1)
    moss = (n2 > 0.6)[..., None]
    floor = np.where(moss, floor * 0.55 + np.array([84, 112, 48]) * 0.45, floor)
    off = np.abs(X - trail_x(Z))
    edge = 0.75 + 0.18 * (V.noise2d(w, h, 13, cell=30, octaves=2) - 0.5)
    dirt = np.stack([160 + 24 * n2, 128 + 20 * n2, 88 + 14 * n2], -1)
    g = np.where((off < edge)[..., None], dirt, floor)
    verge = (off >= edge) & (off < edge + 0.22)
    g[verge] = g[verge] * 0.65 + np.array([96, 120, 52]) * 0.35
    river = (Z >= RIVER[0]) & (Z < RIVER[1])
    g = np.where(river[..., None] & np.ones_like(X, bool)[..., None], np.array([120, 160, 168], np.float32), g)
    sand = ((Z >= RIVER[0] - 0.6) & (Z < RIVER[0])) | ((Z >= RIVER[1]) & (Z < RIVER[1] + 0.5))
    g = np.where(sand[..., None] & np.ones_like(X, bool)[..., None], np.array([176, 160, 126], np.float32), g)
    img = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(7)
    for i in range(90):                                                    # roots
        z0 = rng.uniform(1, RIVER[0] - 1)
        x0, x1 = trail_x(z0) + rng.uniform(-1.6, -0.2), trail_x(z0) + rng.uniform(0.2, 1.6)
        z1 = z0 + rng.uniform(-0.4, 0.4)
        p = [((x0 + 16) * 40, z0 * 40), (((x0 + x1) / 2 + 16) * 40, (z0 + z1) / 2 * 40 + rng.uniform(-6, 6)), ((x1 + 16) * 40, z1 * 40)]
        d.line(p, fill=(76, 54, 38), width=int(rng.integers(2, 4)))
        d.line([(q[0], q[1] - 1) for q in p], fill=(180, 140, 96), width=1)
    for i in range(60):                                                    # fallen branches
        z0, x0 = rng.uniform(0, RIVER[0]), rng.uniform(-14, 14)
        a = rng.uniform(0, np.pi)
        L = rng.uniform(0.6, 2.2) * 40
        d.line([((x0 + 16) * 40, z0 * 40), ((x0 + 16) * 40 + np.cos(a) * L, z0 * 40 + np.sin(a) * L * 0.6)],
               fill=(84, 62, 44), width=2)
    for i in range(1500):
        z0 = rng.uniform(0, RIVER[0])
        x0 = trail_x(z0) + rng.normal(0, 1.2)
        r = rng.uniform(1, 3)
        c = int(rng.uniform(120, 170))
        cx, cy = (x0 + 16) * 40, z0 * 40
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=(c, c - 6, c - 16))
    a = np.asarray(img).astype(np.float32)
    sun = V.noise2d(w, h, 14, cell=22, octaves=2)                          # dappled sun through the canopy
    k = np.clip((sun - 0.5) * 4, 0, 1)[..., None]
    a = a * (0.82 + 0.18 * k) + np.array([255, 220, 160]) * 0.32 * k
    return a


def paint_forest_near(gr):
    w, h = int((gr.nx1 - gr.nx0) * 120), int(gr.nz1 * 120)
    xs = ((np.arange(w) / 120 + gr.nx0 - gr.x0) * 40).astype(int)
    zs = (np.arange(h) / 120 * 40).astype(int)
    base = gr.far[zs][:, xs].copy()
    n = V.noise2d(w, h, 41, cell=6, octaves=2)
    base *= (0.92 + 0.16 * n)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(42)
    for i in range(12000):
        z0 = rng.uniform(0, gr.nz1)
        x0 = trail_x(z0) + rng.normal(0, 1.6)
        cx, cy = (x0 - gr.nx0) * 120, z0 * 120
        on = abs(x0 - trail_x(z0)) < 0.7
        if on and rng.random() < 0.55:
            r = rng.uniform(1, 3.5)
            c = int(rng.uniform(130, 190))
            d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(c, c - 10, c - 22))
            d.point((cx - r * 0.4, cy - r * 0.4), fill=(min(255, c + 46), c + 30, c + 14))
        else:
            a = rng.uniform(0, np.pi)
            L = rng.uniform(3, 8)
            d.line([(cx, cy), (cx + np.cos(a) * L, cy + np.sin(a) * L * 0.5)],
                   fill=[(176, 120, 60), (130, 90, 50), (200, 156, 86), (96, 124, 54)][i % 4])
    return np.asarray(img).astype(np.float32)


GR_F = F.Ground(paint_forest_far, paint_forest_near, -16, 16, 46, 16)


def make_forest():
    rng = np.random.default_rng(23)
    dn = V.noise2d(200, 200, 24, cell=30, octaves=2)
    dens = lambda x, z: 0.25 + 0.75 * dn[int(np.clip(z * 4, 0, 199)), int(np.clip((x + 16) * 6, 0, 199))]

    def xfun(r, z):
        x = r.uniform(-16, 16)
        if abs(x - trail_x(z)) < 1.6 + 0.6 * r.random():
            return None
        if RIVER[0] - 0.8 < z < RIVER[1] + 0.6:
            return None
        return x
    pts = F.scatter(rng, 340, 0.5, 46, xfun, minsep=1.35, density=dens)
    trees = []
    for x, z in pts:
        r = rng.random()
        near = abs(x - trail_x(z)) < 5
        kind = ("pine" if r < 0.42 else "birch" if r < 0.68 else "maple") if near else \
               ("spruce" if r < 0.45 else "pine" if r < 0.75 else "maple" if r < 0.9 else "birch")
        trees.append(("tree", z, x, kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    for i in range(46):
        z = rng.uniform(1, RIVER[0] - 1)
        x = trail_x(z) + rng.choice([-1, 1]) * rng.uniform(1.2, 7)
        trees.append(("rock", z, x, int(rng.integers(0, 8)), round(rng.uniform(0.25, 0.9), 1), rng.random() < 0.5))
    for i in range(12):
        z = rng.uniform(2, RIVER[0] - 1)
        x = trail_x(z) + rng.choice([-1, 1]) * rng.uniform(1.8, 8)
        trees.append(("log", z, x, int(rng.integers(0, 6)), round(rng.uniform(1.5, 3.5), 1), rng.random() < 0.5))
    for i in range(70):
        z = rng.uniform(0.6, RIVER[0] - 0.5)
        x = trail_x(z) + rng.choice([-1, 1]) * rng.uniform(1.1, 9)
        trees.append(("bush", z, x, int(rng.integers(0, 10)), round(rng.uniform(0.4, 1.1), 1), rng.random() < 0.5))
    for i in range(70):                                                    # ferns: geometry
        z = rng.uniform(0.5, RIVER[0] - 0.5)
        x = trail_x(z) + rng.choice([-1, 1]) * rng.uniform(0.9, 4)
        trees.append(("fern", z, x, int(rng.integers(0, 1 << 30)), round(rng.uniform(0.35, 0.7), 2), False))
    for i in range(36):                                                    # far bank across the river
        z = rng.uniform(RIVER[1] + 1, 40)
        x = rng.uniform(-20, 20)
        trees.append(("tree", z, x, ["spruce", "pine", "maple"][i % 3], int(rng.integers(0, 14)), rng.random() < 0.5))
    return trees


FOREST = make_forest()


@lru_cache(maxsize=1500)
def _scaled_cached(kind, seed, size, w, h, flip, fk):
    if kind == "tree":
        m = F.tree(size, seed)[0]
    elif kind == "rock":
        m = F.rock(seed, size, 110)
    elif kind == "log":
        m = F.log(seed, size, 110)
    else:
        m = F.bush(seed, size, 110)
    im = m.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if fk > 0:
        a = np.array(im).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - fk / 20) + np.array(FOG_F, np.float32) * fk / 20
        im = V.to_img(a)
    return im


def scaled(kind, seed, size, w, h, flip, fk):
    """Small (far) sprites are cached; big near ones are made fresh each frame to keep memory flat."""
    if w * h <= 120000:
        return _scaled_cached(kind, seed, size, w, h, flip, fk)
    return _scaled_cached.__wrapped__(kind, seed, size, w, h, flip, fk)


def draw_obj(img, o, cam, t):
    kind, Z, X, a1, a2, flip = o
    z = Z - cam.z
    if z < 0.5:
        return
    if kind == "fern":
        return draw_fern(img, Z, X, a1, a2, cam, t)
    ppm = PPM
    if kind == "tree":
        m, bx, hm = F.tree(a1, a2)
        key = ("tree", a2, a1)
    else:
        ppm = 110                                                        # small props: finer masters
        m = F.rock(a1, a2, ppm) if kind == "rock" else F.log(a1, a2, ppm) if kind == "log" else F.bush(a1, a2, ppm)
        bx = m.width / 2
        key = (kind, a1, a2)
    if kind != "tree" and z < 1.8:                                     # props too close to the lens: out of shot
        return
    s = cam.f / z / ppm
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    sx = cam.sx(X, Z)
    if sx + w < -20 or sx - w > W + 20 or w * h > 3.0e6:
        return
    fk = int(np.clip((z - 8) / 55, 0, 0.75) * 20)
    im = scaled(key[0], key[1], key[2], w, h, flip, fk)
    if kind == "tree" and w > 30:                                       # canopy sway at the tops of near trees
        pass
    left = sx - (w - bx * s) if flip else sx - bx * s
    img.alpha_composite(im, (int(left), int(cam.sy(0, Z) - h + 3 * s)))


def draw_fern(img, Z, X, seed, size, cam, t):
    z = Z - cam.z
    rng = np.random.default_rng(seed)
    sx, gy, sc = cam.sx(X, Z), cam.sy(0, Z), cam.f / z
    if sx < -sc or sx > W + sc:
        return
    d = ImageDraw.Draw(img)
    k = float(np.clip((z - 8) / 55, 0, 0.75))
    cols = [tuple(int(c * (1 - k) + FOG_F[i] * k) for i, c in enumerate(col)) for col in [(40, 66, 30), (70, 104, 42), (150, 170, 80)]]
    for fr in range(8):
        ang = np.radians(-90 + rng.uniform(-75, 75))
        L = size * rng.uniform(0.7, 1.15) * sc
        bend = rng.uniform(0.6, 1.2) * (1 if np.cos(ang) > 0 else -1)
        sw = 0.05 * np.sin(t * 1.7 + seed % 7)
        pts = [(sx + np.cos(ang + (bend * 0.9 + sw) * u) * L * u, gy + np.sin(ang + (bend * 0.9 + sw) * u) * L * u + u * u * L * 0.25)
               for u in np.linspace(0, 1, 9)]
        wd = max(1, int(sc / 90))
        d.line(pts, fill=cols[1], width=wd)
        for i in range(1, 8):
            px, py = pts[i]
            ln = L * 0.18 * (1 - i / 9)
            for sg in (-1, 1):
                a = ang + bend * 0.9 * (i / 8) + sg * 1.2
                d.line([(px, py), (px + np.cos(a) * ln, py + np.sin(a) * ln)], fill=cols[2] if sg < 0 else cols[0], width=wd)


def forest_backdrop(cam):
    a = V.grad(W, H, [(0, (150, 176, 150)), (0.3, (214, 210, 170)), (0.55, (250, 222, 170)), (1, (250, 222, 170))])
    V.glow(a, 380, cam.hor - 70, 300, (255, 236, 190), 0.6, 1.4)
    return a


def render_ground(img_a, cam, gr, t, water=None):
    xs = np.arange(W) - cam.cx
    for y in range(cam.hor + 1, H):
        z = cam.depth_of_row(y)
        Zw = cam.z + z
        if z > 60:
            img_a[y] = FOG_F
            continue
        X = xs * z / cam.f + cam.x
        row = gr.sample_row(X, Zw, z, cam.f)
        if water is not None:
            row = water(row, X, Zw, z, y, t)
        k = float(np.clip((z - 8) / 55, 0, 0.8))
        img_a[y] = row * (1 - k) + np.array(FOG_F, np.float32) * k


FWATER = V.aniso_noise(1280, 1600, 61, cx=40, cy=6)


def forest_water(row, X, Zw, z, y, t):
    """The river glimpsed ahead: bright, sky-reflecting, with glints moving downstream."""
    if not (RIVER[0] <= Zw < RIVER[1]):
        return row
    u = ((X + 16 - t * 0.5) * 40).astype(int) % 1280
    v = int(Zw * 40) % 1600
    n = FWATER[v, u]
    c = np.array([200, 222, 220], np.float32) * 0.6 + np.array([255, 236, 190], np.float32) * 0.4
    out = row * 0.2 + c * 0.8
    out[n > 0.62] = np.array([255, 250, 230])
    return out


def light_char(spr, t, who, key=(255, 214, 160), dapple=True, wet_row=None):
    a = np.array(spr).astype(np.float32)
    al = a[..., 3] > 0
    a[..., :3] = a[..., :3] * 0.94 + np.array(key) * 0.06
    top = al & ~np.roll(al, 1, 0)
    rs = al & ~np.roll(al, -1, 1)
    a[top, :3] = a[top, :3] * 0.45 + np.array([255, 226, 170]) * 0.55
    a[rs & ~top, :3] = a[rs & ~top, :3] * 0.6 + np.array([255, 214, 160]) * 0.4
    if dapple:
        hh, ww = a.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww]
        dp = np.sin((yy + t * SPEED * 70) * 0.09 + xx * 0.06 + (0 if who == "cal" else 2.3)) + \
             0.6 * np.sin((yy * 0.7 - xx) * 0.05 + t * 1.3)
        a[(dp > 0.9) & al, :3] *= 0.86
        a[(dp < -1.1) & al, :3] = np.minimum(255, a[(dp < -1.1) & al, :3] * 1.08)
    return V.to_img(a)


def draw_walker(img, shadows, rig, phase, X, Zc, cam, proj, t, who, rod=False):
    spr, anchor, feet, hands, info = rig.frame(phase, proj)
    sx, gy = cam.sx(X, Zc), cam.sy(0, Zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    if shadows is not None:                                             # contact + soft cast shadow (sun ahead-right)
        al = np.array(spr)[..., 3] > 0
        sh = al[::-1]
        sh = sh[np.linspace(0, sh.shape[0] - 1, int(sh.shape[0] * 0.3)).astype(int)]
        sha = np.zeros(sh.shape + (4,), np.uint8)
        sha[sh] = (30, 20, 10, 80)
        shimg = Image.fromarray(sha)
        shadows.alpha_composite(shimg, (ox - 10, oy + int(anchor[1]) - 3))
        ImageDraw.Draw(shadows).ellipse([sx - 30, gy - 3, sx + 30, gy + 4], fill=(20, 12, 6, 130))
        return
    out = light_char(spr, t, who)
    img.alpha_composite(out, (ox, oy))
    if rod:
        draw_rod(img, ox, oy, hands[1], X, Zc, cam, t, raised=False)
    return ox, oy, feet, anchor


def draw_rod(img, ox, oy, hand, X, Zc, cam, t, raised=False, spring=0.0):
    hx, hy = ox + hand[0] + 2, oy + hand[1] + 5
    tz = 2.4 if not raised else 2.0
    tipX = X + (0.4 if not raised else 0.9)
    tipY = 2.3 if not raised else 2.6
    tx = cam.sx(tipX, Zc + tz) + np.sin(t * 2 * np.pi / 0.85 - 0.6) * (3 if not raised else 1.5) + spring
    ty = cam.sy(tipY, Zc + tz) + abs(np.sin(t * 2 * np.pi / 0.85 - 0.6)) * (3 if not raised else 1)
    d = ImageDraw.Draw(img)
    d.line([(hx - 4, hy + 20), (hx, hy)], fill=(30, 26, 28), width=4)                 # cork butt below the hand
    pts = [(hx + (tx - hx) * u, hy + (ty - hy) * u + np.sin(np.pi * u) * 6) for u in np.linspace(0, 1, 16)]
    for i in range(15):
        d.line([pts[i], pts[i + 1]], fill=(28, 24, 26), width=3 if i < 4 else 2 if i < 9 else 1)
    for i in range(3, 12, 3):
        d.point((pts[i][0] + 1, pts[i][1] - 1), fill=(190, 160, 120))                 # guides catching light
    d.ellipse([hx - 6, hy + 2, hx + 4, hy + 12], fill=(40, 40, 46), outline=(14, 14, 18))   # reel under the hand
    d.point((hx - 1, hy + 6), fill=(236, 120, 40))
    lay = Image.new("RGBA", img.size)
    ImageDraw.Draw(lay).line([pts[-1], (hx, hy + 6)], fill=(250, 246, 236, 90))
    img.alpha_composite(lay)
    return pts[-1]


RIG_CAL = WalkRig("cal", scale=SCALE, **CAL_WALK)
RIG_BRO = WalkRig("brody", scale=SCALE, **BRODY_WALK)
RIG_WADE = WalkRig("cal", scale=SCALE, **CAL_WADE)


def shot_forest(t):
    zc = 4.0 + SPEED * t                                                # the pair's position along the trail
    dist = 3.05 - 0.15 * (t / 3)                                         # camera eases in a touch
    off = 0.75 - 0.25 * (t / 3)                                          # rear three-quarter: camera to their right
    tx = trail_x(zc)
    cam = Camera(x=tx + off + 0.04 * np.sin(t * 0.9), z=zc - dist, h=1.85 + 0.03 * np.sin(t * 0.7), f=340, hor=560)
    a = forest_backdrop(cam)
    render_ground(a, cam, GR_F, t, forest_water)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    V.rays(img, (440, 60), [108, 118, 128, 138, 150], 1100, 0.026, (255, 232, 180), 30, t)
    proj = Proj(f=cam.f, h=cam.h, z=dist)
    walkers = [("brody", tx + 0.48, zc + 0.15, RIG_BRO, 0.35), ("cal", tx - 0.42, zc, RIG_CAL, 0.0)]
    items = [(o[1], "o", o) for o in FOREST] + [(w[2], "w", w) for w in walkers]
    shadows = Image.new("RGBA", (W, H))
    for who, X, Zc, rig, ph in walkers:
        pr = Proj(f=cam.f, h=cam.h, z=Zc - cam.z)
        draw_walker(None, shadows, rig, (t / rig.stride_t + ph) % 1, X, Zc, cam, pr, t, who)
    shadows_done = False
    for Z, k, o in sorted(items, key=lambda q: -q[0]):
        if k == "o":
            draw_obj(img, o, cam, t)
        else:
            if not shadows_done:
                img.alpha_composite(shadows)
                shadows_done = True
            who, X, Zc, rig, ph = o
            pr = Proj(f=cam.f, h=cam.h, z=Zc - cam.z)
            draw_walker(img, None, rig, (t / rig.stride_t + ph) % 1, X, Zc, cam, pr, t, who, rod=(who == "cal"))
    return img


# ================================================================== shot 2: river edge, wading
EDGE = 3.95                                                             # water starts here (z, m)


def depth(Z):
    return np.clip((Z - EDGE) * 0.3, 0, 0.6)


def paint_river_far(w, h):
    X = (np.arange(w) / 40 - 16)[None, :]
    Z = (np.arange(h) / 40)[:, None]
    n1 = V.noise2d(w, h, 71, cell=30, octaves=3)
    gravel = np.stack([150 + 30 * n1, 136 + 26 * n1, 110 + 20 * n1], -1)
    bed = np.stack([110 + 40 * n1, 112 + 34 * n1, 92 + 26 * n1], -1)
    g = np.where((Z < EDGE)[..., None] & np.ones_like(X, bool)[..., None], gravel, bed)
    far = (Z > 24)[..., None] & np.ones_like(X, bool)[..., None]
    g = np.where(far, np.array([80, 96, 60], np.float32) * (0.8 + 0.4 * n1[..., None]), g)
    img = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(72)
    for i in range(5000):                                                 # stones on the bed and the bar
        z0, x0 = rng.uniform(0, 24), rng.uniform(-16, 16)
        r = rng.uniform(1, 4.5)
        c = np.array([(150, 142, 128), (128, 120, 108), (170, 160, 140), (112, 108, 100), (160, 136, 110)][i % 5], np.float32)
        cx, cy = (x0 + 16) * 40, z0 * 40
        d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=tuple(int(v) for v in c * 0.8))
        d.ellipse([cx - r, cy - r * 0.7, cx + r * 0.6, cy], fill=tuple(int(v) for v in c))
    return np.asarray(img).astype(np.float32)


def paint_river_near(gr):
    P_ = gr.nppm
    w, h = int((gr.nx1 - gr.nx0) * P_), int(gr.nz1 * P_)
    xs = ((np.arange(w) / P_ + gr.nx0 - gr.x0) * 40).astype(int)
    zs = (np.arange(h) / P_ * 40).astype(int)
    base = gr.far[zs][:, xs].copy() * 0.94
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(73)
    STONES = [(150, 142, 128), (128, 120, 108), (170, 160, 140), (112, 108, 100), (160, 136, 110), (96, 92, 86), (186, 176, 156)]
    for i in range(16000):
        z0, x0 = rng.uniform(0, gr.nz1), rng.uniform(gr.nx0, gr.nx1)
        r = rng.uniform(1.5, 8) * (P_ / 120) * (0.7 if z0 < EDGE else 1.0)
        c = np.array(STONES[i % len(STONES)], np.float32) * rng.uniform(0.85, 1.1)
        cx, cy = (x0 - gr.nx0) * P_, z0 * P_
        d.ellipse([cx - r, cy - r * 0.65, cx + r, cy + r * 0.65], fill=tuple(int(v) for v in c * 0.72))
        d.ellipse([cx - r, cy - r * 0.65, cx + r * 0.55, cy - r * 0.05], fill=tuple(int(v) for v in c))
        d.point((cx - r * 0.4, cy - r * 0.4), fill=tuple(int(min(255, v * 1.3)) for v in c))
    return np.asarray(img).astype(np.float32)


GR_R = F.Ground(paint_river_far, paint_river_near, -16, 16, 40, 10, nx=(-5, 6), nppm=200)
RWATER = V.aniso_noise(1280, 1600, 81, cx=36, cy=5)
RWATER2 = V.noise2d(1280, 1600, 82, cell=10, octaves=2)
WCOL = np.array([52, 104, 108], np.float32)


def river_backdrop(cam):
    a = V.grad(W, H, [(0, (120, 170, 210)), (0.35, (200, 214, 220)), (0.52, (255, 226, 180)), (1, (255, 226, 180))])
    V.glow(a, 400, cam.hor - 40, 260, (255, 232, 180), 0.6, 1.5)
    yy = np.arange(H)[:, None]
    for base, amp, sd, top, bot in [(cam.hor - 60, 14, 91, (150, 160, 150), (130, 146, 130)), (cam.hor - 26, 8, 92, (88, 108, 76), (70, 90, 60))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 224, 170), rim_k=0.4)
    return a


def make_water_fn(backdrop):
    def water(row, X, Zw, z, y, t):
        if Zw < EDGE or Zw > 24:
            return row
        dpt = float(depth(Zw))
        u = ((X + 16 - t * 0.7) * 40).astype(int) % 1280                  # current flows to the right
        v = int(Zw * 40) % 1600
        n = RWATER[v, u]
        n2 = RWATER2[v, ((X + 16 - t * 0.35) * 40).astype(int) % 1280]
        k = float(np.clip(0.16 + dpt * 1.1 + z * 0.012, 0, 0.82))
        out = row * (1 - k) + WCOL * k
        ym = 2 * (y - 0) * 0 + int(np.clip(2 * backdrop["hor"] - y, 0, H - 1))
        fr = float(np.clip(0.08 + (z - 2) / 18, 0.05, 0.75))
        refl = backdrop["a"][ym]
        out = out * (1 - fr) + refl * fr * (0.85 + 0.15 * n2[:, None] if n2.ndim == 1 else 1)
        out = out * (0.94 + 0.12 * n[:, None])                             # ripple light/dark
        thr = 0.70 + 0.12 * np.clip(1 - z / 6, 0, 1)                      # near the camera: fewer, finer glints
        glint = (n > thr) & (np.abs(X - 2.6) < 2.5 + z * 0.12) & (z > 2.6)
        out[glint] = np.array([255, 246, 214])
        foam = n > thr + 0.06
        out[foam] = out[foam] * 0.6 + np.array([236, 242, 240]) * 0.4
        return out
    return water


def shot_wade(t):
    v = 2 * CAL_WADE["step"] / CAL_WADE["stride_t"]
    zc = 3.6 + v * t
    dist = 2.9 - 0.25 * (t / 3)
    off = 1.05 - 0.35 * (t / 3)                                          # low rear three-quarter, swinging round
    cam = Camera(x=off, z=zc - dist, h=1.45, f=340, hor=520)
    bd = river_backdrop(cam)
    a = bd.copy()
    render_ground(a, cam, GR_R, t, make_water_fn({"a": bd, "hor": cam.hor}))
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    rng = np.random.default_rng(5)
    far = []
    for i in range(60):
        far.append(("tree", rng.uniform(25, 40), rng.uniform(-22, 22), ["spruce", "pine", "maple", "birch"][i % 4],
                    int(rng.integers(0, 14)), rng.random() < 0.5))
    for i in range(14):
        far.append(("rock", rng.uniform(5.5, 15), rng.uniform(-6, 9), int(rng.integers(0, 8)), round(rng.uniform(0.2, 0.5), 1), False))
    for o in sorted(far, key=lambda q: -q[1]):
        if o[0] == "rock":
            draw_wet_rock(img, o, cam, t)
        else:
            draw_obj(img, o, cam, t)
    # Cal: wading rig, legs under the surface drawn through the water
    pr = Proj(f=cam.f, h=cam.h, z=dist)
    phase = (t / CAL_WADE["stride_t"]) % 1
    spr, anchor, feet, hands, info = RIG_WADE.frame(phase, pr)
    X = 0.0
    sx, gy = cam.sx(X, zc), cam.sy(0, zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    d_here = float(depth(zc))
    ws = int(round(cam.sy(d_here, zc))) - oy                             # water-surface row inside the sprite
    lit = np.array(light_char(spr, t, "cal", dapple=False))
    if d_here > 0.01 and 0 < ws < lit.shape[0]:
        sub = lit[ws:].astype(np.float32)
        sub[..., :3] = sub[..., :3] * 0.45 + WCOL * 0.55
        for r in range(sub.shape[0]):
            sub[r] = np.roll(sub[r], int(np.sin(r * 0.9 + t * 7) * 1.2), axis=0)
        sub[..., 3] *= np.clip(1 - np.arange(sub.shape[0])[:, None] / 30, 0.15, 0.8)
        lit = lit.copy()
        lit[ws:] = sub.clip(0, 255).astype(np.uint8)
    else:
        ImageDraw.Draw(img).ellipse([sx - 28, gy - 3, sx + 28, gy + 4], fill=(30, 22, 16, 120))
    img.alpha_composite(Image.fromarray(lit), (ox, oy))
    if d_here > 0.01:
        surf_y = oy + ws
        d = ImageDraw.Draw(img, "RGBA")
        for fx, fy, lift, stance, i in feet:                              # water piled against each leg
            lx = ox + fx
            d.line([(lx - 10, surf_y), (lx + 10, surf_y)], fill=(236, 246, 244, 210))
            for kk in range(3):
                age = (t * 1.1 + kk / 3 + i * 0.5) % 1
                r = 10 + age * 34
                d.ellipse([lx - r, surf_y - r * 0.18, lx + r, surf_y + r * 0.18], outline=(236, 246, 244, int(150 * (1 - age))))
            for kk in range(3):                                           # V-wake trailing downstream (right)
                u = (t * 1.4 + kk / 3) % 1
                d.line([(lx + 8 + u * 18, surf_y - u * 2), (lx + 14 + u * 40, surf_y - u * 6)], fill=(236, 246, 244, int(170 * (1 - u))))
                d.line([(lx + 8 + u * 18, surf_y + 1 + u * 2), (lx + 14 + u * 40, surf_y + 2 + u * 7)], fill=(236, 246, 244, int(170 * (1 - u))))
        for tc, side in RIG_WADE.contacts(t):                             # splash as each boot comes down
            age = t - tc
            if 0 <= age < 0.45 and float(depth(3.6 + v * tc)) > 0.01:
                fx = [f for f in feet if f[4] == side]
                lx = ox + (fx[0][0] if fx else anchor[0])
                rr = np.random.default_rng(int(tc * 100))
                for k in range(10):
                    vx, vy = rr.uniform(-60, 60), rr.uniform(-150, -70)
                    px, py = lx + vx * age, surf_y + vy * age + 380 * age * age
                    if py <= surf_y + 2:
                        d.rectangle([px, py, px + 1, py + 1], fill=(240, 250, 250, int(230 * (1 - age / 0.45))))
    draw_rod(img, ox, oy, hands[1], X, zc, cam, t, raised=True)
    return img


def draw_wet_rock(img, o, cam, t):
    """A boulder standing in the current: the water line and a little foam on the upstream side."""
    kind, Z, X, seed, size, flip = o
    z = Z - cam.z
    if z < 0.6:
        return
    m = F.rock(seed, size)
    s = cam.f / z / PPM
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    sx = cam.sx(X, Z)
    if sx + w < 0 or sx - w > W:
        return
    im = m.resize((w, h), Image.NEAREST)
    a = np.array(im)
    sub = int(h * 0.35)
    a[h - sub:, 3] = 0                                                    # the bottom is under water
    gy = cam.sy(float(depth(Z)), Z)
    img.alpha_composite(Image.fromarray(a), (int(sx - w / 2), int(gy - (h - sub))))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(sx - w / 2, gy), (sx + w / 2, gy)], fill=(236, 246, 244, 200))
    for k in range(2):
        u = (t * 1.2 + k / 2) % 1
        d.line([(sx + w / 2, gy - 1), (sx + w / 2 + 6 + u * w, gy - 1 - u * 2)], fill=(236, 246, 244, int(150 * (1 - u))))


# ================================================================== frame / title / finish
def title(img):
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 27)
    s = "what fishing feels like…"
    w = d.textlength(s, font=f)
    x, y = int((W - w) / 2), 140
    for dx, dy, c in [(2, 3, (20, 14, 10)), (1, 2, (20, 14, 10)), (-1, 1, (20, 14, 10)), (1, 0, (20, 14, 10))]:
        d.text((x + dx, y + dy), s, font=f, fill=c)
    d.text((x, y), s, font=f, fill=(255, 248, 232))


def finish(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 1.5)) ** 2 + ((yy - H / 2) / (H / 1.5)) ** 2)
    a *= (1 - np.clip(r - 0.62, 0, 1) * 0.5)[..., None]
    a += (V.bayer(H, W)[..., None] - 0.5) * 5
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST)


def frame(T):
    img = shot_forest(T) if T < 3.0 else shot_wade(T - 3.0)
    img = grade(img, sat=0.9, shadow=(30, 26, 22), light=(255, 222, 170), amt=0.14, levels=40)
    title(img)
    return img


DUR = 6.0

if __name__ == "__main__":
    if "--still" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            finish(frame(t)).save(f"/tmp/tor/p2_{t:.2f}.png")
        sys.exit()
    path = os.path.join(OUT, "FISHWAY_ANIMATION_POC_02.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                          path + ".v.mp4"], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(finish(frame(k / FPS)).tobytes())
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    SR = V1.SR
    n = int(SR * DUR)
    au = np.zeros(n, np.float32)
    n1 = int(SR * 3.0)
    au[:n1] += V1.wind(n1, 3, 0.3) * 0.22
    au[n1:] += V1.river(n - n1, 5, 1.1) * 0.20
    for rig, ph, vol in [(RIG_CAL, 0.0, 0.45), (RIG_BRO, 0.35, 0.6)]:
        for tc, side in rig.contacts(3.0, ph):
            m = int(0.09 * SR)
            st = V1.fast_lp(V1._noise(m, int(tc * 1000) + side), 4) * np.exp(-np.arange(m) / SR * 45)
            V1.place(au, st * vol, tc)
    for tc, side in RIG_WADE.contacts(3.0):
        if depth(3.6 + 0.5 * tc) > 0.01:
            m = int(0.3 * SR)
            sp = (V1._noise(m, int(tc * 1000)) - V1.fast_lp(V1._noise(m, int(tc * 1000)), 6)) * np.exp(-np.arange(m) / SR * 12)
            V1.place(au, sp * 0.35, 3.0 + tc)
        else:
            m = int(0.09 * SR)
            V1.place(au, V1.fast_lp(V1._noise(m, 9 + side), 3) * np.exp(-np.arange(m) / SR * 40) * 0.5, 3.0 + tc)
    for at, sd, vv in [(0.3, 31, 0.06), (1.5, 32, 0.05), (2.4, 33, 0.05), (4.2, 34, 0.04)]:
        V1.place(au, V1.songbird(sd, vv), at)
    wav = path + ".wav"
    V1.write_wav(wav, au)
    V1.loud_mux(path + ".v.mp4", wav, path, -18)
    os.remove(wav); os.remove(path + ".v.mp4")
    for k in range(8):
        for nm, rig in [("cal_walk", RIG_CAL), ("brody_walk", RIG_BRO), ("cal_wade", RIG_WADE)]:
            rig.frame(k / 8, Proj(f=340, h=1.85, z=3.0))[0].save(os.path.join(OUT, "frames_poc02", f"{nm}_{k}.png"))
    print("done")

