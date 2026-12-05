"""FISHWAY - WHAT FISHING FEELS LIKE  EP02: "...when you get skunked."   28 s, 1080x1920, 30 fps

A new story in the same world. Engine: fwworld + poc02/episode/expanded (river, rain-free X-river,
trees, water), the front-facing bank world from the Skill Tree, fwcycles; new here: a side-profile
casting rig (backlit), the bead-change close-up, the time-lapse, the valley overlook, and the
EP03 teaser footage (reels/feels_ep03/teaser.py). Series text: tools/fwtitle.py.

 01  0.0- 3.5  Optimism          dawn on the bank: Brody digs in the tackle box, fist-pumps; Cal points at the river
 02  3.5- 5.4  The perfect drift side-profile cast, backlit by the sunrise, the line unrolls, the float lands
     5.4- 7.0                    float level: it rides the seam... and keeps going
 03  7.0-10.2  Trying everything close-up: Brody slides the old bead off, hovers, picks another; four tried beads
                                 already sit in a row on the lid
 04 10.2-14.6  Hours pass        time-lapse bank (clouds race, shadows swing) / Brody mid-cast, side-tracking at a new
                                 run / a float drifting under moving afternoon shadows
 05 14.6-18.6  Accepting defeat  late light: Brody looks into his empty net; Cal reels up, breaks his rod down, nods,
                                 points up at the overlook
 06 18.6-24.6  The real reason   on the rocks above the valley at sunset: they laugh; the camera cranes up and the
                                 river valley opens up below. "Still a good day."
 07 24.6-28.0  The next cast     EP03 footage: the rod loads, bucks, goes slack, springs back - cut.
                                 NEXT: THE ONE THAT GOT AWAY / Follow for the next cast.

python3 reels/feels_ep02/ep02.py [--still t1,t2,...] [--sheet]
"""
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "reels", "skilltree"))
sys.path.insert(0, os.path.join(ROOT, "reels", "feels_ep03"))
import skilltree as ST                              # front-facing bank world + the whole engine through expanded.py
from skilltree import X, V, F, C, P2, E, A, Camera, W, H, S, ease, lerp, grade, front, rod2d, bushes
import fwtitle as TT
import teaser as TZ
from walkrig import Proj

FPS = 30
DUR = 28.0
OUT = os.path.join(ROOT, "library", "reels", "feels_ep02")
SHOTS = [(0.0, 3.5), (3.5, 5.4), (5.4, 7.0), (7.0, 10.2), (10.2, 11.7), (11.7, 13.1), (13.1, 14.6), (14.6, 18.6),
         (18.6, 24.6), (24.6, 28.0)]
TITLE = ["what fishing feels like", "when you get skunked."]


def pace(t, a, b):
    return ease((t - a) / max(1e-6, b - a))


# ================================================================== the front-facing bank, any time of day
def sky_dawn(cam):
    a = V.grad(W, H, [(0, (70, 92, 140)), (0.3, (190, 160, 170)), (0.48, (246, 196, 160)), (0.55, (236, 214, 190)), (1, (236, 214, 190))])
    V.glow(a, 120, cam.hor - 40, 240, (255, 210, 160), 0.7, 1.5)
    for base, amp, sd, top, bot in [(cam.hor - 58, 14, 301, (150, 140, 160), (138, 130, 150)), (cam.hor - 22, 8, 302, (96, 104, 110), (86, 96, 100))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 200, 150), rim_k=0.3)
    return a


def sky_day(cam, u):
    """u: 0 = late morning, 1 = early afternoon (time-lapse)."""
    top = np.array((96, 150, 214)) * (1 - u) + np.array((80, 140, 210)) * u
    a = V.grad(W, H, [(0, tuple(top)), (0.35, (160, 200, 228)), (0.52, (218, 228, 222)), (1, (218, 228, 222))])
    V.glow(a, int(lerp(120, 420, u)), int(cam.hor - 260 + 60 * abs(u - 0.5)), 200, (255, 250, 230), 0.4, 1.6)
    for base, amp, sd, top_, bot in [(cam.hor - 60, 16, 231, (140, 160, 170), (128, 150, 160)), (cam.hor - 24, 8, 232, (96, 124, 104), (86, 114, 94))]:
        V.ridge(a, base, amp, sd, top_, bot)
    return a


def sky_late(cam):
    a = V.grad(W, H, [(0, (110, 130, 180)), (0.32, (230, 180, 140)), (0.5, (255, 186, 120)), (1, (255, 186, 120))])
    V.glow(a, 470, cam.hor - 70, 260, (255, 200, 130), 0.75, 1.5)
    for base, amp, sd, top, bot in [(cam.hor - 60, 16, 231, (160, 130, 130), (146, 118, 118)), (cam.hor - 24, 8, 232, (100, 96, 70), (86, 86, 60))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 200, 140), rim_k=0.4)
    return a


def bank(cam, t, sky, fog, tint=None, tree_style="summer", mist=None, cloud_t=None):
    bd = sky(cam)
    if cloud_t is not None:
        ci = V.to_img(bd).convert("RGBA")
        clouds(ci, cloud_t, 420, alpha=190)
        bd = np.asarray(ci.convert("RGB")).astype(np.float32)
    a = bd.copy()
    X.render_ground_fog(a, cam, ST.GR_SUMMER, t, ST.bank_water({"a": bd, "hor": cam.hor}), fogcol=fog, start=6, span=50)
    if tint is not None:
        a = a * (1 - tint[1]) + np.array(tint[0]) * tint[1]
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    for o in sorted(ST.TREES_SUM, key=lambda q: -q[1]):
        X.draw_tree(img, o, cam, tree_style, fog)
    if mist is not None:
        for m in mist:
            img.alpha_composite(m.layer(t))
    return img


CLOUDS = [(float(x), float(y), float(w)) for x, y, w in zip(np.random.default_rng(3).uniform(-300, 900, 9),
                                                            np.random.default_rng(4).uniform(40, 300, 9),
                                                            np.random.default_rng(5).uniform(60, 150, 9))]


def clouds(img, t, speed, shade=(255, 255, 255), alpha=200):
    d = ImageDraw.Draw(img, "RGBA")
    for x0, y, w in CLOUDS:
        x = (x0 + t * speed) % (W + 400) - 200
        for k in range(5):
            cx = x + (k - 2) * w * 0.3
            r = w * (0.28 + 0.12 * np.sin(k * 1.7))
            d.ellipse([cx - r, y - r * 0.55, cx + r, y + r * 0.4], fill=shade + (alpha,))
        d.rectangle([x - w * 0.6, y, x + w * 0.6, y + w * 0.12], fill=shade + (alpha,))


def birds(img, t, seed=1, n=3, y0=150, speed=40, col=(30, 26, 30)):
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = (rng.uniform(0, W) + t * speed * (0.8 + 0.4 * k)) % (W + 60) - 30
        y = y0 + rng.uniform(-40, 40) + np.sin(t * 1.5 + k) * 6
        f = int(t * 6 + k) % 2
        d.line([(x - 5, y - 2 * f), (x, y), (x + 5, y - 2 * f)], fill=col, width=1)


def shadow_dir(img, cam, X_, Z, length, ang, w):
    """A cast shadow lying on the ground from the feet, swinging with the sun (time-lapse)."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    sx, gy = cam.sx(X_, Z), cam.sy(0, Z)
    ex, ey = sx + np.cos(ang) * length, gy - np.sin(ang) * length * 0.25
    for k in range(10):
        q = k / 9
        px, py = sx + (ex - sx) * q, gy + (ey - gy) * q
        r = w * (1 - 0.4 * q)
        d.ellipse([px - r, py - r * 0.3, px + r, py + r * 0.3], fill=(20, 22, 30, 60))
    img.alpha_composite(lay)


def breathe_front(img, cam, name, X_, Z, t, **kw):
    """front() plus breathing: a one-pixel lift of the torso on the in-breath (feet stay planted)."""
    lift = kw.pop("lift", 0.0) + (1 if np.sin(2 * np.pi * t / 3.2 + X_ * 3) > 0.4 else 0)
    return front(img, cam, name, X_, Z, t, lift=lift, **kw)


# ================================================================== 01 optimism (dawn)
MIST1 = V.Mist(W, H, 41, (250, 236, 222), 0.5, (590, 760), cell=40, speed=8)


def s01(t):
    cam = Camera(x=-0.1 + 0.25 * pace(t, 0, 3.5), z=0.2 + 0.2 * pace(t, 0, 3.5), h=1.15, f=400, hor=520)
    img = bank(cam, t, sky_dawn, (236, 214, 190), tint=((255, 200, 160), 0.12), tree_style="dawn", mist=[MIST1])
    birds(img, t, 2, 3, 200, 30)
    bushes(img, cam, t, 71)
    # Brody: rummaging in the tackle box, then up with a fist pump, grinning at the water
    bp = "brody_gear_open" if t < 1.55 else ("brody_pump" if t < 2.5 else "brody_agree")
    rum = int(round(np.sin(t * 12))) if t < 1.55 else 0
    lift = 6 * max(0.0, 1 - abs(t - 1.75) / 0.2) if 1.55 <= t < 2.0 else 0
    breathe_front(img, cam, bp, -0.6, 3.1, t, lift=lift + rum * 0.5, key=(255, 214, 170))
    # Cal: rod in hand, checks the float, then points out the pool - today's the day
    cp = "cal_idle" if t < 1.25 else ("cal_talk_a" if t < 2.6 else "cal_nod")
    h = breathe_front(img, cam, cp, 0.65, 3.35, t, key=(255, 214, 170), flip=(cp == "cal_talk_a"))
    k = S * (cam.f / 340) * (2.6 / (3.35 - cam.z))
    if cp == "cal_idle" and h:
        hx, hy, _ = h
        tip = (hx + 26 * k, hy - 104 * k)
        fl = (tip[0] + np.sin(t * 2.4) * 3, tip[1] + 34 * k)
        rod2d(img, (hx, hy), tip, line_to=fl, k=k)
        E.float_sprite(img, fl[0], fl[1] + 10, 7)                         # float dangling from the tip
    else:
        sx, gy = cam.sx(0.65, 3.35), cam.sy(0, 3.35)
        rod2d(img, (sx + 24 * k, gy - 38 * k), (sx + 50 * k, gy - 168 * k), k=k)       # rod resting on his shoulder
    return img


def tx01(img, t):
    return TT.title(img, TITLE, 1 - pace(t, 3.0, 3.45))


# ================================================================== 02a side-profile cast, backlit
CALC = {"hood": (139, 125, 130), "pants": (52, 54, 62), "boot": (90, 70, 54), "skin": (226, 160, 116), "cap": (128, 126, 132),
        "pack": (30, 30, 34), "zip": (240, 130, 50), "hair": (44, 34, 30)}


def cast_keys(t):
    """Rod angle (deg above horizontal, forward), hand offset from the shoulder (m), torso lean (deg), heel lift."""
    keys = [(0.0, 42, (0.26, -0.14), 0, 0), (0.30, 42, (0.26, -0.14), 0, 0), (0.62, 112, (0.08, 0.12), -6, 0),
            (0.74, 118, (0.06, 0.14), -7, 0), (1.04, 22, (0.34, 0.0), 10, 1), (1.30, 12, (0.36, -0.1), 8, 0.6),
            (1.9, 14, (0.34, -0.12), 4, 0.2)]
    for (t0, r0, h0, l0, e0), (t1, r1, h1, l1, e1) in zip(keys, keys[1:]):
        if t <= t1:
            u = ease((t - t0) / (t1 - t0))
            return r0 + (r1 - r0) * u, (h0[0] + (h1[0] - h0[0]) * u, h0[1] + (h1[1] - h0[1]) * u), l0 + (l1 - l0) * u, e0 + (e1 - e0) * u
    return keys[-1][1], keys[-1][2], keys[-1][3], keys[-1][4]


def caster(img, foot, ppm, t, sun_x):
    """Cal in profile facing right, articulated: legs, torso lean, casting arm, line hand, head and cap.
    Backlit: colours held low, a warm rim on the edges that face the sun. Returns (hand px, rod angle)."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    fx, fy = foot
    R, hoff, lean, heel = cast_keys(t)
    P = lambda x, y: (fx + x * ppm, fy - y * ppm)
    li = np.radians(lean)
    hip = (0.0, 0.62)
    sh = (hip[0] + np.sin(li) * 0.42, hip[1] + np.cos(li) * 0.42)
    k = 0.58
    col = {n: tuple(int(c * k) for c in v) for n, v in CALC.items()}

    def limb(a, b, w, c):
        d.line([P(*a), P(*b)], fill=c + (255,), width=max(2, int(w * ppm)))
        for p in (a, b):
            x, y = P(*p)
            r = w * ppm / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,))
    # legs: back leg straight-ish, front knee flexes on the drive; back heel lifts
    back_foot, front_foot = (-0.20, 0.0 + 0.05 * heel), (0.22, 0.0)
    kb = (-0.10 + 0.05 * heel, 0.32)
    kf = (0.15 + 0.04 * max(0, lean) / 10, 0.32 - 0.03 * max(0, lean) / 10)
    for a_, b_, c_ in ((hip, kb, col["pants"]), (kb, back_foot, col["pants"]), (hip, kf, col["pants"]), (kf, front_foot, col["pants"])):
        limb(a_, b_, 0.17, c_)
    for fo in (back_foot, front_foot):
        x, y = P(*fo)
        d.rectangle([x - 0.06 * ppm, y - 0.06 * ppm, x + 0.14 * ppm, y + 2], fill=col["boot"] + (255,))
    # torso (hoodie), hood bump at the back of the neck
    tors = [P(hip[0] - 0.19, hip[1] - 0.06), P(hip[0] + 0.19, hip[1] - 0.06), P(sh[0] + 0.17, sh[1]), P(sh[0] - 0.19, sh[1] + 0.02)]
    d.polygon(tors, fill=col["hood"] + (255,))
    hx_, hy_ = P(sh[0] - 0.12, sh[1] + 0.04)
    d.ellipse([hx_ - 0.08 * ppm, hy_ - 0.07 * ppm, hx_ + 0.06 * ppm, hy_ + 0.05 * ppm], fill=col["hood"] + (255,))
    # the hip pack, worn at the front of the waist, an orange zipper pull catching the light
    px_, py_ = P(hip[0] + 0.19, hip[1] + 0.0)
    d.rounded_rectangle([px_ - 0.05 * ppm, py_ - 0.08 * ppm, px_ + 0.1 * ppm, py_ + 0.08 * ppm], 3, fill=col["pack"] + (255,))
    d.rectangle([px_ + 0.06 * ppm, py_ - 0.04 * ppm, px_ + 0.09 * ppm, py_ + 0.01 * ppm], fill=CALC["zip"] + (255,))
    # line hand (far arm) at the hip, holding the line
    lh = (hip[0] + 0.22, hip[1] + 0.06 + 0.02 * np.sin(t * 2))
    limb(sh, ((sh[0] + lh[0]) / 2 + 0.02, (sh[1] + lh[1]) / 2 - 0.06), 0.13, tuple(int(c * 0.8) for c in col["hood"]))
    limb(((sh[0] + lh[0]) / 2 + 0.02, (sh[1] + lh[1]) / 2 - 0.06), lh, 0.11, tuple(int(c * 0.8) for c in col["hood"]))
    # head and cap (brim forward), profile nose
    hc = (sh[0] + 0.03, sh[1] + 0.25)
    x, y = P(*hc)
    r = 0.2 * ppm
    d.ellipse([x - r, y - r, x + r, y + r], fill=col["skin"] + (255,))
    d.chord([x - r * 1.05, y - r * 1.15, x + r * 1.05, y + r * 0.6], 180, 360, fill=col["cap"] + (255,))
    d.rectangle([x, y - r * 0.32, x + r * 1.55, y - r * 0.12], fill=col["cap"] + (255,))
    d.polygon([(x + r * 0.95, y + r * 0.05), (x + r * 1.18, y + r * 0.22), (x + r * 0.92, y + r * 0.32)], fill=col["skin"] + (255,))
    d.rectangle([x - r * 1.0, y - r * 0.1, x - r * 0.5, y + r * 0.5], fill=col["hair"] + (255,))
    # casting arm (near side): shoulder -> elbow -> hand
    hand = (sh[0] + hoff[0], sh[1] + hoff[1])
    el = ((sh[0] + hand[0]) / 2 - 0.05, (sh[1] + hand[1]) / 2 - 0.07)
    limb(sh, el, 0.14, col["hood"])
    limb(el, hand, 0.12, col["hood"])
    hpx = P(*hand)
    d.ellipse([hpx[0] - 0.065 * ppm, hpx[1] - 0.065 * ppm, hpx[0] + 0.065 * ppm, hpx[1] + 0.065 * ppm], fill=col["skin"] + (255,))
    # rim light from the sun side
    a = np.array(lay)
    m = a[..., 3] > 0
    dx = 2 if sun_x > fx else -2
    edge = m & ~np.roll(m, dx, axis=1) | (m & ~np.roll(m, 2, axis=0))
    a[edge, :3] = (a[edge, :3] * 0.3 + np.array([255, 196, 136]) * 0.7).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a))
    return hpx, R


def side_rod(img, hand, R, L, bend, line_pts=None):
    d = ImageDraw.Draw(img, "RGBA")
    ra = np.radians(R)
    pts = []
    for s in np.linspace(0, 1, 26):
        off = bend * L * 0.18 * s ** 2
        x = hand[0] + np.cos(ra) * L * s + np.sin(ra) * off
        y = hand[1] - np.sin(ra) * L * s + np.cos(ra) * off
        pts.append((x, y))
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(16, 12, 14, 255), width=max(1, int(round(4 - 3 * i / 25))))
    d.line(pts[0:4], fill=(70, 50, 40, 255), width=4)
    for p in pts[3:22]:
        if np.random.default_rng(abs(int(p[0]))).random() < 0.25:
            d.point(p, fill=(255, 200, 140, 255))
    if line_pts:
        d.line([pts[-1]] + line_pts, fill=(255, 240, 216, 210))
    return pts[-1]


def s02a(t):
    cam = Camera(x=0.6 + 0.12 * t, z=1.0, h=1.7, f=330, hor=520)
    img = E.river_scene(cam, t + 30, sunset=False, far_seed=23)
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    a = a * 0.8 + np.array([255, 190, 140]) * 0.2                         # first light: warm, low sun
    V.glow(a, 400, cam.hor - 40, 220, (255, 210, 160), 0.6, 1.5)
    img = V.to_img(a).convert("RGBA")
    Zc, Xc = 3.55, -0.3
    dist = Zc - cam.z
    ppm = cam.f / dist
    foot = (cam.sx(Xc, Zc), cam.sy(0, Zc))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([foot[0] - 0.45 * ppm, foot[1] - 3, foot[0] + 0.55 * ppm, foot[1] + 4], fill=(30, 16, 20, 140))
    hand, R = caster(img, foot, ppm, t, 330)
    L = 2.6 * ppm
    land = (cam.sx(3.4, 7.2), cam.sy(0, 7.2))
    load = max(0.0, 1 - abs(t - 0.72) / 0.12) * -0.6 + max(0.0, 1 - abs(t - 1.0) / 0.12) * 0.7
    tip_guess = (hand[0] + np.cos(np.radians(R)) * L, hand[1] - np.sin(np.radians(R)) * L)
    if t < 0.3:                                                             # ready: float hanging below the tip
        lp = [(tip_guess[0] + 4, tip_guess[1] + 0.9 * ppm)]
        tip = side_rod(img, hand, R, L, 0, lp)
        E.float_sprite(img, lp[0][0], lp[0][1] + 8, 8)
    elif t < 1.0:                                                           # back cast: the line trails behind in a loop
        q = pace(t, 0.3, 0.9)
        tx, ty = tip_guess
        lp = [(tx - 20 * q - 60 * q * s, ty + 20 * (1 - q) + 30 * np.sin(np.pi * s) * (1 - q) - 10 * s) for s in np.linspace(0, 1, 10)]
        tip = side_rod(img, hand, R, L, load, lp)
        E.float_sprite(img, lp[-1][0], lp[-1][1] + 6, 8)
    elif t < 1.45:                                                          # forward: the loop unrolls and the float flies
        q = pace(t, 1.0, 1.45)
        tip = side_rod(img, hand, R, L, load)
        fx = tip[0] + (land[0] - tip[0]) * q
        fy = tip[1] + (land[1] - tip[1]) * q - np.sin(np.pi * q) * 80
        mid = ((tip[0] + fx) / 2, (tip[1] + fy) / 2 - 20 * (1 - q))
        ImageDraw.Draw(img, "RGBA").line([tip, mid, (fx, fy)], fill=(255, 240, 216, 210))
        E.float_sprite(img, fx, fy, 7)
    else:                                                                   # landed: line lies to the float, drifting
        q = t - 1.45
        fx, fy = land[0] + q * 14, land[1]
        tip = side_rod(img, hand, R, L, 0, [((tip_guess[0] + fx) / 2, (tip_guess[1] + fy) / 2 + 25), (fx, fy - 2)])
        E.float_sprite(img, fx, fy, 7)
        age = q / 0.5
        if age < 1:
            r = 4 + age * 26
            d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(255, 240, 220, int(220 * (1 - age))))
            ST.splash_burst(d, fx, fy, q, 3, n=10, spread=20, up=60, life=0.35)
    return img


# ================================================================== 02b / 04c float level
def float_level(t, seed=17, late=False, x0=2.0, shadow_sweep=False):
    vx = 0.30
    fX = x0 + vx * t
    cam = Camera(x=fX - 0.32 + 0.05 * t, z=8.0, h=0.3, f=340, hor=560)
    keep = P2.depth
    P2.depth = lambda Z: 0.7
    img = E.river_scene(cam, t + seed, rocks=False, far_seed=seed, sunset=late)
    P2.depth = keep
    if not late:
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        a = a * 0.86 + np.array([255, 220, 180]) * 0.14
        img = V.to_img(a).convert("RGBA")
    if shadow_sweep:                                                        # tree shadows sliding across the water (time-lapse)
        lay = Image.new("RGBA", img.size)
        ld = ImageDraw.Draw(lay)
        for k in range(4):
            x = (k * 210 - t * 260) % (W + 400) - 200
            ld.polygon([(x, 560), (x + 120, 560), (x + 260, 960), (x + 60, 960)], fill=(20, 16, 30, 45))
        img.alpha_composite(lay)
    Zf = cam.z + 1.15
    sx, sy = cam.sx(fX, Zf), cam.sy(0, Zf)
    bob = np.sin(t * 2.6) * 1.2 + np.sin(t * 5.1) * 0.5
    size = 0.16 * cam.f / (Zf - cam.z)
    lay = Image.new("RGBA", img.size)
    ImageDraw.Draw(lay).line([(sx, sy - size + bob), (sx - 170, -40)], fill=(250, 246, 236, 150))
    img.alpha_composite(lay)
    refl = Image.new("RGBA", img.size)
    ImageDraw.Draw(refl).rectangle([sx - size * 0.08, sy + 2, sx + size * 0.08, sy + 2 + size * 0.7], fill=(243, 233, 210, 70))
    img.alpha_composite(refl)
    E.float_sprite(img, sx, sy + bob, size, sink=0.0, lean=0.06)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(3):
        age = (t * 0.8 + k / 3) % 1
        r = size * 0.25 + age * size * 1.6
        d.ellipse([sx - r + age * 12, sy - r * 0.22 + bob, sx + r + age * 12, sy + r * 0.22 + bob], outline=(240, 246, 244, int(150 * (1 - age))))
    lx = sx + 140 - t * 30 + np.sin(t) * 6                                  # a leaf drifting past faster than the float
    ly = sy + 26 + np.sin(t * 2) * 2
    d.polygon([(lx - 7, ly), (lx, ly - 3), (lx + 7, ly), (lx, ly + 3)], fill=(150, 120, 50, 230))
    return img


def s02b(t):
    return float_level(t, 17, False, 2.0)


# ================================================================== 03 the bead change (close-up, 2x canvas)
CW, CH = 270, 480
BEADS = [(244, 178, 140), (240, 120, 70), (236, 110, 140), (190, 220, 60), (210, 60, 50), (250, 200, 120), (255, 150, 170), (230, 90, 40),
         (170, 200, 90), (250, 230, 180), (220, 140, 60), (240, 160, 200)]
SLOTS = [(52 + (i % 4) * 46, 214 + (i // 4) * 50) for i in range(12)]


@lru_cache(None)
def gravel_box():
    a = np.zeros((CH, CW, 3), np.float32)
    n = V.noise2d(CW, CH, 61, cell=10, octaves=2)
    a[:] = np.stack([118 + 30 * n, 110 + 26 * n, 94 + 20 * n], -1)
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(62)
    for i in range(700):
        x, y, r = rng.uniform(0, CW), rng.uniform(0, CH), rng.uniform(2, 7)
        c = [(150, 140, 120), (120, 112, 98), (170, 160, 138), (100, 98, 92)][i % 4]
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=tuple(int(v * 0.8) for v in c))
        d.ellipse([x - r, y - r * 0.7, x + r * 0.5, y], fill=c)
    d.rectangle([24, 186, 246, 372], fill=(70, 76, 84), outline=(20, 22, 26))      # tackle box tray
    d.rectangle([28, 190, 242, 368], fill=(150, 170, 178))
    for i, (x, y) in enumerate(SLOTS):
        d.rectangle([x - 20, y - 22, x + 20, y + 22], fill=(196, 212, 216), outline=(110, 126, 134))
        for j in range(5):                                                  # beads in each compartment
            bx, by = x - 10 + (j % 3) * 9, y - 8 + (j // 3) * 12
            d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=BEADS[i], outline=tuple(int(v * 0.55) for v in BEADS[i]))
            d.point((bx - 1, by - 2), fill=(255, 255, 255))
    d.rectangle([24, 96, 246, 182], fill=(80, 86, 94), outline=(20, 22, 26))       # the lid, flipped open
    d.rectangle([30, 102, 240, 176], fill=(176, 190, 196))
    for k, c in enumerate([(236, 110, 140), (240, 120, 70), (250, 200, 120), (210, 60, 50)]):   # four beads already tried today
        bx, by = 60 + k * 22, 140
        d.ellipse([bx - 6, by - 6, bx + 6, by + 6], fill=c, outline=tuple(int(v * 0.55) for v in c))
        d.point((bx - 2, by - 3), fill=(255, 255, 255))
    return img


def s03(t):
    img = gravel_box().copy()
    d = ImageDraw.Draw(img, "RGBA")
    # the line comes down from the float (top left) to his fingers; a bead pegged on it
    old, new = BEADS[0], BEADS[3]
    line_top = (40, -10)
    if t < 1.0:                                                             # slide the old bead off, drop it on the lid
        q = pace(t, 0.15, 0.8)
        lhx, lhy = 150, 120 - 10 * q
        bead = (lerp(150, 148, q), lerp(150, 150, q) + 40 * q)
        if t > 0.8:
            q2 = pace(t, 0.8, 1.0)
            bead = (lerp(148, 148, q2), lerp(190, 140, q2))
        rhx, rhy = bead[0] + 12, bead[1] + 8
        bead_col = old
    elif t < 2.1:                                                           # hover... this one? no... this one
        pts = [(1.0, 160, 300), (1.35, 98, 214), (1.6, 190, 264), (1.85, 144, 264), (2.1, 144, 264)]
        rhx, rhy = ST.lerp(0, 0, 0), 0
        for (t0, x0, y0), (t1, x1, y1) in zip(pts, pts[1:]):
            if t <= t1:
                u = ease((t - t0) / (t1 - t0))
                rhx, rhy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                break
        lhx, lhy = 150, 110
        bead = None
        bead_col = None
    else:                                                                   # thread the new bead up to the peg
        q = pace(t, 2.1, 2.7)
        bead = (lerp(144, 150, q), lerp(264, 150, q))
        rhx, rhy = bead[0] + 12, bead[1] + 8
        if t > 2.75:                                                        # a satisfied double tap: this is the one
            tap = max(0.0, np.sin((t - 2.75) * 18)) * (t < 3.1)
            rhx, rhy = rhx + 6, rhy - 10 + 5 * tap
        lhx, lhy = 150, 110
        bead_col = new
    # the old bead joins the "tried" row on the lid
    if t >= 1.0:
        d.ellipse([148 - 6, 134, 148 + 6, 146], fill=old, outline=tuple(int(v * 0.55) for v in old))
        d.point((146, 137), fill=(255, 255, 255))
    if 2.1 <= t < 2.4 or t < 0:                                             # the chartreuse slot is one bead lighter
        pass
    d.line([line_top, (lhx, lhy), (150, 160), (150, 186)], fill=(250, 246, 236, 220))
    d.line([(150, 186), (152, 200)], fill=(140, 140, 150, 255), width=2)   # hook shank
    d.arc([144, 196, 160, 212], 0, 200, fill=(140, 140, 150, 255), width=2)
    if bead is not None:
        bx, by = bead
        d.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=bead_col, outline=tuple(int(v * 0.55) for v in bead_col))
        d.point((bx - 2, by - 3), fill=(255, 255, 255))
    if t > 2.75:                                                            # a little glint: this is the one
        g = (t - 2.75) / 0.4
        if g < 1:
            r = 4 + g * 10
            d.line([(150 - r, 150), (150 + r, 150)], fill=(255, 255, 220, int(255 * (1 - g))))
            d.line([(150, 150 - r), (150, 150 + r)], fill=(255, 255, 220, int(255 * (1 - g))))
    X.hand_lr(d, lhx, lhy, side=1, pinch=1.0, sleeve=(236, 170, 40), from_xy=(lhx - 60, -40), k=1.5)
    X.hand_lr(d, rhx, rhy, side=-1, pinch=0.9, sleeve=(236, 170, 40), from_xy=(rhx + 70, -40), k=1.5)
    return img.resize((W, H), Image.NEAREST)


# ================================================================== 04a time-lapse on the bank
def s04a(t):
    u = t / 1.5
    cam = Camera(x=0.1, z=0.25, h=1.2, f=380, hor=520)
    img = bank(cam, t * 8, lambda c: sky_day(c, u), (218, 228, 222), cloud_t=t)
    bushes(img, cam, t, 81)
    ang = np.radians(lerp(160, 20, u))                                      # the sun swings, so do the shadows
    for X_, Z in ((-0.55, 3.0), (0.65, 3.2)):
        shadow_dir(img, cam, X_, Z, 70, ang, 18)
    step = int(t * 4)                                                       # time-lapse: the poses jump on
    cps = ["cal_idle", "cal_think", "cal_arms_crossed", "cal_idle", "cal_think", "cal_idle"]
    bps = ["brody_idle", "brody_think", "brody_agree", "brody_think", "brody_idle", "brody_think"]
    cp, bp = cps[step % 6], bps[step % 6]
    hb = front(img, cam, bp, -0.55, 3.0, t, key=(255, 236, 210))
    hc = front(img, cam, cp, 0.65, 3.2, t, key=(255, 236, 210), flip=True)
    for h, fX, ph in ((hb, -1.0, 0.0), (hc, 0.1, 1.3)):
        if h:
            hx, hy, k = h
            fx, fy = cam.sx(fX + (t * 3 + ph) % 1.4 - 0.7, 1.4), cam.sy(0, 1.4)
            rod2d(img, (hx, hy), (hx - 40 * k, hy - 80 * k), line_to=(fx, fy - 2), sag=8, k=k, line_alpha=150)
            E.float_sprite(img, fx, fy, 7)
    return img


# ================================================================== 04b Brody mid-cast, side-tracking at a new run
BRODY_CAST = None


def s04b(t):
    cam = Camera(x=-1.0 + 0.9 * t, z=0.5, h=1.6, f=320, hor=520)
    img = E.river_scene(cam, t + 40, far_seed=29)
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    a = a * 0.9 + np.array([255, 236, 200]) * 0.1
    img = V.to_img(a).convert("RGBA")
    spr = A.sprite("brody_cast")
    k = 3.0
    im = spr.resize((int(spr.width * k), int(spr.height * k)), Image.NEAREST)
    im = P2.light_char(im, t, "brody", key=(255, 226, 180), dapple=False)
    bob = int(round(np.sin(t * 3) * 2))
    x = int(60 - 50 * t)                                                    # he is nearer than the river: moves faster
    img.alpha_composite(im, (x, H - im.height + 30 + bob))
    d = ImageDraw.Draw(img, "RGBA")
    for kk in range(10):                                                    # grass at his knees, near the lens
        gx = (kk * 70 - t * 260) % (W + 80) - 40
        d.polygon([(gx - 6, H + 2), (gx + 6, H + 2), (gx + 14 + np.sin(t * 3 + kk) * 4, H - 90 - kk % 3 * 30)], fill=(30, 46, 30, 255))
    return img


def s04c(t):
    return float_level(t, 33, True, 4.0, shadow_sweep=True)


# ================================================================== 05 accepting defeat
def net_glow(img, c, rx, ry):
    """Backlit mesh: the empty net catches the low sun so it reads against the trees."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=(255, 226, 180, 70))
    for k in range(-4, 5):                                                  # mesh squares across the hoop, lit
        x = c[0] + k * rx / 5
        d.line([(x, c[1] - ry * 0.95), (x, c[1] + ry * 0.95 + ry * 1.2)], fill=(255, 236, 200, 90))
    for k in range(1, 5):
        y = c[1] - ry + k * ry * 0.5
        d.line([(c[0] - rx * 0.9, y), (c[0] + rx * 0.9, y)], fill=(255, 236, 200, 90))
    d.ellipse([c[0] - rx - 2, c[1] - ry - 2, c[0] + rx + 2, c[1] + ry + 2], outline=(255, 210, 150, 230), width=2)
    img.alpha_composite(lay)


def s05(t):
    cam = Camera(x=0.05, z=0.3 + 0.12 * pace(t, 0, 4), h=1.2, f=400, hor=520)
    img = bank(cam, t + 60, sky_late, (255, 196, 140), tint=((255, 160, 100), 0.26), tree_style="gold")
    bushes(img, cam, t, 91)
    for X_, Z in ((-0.55, 3.05), (0.65, 3.35)):
        shadow_dir(img, cam, X_, Z, 120, np.radians(165), 20)               # long late shadows
    # Brody and the empty net
    bp = "brody_idle" if t < 1.7 else ("brody_think" if t < 3.0 else "brody_agree")
    slump = 2 if 1.4 < t < 3.0 else 0
    hb = front(img, cam, bp, -0.55, 3.05, t, lift=-slump, key=(255, 200, 150))
    kb = S * (cam.f / 340) * (2.6 / (3.05 - cam.z))
    sxb, gyb = cam.sx(-0.55, 3.05), cam.sy(0, 3.05)
    if t < 1.9:                                                             # the net: up to look into it, then down
        up_ = pace(t, 0.1, 0.6) * (1 - pace(t, 1.3, 1.9))
        hc = (sxb + 46 * kb, gyb - (60 + 40 * up_) * kb)
        tilt = 0.25 + 0.6 * up_
        net_glow(img, hc, 40 * kb, 40 * kb * tilt)
        C.landing_net(img, hc, 40 * kb, 40 * kb * tilt, (sxb + 16 * kb, gyb - 44 * kb), sag=0.35 + 0.3 * up_, t=t)
    else:
        net_glow(img, (sxb + 40 * kb, gyb - 22 * kb), 34 * kb, 10 * kb)
        C.landing_net(img, (sxb + 40 * kb, gyb - 22 * kb), 34 * kb, 10 * kb, (sxb + 18 * kb, gyb - 56 * kb), sag=0.2, t=t)
    # Cal reels up, breaks the rod down, looks over, points up to the overlook
    cp = "cal_idle" if t < 1.9 else ("cal_nod" if t < 2.4 else "cal_point")
    hc_ = front(img, cam, cp, 0.65, 3.35, t, key=(255, 200, 150), flip=(cp == "cal_point"))
    kc = S * (cam.f / 340) * (2.6 / (3.35 - cam.z))
    if cp == "cal_idle" and hc_:
        hx, hy, _ = hc_
        two = t > 1.2                                                      # rod broken down into two pieces
        L = 104 if not two else 54
        tip = (hx + 24 * kc, hy - L * kc)
        reel = pace(t, 0.0, 0.9)
        fl = (tip[0] + 2, tip[1] + (60 - 52 * reel) * kc) if not two else None
        rod2d(img, (hx, hy), tip, line_to=fl, k=kc)
        if fl:
            E.float_sprite(img, fl[0], fl[1] + 6, 7)
        if two:
            rod2d(img, (hx + 6 * kc, hy + 2), (hx + 30 * kc, hy - 52 * kc), k=kc, reel=False)
    else:
        sxc, gyc = cam.sx(0.65, 3.35), cam.sy(0, 3.35)
        rod2d(img, (sxc + 22 * kc, gyc - 40 * kc), (sxc + 34 * kc, gyc - 110 * kc), k=kc)
    for k_ in range(int(t * 3)):                                            # gnats in the low sun
        pass
    ST.U  # noqa
    m = C.Motes(W, H, 40, 7)
    m.draw(img, t, col=(255, 230, 170), alpha=150, flow=(6, -2), box=(0, 300, W, 760))
    return img


# ================================================================== 06 the real reason: the overlook
@lru_cache(None)
def vista_layers():
    """Painted valley (sky, far ridges, valley forest, mid slopes) drawn once, larger than the frame."""
    Wb, Hb = W + 80, H + 300
    sky = V.grad(Wb, Hb, [(0, (64, 52, 110)), (0.2, (170, 90, 120)), (0.36, (250, 150, 100)), (0.46, (255, 206, 130)), (1, (255, 206, 130))])
    V.glow(sky, 330, 470, 320, (255, 200, 130), 0.8, 1.4)
    V.glow(sky, 330, 470, 30, (255, 244, 210), 1.0, 1.0)
    far = np.zeros_like(sky)
    far[:] = sky
    V.ridge(far, 470, 26, 501, (176, 110, 130), (150, 96, 120), rim=(255, 196, 140), rim_k=0.4)
    V.ridge(far, 505, 18, 502, (120, 76, 100), (104, 66, 90), rim=(255, 180, 130), rim_k=0.3)
    valley = np.zeros_like(sky)
    valley[:] = 0
    return Image.fromarray(sky.clip(0, 255).astype(np.uint8)), Image.fromarray(far.clip(0, 255).astype(np.uint8))


def river_ribbon(img, t, oy, scale=1.0):
    """The river far below, winding from the horizon toward the lower left, carrying the sunset."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    left, right = [], []
    for s in np.linspace(0, 1, 40):
        y = 524 + oy + s ** 1.4 * 420 * scale
        cx = 290 + np.sin(s * 5.0 + 0.6) * (24 + 70 * s)
        w = 7 + 46 * s ** 1.2
        left.append((cx - w, y)); right.append((cx + w, y))
    d.polygon(left + right[::-1], fill=(236, 160, 128, 255))
    d.line(left, fill=(40, 30, 40, 255), width=2)
    d.line(right, fill=(40, 30, 40, 255), width=2)
    for s in np.linspace(0, 1, 40):                                         # reflections shimmer and drift downstream
        y = 524 + oy + s ** 1.4 * 420 * scale
        cx = 290 + np.sin(s * 5.0 + 0.6) * (24 + 70 * s)
        w = 7 + 46 * s ** 1.2
        for k in range(2):
            ph = (t * 0.6 + s * 7 + k * 0.5) % 1
            gx = cx - w + 2 * w * ph
            d.line([(gx - 3 - w * 0.1, y), (gx + 3 + w * 0.1, y)], fill=(255, 244, 214, 200))
    img.alpha_composite(lay)


def slopes(img, oy):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    V.ridge(a, int(560 + oy * 0.9), 30, 511, (52, 50, 56), (44, 40, 48), rim=(255, 170, 120), rim_k=0.25)
    out = V.to_img(a).convert("RGBA")
    return out


ROCK = None


def overlook_rock(w, h):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(9)
    top = [(x, h * 0.18 + np.sin(x * 0.02) * 10 + rng.uniform(-3, 3)) for x in np.linspace(0, w, 30)]
    d.polygon(top + [(w, h), (0, h)], fill=(70, 58, 56, 255))
    a = np.array(im).astype(np.float32)
    v = np.clip((np.arange(h)[:, None] - h * 0.18) / (h * 0.8), 0, 1)
    a[..., :3] *= (1.1 - 0.6 * v)[..., None]
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.line(top, fill=(255, 186, 130, 255), width=2)
    for k in range(18):                                                     # cracks
        x = rng.uniform(0, w)
        y = rng.uniform(h * 0.3, h)
        d.line([(x, y), (x + rng.uniform(-20, 20), y + rng.uniform(10, 40))], fill=(40, 32, 32, 255))
    return im


GRASS6 = [(float(x), float(hh), float(p)) for x, hh, p in zip(np.linspace(-10, 560, 50), np.random.default_rng(15).uniform(16, 50, 50),
                                                              np.random.default_rng(16).uniform(0, 6.28, 50))]
MOTES6 = C.Motes(W, H, 50, 19)


def s06(t):
    sky, far = vista_layers()
    u = pace(t, 0.2, 4.6)                                                   # the crane: up and back
    img = Image.new("RGBA", (W, H))
    co = int(120 + 40 * u)                                                  # crop offset: the sky drifts as we lift
    img.paste(far.crop((40, co, 40 + W, co + H)).convert("RGBA"), (0, 0))
    hz = 505 - co                                                           # foot of the far ridges on screen
    oy_r = int(lerp(60, 0, u))
    a_ = np.asarray(img.convert("RGB")).astype(np.float32)                  # the valley floor, hazy, just under the ridges
    V.ridge(a_, hz + 14 + oy_r, 10, 511, (92, 66, 92), (70, 52, 76), rim=(255, 170, 130), rim_k=0.2)
    img = V.to_img(a_).convert("RGBA")
    river_ribbon(img, t, hz + 16 + oy_r - 524, 1.0)
    birds(img, t, 6, 3, 380, 22, col=(40, 24, 30))
    mist = V.Mist(W, H, 61, (255, 214, 180), 0.3, (hz + 30, hz + 160), cell=50, speed=7)
    img.alpha_composite(mist.layer(t))
    # foreground: the rocks they sit on, and them; they sink in frame as the camera rises
    sc = lerp(1.35, 1.0, u)
    fg_y = int(lerp(560, 700, u))
    rw, rh = int(W * 1.3 * sc), int(420 * sc)
    rock = overlook_rock(rw, rh)
    rx = int(W / 2 - rw / 2)
    img.alpha_composite(rock, (rx, fg_y))
    seat_y = fg_y + int(rh * 0.2)
    laugh = 2.4 < t < 3.3
    for who, xoff, spr, ph, hr in [("brody", 40, E.BRO_SEAT, 0.4, int(68 * S)), ("cal", -40, E.CAL_SEAT, 0.0, int(56 * S))]:
        fr = E.seat_frame(spr, t, ph, hr)
        if laugh:                                                           # shoulders shaking with a laugh
            sh = 1 if int(t * 12 + ph * 3) % 2 else 0
            a = np.array(fr)
            cut = int(a.shape[0] * 0.75)
            a2 = a.copy()
            a2[:cut - sh] = a[sh:cut]
            fr = Image.fromarray(a2)
        k = 1.25 * sc
        fr = fr.resize((max(1, int(fr.width * k)), max(1, int(fr.height * k))), Image.NEAREST)
        lean = 4 if (who == "brody" and laugh) else (-2 if who == "cal" and laugh else 0)
        if lean:
            fr = fr.rotate(lean, resample=Image.NEAREST, center=(fr.width / 2, fr.height))
        fr = P2.light_char(fr, t, who, key=(255, 170, 110), dapple=False)
        a = np.array(fr).astype(np.float32)
        a[..., :3] = a[..., :3] * 0.62 + np.array([255, 150, 100]) * 0.12 * (a[..., 3:4] > 0)
        img.alpha_composite(V.to_img(a), (int(W / 2 + xoff * sc - fr.width / 2), int(seat_y - fr.height + 8 * sc)))
    d = ImageDraw.Draw(img)
    for x, hh, ph in GRASS6:                                                # grass on the rock, swaying in the evening air
        gx = W / 2 + (x - W / 2) * sc
        gy = fg_y + rh * 0.2 + 6
        if int(ph * 10) % 3 == 0:
            continue
        sw = np.sin(t * 1.3 + ph) * 3 + (ph - 3) * 3
        hh2 = hh * 0.6
        d.line([(gx, gy), (gx + sw * 0.5, gy - hh2 * 0.5 * sc), (gx + sw, gy - hh2 * sc)], fill=(40, 26, 24), width=2)
        d.point((gx + sw, gy - hh2 * sc), fill=(255, 190, 130))
    MOTES6.draw(img, t, col=(255, 220, 160), alpha=170, flow=(5, -3), box=(0, 300, W, 800))
    return img


def tx06(img, t):
    return TT.closing(img, "Still a good day.", pace(t, 3.9, 4.4) * (1 - pace(t, 5.6, 6.0)), y=150)


# ================================================================== 07 the next cast (EP03 footage)
T7_CUT = 2.5


def s07(t):
    if t < T7_CUT:
        return TZ.frame(t)
    img = TZ.frame(2.0 + (t - T7_CUT) * 0.4, show_face=False)              # held: the rod still trembling
    a = np.asarray(img.convert("RGB")).astype(np.float32) * 0.42
    return V.to_img(a).convert("RGBA")


def tx07(img, t):
    return TT.next_card(img, pace(t, T7_CUT, T7_CUT + 0.2), pace(t, T7_CUT + 0.35, T7_CUT + 0.55), y=380)


# ================================================================== assembly
DRAW = [s01, s02a, s02b, s03, s04a, s04b, s04c, s05, s06, s07]
TEXT = {0: tx01, 8: tx06, 9: tx07}
GRADES = [dict(sat=0.92, shadow=(30, 24, 30), light=(255, 220, 180), amt=0.14, levels=40),
          dict(sat=0.95, shadow=(40, 20, 24), light=(255, 200, 150), amt=0.14, levels=40),
          dict(sat=0.92, shadow=(30, 26, 26), light=(255, 224, 186), amt=0.12, levels=40),
          dict(sat=0.95, shadow=(30, 26, 22), light=(255, 230, 196), amt=0.10, levels=40),
          dict(sat=0.95, shadow=(24, 30, 34), light=(255, 246, 226), amt=0.10, levels=40),
          dict(sat=0.95, shadow=(28, 28, 26), light=(255, 236, 200), amt=0.12, levels=40),
          dict(sat=0.9, shadow=(40, 22, 22), light=(255, 196, 140), amt=0.14, levels=40),
          dict(sat=0.9, shadow=(40, 24, 18), light=(255, 196, 140), amt=0.14, levels=40),
          dict(sat=0.9, shadow=(44, 22, 30), light=(255, 190, 130), amt=0.12, levels=40),
          dict(sat=0.95, shadow=(24, 30, 34), light=(230, 236, 236), amt=0.10, levels=40)]


def frame(T):
    i = max(k for k, (a, b) in enumerate(SHOTS) if T >= a)
    t = T - SHOTS[i][0]
    img = grade(DRAW[i](t), **GRADES[i]).convert("RGB")
    if i in TEXT:
        img = TEXT[i](img, t)
    return img.convert("RGB")


# ================================================================== sound (no music: the master is music-free)
def sound(n, sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    au = np.zeros(n, np.float32)
    nz, lp = F1._noise, F1.fast_lp

    def put(clip, at, vol=1.0):
        F1.place(au, np.asarray(clip, np.float32) * vol, at)

    def seg(a, b, clip):
        i0, i1 = int(a * sr), int(b * sr)
        c = np.asarray(clip[: i1 - i0], np.float32).copy()
        m = int(0.08 * sr)
        c[:m] *= np.linspace(0, 1, m); c[-m:] *= np.linspace(1, 0, m)
        au[i0:i0 + len(c)] += c

    def hit(at, dur, seed, k, decay, hp=False, vol=1.0):
        m = int(dur * sr)
        x = nz(m, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        put(x * np.exp(-np.arange(m) / sr * decay), at, vol)

    L = lambda a, b: int((b - a) * sr)
    seg(0.0, 3.5, F1.river(L(0, 3.5), 1, 0.6) * 0.14 + F1.wind(L(0, 3.5), 2, 0.2) * 0.08)
    for at, sd in [(0.3, 11), (1.4, 12), (2.6, 13)]:
        put(F1.songbird(sd, 0.05), at)
    for k in range(6):                                                      # tackle box rummage, gravel underfoot
        hit(0.2 + k * 0.22, 0.05, 20 + k, 8, 60, hp=True, vol=0.14)
    for k in range(3):
        hit(1.6 + k * 0.28, 0.1, 30 + k, 4, 40, vol=0.3)
    seg(3.5, 7.0, F1.river(L(3.5, 7.0), 3, 0.8) * 0.16)
    hit(3.5 + 0.55, 0.3, 40, 3, 7, hp=True, vol=0.22)                       # back cast swish
    hit(3.5 + 0.95, 0.35, 41, 3, 6, hp=True, vol=0.3)                       # forward cast
    for k in range(10):                                                     # line peeling off the reel
        put(nz(int(0.01 * sr), 50 + k) * 0.08, 3.5 + 1.0 + k * 0.04)
    hit(3.5 + 1.46, 0.15, 42, 5, 30, vol=0.3)                               # float lands
    seg(5.4, 7.0, lp(nz(L(5.4, 7.0), 4), 3) * 0.07)                         # water close at float level
    seg(7.0, 10.2, F1.river(L(7.0, 10.2), 5, 0.4) * 0.07)
    for at in (7.3, 7.6, 8.0, 8.4, 9.15, 9.4, 9.7):                         # bead clicks, tray rattles
        hit(at, 0.04, int(at * 100), 9, 90, hp=True, vol=0.13)
    seg(10.2, 11.7, F1.river(L(10.2, 11.7), 6, 1.0) * 0.12 + F1.wind(L(10.2, 11.7), 7, 0.6) * 0.18)
    seg(11.7, 13.1, F1.river(L(11.7, 13.1), 8, 0.9) * 0.16)
    hit(11.7 + 0.4, 0.3, 43, 3, 7, hp=True, vol=0.2)
    seg(13.1, 14.6, lp(nz(L(13.1, 14.6), 9), 3) * 0.07)
    seg(14.6, 18.6, F1.river(L(14.6, 18.6), 10, 0.6) * 0.12 + F1.crickets(L(14.6, 18.6), 2, 0.006))
    for k in range(16):                                                     # reeling up
        put(nz(int(0.012 * sr), 60 + k) * 0.06, 14.6 + 0.1 + k * 0.05)
    hit(14.6 + 1.2, 0.06, 61, 7, 60, hp=True, vol=0.2)                      # rod sections pulled apart
    zl = int(0.3 * sr)
    zz = nz(zl, 62) * (np.sin(np.arange(zl) / sr * 2 * np.pi * 70) > 0)     # hip pack zip
    put((zz - lp(zz, 6)) * 0.12 * np.sin(np.linspace(0, np.pi, zl)), 14.6 + 1.5)
    for k in range(4):                                                      # footsteps on gravel, heading up
        hit(14.6 + 3.2 + k * 0.2, 0.09, 63 + k, 4, 45, vol=0.25)
    seg(18.6, 24.6, F1.river(L(18.6, 24.6), 11, 0.4) * 0.07 + F1.wind(L(18.6, 24.6), 12, 0.3) * 0.12 + F1.crickets(L(18.6, 24.6), 3, 0.01))
    for at, sd in [(19.4, 14), (21.6, 15)]:
        put(F1.songbird(sd, 0.03), at)
    t7 = 24.6
    tz = TZ.sound(sr)
    put(tz[: int(T7_CUT * sr)], t7)
    seg(t7 + T7_CUT, 28.0, F1.river(L(t7 + T7_CUT, 28.0), 16, 0.5) * 0.08)
    return au


def sheet(path_):
    ts = [1.8, 4.6, 6.2, 8.8, 10.9, 12.4, 13.8, 16.6, 22.8, 27.4]
    th = [frame(T).resize((180, 320), Image.NEAREST) for T in ts]
    sh = Image.new("RGB", (5 * 184 + 4, 2 * 324 + 4), (20, 18, 20))
    for k, im in enumerate(th):
        sh.paste(im, (4 + (k % 5) * 184, 4 + (k // 5) * 324))
    sh.save(path_)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        os.makedirs("/tmp/e2", exist_ok=True)
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).resize((W, H), Image.NEAREST).save(f"/tmp/e2/s_{T:05.2f}.png")
        sys.exit()
    if "--sheet" in sys.argv:
        sheet(os.path.join(OUT, "EP02_CONTACT_SHEET.png"))
        sys.exit()
    base = os.path.join(OUT, "_v.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(P2.finish(frame(k / FPS)).tobytes())
        if k % 90 == 0:
            print("frame", k, flush=True)
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    sr = F1.SR
    wav = os.path.join(OUT, "_a.wav")
    F1.write_wav(wav, sound(int(sr * DUR), sr))
    F1.loud_mux(base, wav, os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V1.mp4"), -16)
    os.remove(wav); os.remove(base)
    P2.finish(frame(1.8)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_COVER.png"))
    sheet(os.path.join(OUT, "EP02_CONTACT_SHEET.png"))
    print("done")
