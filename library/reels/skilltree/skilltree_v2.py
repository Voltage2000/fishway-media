"""FISHWAY - THE FISHING SKILL TREE, Episode 01  -  V2 (25 s, deliberate pacing)

Same world, sprites and HUD kit as V1 (skilltree.py is imported and left untouched); every scene is
re-animated with a beginning, an action and a payoff, and each notification lands after its action
with time to read it.

 01  0.0- 3.5  LV 1    waiting on the float -> it dips -> lifts a tiny fish -> celebrates far too hard   (+1 XP)
 02  3.5- 7.0  LV 5    hands fight the bird's nest, Brody starts laughing -> one big pull frees it      -> skill toast
 03  7.0-11.0  LV 15   twelve items pop into the inventory, money drains -> $3 -> Cal freezes, a moth
                       flutters out of the wallet                                                         -> stat-down toast
 04 11.0-14.5  LV 30   side-tracking through the rain, float drifting -> lightning -> Cal just smiles   -> stat-up toast
 05 14.5-18.5  LV 50   quiet: float twitches... twitches... goes under -> hookset, fight, jump -> net    -> achievement
 06 18.5-22.5  LV 100  Cal points out the float to the new angler -> first fish -> celebration, Cal laughs -> skill toast
 07 22.5-25.0          pull back: "Your fishing journey is just beginning." -> "Follow to unlock the next
                       chapter." + CHAPTER 02 locked; the HUD resets to LV 1 and loops to frame 1

python3 reels/skilltree/skilltree_v2.py [--still t1,t2,...] [--sheet]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skilltree as V1
from skilltree import (X, V, C, P2, E, U, Camera, W, H, S, ease, lerp, grade, front, rod2d, bank_scene, bushes,
                       tiny_fish, splash_burst, vignette, big, ROOT, OUT, FPS)

DUR = 25.0
SHOTS = [(0.0, 3.5), (3.5, 7.0), (7.0, 11.0), (11.0, 14.5), (14.5, 18.5), (18.5, 22.5), (22.5, 25.0)]


# ------------------------------------------------------------------ shared: an angler on the bank with a float out
def float_bob(img, cam, fX, fZ, t, dip=0.0, under=False):
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ)
    d = ImageDraw.Draw(img, "RGBA")
    if under:
        age = min(1.0, dip)
        r = 6 + age * 26
        d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(240, 246, 244, int(220 * (1 - age))))
        return fx, fy + 4
    yy = fy + np.sin(t * 3.2) * 1.2 + dip * 6
    E.float_sprite(img, fx, yy, 9)
    age = (t * 0.8) % 1
    r = 6 + age * 14
    d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(240, 246, 244, int(130 * (1 - age))))
    if dip > 0.3:
        r = 8 + dip * 10
        d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(240, 246, 244, 200))
    return fx, yy - 8


def twitch(t, times, w=0.16):
    return max([max(0.0, 1 - abs(t - a) / w) for a in times] + [0.0])


def catch2(img, cam, t, who, X_, Z, t_bite, t_up, twitches=()):
    """Wait on the float (twitches), bite at t_bite, lift a tiny fish until t_up, then celebrate."""
    d = ImageDraw.Draw(img, "RGBA")
    fwX, fwZ = X_ - 0.4, 1.6
    if t < t_bite + 0.12:
        lean = -3 * ease((t - (t_bite - 0.6)) / 0.5)                   # leans in as the float starts to move
        hx, hy, k = front(img, cam, "cal_idle", X_, Z, t, kind=who, flip=True, rot=lean)
        tip = (hx - 70 * k, hy - 60 * k)
        under = t >= t_bite
        lx, ly = float_bob(img, cam, fwX, fwZ, t, dip=(t - t_bite) / 0.3 if under else twitch(t, twitches), under=under)
        rod2d(img, (hx, hy), tip, line_to=(lx, ly), sag=8, k=k, line_alpha=170)
        return None
    if t < t_up:
        u = (t - t_bite - 0.12) / (t_up - t_bite - 0.12)
        hx, hy, k = front(img, cam, "cal_idle", X_, Z, t, kind=who, flip=True)
        tip = (hx - 70 * k + 30 * k * u, hy - 60 * k - 50 * k * u)
        fx, fy = cam.sx(fwX, fwZ), cam.sy(0, fwZ)
        if u > 0.35:
            q = (u - 0.35) / 0.65
            fx, fy = fx + (tip[0] - fx) * q * 0.7, fy + (tip[1] + 30 * k - fy) * q
        rod2d(img, (hx, hy), tip, bend=0.3 if u < 0.35 else 0.1, line_to=(fx, fy), k=k)
        fish = tiny_fish(int(11 * k), phase=t * 4).rotate(80 if u > 0.35 else 0, expand=True, resample=Image.NEAREST)
        img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - (0 if u > 0.35 else fish.height * 0.3))))
        splash_burst(d, cam.sx(fwX, fwZ), cam.sy(0, fwZ), t - t_bite - 0.25, 5, n=16, spread=34, up=110)
        return None
    tc = t - t_up
    lift = abs(np.sin(tc * 9.5)) * 16 * max(0.3, 1 - tc / 3.0)
    hx, hy, k = front(img, cam, "cal_excited", X_, Z, t, kind=who, lift=lift, flip=True)
    tip = (hx - 22 * k, hy - 78 * k)
    sw = np.sin(tc * 8) * 10 * k
    fx, fy = tip[0] + sw, tip[1] + 34 * k
    rod2d(img, (hx, hy + 6 * k), tip, line_to=(fx, fy - 4 * k), k=k)
    fish = tiny_fish(int(11 * k), phase=tc * 5).rotate(90 + sw * 2, expand=True, resample=Image.NEAREST)
    img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - 4 * k)))
    for j in range(10):
        age = (tc * 1.3 + j / 10) % 1
        ang = j * 0.63 + tc
        r = 10 + age * 40 * k
        px, py = fx + np.cos(ang) * r, fy + np.sin(ang) * r * 0.8
        d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=(255, 236, 150, int(255 * (1 - age))))
    return fx, fy


# ================================================================== 01  LV 1
T1_BITE, T1_UP = 1.05, 1.6


def s01(t):
    cam = Camera(x=0.05, z=0.12 + 0.22 * ease(t / 3.5), h=1.2, f=400, hor=520)
    img = bank_scene(cam, t)
    bushes(img, cam, t, 31)
    catch2(img, cam, t, "young", -0.25, 3.05, T1_BITE, T1_UP, twitches=(0.55, 0.85))
    return img


def ui01(img, t):
    U.badge(img, 1, 9, xp=0.06 + 0.3 * ease((t - T1_UP - 0.2) / 0.5))
    U.caption(img, "Every angler starts\nat Level 1.", 150, 1 - ease((t - 3.2) / 0.3), size=30)
    U.floater(img, "+1 XP", 120, 380, t - T1_UP - 0.15, life=1.1)


# ================================================================== 02  LV 5
T2_FREE = 2.0


def s02(t):
    img = V1.soft_bank().copy()
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(8):
        gx = (k * 29 + t * 16) % (V1.LW + 20) - 10
        d.line([(gx, 190 + k * 13), (gx + 8, 190 + k * 13)], fill=(220, 236, 230, 150))
    if t < 0.9:
        face = "neutral"
    elif t < T2_FREE:
        face = "laugh" if int(t * 5) % 2 == 0 else "neutral"
    else:
        face = "excited" if t < 2.6 else ("laugh" if int(t * 4) % 2 == 0 else "excited")
    bob = int(round(np.sin(t * 9) * 1)) if 0.9 < t < T2_FREE else 0
    img.alpha_composite(V1.BRO_BUSTS[face], (104, 246 + bob))
    d.line([(-10, 270), (190, 104)], fill=(26, 22, 22, 255), width=4)
    d.line([(-10, 268), (190, 102)], fill=(110, 100, 96, 255))
    rx, ry = 22, 236
    d.rectangle([rx - 2, ry - 2, rx + 3, ry + 12], fill=(40, 40, 46, 255))
    d.ellipse([rx - 12, ry + 8, rx + 14, ry + 30], fill=(70, 72, 80, 255), outline=(20, 20, 24, 255))
    d.ellipse([rx - 6, ry + 13, rx + 8, ry + 25], fill=(214, 220, 222, 255), outline=(20, 20, 24, 255))
    prog = ease((t - 0.2) / (T2_FREE - 0.2))                               # how much of the nest is picked out
    if t < T2_FREE:
        spread = 10 * np.sin(t * 3.4) ** 2 + 4 * prog
        jerk = 3 * max(0.0, 1 - abs(t - (T2_FREE - 0.15)) / 0.15)         # the big pull
        spread += jerk * 3
    else:
        spread = 14 + 12 * ease((t - T2_FREE) / 0.35)                      # free: the line pulls straight
    lh = (50 - spread, 176 + np.sin(t * 7) * 1.5 * (t < T2_FREE))
    rh = (106 + spread, 168 - np.sin(t * 6) * 1.5 * (t < T2_FREE))
    cx, cy = (lh[0] + rh[0]) / 2, (lh[1] + rh[1]) / 2 + 4
    rng = np.random.default_rng(7)
    lay = Image.new("RGBA", img.size)
    ld = ImageDraw.Draw(lay)
    loops = int(round(26 * (1 - prog) + 2)) if t < T2_FREE else 0
    for k in range(26):
        r0 = rng.uniform(6, 22) * (1 - 0.4 * prog)
        ox, oy = rng.normal(0, 9), rng.normal(0, 7)
        ph = rng.uniform(0, 6.28)
        sweep = rng.uniform(0.6, 1.2)
        if k >= loops:
            continue
        jig = np.sin(t * 8 + ph) * 1.5
        pts = [(cx + ox + np.cos(a) * r0 * (1 + 0.3 * np.sin(3 * a + ph)) + jig, cy + oy + np.sin(a) * r0 * 0.6 + jig * 0.5)
               for a in np.linspace(ph, ph + 2 * np.pi * sweep, 16)]
        ld.line(pts, fill=(246, 242, 230, 230))
    ld.line([(rx + 2, ry + 18), (lh[0] + 6, lh[1] + 4)], fill=(246, 242, 230, 230))
    ld.line([(lh[0] + 10, lh[1] - 4), (rh[0] - 8, rh[1] - 6)], fill=(255, 250, 240, 255))
    if t >= T2_FREE and t < T2_FREE + 0.4:                                   # a glint runs along the freed line
        q = (t - T2_FREE) / 0.4
        gx = lh[0] + 10 + (rh[0] - lh[0] - 18) * q
        gy = lh[1] - 4 + (rh[1] - lh[1] - 2) * q
        ld.rectangle([gx - 2, gy - 2, gx + 2, gy + 2], fill=(255, 255, 230, 255))
    img.alpha_composite(lay)
    X.hand_lr(d, lh[0], lh[1], side=1, pinch=1.0, from_xy=(lh[0] - 30, 336), k=1.5)
    X.hand_lr(d, rh[0], rh[1], side=-1, pinch=1.0, from_xy=(rh[0] - 18, 336), k=1.5)
    return X.up3(img)


def ui02(img, t):
    U.badge(img, 5, t, xp=0.12 + 0.25 * ease((t - T2_FREE - 0.1) / 0.6), prev=1)
    U.toast(img, "NEW SKILL UNLOCKED", "Untangling knots", t - (T2_FREE + 0.15), life=1.35, ic="spool", col=U.GOLD)


# ================================================================== 03  LV 15
POP0, POPDT = 0.35, 0.165
T3_BROKE = POP0 + 11 * POPDT + 0.12                                         # after the last item


def shop_state(t):
    n = int(np.clip((t - POP0) / POPDT + 1, 0, 12)) if t >= POP0 else 0
    spent = sum(V1.PRICES[:n])
    return n, max(3, V1.MONEY0 - spent)


def s03(t):
    back, near = V1.shop_layers()
    img = Image.new("RGBA", (W, H))
    dx = ease(t / 4.0)
    img.alpha_composite(back.crop((int(40 * dx), 0, int(40 * dx) + W, H)))
    cam = Camera(x=0.0, z=0.0, h=0.5, f=420, hor=470)
    n, money = shop_state(t)
    if t < T3_BROKE:
        name = "cal_excited"
        lift = abs(np.sin(t * 10)) * (4 + 1.2 * n)                          # more excited with every item
    else:
        name = "cal_react"
        lift = 0
    front(img, cam, name, -0.05 - 0.04 * dx, 2.0, t, lift=lift, key=(255, 226, 180))
    img.alpha_composite(near.crop((int(140 * dx), 0, int(140 * dx) + W, H)))
    return img


def moth(img, x, y, t):
    lay = Image.new("RGBA", (24, 18))
    d = ImageDraw.Draw(lay)
    x0, y0 = 12, 8
    flap = int(t * 14) % 2
    if flap:
        d.polygon([(x0 - 1, y0), (x0 - 11, y0 - 7), (x0 - 8, y0 + 3)], fill=(214, 204, 186), outline=(60, 54, 48))
        d.polygon([(x0 + 1, y0), (x0 + 11, y0 - 7), (x0 + 8, y0 + 3)], fill=(214, 204, 186), outline=(60, 54, 48))
    else:
        d.polygon([(x0 - 1, y0), (x0 - 10, y0 + 4), (x0 - 5, y0 + 7)], fill=(190, 180, 164), outline=(60, 54, 48))
        d.polygon([(x0 + 1, y0), (x0 + 10, y0 + 4), (x0 + 5, y0 + 7)], fill=(190, 180, 164), outline=(60, 54, 48))
    d.rectangle([x0 - 1, y0 - 3, x0 + 1, y0 + 4], fill=(80, 72, 64))
    lay = lay.resize((48, 36), Image.NEAREST)
    img.alpha_composite(lay, (int(x - 24), int(y - 18)))


def ui03(img, t):
    U.badge(img, 15, t, xp=0.5, prev=5)
    n, money = shop_state(t)
    k = ease(t / 0.25)
    shake = int(3 * np.sin(t * 60)) if T3_BROKE < t < T3_BROKE + 0.3 else 0
    box = (40 + shake, int(566 + (1 - k) * 300), 500 + shake, int(800 + (1 - k) * 300))
    age = (t - POP0) % POPDT if 0 < n <= 12 and t < T3_BROKE else None
    U.inventory(img, n, money, t, box=box, delta_age=age, delta=V1.PRICES[n - 1] if n else 0)
    mt = t - (T3_BROKE + 0.35)
    if 0 <= mt < 1.6:                                                        # the wallet is so empty a moth flies out
        mx = 80 + mt * 50 + np.sin(mt * 9) * 10
        my = 770 - mt * 300
        moth(img, mx, my, t)
    U.toast(img, "STAT DOWN", "Financial stability decreased.", t - (T3_BROKE + 0.55), life=1.6, ic="coin", col=U.RED, y=130)


# ================================================================== 04  LV 30
T4_FLASH = 1.35


def s04(t):
    u = t / 3.5
    cam = Camera(x=-1.3 + 2.4 * u, z=0.2, h=1.25, f=380, hor=520)
    img = bank_scene(cam, t, "rain")
    bushes(img, cam, t, 41, dark=True)
    name = "cal_idle" if t < T4_FLASH + 0.35 else "cal_nod"
    hx, hy, k = front(img, cam, name, 0.0, 3.05, t, key=(190, 200, 214), wet=True, flip=True)
    fX = 1.5 - 2.8 * u
    fZ = 1.2
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ) + np.sin(t * 4) * 1.2
    tip = (min(hx - 14 * k, hx + (fx - hx) * 0.5), hy - 92 * k)
    rod2d(img, (hx, hy), tip, bend=0.05, line_to=(fx, fy - 3), sag=10, k=k, line_alpha=150)
    E.float_sprite(img, fx, fy, 9)
    d = ImageDraw.Draw(img, "RGBA")
    age = (t * 1.1) % 1
    r = 6 + age * 16
    d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(230, 236, 240, int(150 * (1 - age))))
    for j in range(6):
        a2 = (t * 2.2 + j / 6) % 1
        px = hx + 10 * k - j * 5 * k
        py = hy - 70 * k + a2 * 60
        d.line([(px, py), (px, py + 3)], fill=(220, 230, 240, int(200 * (1 - a2))))
    X.RAIN.draw(img, t, col=(206, 214, 222))
    for x, hh, ph in V1.REEDS:
        sx = x - 600 * u
        if -20 < sx < W + 20:
            sw = np.sin(t * 2.5 + ph) * 5
            lean = 18 * np.sin(ph * 3)
            for j, dx_ in enumerate((-6, 0, 5)):
                tipx = sx + dx_ * 2 + lean * (0.6 + 0.2 * j) + sw
                tipy = H - hh * (0.75 + 0.15 * j)
                d.polygon([(sx + dx_ - 3, H + 4), (sx + dx_ + 3, H + 4), (tipx, tipy)], fill=(22, 32, 26, 255))
                d.line([(sx + dx_ + 2, H), (tipx, tipy)], fill=(130, 150, 156, 170))
    fl = max(0.0, 1 - abs(t - T4_FLASH) / 0.05) + 0.6 * max(0.0, 1 - abs(t - T4_FLASH - 0.16) / 0.04)
    if fl > 0:                                                                # lightning over the far hills
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        a = a + (np.array([235, 240, 255]) - a) * min(0.65, fl * 0.65)
        img = V.to_img(a).convert("RGBA")
        bd = ImageDraw.Draw(img)
        bx = 400
        pts = [(bx, 0)]
        rr = np.random.default_rng(3)
        for s_ in range(8):
            pts.append((pts[-1][0] + rr.uniform(-18, 14), pts[-1][1] + 60))
        bd.line(pts, fill=(255, 255, 255), width=2)
    return img


def ui04(img, t):
    U.badge(img, 30, t, xp=0.62, prev=15)
    U.toast(img, "STAT UP", "Weather resistance increased.", t - 1.85, life=1.65, ic="drop", col=U.BLUE)


# ================================================================== 05  LV 50
T5_BITE, T5_NET = 1.3, 2.6


def fight(t, cam, img):
    """Hookset and fight at front view; t from the hookset."""
    hx, hy, k = front(img, cam, "cal_react", 0.55, 3.0, t, rot=6, flip=True)
    run = np.sin(t * 3.1) * 0.35 - t * 0.2
    fX, fZ = -0.3 + run, 1.6
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ)
    jt = t - 0.4
    jumping = 0 <= jt < 0.55
    if jumping:
        q = jt / 0.55
        fy -= np.sin(np.pi * q) * 150
        fx += (q - 0.5) * 60
    tip = (hx + (fx - hx) * 0.42, hy - 100 * k)
    rod2d(img, (hx, hy), tip, bend=0.55 + 0.08 * np.sin(t * 11), line_to=(fx, fy), sag=-2, k=k, line_alpha=230)
    d = ImageDraw.Draw(img, "RGBA")
    if jumping:
        fish, _, _ = C.steelhead(150, phase=jt * 3.5, amp=0.12)
        fish = fish.transpose(Image.FLIP_LEFT_RIGHT).rotate((0.5 - q) * 60, expand=True, resample=Image.NEAREST)
        img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - fish.height / 2)))
    else:
        L = 130
        fish, _, _ = C.steelhead(L, phase=t * 4.5, amp=0.12)
        fish = fish.transpose(Image.FLIP_LEFT_RIGHT)
        a = np.array(fish)
        cut = int(a.shape[0] * 0.42)
        a[cut:, 3] = 0
        a[:cut, :3] = (a[:cut, :3] * 0.85).astype(np.uint8)
        img.alpha_composite(Image.fromarray(a), (int(fx - fish.width / 2), int(fy - cut)))
        rr = np.random.default_rng(int(t * 15))
        for kk in range(40):
            px, py = fx + rr.normal(0, L * 0.35), fy + rr.normal(0, 4)
            d.rectangle([px, py - rr.uniform(0, 8), px + 2, py], fill=(244, 250, 250, 200))
    for b0 in (0.38, 0.95):
        splash_burst(d, fx, cam.sy(0, fZ), t - b0, int(b0 * 100), n=40, spread=120, up=260, life=0.5)
        a_ = t - b0
        if 0 <= a_ < 0.5:
            r = 20 + a_ * 160
            d.ellipse([fx - r, cam.sy(0, fZ) - r * 0.2, fx + r, cam.sy(0, fZ) + r * 0.2], outline=(244, 250, 250, int(200 * (1 - a_ / 0.5))))
    if t < 0.35:
        rr = np.random.default_rng(int(t * 30))
        for kk in range(22):
            q2 = rr.random()
            d.point((tip[0] + (fx - tip[0]) * q2 + rr.normal(0, 2), tip[1] + (fy - tip[1]) * q2 + rr.normal(0, 2)), fill=(250, 252, 252, 200))


def s05(t):
    if t >= T5_NET:
        X.YELLOW = X.SLEEVE
        return X.s10(0.5 + (t - T5_NET) * 0.9)
    if t < T5_BITE:                                                          # the quiet before: a float that won't sit still
        cam = Camera(x=0.25, z=0.05 + 0.2 * ease(t / T5_BITE), h=0.85, f=400, hor=560)
        img = bank_scene(cam, t + 3)
        bushes(img, cam, t, 51)
        lean = -2.5 * ease((t - 0.5) / 0.6)
        hx, hy, k = front(img, cam, "cal_idle", 0.55, 3.0, t, flip=True, rot=lean)
        dip = twitch(t, (0.55, 0.95), 0.12)
        lx, ly = float_bob(img, cam, -0.2, 1.6, t, dip=dip)
        rod2d(img, (hx, hy), (hx - 60 * k, hy - 70 * k), line_to=(lx, ly), sag=7, k=k, line_alpha=170)
        return img
    tf = t - T5_BITE
    hk = max(0.0, 1 - abs(tf - 0.08) / 0.3) + max(0.0, 1 - abs(tf - 0.65) / 0.35)
    shake = hk * 3
    cam = Camera(x=0.25 + 0.02 * shake * np.sin(t * 57), z=0.25 + 0.1 * ease(tf / 1.3), h=0.85 + 0.01 * shake * np.sin(t * 49), f=400, hor=560)
    img = bank_scene(cam, t + 3)
    bushes(img, cam, t, 51)
    fight(tf, cam, img)
    return img


def ui05(img, t):
    U.badge(img, 50, t, xp=0.8, prev=30)
    U.toast(img, "ACHIEVEMENT", "Rare encounter completed", t - 2.95, life=1.05, ic="fish", col=U.GOLD)


# ================================================================== 06  LV 100
T6_BITE, T6_UP = 1.2, 1.75


def s06(t, tail=False):
    T = t if not tail else 4.0 + t
    pull = 0 if not tail else ease(t / 2.5)
    cam = Camera(x=0.25, z=0.12 + 0.2 * ease(min(T, 4.0) / 4.0) - 0.2 * pull, h=1.2 + 0.28 * pull, f=400, hor=520 - int(10 * pull))
    img = bank_scene(cam, T, "golden")
    bushes(img, cam, T, 61)
    if T < T6_BITE:                                                          # coaching: Cal points out the float
        pose_ = "cal_point" if T > 0.35 else "cal_idle"
        h = front(img, cam, pose_, 0.75, 3.45, T, key=(255, 200, 140), flip=True)
        if pose_ == "cal_idle":
            hx, hy, k = h
            rod2d(img, (hx, hy), (hx - 18 * k, hy - 110 * k), k=k)
        else:
            k = S * (cam.f / 340) * (2.6 / (3.45 - cam.z))
            sx, gy = cam.sx(0.75, 3.45), cam.sy(0, 3.45)
            rod2d(img, (sx + 20 * k, gy - 40 * k), (sx + 40 * k, gy - 170 * k), k=k)       # rod resting on his shoulder
    else:
        pose_ = "cal_nod" if T < T6_UP + 0.5 else "cal_laugh"
        k = S * (cam.f / 340) * (2.6 / (3.45 - cam.z))
        front(img, cam, pose_, 0.75, 3.45, T, key=(255, 200, 140))
        sx, gy = cam.sx(0.75, 3.45), cam.sy(0, 3.45)
        rod2d(img, (sx + 22 * k, gy - 40 * k), (sx + 46 * k, gy - 170 * k), k=k)
    catch2(img, cam, T, "rookie", -0.3, 3.0, T6_BITE, T6_UP, twitches=(0.7, 0.95))
    return img


def ui06(img, t):
    U.badge(img, 100, t, xp=1.0, prev=50)
    U.toast(img, "NEW SKILL UNLOCKED", "Passing it on", t - 2.2, life=1.8, ic="heart", col=U.SALMON)


def s07(t):
    return s06(t, tail=True)


def ui07(img, t):
    if t < 2.05:
        U.badge(img, 100, 9, xp=1.0)
    else:
        U.badge(img, 1, t - 2.05, xp=0.06)
    k1 = ease(t / 0.25) * (1 - ease((t - 1.0) / 0.2))
    U.caption(img, "Your fishing journey\nis just beginning.", 170, k1, size=28)
    k2 = ease((t - 1.1) / 0.25)
    U.caption(img, "Follow to unlock\nthe next chapter.", 170, k2, size=28, col=U.GOLD)
    U.chapter_lock(img, k2, t, logo=V1.LOGO, y=258)


DRAW = [s01, s02, s03, s04, s05, s06, s07]
UI = [ui01, ui02, ui03, ui04, ui05, ui06, ui07]


def frame(T):
    i = max(k for k, (a, b) in enumerate(SHOTS) if T >= a)
    t = T - SHOTS[i][0]
    g = V1.GRADE[i]
    if i == 4 and t >= T5_NET:
        g = dict(sat=0.95, shadow=(10, 30, 36), light=(220, 240, 236), amt=0.10, levels=40)
    img = grade(DRAW[i](t), **g).convert("RGBA")
    img = vignette(img)
    UI[i](img, t)
    return img.convert("RGB")


# ================================================================== sound
def chiptune(n, sr):
    out = np.zeros(n, np.float32)
    beat = 0.6                                                               # 100 bpm: unhurried
    prog = [(45, [57, 61, 64]), (50, [57, 62, 66]), (52, [56, 59, 64]), (45, [57, 61, 64])]
    tt, k = 0.0, 0
    while tt < n / sr:
        bass, ch = prog[k % 4]
        if tt >= 18.5:
            bass, ch = bass + 2, [c + 2 for c in ch]
        m = int(beat * 2 * sr)
        t = np.arange(m) / sr
        f = 440 * 2 ** ((bass - 69) / 12)
        seg = (2 * np.abs(2 * ((t * f) % 1) - 1) - 1) * 0.05 * np.exp(-t * 1.0)
        for j in range(8):
            note = ch[j % 3] + (12 if j % 4 == 3 else 0)
            fa = 440 * 2 ** ((note - 69) / 12)
            i0, mm = int(j * beat / 4 * sr), int(beat / 4 * sr)
            ta = np.arange(mm) / sr
            seg[i0:i0 + mm] += np.where((ta * fa) % 1 < 0.25, 1, -1) * 0.016 * np.exp(-ta * 12)
        i = int(tt * sr)
        e = min(n, i + m)
        out[i:e] += seg[: e - i]
        tt += beat * 2
        k += 1
    ts = np.arange(n) / sr
    env = np.clip(ts / 0.05, 0, 1)
    env *= np.where((ts > 14.5) & (ts < 15.8), 0.25, 1.0)                    # hush while the float twitches
    env *= np.where((ts > 9.4) & (ts < 10.4), 0.4, 1.0)                     # the broke beat
    env *= np.clip((n / sr - ts) / 0.4, 0, 1) * 0.8 + 0.2
    return out * env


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
        m = int(0.05 * sr)
        c[:m] *= np.linspace(0, 1, m); c[-m:] *= np.linspace(1, 0, m)
        au[i0:i0 + len(c)] += c

    def hit(at, dur, seed, k, decay, hp=False, vol=1.0):
        m = int(dur * sr)
        x = nz(m, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        put(x * np.exp(-np.arange(m) / sr * decay), at, vol)

    seg(0.0, 3.5, F1.river(int(3.5 * sr), 1, 0.7) * 0.14)
    seg(3.5, 7.0, F1.river(int(3.5 * sr), 2, 0.5) * 0.08)
    seg(7.0, 11.0, lp(nz(int(4 * sr), 3), 2) * 0.05)
    seg(11.0, 14.5, (nz(int(3.5 * sr), 4) - lp(nz(int(3.5 * sr), 4), 4)) * 0.18 + F1.river(int(3.5 * sr), 5, 0.8) * 0.1)
    seg(14.5, 18.5, F1.river(int(4 * sr), 6, 1.0) * 0.18)
    seg(18.5, 25.0, F1.river(int(6.5 * sr), 7, 0.6) * 0.12 + F1.crickets(int(6.5 * sr), 2, 0.008))
    for at, sd in [(0.3, 11), (19.6, 12), (21.4, 13)]:
        put(F1.songbird(sd, 0.04), at)
    # 01
    for tw in (0.55, 0.85):
        hit(tw, 0.06, int(tw * 100), 8, 60, vol=0.12)
    hit(T1_BITE, 0.2, 13, 6, 18, hp=True, vol=0.25)
    put(U.sfx_pop(880), T1_UP + 0.15)
    # 02
    s2 = 3.5
    for k in range(12):
        hit(s2 + 0.25 + k * 0.14, 0.06, 20 + k, 7, 40, hp=True, vol=0.12)
    hit(s2 + T2_FREE - 0.12, 0.25, 30, 5, 12, hp=True, vol=0.2)
    put(U.sfx_toast(), s2 + T2_FREE + 0.15)
    # 03
    s3 = 7.0
    for k in range(12):
        at = s3 + POP0 + k * POPDT
        put(U.sfx_pop(520 + k * 30), at)
        put(U.sfx_coin(), at + 0.05)
    put(U.sfx_down(), s3 + T3_BROKE + 0.05)
    put(U.sfx_toast(), s3 + T3_BROKE + 0.55)
    for k in range(8):
        hit(s3 + T3_BROKE + 0.35 + k * 0.07, 0.03, 90 + k, 9, 80, hp=True, vol=0.05)   # moth wings
    # 04
    s4 = 11.0
    hit(s4 + T4_FLASH + 0.25, 1.6, 77, 1, 1.6, vol=0.9)                       # thunder
    hit(s4 + T4_FLASH + 0.3, 0.6, 78, 3, 3, vol=0.35)
    put(U.sfx_toast(), s4 + 1.85)
    # 05
    s5 = 14.5
    for tw in (0.55, 0.95):
        hit(s5 + tw, 0.06, int(tw * 100) + 5, 8, 60, vol=0.14)
    hit(s5 + T5_BITE + 0.05, 0.3, 50, 3, 7, hp=True, vol=0.32)
    for k in range(int(1.25 * 20)):
        put(nz(int(0.012 * sr), 60 + k) * 0.1, s5 + T5_BITE + 0.1 + k / 20)
    for b in (0.38, 0.95):
        hit(s5 + T5_BITE + b, 0.5, int(b * 10), 5, 7, hp=True, vol=0.45)
    hit(s5 + T5_NET + 0.35, 0.5, 70, 5, 8, hp=True, vol=0.3)
    put(U.sfx_toast(), s5 + 2.95)
    # 06
    s6 = 18.5
    for tw in (0.7, 0.95):
        hit(s6 + tw, 0.06, int(tw * 100) + 9, 8, 60, vol=0.12)
    hit(s6 + T6_BITE, 0.2, 80, 6, 18, hp=True, vol=0.25)
    put(U.sfx_toast(), s6 + 2.2)
    # 07
    put(U.sfx_toast(), 22.5 + 1.1)
    put(U.sfx_pop(520), 22.5 + 2.05)
    for at in (3.5, 7.0, 11.0, 14.5, 18.5):
        put(U.sfx_levelup(), at)
    return au


def sheet(path_):
    ts = [2.4, 5.8, 10.0, 13.2, 16.6, 21.3, 24.6]
    th = [frame(T).resize((180, 320), Image.NEAREST) for T in ts]
    sh = Image.new("RGB", (7 * 184 + 4, 324 + 4), (20, 18, 20))
    for k, im in enumerate(th):
        sh.paste(im, (4 + k * 184, 4))
    sh.save(path_)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        os.makedirs("/tmp/st2", exist_ok=True)
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            frame(T).save(f"/tmp/st2/s_{T:05.2f}.png")
        sys.exit()
    if "--sheet" in sys.argv:
        sheet(os.path.join(OUT, "SKILL_TREE_EP01_V2_CONTACT_SHEET.png"))
        sys.exit()
    base = os.path.join(OUT, "_video2.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(big(frame(k / FPS)).tobytes())
        if k % 90 == 0:
            print("frame", k, flush=True)
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    sr = F1.SR
    n = int(sr * DUR)
    fx = sound(n, sr)
    mus = chiptune(n, sr)
    for name, mix, lufs in [("FISHWAY_SKILL_TREE_EP01_V2", fx + mus, -14), ("FISHWAY_SKILL_TREE_EP01_V2_NO_MUSIC", fx, -16)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        F1.write_wav(wav, mix)
        F1.loud_mux(base, wav, os.path.join(OUT, f"{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    big(frame(2.2)).save(os.path.join(OUT, "FISHWAY_SKILL_TREE_EP01_V2_COVER.png"))
    sheet(os.path.join(OUT, "SKILL_TREE_EP01_V2_CONTACT_SHEET.png"))
    print("done")
