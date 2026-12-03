"""FISHWAY - WHAT FISHING FEELS LIKE  (Expanded Game Cinematic Edition, V2)   24 s, 1080x1920, 30 fps

A montage of fishing memories inside one video game. Same art, same engine (tools/fwworld.py,
tools/walkrig.py, poc02.py, episode.py), a wider world. New reusable pieces live in tools/fwcycles.py.

 01  0.0- 1.5  Garage        close-up: Cal's hands pack a float into the FISHWAY hip pack before sunrise
 02  1.5- 3.0  Road trip     chase cam behind the truck on a winding forest road at dawn
 03  3.0- 4.5  Coffee        over-the-shoulder: steaming mug, mist on the river
 04  4.5- 6.0  Trail         the approved forest walk (reused, shortened)
 05  6.0- 7.5  The river     a wide river revealed past foreground boughs
 06  7.5- 9.0  Into it       the wade, tighter
 07  9.0-10.5  The cast      low rear three-quarter, backlit, full-body cast
 08 10.5-12.0  The drift     water-level float tracking (reused)
 09 12.0-13.5  Fish on       low, pushing camera with a shake on the hookset
 10 13.5-15.0  The catch     Brody slips the net under Cal's steelhead (kept in the water)
 11 15.0-16.5  The release   underwater: the fish kicks out of Cal's hands
 12 16.5-18.0  Rainy days    a narrow spruce river in the rain
 13 18.0-19.5  Autumn        Cal walks a maple-lined bank, leaves falling
 14 19.5-21.5  Friends       wide: Cal, Brody and other anglers spread down a riffle
 15 21.5-24.0  Good days     Cal and Brody on a driftwood log at sunset, slow pullback

python3 reels/feels_anim/expanded.py [--still t1,t2,...] [--sheet]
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
sys.path.insert(0, HERE)
import vista as V
import fwworld as F
import fwcycles as C
from fwworld import Camera, W, H, PPM
from walkrig import WalkRig, Proj, CAL_WADE
from backview import cal_back, brody_back
from crewlook import grade
import poc02 as P2
import episode as E                                  # (also installs the shallow-water depth into poc02)

FPS = 30
OUT = os.path.join(ROOT, "library", "reels", "feels_anim")
SHOTS = [(0.0, 1.5), (1.5, 3.0), (3.0, 4.5), (4.5, 6.0), (6.0, 7.5), (7.5, 9.0), (9.0, 10.5), (10.5, 12.0),
         (12.0, 13.5), (13.5, 15.0), (15.0, 16.5), (16.5, 18.0), (18.0, 19.5), (19.5, 21.5), (21.5, 24.0)]
DUR = 24.0
S = E.S
LW, LH = 180, 320                                    # close-up canvas: 3x chunkier pixels
SLEEVE, SKIN, SKIN_D, OUTL = (139, 125, 130), (240, 170, 120), (204, 130, 92), (58, 34, 28)
YELLOW = (236, 170, 40)


def up3(img):
    return img.resize((W, H), Image.NEAREST)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * ease(u)


def path(t, keys):
    """Piecewise eased path through (time, x, y) keys."""
    for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return lerp(x0, x1, u), lerp(y0, y1, u)
    return keys[-1][1], keys[-1][2]


def hand_lr(d, x, y, side=1, pinch=0.0, sleeve=SLEEVE, from_xy=None, skin=SKIN, k=1.6):
    """A close-up hand (back of the hand toward camera) on a tapering forearm from from_xy, 3x canvas.
    k scales the hand; returns the pinch point between thumb and index finger."""
    fx, fy = from_xy if from_xy else (x - side * 30, y + 70)
    wx, wy = x - side * 3 * k, y + 6 * k                                                  # wrist
    dx, dy = wx - fx, wy - fy
    n = max(1e-6, np.hypot(dx, dy))
    nx, ny = -dy / n, dx / n
    r0, r1 = 9 * k, 5.5 * k
    arm = [(fx + nx * r0, fy + ny * r0), (wx + nx * r1, wy + ny * r1), (wx - nx * r1, wy - ny * r1), (fx - nx * r0, fy - ny * r0)]
    d.polygon(arm, fill=sleeve, outline=OUTL)
    d.line([arm[0], arm[1]], fill=tuple(int(c * 1.12) if c < 228 else 255 for c in sleeve))
    d.line([arm[3], arm[2]], fill=tuple(int(c * 0.72) for c in sleeve), width=2)
    cx, cy = wx - dx / n * 3 * k, wy - dy / n * 3 * k                                      # cuff
    d.line([(cx + nx * r1 * 1.1, cy + ny * r1 * 1.1), (cx - nx * r1 * 1.1, cy - ny * r1 * 1.1)], fill=tuple(int(c * 0.8) for c in sleeve), width=max(2, int(2 * k)))
    d.ellipse([x - 7 * k, y - 5 * k, x + 7 * k, y + 7 * k], fill=skin, outline=OUTL)        # back of the hand
    tipx, tipy = x + side * (8 - 2 * pinch) * k, y + (-6 + 2 * pinch) * k
    for j in range(3):                                                                      # curled fingers
        fx_, fy_ = x + side * (2 + j * 2) * k, y + (-5.5 + j * 2) * k
        d.ellipse([fx_ - 3 * k, fy_ - 2.5 * k, fx_ + 3 * k, fy_ + 2.5 * k], fill=skin, outline=OUTL)
    d.line([(x - side * 4 * k, y + 2 * k), (tipx, tipy)], fill=OUTL, width=int(5 * k))     # thumb
    d.line([(x - side * 4 * k, y + 2 * k), (tipx, tipy)], fill=SKIN_D if skin == SKIN else skin, width=int(3 * k))
    d.line([(x - 4 * k, y + 1.5 * k), (x + 3 * k, y + 1.5 * k)], fill=SKIN_D)
    return tipx, tipy


def float_lr(d, x, y, ang=0.0, L=14):
    """A FISHWAY balsa stick float, close-up size: red tip, black band, cream body, wire stem."""
    ca, sa = np.cos(ang), np.sin(ang)
    P = lambda u, v: (x + sa * u + ca * v, y - ca * u + sa * v)
    d.line([P(-3, 0), P(0, 0)], fill=(60, 56, 52))
    for u0, u1, c in [(0, L * 0.72, (243, 233, 210)), (L * 0.72, L * 0.8, (20, 18, 18)), (L * 0.8, L, (236, 86, 58))]:
        d.polygon([P(u0, -1.3), P(u1, -1.3), P(u1, 1.3), P(u0, 1.3)], fill=c)
    d.line([P(1, 1.3), P(L * 0.7, 1.3)], fill=(196, 182, 156))


# ================================================================== 01 garage
LOGO = Image.open(os.path.join(ROOT, "library", "brand", "FISHWAY_logo_official.jpg")).convert("RGBA")
LOGO_S = LOGO.resize((22, 22), Image.LANCZOS)
MOTES = C.Motes(LW, LH, 70, 3)


def garage_room():
    a = V.grad(LW, LH, [(0, (30, 27, 32)), (0.55, (40, 34, 34)), (1, (44, 36, 32))])
    img = V.to_img(a).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([120, 14, 168, 64], fill=(18, 16, 20))                                       # window, first light
    win = V.grad(44, 46, [(0, (22, 28, 62)), (0.6, (60, 58, 104)), (1, (150, 96, 110))])
    img.paste(V.to_img(win), (122, 16))
    rng = np.random.default_rng(2)
    for _ in range(9):
        d.point((rng.integers(123, 165), rng.integers(17, 40)), fill=(220, 220, 240))
    d.polygon([(122, 52), (134, 44), (146, 50), (158, 42), (166, 48), (166, 62), (122, 62)], fill=(14, 18, 24))   # treeline
    d.line([(144, 16), (144, 62)], fill=(18, 16, 20), width=2)
    d.line([(122, 38), (166, 38)], fill=(18, 16, 20), width=2)
    d.rectangle([10, 72, 110, 178], fill=(84, 62, 46))                                       # pegboard
    for yy in range(76, 176, 6):
        for xx in range(14, 108, 6):
            d.point((xx, yy), fill=(54, 40, 32))
    d.line([(30, 80), (30, 86)], fill=(150, 150, 156)); d.ellipse([20, 86, 40, 120], outline=(30, 30, 32), width=2)   # spare net hoop
    d.line([(30, 120), (30, 150)], fill=(30, 30, 32), width=2)
    for k in range(3):                                                                         # spools of line
        cx = 60 + k * 14
        d.line([(cx, 84), (cx, 90)], fill=(150, 150, 156))
        d.ellipse([cx - 5, 90, cx + 5, 100], fill=[(80, 150, 120), (200, 190, 170), (220, 110, 60)][k], outline=(20, 20, 22))
        d.ellipse([cx - 2, 93, cx + 2, 97], fill=(40, 40, 44))
    d.line([(92, 110), (100, 140)], fill=(30, 30, 34), width=3); d.line([(100, 110), (92, 140)], fill=(30, 30, 34), width=3)  # pliers
    d.ellipse([86, 104, 96, 112], outline=(220, 90, 50), width=2); d.ellipse([96, 104, 106, 112], outline=(220, 90, 50), width=2)
    for k, x0 in enumerate((2, 7, 12)):                                                       # rods racked by the window
        d.line([(x0, 10), (x0 + 3, 190)], fill=(22, 18, 18), width=2)
        d.rectangle([x0 + 1, 150, x0 + 4, 170], fill=(96, 72, 54))
    d.rectangle([0, 186, LW, LH], fill=(112, 80, 54))                                          # workbench
    for yy in (214, 250, 290):
        d.line([(0, yy), (LW, yy + 2)], fill=(84, 58, 40))
    for _ in range(160):
        x, y = rng.uniform(0, LW), rng.uniform(190, LH)
        d.line([(x, y), (x + rng.uniform(6, 20), y + rng.uniform(-0.5, 0.5))], fill=(98, 70, 48))
    d.rectangle([0, 184, LW, 188], fill=(150, 112, 78))
    # tackle box (open) with floats
    d.rectangle([8, 226, 62, 266], fill=(120, 140, 150), outline=(40, 46, 52))
    for x in range(8, 63, 11):
        d.line([(x, 226), (x, 266)], fill=(84, 100, 110))
    d.line([(8, 246), (62, 246)], fill=(84, 100, 110))
    d.polygon([(8, 226), (62, 226), (58, 206), (12, 206)], fill=(170, 190, 196), outline=(60, 70, 78))   # clear lid, hinged up
    for k in range(4):
        float_lr(d, 12 + k * 11, 262, ang=np.pi / 2, L=9) if k != 1 else None
    for k in range(5):
        d.ellipse([10 + k * 11, 230, 14 + k * 11, 234], fill=(60, 60, 66))                     # split shot
    d.ellipse([150, 240, 172, 262], fill=(60, 140, 110), outline=(20, 30, 26)); d.ellipse([157, 247, 165, 255], fill=(30, 34, 36))
    return img


GARAGE = garage_room()


def pack_back(d):
    d.rounded_rectangle([64, 212, 150, 264], 8, fill=(44, 46, 52), outline=(14, 14, 18))
    d.rectangle([70, 212, 144, 222], fill=(16, 16, 20))                                       # open main compartment


def pack_front(img, d, zip_x):
    d.rounded_rectangle([64, 220, 150, 264], 8, fill=(48, 50, 56), outline=(14, 14, 18))
    d.line([(68, 220), (146, 220)], fill=(90, 90, 98))                                         # zipper track
    d.line([(64, 236), (62, 237)], fill=(28, 28, 32), width=5); d.line([(150, 236), (176, 238)], fill=(28, 28, 32), width=5)  # waist strap
    d.rounded_rectangle([76, 232, 138, 258], 5, fill=(56, 58, 64), outline=(18, 18, 22))       # front pocket
    d.line([(80, 233), (134, 233)], fill=(100, 100, 108))
    img.alpha_composite(LOGO_S, (96, 234))                                                     # official logo on the front panel
    for x, y in ((zip_x, 219), (134, 232)):                                                    # orange zipper pulls
        d.rectangle([x - 1, y, x + 2, y + 7], fill=(236, 120, 40), outline=(90, 40, 16))
    d.line([(64, 262), (150, 262)], fill=(30, 30, 36))


def s01(t):
    img = GARAGE.copy()
    d = ImageDraw.Draw(img)
    hx, hy = path(t, [(0.0, 14, 340), (0.42, 18, 252), (0.55, 18, 254), (0.85, 64, 192), (1.0, 96, 196), (1.22, 96, 212),
                      (1.5, 70, 300)])
    carrying = 0.5 < t < 1.22
    pack_back(d)
    if t < 0.5:                                                                                # the float still in its slot
        float_lr(d, 23, 262, ang=np.pi / 2, L=9)
    if carrying:
        float_lr(d, hx + 11, hy - 2 + (2 if t < 1.0 else 1), ang=0.15 if t < 1.0 else 0.0, L=18)
    zip_x = 144 if t < 1.2 else lerp(144, 120, (t - 1.2) / 0.3)
    pack_front(img, d, zip_x)
    hand_lr(d, hx, hy, side=1, pinch=1.0 if carrying else 0.0, from_xy=(hx - 46, hy + 110))
    zx = zip_x + 2                                                                             # the other hand on the zipper
    hand_lr(d, zx + 10, 214 + (1 if t > 1.2 else 0), side=-1, pinch=0.8, from_xy=(zx + 56, 340))
    # the work lamp: warm pool on the bench, the rest of the garage dark
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:LH, 0:LW]
    flick = 1 + 0.02 * np.sin(t * 37) * np.sin(t * 11)
    r = np.sqrt(((xx - 80) / 120) ** 2 + ((yy - 230) / 150) ** 2)
    k = np.clip(1.25 - r, 0.38, 1.12)[..., None] * flick
    a = a * k + np.array([40, 22, 6]) * np.clip(1 - r, 0, 1)[..., None]
    img = V.to_img(V.quant(a, 3)).convert("RGBA")
    MOTES.draw(img, t, col=(255, 226, 170), alpha=120, flow=(3, -2), box=(30, 120, 150, 240))
    return up3(img)


# ================================================================== 02 road trip (chase cam)
def road_x(z):
    return 2.4 * np.sin(z / 23.0) + 0.9 * np.sin(z / 9.5)


def paint_road_far(w, h):
    X = (np.arange(w) / 40 - 16)[None, :]
    Z = (np.arange(h) / 40)[:, None]
    n1 = V.noise2d(w, h, 51, cell=36, octaves=3)
    floor = np.stack([70 + 26 * n1, 74 + 24 * n1, 46 + 14 * n1], -1)
    off = X - road_x(Z)
    g = floor
    shoulder = np.abs(off) < 4.2
    g = np.where(shoulder[..., None], np.stack([150 + 20 * n1, 136 + 18 * n1, 112 + 14 * n1], -1), g)
    asphalt = np.abs(off) < 3.3
    g = np.where(asphalt[..., None], np.stack([70 + 10 * n1, 72 + 10 * n1, 78 + 10 * n1], -1), g)
    edge = (np.abs(np.abs(off) - 3.05) < 0.08)
    g = np.where(edge[..., None], np.array([214, 214, 206], np.float32), g)
    dash = (np.abs(off) < 0.07) & ((Z % 9.0) < 3.0)
    g = np.where(dash[..., None], np.array([230, 184, 50], np.float32), g)
    return g


def paint_road_near(gr):
    P_ = gr.nppm
    w, h = int((gr.nx1 - gr.nx0) * P_), int(gr.nz1 * P_)
    xs = ((np.arange(w) / P_ + gr.nx0 - gr.x0) * 40).astype(int)
    zs = (np.arange(h) / P_ * 40).astype(int)
    base = gr.far[zs][:, xs].copy()
    n = V.noise2d(w, h, 52, cell=4, octaves=2)
    base *= (0.9 + 0.2 * n)[..., None]
    return base


GR_ROAD = F.Ground(paint_road_far, paint_road_near, -16, 16, 110, 40, nx=(-8, 8), nppm=60)


def make_roadside():
    rng = np.random.default_rng(31)

    def xfun(r, z):
        x = r.uniform(-16, 16)
        return None if abs(x - road_x(z)) < 5.5 else x
    pts = F.scatter(rng, 300, 2, 110, xfun, minsep=1.6)
    objs = []
    for x, z in pts:
        r = rng.random()
        kind = "spruce" if r < 0.45 else "pine" if r < 0.75 else "birch" if r < 0.9 else "maple"
        objs.append(("tree", z, x, kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    return objs


ROADSIDE = make_roadside()
FOG_DAWN = (226, 190, 168)


def render_ground_fog(img_a, cam, gr, t, water=None, fogcol=P2.FOG_F, start=8, span=55, cap=0.8):
    xs = np.arange(W) - cam.cx
    fc = np.array(fogcol, np.float32)
    for y in range(cam.hor + 1, H):
        z = cam.depth_of_row(y)
        Zw = cam.z + z
        if z > 70:
            img_a[y] = fc
            continue
        X = xs * z / cam.f + cam.x
        row = gr.sample_row(X, Zw, z, cam.f)
        if water is not None:
            row = water(row, X, Zw, z, y, t)
        k = float(np.clip((z - start) / span, 0, cap))
        img_a[y] = row * (1 - k) + fc * k


@lru_cache(maxsize=1600)
def _tree_scaled(kind, seed, style, w, h, flip, fk, fogcol):
    m, bx, hm = tree_master(kind, seed, style)
    im = m.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if fk:
        a = np.array(im).astype(np.float32)
        k = fk / 20
        a[..., :3] = a[..., :3] * (1 - k) + np.array(fogcol, np.float32) * k
        im = V.to_img(a)
    return im


@lru_cache(None)
def tree_master(kind, seed, style):
    m, bx, hm = F.tree(kind, seed)
    if style == "autumn" and kind in ("maple", "birch", "pine"):
        if kind == "pine":
            return m, bx, hm
        m = C.autumn(m, seed + (7 if kind == "birch" else 0)) if kind == "maple" else \
            C.recolor(m, [((110, 132, 46), (236, 190, 60), 0.12)])
    if style == "rain":
        a = np.array(m).astype(np.float32)
        g = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] = (a[..., :3] * 0.6 + g * 0.4) * 0.72
        m = V.to_img(a)
    return m, bx, hm


def draw_tree(img, o, cam, style, fogcol, start=8, span=55, cap=0.75):
    kind, Z, X, a1, a2, flip = o
    z = Z - cam.z
    if z < 0.8:
        return
    m, bx, hm = tree_master(a1, a2, style)
    s = cam.f / z / PPM
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    sx = cam.sx(X, Z)
    if sx + w < -20 or sx - w > W + 20 or w * h > 3.0e6:
        return
    fk = int(np.clip((z - start) / span, 0, cap) * 20)
    im = _tree_scaled(a1, a2, style, w, h, flip, fk, fogcol) if w * h < 120000 else \
        _tree_scaled.__wrapped__(a1, a2, style, w, h, flip, fk, fogcol)
    left = sx - (w - bx * s) if flip else sx - bx * s
    img.alpha_composite(im, (int(left), int(cam.sy(0, Z) - h + 3 * s)))


def dawn_sky(cam):
    a = V.grad(W, H, [(0, (52, 70, 122)), (0.28, (150, 120, 150)), (0.45, (236, 160, 130)), (0.55, FOG_DAWN), (1, FOG_DAWN)])
    V.glow(a, 300, cam.hor - 20, 260, (255, 200, 140), 0.7, 1.5)
    V.glow(a, 300, cam.hor - 16, 22, (255, 240, 200), 1.0, 1.0)
    for base, amp, sd, top, bot in [(cam.hor - 44, 12, 61, (120, 100, 120), (110, 92, 112)), (cam.hor - 14, 8, 62, (80, 72, 90), (74, 66, 84))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 190, 140), rim_k=0.35)
    return a


HEAD_CAL = cal_back(False).crop((6, 0, 66, 64))
HEAD_BRO = brody_back(False).crop((18, 0, 86, 66))
VTRUCK = 11.0


def s02(t):
    tz = 9.0 + VTRUCK * t
    camz = tz - 5.4
    cx = road_x(camz + 4.0) + 1.0
    cam = Camera(x=cx + 0.05 * np.sin(t * 3), z=camz, h=1.95 + 0.03 * np.sin(t * 5), f=340, hor=540)
    a = dawn_sky(cam)
    render_ground_fog(a, cam, GR_ROAD, t, fogcol=FOG_DAWN, start=10, span=60)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    tX = road_x(tz) + 1.65
    objs = [o for o in ROADSIDE if o[1] > cam.z + 1.0]
    truck_drawn = False
    for o in sorted(objs, key=lambda q: -q[1]):
        if not truck_drawn and o[1] < tz:
            truck_drawn = True
            draw_truck(img, cam, tX, tz, t)
        draw_tree(img, o, cam, "dawn", FOG_DAWN, start=10, span=60)
    if not truck_drawn:
        draw_truck(img, cam, tX, tz, t)
    return img


def draw_truck(img, cam, X, Z, t):
    dist = Z - cam.z
    w = 2.0 * cam.f / dist
    slope = (road_x(Z + 1) - road_x(Z - 1)) / 2
    side = float(np.clip((slope - (X - cam.x) / dist) * 3.0, -1, 1))
    hs = w / 130
    heads = [(HEAD_CAL.resize((int(HEAD_CAL.width * hs * 0.5), int(HEAD_CAL.height * hs * 0.5)), Image.NEAREST), 0.3),
             (HEAD_BRO.resize((int(HEAD_BRO.width * hs * 0.5), int(HEAD_BRO.height * hs * 0.5)), Image.NEAREST), 0.72)]
    tr, gh, ox = C.truck_rear(w, t, heads, side=side, speed=1.0)
    bounce = int(round(np.sin(t * 13) * 0.8 + np.sin(t * 5.3) * 0.6))
    sx, gy = cam.sx(X, Z), cam.sy(0, Z)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([sx - w * 0.6, gy - 4, sx + w * 0.6, gy + 5], fill=(20, 16, 20, 150))           # contact shadow
    img.alpha_composite(tr, (int(sx - w / 2 - ox), int(gy - gh + bounce)))
    for k in range(4):                                                                           # exhaust in the cold air
        age = (t * 1.4 + k / 4) % 1
        px, py = sx - w * 0.36 - age * 30, gy - 6 - age * 18
        r = 2 + age * 6
        d.ellipse([px - r, py - r, px + r, py + r], fill=(200, 190, 196, int(22 * (1 - age))))
    for xl in (sx - w * 0.44, sx + w * 0.44):                                                    # taillight glow
        V_glow_dot(d, xl, gy - gh * 0.62 + bounce, 3, (255, 70, 60), 40)


def V_glow_dot(d, x, y, r, col, a):
    for k in range(3):
        rr = r * (1 + k * 0.7)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (int(a / (k + 1)),))


# ================================================================== 03 coffee, over the shoulder
IDLE1 = WalkRig("cal", scale=1.0, step=0.001, stride_t=1.0, lift=0, bob=0, sway=0, hip_tilt=0, shoulder_tilt=0, arm=0)
MIST_A = V.Mist(W, H, 21, (236, 230, 222), 0.85, (470, 640), cell=46, speed=9)
MIST_B = V.Mist(W, H, 22, (246, 240, 232), 0.6, (520, 700), cell=30, speed=-6)
STEAM = C.Steam(30, 5)


def s03(t):
    cam = Camera(x=0.6 + 0.08 * t, z=1.2, h=1.5, f=330, hor=560)
    keep = P2.depth
    P2.depth = lambda Z: np.clip((Z - 2.2) * 0.3, 0, 0.6)
    bd = E.river_backdrop(cam)
    a = bd.copy()
    P2.render_ground(a, cam, P2.GR_R, t, P2.make_water_fn({"a": bd, "hor": cam.hor}))
    P2.depth = keep
    a = a * 0.8 + np.array([236, 222, 206]) * 0.2                                                # soft, misty morning
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    rng = np.random.default_rng(12)
    for i in range(40):
        o = ("tree", rng.uniform(26, 40), rng.uniform(-20, 22), ["spruce", "pine", "birch"][i % 3], int(rng.integers(0, 14)), rng.random() < 0.5)
        draw_tree(img, o, cam, "dawn", (236, 228, 214), start=4, span=30, cap=0.85)
    img.alpha_composite(MIST_A.layer(t))
    img.alpha_composite(MIST_B.layer(t))
    # Cal, over the shoulder, at 4x (a 135x240 layer scaled up)
    lay = Image.new("RGBA", (135, 240))
    spr, anchor, feet, hands, info = IDLE1.frame(0.25, Proj(f=330, h=1.5, z=2.0), arm_angle=10)
    spr = V.breathe(spr, t, period=3.0, amp=1)
    ox, oy = 4 + int(round(np.sin(t * 0.7) * 0.6)), 104
    lay.alpha_composite(spr, (ox, oy))
    _, px, py = hands[1]
    sip = ease((t - 0.45) / 0.5) - ease((t - 1.15) / 0.35)
    mx, my = ox + px + 8 - 3 * sip, oy + py - 2 - 12 * sip                                     # the mug, rising for a sip
    d = ImageDraw.Draw(lay)
    d.line([(ox + px, oy + py), (mx - 3, my + 7)], fill=(20, 18, 22), width=9)                  # upper arm + forearm
    d.line([(ox + px, oy + py), (mx - 3, my + 7)], fill=SLEEVE, width=7)
    d.line([(ox + px + 2, oy + py), (mx - 1, my + 7)], fill=(104, 94, 100), width=2)
    d.rounded_rectangle([mx - 3, my - 1, mx + 6, my + 9], 1, fill=(54, 58, 64), outline=(16, 16, 18))   # enamel camp mug
    d.line([(mx - 3, my - 1), (mx + 6, my - 1)], fill=(232, 226, 214))
    d.arc([mx + 4, my + 1, mx + 9, my + 6], 270, 90, fill=(16, 16, 18), width=1)
    d.line([(mx - 2, my + 2), (mx - 2, my + 7)], fill=(120, 124, 130))
    d.ellipse([mx - 5, my + 3, mx + 1, my + 9], fill=SKIN, outline=OUTL)                         # fingers round it
    lit = P2.light_char(lay, t, "cal", key=(255, 228, 190), dapple=False)
    img.alpha_composite(lit.resize((540, 960), Image.NEAREST), (0, 0))
    STEAM.draw(img, (mx * 4 + 8, my * 4 - 4), t, scale=1.6, drift=18)
    return img


# ================================================================== 04 trail (reused)
def s04(t):
    return E.forest(t + 1.2)


# ================================================================== 05 the river, revealed
TRUNK_COL = (24, 20, 18)


def s05(t):
    u = t / 1.5
    cam = Camera(x=-1.4 + 1.5 * ease(u), z=0.4 + 0.5 * u, h=2.5, f=290, hor=520)
    img = E.river_scene(cam, t + 2.0, far_seed=11)
    d = ImageDraw.Draw(img, "RGBA")
    # foreground framing, much nearer than the camera's subject: moves fast and clears the view
    sh = ease(u) * 360
    tx = 40 - sh * 1.1
    d.polygon([(tx - 70, -10), (tx + 22, -10), (tx + 30, 980), (tx - 90, 980)], fill=TRUNK_COL + (255,))   # trunk on the left
    d.line([(tx + 24, -10), (tx + 30, 980)], fill=(255, 210, 150, 120), width=2)
    for k in range(3):
        b = C.bough(520 - k * 90, 40 + k)
        bx, by = int(-60 + k * 40 - sh * (1.4 + 0.3 * k)), int(-40 + k * 90 - sh * 0.25)
        img.alpha_composite(b, (bx, by))
    br = C.bough(460, 47).transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(br, (int(260 + sh * 1.0), int(640 + sh * 0.4)))
    return img


# ================================================================== 06 into the water (reused wade, tighter)
def s06(t):
    zc = 3.75 + E.WADE_V * (t + 0.7) * 1.2
    dist = 2.05
    cam = Camera(x=0.42 - 0.12 * t / 1.5, z=zc - dist, h=1.05, f=380, hor=650)
    img = E.river_scene(cam, t + 4)
    pr = Proj(f=cam.f, h=cam.h, z=dist)
    tt = t + 0.7
    phase = (tt * 1.2 / CAL_WADE["stride_t"]) % 1
    spr, anchor, feet, hands, info = P2.RIG_WADE.frame(phase, pr)
    sx, gy = cam.sx(0, zc), cam.sy(0, zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    dh = float(E.depth(zc))
    ws = int(round(cam.sy(dh, zc))) - oy
    spr = P2.light_char(spr, t, "cal", dapple=False)
    E.water_char(img, spr, ox, oy, ws if dh > 0.01 else 10 ** 6, t)
    if dh > 0.01:
        E.leg_water(img, feet, ox, oy + ws, t, min(1, dh / 0.1))
        d = ImageDraw.Draw(img, "RGBA")
        for tc, sd in P2.RIG_WADE.contacts(tt * 1.2):
            age = tt - tc / 1.2
            if 0 <= age < 0.45:
                fx = [f for f in feet if f[4] == sd]
                lx = ox + (fx[0][0] if fx else anchor[0])
                rr = np.random.default_rng(int(tc * 100))
                for k in range(14):
                    vx, vy = rr.uniform(-70, 70), rr.uniform(-180, -80)
                    px, py = lx + vx * age, oy + ws + vy * age + 420 * age * age
                    if py <= oy + ws + 2:
                        d.rectangle([px, py, px + 1, py + 1], fill=(240, 250, 250, int(230 * (1 - age / 0.45))))
    hx, hy = ox + hands[1][0] + 2, oy + hands[1][1] + 5
    E.rod3d(img, cam, (hx, hy), (0.3, 0.45, zc + 0.05), 34 + np.sin(t * 2.6) * 1.5, yaw=0.3)
    return img


# ================================================================== 07 the cast, low rear three-quarter
LAND7 = (-2.2, E.CAL_Z3 + 7.5)


def s07(t):
    zc = E.CAL_Z3
    tc = t + 0.35                                                       # start just before the lift
    cam = Camera(x=-0.78 - 0.15 * t / 1.5, z=zc - 1.7, h=0.85, f=330, hor=660)
    img = E.river_scene(cam, t + 7, far_seed=13)
    a_sh, a_el, pitch, bend, mode, u = E.cast_state(tc)
    # body through the cast: load (sink and rock back), then drive forward
    lean = 0
    dip = 0
    if 0.6 < tc < 1.2:
        dip = 2 * ease((tc - 0.6) / 0.4)
    elif 1.2 <= tc < 1.6:
        lean, dip = 1, 2 - 2 * ease((tc - 1.2) / 0.4)
    hand, hw = E.stand_in_water(img, cam, zc + 0.0, t, (a_sh, a_el), lean=lean)
    hand = (hand[0], hand[1] + dip)
    yaw = -0.42
    if mode in ("hang", "back"):
        tip_s, tip = E.rod3d(img, cam, hand, hw, pitch, yaw=yaw, bend=bend)
        if mode == "back":                                              # line unrolling behind in a loop
            lay = Image.new("RGBA", img.size)
            ld = ImageDraw.Draw(lay)
            k = (tc - 1.0) / 0.2
            pts = [(tip_s[0] + 40 * s + 30 * s * s, tip_s[1] - 10 * s + (60 * s * s) * (1 - k)) for s in np.linspace(0, 1, 16)]
            ld.line(pts, fill=(255, 250, 236, 190))
            img.alpha_composite(lay)
            E.float_sprite(img, pts[-1][0], pts[-1][1] + 6, 8)
        else:
            fx, fy = tip_s[0] + 6, tip_s[1] + 34
            E.rod3d(img, cam, hand, hw, pitch, yaw=yaw, bend=bend, line_to=(fx, fy), sag=2)
            E.float_sprite(img, fx, fy + 8, 8)
    elif mode == "fly":
        tip_s, tip = E.rod3d(img, cam, hand, hw, pitch, yaw=yaw, bend=bend)
        k = min(1.0, u)
        X = tip[0] + (LAND7[0] - tip[0]) * k
        Z = tip[2] + (LAND7[1] - tip[2]) * k
        Y = tip[1] * (1 - k) + 1.4 * np.sin(np.pi * k) * (1 - k * 0.3)
        fx, fy = cam.sx(X, Z), cam.sy(max(0, Y), Z)
        E.rod3d(img, cam, hand, hw, pitch, yaw=yaw, bend=bend, line_to=(fx, fy), sag=-8)
        E.float_sprite(img, fx, fy, max(4, 8 * 2.2 / (Z - cam.z)))
    else:
        fz = LAND7[1] - cam.z
        fx, fy = cam.sx(LAND7[0], LAND7[1]), cam.sy(0, LAND7[1])
        E.rod3d(img, cam, hand, hw, pitch, yaw=yaw, line_to=(fx, fy - 3), sag=10, alpha_line=130)
        E.float_sprite(img, fx, fy, max(4, 0.16 * cam.f / fz))
        d = ImageDraw.Draw(img, "RGBA")
        age = tc - 2.2
        for kk in range(3):
            aa = age * 0.9 + kk * 0.3
            if aa < 1.2:
                r = 3 + aa * 20
                d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(240, 246, 244, int(170 * (1 - aa / 1.2))))
    return img


# ================================================================== 08 the drift (reused)
def s08(t):
    return E.s4(t + 1.3)


# ================================================================== 09 fish on, dynamic camera
def s09(t):
    zc = E.CAL_Z3
    hs = (t - 0.12) / 0.22
    kick = max(0.0, 1 - abs(t - 0.3) / 0.35)
    shake = kick * 3.0
    push = ease(t / 1.5)
    cam = Camera(x=0.95 - 0.15 * push + 0.01 * shake * np.sin(t * 61), z=zc - 2.3 + 0.35 * push, h=0.95 + 0.004 * shake * np.sin(t * 53),
                 f=330 + 40 * push, hor=620)
    img = E.river_scene(cam, t + 10, far_seed=5)
    a_sh = lerp(30, 150, hs)
    pitch = lerp(24, 80, hs)
    run = np.sin(t * 2.6) * 0.4 + t * 0.35
    hand, hw = E.stand_in_water(img, cam, zc, t, (a_sh, -24), lean=1 if t > 0.25 else 0)
    eX, eZ = 0.9 + run, zc + 4.2
    ex, ey = cam.sx(eX, eZ), cam.sy(0, eZ)
    bend = 0.0 if t < 0.22 else 0.38 + 0.07 * np.sin(t * 10)
    E.rod3d(img, cam, hand, hw, pitch, bend=bend, line_to=(ex, ey), sag=0, alpha_line=210)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([ex - 6, ey - 1, ex + 6, ey + 2], outline=(240, 246, 244, 210))
    if 0.2 < t < 0.6:                                                   # spray off the line as it comes tight
        rr = np.random.default_rng(int(t * 30))
        for k in range(20):
            q = rr.random()
            px = hand[0] + (ex - hand[0]) * (0.5 + 0.5 * q) + rr.normal(0, 3)
            py = hand[1] + (ey - hand[1]) * (0.5 + 0.5 * q) + rr.normal(0, 3)
            d.point((px, py), fill=(250, 252, 252, 180))
    jt = t - 0.75
    if 0 <= jt < 0.6:                                                   # the steelhead clears the water
        uu = jt / 0.6
        sc = cam.f / (eZ - cam.z)
        L = int(0.75 * sc)
        fish, snout, mouth = C.steelhead(L, phase=jt * 3, amp=0.1)
        fish = fish.rotate(np.degrees((0.5 - uu) * 1.2), expand=True, resample=Image.NEAREST)
        fx = ex + (uu - 0.5) * 0.5 * sc
        fy = ey - np.sin(np.pi * uu) * 0.55 * sc
        img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - fish.height / 2)))
    for burst in (0.75, 1.35):
        a_ = t - burst
        if 0 <= a_ < 0.45:
            rr = np.random.default_rng(int(burst * 10))
            for k in range(30):
                vx, vy = rr.uniform(-100, 100), rr.uniform(-220, -70)
                px, py = ex + vx * a_, ey + vy * a_ + 460 * a_ * a_
                if py <= ey + 1:
                    d.rectangle([px, py, px + 1, py + 1], fill=(245, 250, 250, int(240 * (1 - a_ / 0.45))))
            r = 6 + a_ * 80
            d.ellipse([ex - r, ey - r * 0.22, ex + r, ey + r * 0.22], outline=(245, 250, 250, int(200 * (1 - a_ / 0.45))))
    return img


# ================================================================== 10 the catch (close-up, kept in the water)
WTEX = V.aniso_noise(LW * 2, LH * 2, 91, cx=26, cy=6)
BED = None


def river_bed():
    a = np.zeros((LH, LW, 3), np.float32)
    n = V.noise2d(LW, LH, 93, cell=14, octaves=2)
    a[:] = np.stack([88 + 30 * n, 92 + 28 * n, 78 + 20 * n], -1)
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(94)
    for i in range(900):
        x, y, r = rng.uniform(0, LW), rng.uniform(0, LH), rng.uniform(1.5, 6)
        c = [(150, 142, 128), (120, 112, 100), (170, 160, 140), (104, 100, 92), (156, 132, 106)][i % 5]
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=tuple(int(v * 0.8) for v in c))
        d.ellipse([x - r, y - r * 0.7, x + r * 0.5, y], fill=c)
    return np.asarray(img).astype(np.float32)


BED = river_bed()


def water_surface(t, tint=(52, 104, 108), k=0.55):
    """Looking down into clear shallow water: the bed wobbles under moving light and dark ripples."""
    yy, xx = np.mgrid[0:LH, 0:LW]
    off = (np.sin(yy * 0.21 + t * 4) * 1.6 + np.sin(xx * 0.17 + t * 3) * 1.0).astype(int)
    bed = BED[yy, np.clip(xx + off, 0, LW - 1)]
    n = WTEX[(yy + int(t * 30)) % (LH * 2), (xx + int(t * 8)) % (LW * 2)]
    a = bed * (1 - k) + np.array(tint) * k
    a = a * (0.9 + 0.22 * n[..., None])
    a[n > 0.74] = (236, 246, 240)
    return a


def s10(t):
    a = water_surface(t)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # the net: Brody holds it in the water, hoop just under the surface
    hoop = (104 + np.sin(t * 2) * 1.5, 186 - 8 * ease((t - 0.8) / 0.6))
    # the fish, led in on Cal's line from upstream (top left), sliding head-first into the hoop
    p = ease(t / 0.85)
    fx, fy = lerp(8, 92, p), lerp(92, 176, p)
    fish, snout, mouth = C.steelhead(92, phase=t * (2.2 if t < 0.85 else 3.6), amp=0.05 if t < 0.85 else 0.09)
    fish = fish.rotate(-38 + 10 * p, expand=True, resample=Image.NEAREST)
    fa = np.array(fish).astype(np.float32)                              # under the surface: water tint, lower contrast
    fa[..., :3] = fa[..., :3] * 0.72 + np.array([60, 110, 112]) * 0.28
    fish = V.to_img(fa)
    C.landing_net(img, hoop, 46, 26, (150, 82), sag=0.6, t=t)
    img.alpha_composite(fish, (int(fx - fish.width / 2), int(fy - fish.height / 2)))
    if t > 0.85:                                                        # mesh over the fish once it is in the bag
        lay = Image.new("RGBA", img.size)
        ld = ImageDraw.Draw(lay)
        for k in range(-6, 7):
            ld.line([(hoop[0] + k * 8 - 30, hoop[1] - 30), (hoop[0] + k * 8 + 30, hoop[1] + 50)], fill=(214, 226, 218, 70))
            ld.line([(hoop[0] + k * 8 + 30, hoop[1] - 30), (hoop[0] + k * 8 - 30, hoop[1] + 50)], fill=(214, 226, 218, 70))
        m = Image.new("L", img.size)
        ImageDraw.Draw(m).ellipse([hoop[0] - 44, hoop[1] - 24, hoop[0] + 44, hoop[1] + 40], fill=255)
        img.paste(Image.alpha_composite(img.copy(), lay), (0, 0), m)
    # the surface line where the hoop breaks it, rings, drips off the rim
    d = ImageDraw.Draw(img, "RGBA")
    for kk in range(1):
        age = (t * 0.7) % 1
        r = 46 + age * 24
        d.ellipse([hoop[0] - r, hoop[1] - r * 0.56, hoop[0] + r, hoop[1] + r * 0.56], outline=(236, 246, 244, int(110 * (1 - age))))
    # line from the top-left to the fish's mouth
    ang = np.radians(-38 + 10 * p)
    mx = fx + np.cos(ang) * 50
    my = fy - np.sin(ang) * 50
    d.line([(-4, -30), (mx, my)], fill=(250, 246, 236, 170))
    # Brody's arm holding the net handle (yellow sleeve) from the top right; Cal's shins in the water at the left
    d.line([(150, 82), (170, 58)], fill=(28, 26, 26, 255), width=4)
    hand_lr(d, 156, 74, side=-1, pinch=0.6, sleeve=YELLOW, from_xy=(214, 10), k=1.4)
    return up3(img)


# ================================================================== 11 the release (underwater)
UW_P = C.Motes(LW, LH, 90, 17)


def underwater_bg(t):
    a = V.grad(LW, LH, [(0, (150, 200, 196)), (0.12, (96, 160, 160)), (0.55, (40, 98, 104)), (1, (22, 58, 66))])
    yy, xx = np.mgrid[0:LH, 0:LW]
    for k in range(5):                                                   # light shafts from the surface, swaying
        x0 = 30 + k * 34 + np.sin(t * 0.9 + k) * 6
        sl = 0.35
        dx = xx - (x0 + yy * sl)
        a += (np.clip(1 - np.abs(dx) / (6 + k), 0, 1) * np.clip(1 - yy / 260, 0, 1) * 34)[..., None] * np.array([1.0, 1.0, 0.9])
    surf = 18 + np.sin(xx * 0.12 + t * 3) * 3 + np.sin(xx * 0.31 - t * 4) * 1.5           # the underside of the surface
    s = yy < surf
    a[s] = a[s] * 0.5 + np.array([230, 246, 240]) * 0.5
    a[np.abs(yy - surf) < 1] = (240, 252, 248)
    return a


def s11(t):
    a = underwater_bg(t)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(5)
    d.polygon([(0, 270), (40, 262), (90, 268), (140, 258), (180, 264), (180, 320), (0, 320)], fill=(70, 82, 72))  # gravel bed
    for i in range(160):
        x, y, r = rng.uniform(0, LW), rng.uniform(262, LH), rng.uniform(1, 4)
        c = [(110, 118, 104), (88, 96, 86), (130, 132, 116)][i % 3]
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=c)
    d.polygon([(118, 262), (132, 236), (160, 232), (176, 252), (170, 266)], fill=(58, 70, 66), outline=(30, 40, 40))   # a boulder
    d.line([(132, 236), (160, 232)], fill=(150, 190, 180))
    for k in range(5):                                                   # weed swaying in the current
        x0 = 20 + k * 22
        d.line([(x0, 268), (x0 + 6 + np.sin(t * 2 + k) * 4, 244), (x0 + 12 + np.sin(t * 2 + k + 1) * 6, 226)], fill=(60, 100, 60), width=2)
    # Cal's hands opening under the surface (sleeves pushed up, skin tinted by the water)
    opn = ease((t - 0.25) / 0.4)
    sk = tuple(int(v * 0.75 + w_ * 0.25) for v, w_ in zip(SKIN, (60, 120, 120)))
    sl = tuple(int(v * 0.7 + w_ * 0.3) for v, w_ in zip(SLEEVE, (60, 120, 120)))
    hx, hy = 56 - opn * 16, 104 - opn * 26
    hand_lr(d, hx, hy, side=1, pinch=0.0, sleeve=sl, from_xy=(hx - 70, 0), skin=sk, k=1.05)
    hx2, hy2 = 104 + opn * 10, 108 - opn * 22
    hand_lr(d, hx2, hy2, side=-1, pinch=0.0, sleeve=sl, from_xy=(hx2 + 66, 0), skin=sk, k=1.05)
    # the steelhead kicks out of the hands and swims away, down and into the blue
    go = ease((t - 0.35) / 1.15)
    L = int(lerp(108, 40, go))
    fish, snout, mouth = C.steelhead(L, phase=t * lerp(1.2, 4.0, go), amp=lerp(0.04, 0.11, min(1, go * 2)))
    fx, fy = lerp(76, 150, go), lerp(96, 176, go)
    fa = np.array(fish).astype(np.float32)
    fade = 0.25 + 0.55 * go
    fa[..., :3] = fa[..., :3] * (1 - fade) + np.array([40, 100, 106]) * fade
    img.alpha_composite(V.to_img(fa), (int(fx - fish.width / 2), int(fy - fish.height / 2)))
    if go > 0.05:                                                        # bubbles off the tail kick
        for k in range(8):
            age = (t * 1.6 + k / 8) % 1
            bx = fx - L * 0.5 - k * 3 + np.sin(age * 9 + k) * 2
            by = fy - age * 60
            d.ellipse([bx - 1, by - 1, bx + 1, by + 1], outline=(230, 246, 240, int(200 * (1 - age))))
    UW_P.draw(img, t, col=(210, 236, 226), alpha=140, flow=(10, 2))
    return up3(img)


# ================================================================== 12 rainy days: a narrow spruce river
def rx0_rain(z):
    return 0.2 + 0.5 * np.sin(z / 10.0)


def paint_rain_far(w, h):
    X = (np.arange(w) / 40 - 16)[None, :]
    Z = (np.arange(h) / 40)[:, None]
    n1 = V.noise2d(w, h, 101, cell=24, octaves=3)
    bank = np.stack([62 + 20 * n1, 64 + 20 * n1, 60 + 18 * n1], -1)                       # dark wet slate
    moss = np.stack([46 + 16 * n1, 66 + 20 * n1, 44 + 12 * n1], -1)
    x0 = rx0_rain(Z)
    g = np.where((X < x0 - 2.2)[..., None], moss, bank)
    g = np.where((X > x0 + 6.5)[..., None], moss, g)
    img = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(102)
    for i in range(3500):
        z0, x0_ = rng.uniform(0, 60), rng.uniform(-16, 16)
        r = rng.uniform(1, 4)
        c = [(84, 88, 90), (70, 72, 76), (100, 102, 100), (60, 62, 64)][i % 4]
        cx, cy = (x0_ + 16) * 40, z0 * 40
        d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=c)
        d.point((cx - r * 0.3, cy - r * 0.4), fill=(150, 156, 160))                        # wet sheen
    return np.asarray(img).astype(np.float32)


def paint_rain_near(gr):
    P_ = gr.nppm
    w, h = int((gr.nx1 - gr.nx0) * P_), int(gr.nz1 * P_)
    xs = ((np.arange(w) / P_ + gr.nx0 - gr.x0) * 40).astype(int)
    zs = (np.arange(h) / P_ * 40).astype(int)
    base = gr.far[zs][:, xs].copy()
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(103)
    for i in range(9000):
        z0, x0_ = rng.uniform(0, gr.nz1), rng.uniform(gr.nx0, gr.nx1)
        r = rng.uniform(1.5, 6)
        c = np.array([(84, 88, 90), (70, 72, 76), (104, 106, 104), (60, 62, 64)][i % 4], np.float32) * rng.uniform(0.85, 1.1)
        cx, cy = (x0_ - gr.nx0) * P_, z0 * P_
        d.ellipse([cx - r, cy - r * 0.65, cx + r, cy + r * 0.65], fill=tuple(int(v * 0.75) for v in c))
        d.ellipse([cx - r, cy - r * 0.65, cx + r * 0.5, cy - r * 0.1], fill=tuple(int(v) for v in c))
        d.point((cx - r * 0.4, cy - r * 0.4), fill=(176, 182, 186))
    return np.asarray(img).astype(np.float32)


GR_RAIN = F.Ground(paint_rain_far, paint_rain_near, -16, 16, 60, 10, nx=(-5, 6), nppm=160)
FOG_RAIN = (150, 160, 164)
RWATER = V.aniso_noise(1280, 2400, 104, cx=30, cy=8)


def make_rain_water(backdrop):
    def water(row, X, Zw, z, y, t):
        x0 = rx0_rain(Zw)
        m = (X > x0) & (X < x0 + 6.0)
        if not m.any():
            return row
        dpt = np.clip((X - x0) * 0.35, 0, 0.8) * np.clip((x0 + 6.0 - X) * 0.5, 0, 1)
        u = ((X + 16) * 40).astype(int) % 1280
        v = int((Zw - t * 1.4) * 40) % 2400                                 # current runs away from us
        n = RWATER[v, u]
        k = np.clip(0.2 + dpt * 0.9, 0, 0.85)[:, None]
        out = row * (1 - k) + np.array([28, 44, 48]) * k
        ym = int(np.clip(2 * backdrop["hor"] - y, 0, H - 1))
        fr = float(np.clip(0.1 + (z - 2) / 20, 0.08, 0.55))
        out = out * (1 - fr) + backdrop["a"][ym] * 0.8 * fr
        out = out * (0.92 + 0.14 * n[:, None])
        rings = C.rain_rings(X, Zw, z, t, cell=0.32, speed=0.24) * float(np.clip((z - 0.8) / 2.0, 0.25, 1.0))
        out = out + (np.array([220, 228, 232]) - out) * (rings[:, None] * 0.6)
        foam = (n > 0.78) & (dpt > 0.15) & (z > 3.0)
        out[foam] = out[foam] * 0.55 + np.array([214, 222, 224]) * 0.45
        return np.where(m[:, None], out, row)
    return water


def make_rain_world():
    rng = np.random.default_rng(105)
    objs = []
    for i in range(170):
        z = rng.uniform(2, 60)
        side = rng.choice([-1, 1])
        x = rx0_rain(z) - rng.uniform(2.6, 11) if side < 0 else rx0_rain(z) + 6.0 + rng.uniform(1.2, 9)
        objs.append(("tree", z, x, "spruce" if rng.random() < 0.8 else "birch", int(rng.integers(0, 14)), rng.random() < 0.5))
    rocks = [(rng.uniform(4, 14), rng.uniform(1.0, 5.0), int(rng.integers(0, 8)), round(rng.uniform(0.3, 0.6), 1)) for _ in range(12)]
    return objs, rocks


RAIN_OBJS, RAIN_ROCKS = make_rain_world()
RAIN = C.Rain(W, H, 600, 9, slant=0.16)


def rain_sky(cam):
    a = V.grad(W, H, [(0, (104, 112, 120)), (0.4, (140, 148, 152)), (0.58, FOG_RAIN), (1, FOG_RAIN)])
    for base, amp, sd, top, bot in [(cam.hor - 70, 22, 111, (96, 108, 108), (90, 102, 102)), (cam.hor - 30, 12, 112, (72, 84, 82), (66, 78, 76))]:
        V.ridge(a, base, amp, sd, top, bot)
    return a


def s12(t):
    zc = 2.9
    cam = Camera(x=0.85 + 0.1 * t, z=0.5 + 0.12 * t, h=1.5, f=320, hor=560)
    bd = rain_sky(cam)
    a = bd.copy()
    render_ground_fog(a, cam, GR_RAIN, t, make_rain_water({"a": bd, "hor": cam.hor}), fogcol=FOG_RAIN, start=3, span=30, cap=0.88)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    items = [(o[1], "t", o) for o in RAIN_OBJS] + [(r[0], "r", r) for r in RAIN_ROCKS] + [(zc, "c", None)]
    for Z, k, o in sorted(items, key=lambda q: -q[0]):
        if Z - cam.z < 0.8:
            continue
        if k == "t":
            draw_tree(img, o, cam, "rain", FOG_RAIN, start=3, span=30, cap=0.88)
        elif k == "r":
            Zr, Xr, sd, sz = o
            draw_boulder(img, cam, Xr + rx0_rain(Zr), Zr, sd, sz, t, FOG_RAIN)
        else:
            cal_on_bank(img, cam, t, rx0_rain(zc) - 0.35, zc)
    RAIN.draw(img, t, col=(206, 214, 222))
    return img


def draw_boulder(img, cam, X, Z, seed, size, t, fogcol):
    z = Z - cam.z
    m = F.rock(seed, size)
    s = cam.f / z / PPM
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    sx = cam.sx(X, Z)
    if sx + w < 0 or sx - w > W:
        return
    a = np.array(m.resize((w, h), Image.NEAREST)).astype(np.float32)
    a[..., :3] = a[..., :3] * np.array([0.62, 0.68, 0.7])                                  # wet, dark
    k = float(np.clip((z - 3) / 30, 0, 0.88))
    a[..., :3] = a[..., :3] * (1 - k) + np.array(fogcol) * k
    sub = int(h * 0.3)
    a[h - sub:, 3] = 0
    gy = cam.sy(0.15, Z)
    img.alpha_composite(V.to_img(a), (int(sx - w / 2), int(gy - (h - sub))))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(sx - w / 2, gy), (sx + w / 2, gy)], fill=(220, 228, 230, 180))
    uu = (t * 1.5) % 1
    d.line([(sx - w / 2, gy + 1), (sx - w / 2 + uu * w * 0.4, gy + 2 + uu * 3)], fill=(220, 228, 230, int(160 * (1 - uu))))


def cal_on_bank(img, cam, t, X, Zc):
    """Cal on the wet gravel at the water's edge, rod held out over the run, float out in the seam."""
    pr = Proj(f=cam.f, h=cam.h, z=Zc - cam.z)
    spr, anchor, feet, hands, info = E.IDLE.frame(0.25, pr, arm_angle=34)
    sx, gy = cam.sx(X, Zc), cam.sy(0, Zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    spr_a = spr.copy()
    _, px, py = hands[1]
    hand = E.draw_arm(spr_a, (px, py), 34, -30)
    a = np.array(P2.light_char(spr_a, t, "cal", key=(190, 200, 210), dapple=False)).astype(np.float32)
    a[..., :3] *= np.array([0.8, 0.84, 0.88])
    wet = a[..., 3] > 0                                                    # rain sheen on the top edges
    top = wet & ~np.roll(wet, 2, 0)
    a[top, :3] = a[top, :3] * 0.6 + np.array([220, 228, 236]) * 0.4
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([sx - 26, gy - 3, sx + 26, gy + 4], fill=(20, 22, 24, 130))
    img.alpha_composite(V.to_img(a), (ox, oy))
    hw = (X + 0.32, 0.45 + 0.75 * (1 - np.cos(np.radians(34))) / 2, Zc + 0.05)
    fX, fZ = X + 2.6 + 0.25 * np.sin(t * 0.8), Zc + 5.5 + t * 0.6
    fx, fy = cam.sx(fX, fZ), cam.sy(0, fZ)
    E.rod3d(img, cam, (ox + hand[0], oy + hand[1]), hw, 30, yaw=0.45, line_to=(fx, fy - 2), sag=8, alpha_line=120)
    E.float_sprite(img, fx, fy + np.sin(t * 3) * 0.8, max(4, 0.16 * cam.f / (fZ - cam.z)))


# ================================================================== 13 autumn: a maple-lined bank
def trail_a(z):
    return -1.9 + 0.5 * np.sin(z / 8.0)


def rx0_aut(z):
    return 0.1 + 0.6 * np.sin(z / 12.0)


def paint_aut_far(w, h):
    X = (np.arange(w) / 40 - 16)[None, :]
    Z = (np.arange(h) / 40)[:, None]
    n1 = V.noise2d(w, h, 121, cell=30, octaves=3)
    n2 = V.noise2d(w, h, 122, cell=6, octaves=2)
    litter = np.stack([150 + 50 * n2, 84 + 34 * n2, 40 + 16 * n1], -1)                    # fallen leaves
    red = (n2 > 0.62)[..., None]
    litter = np.where(red, np.array([176, 56, 34], np.float32) * (0.8 + 0.3 * n1[..., None]), litter)
    gold = (n2 < 0.3)[..., None]
    litter = np.where(gold, np.array([210, 160, 60], np.float32) * (0.8 + 0.3 * n1[..., None]), litter)
    path_ = np.abs(X - trail_a(Z)) < 0.55 + 0.1 * n1
    g = np.where(path_[..., None], np.stack([128 + 20 * n2, 100 + 16 * n2, 70 + 10 * n2], -1), litter)
    x0 = rx0_aut(Z)
    gravel = (X > x0 - 0.7) & (X <= x0)
    g = np.where(gravel[..., None], np.stack([160 + 20 * n1, 146 + 18 * n1, 120 + 14 * n1], -1), g)
    return g


def paint_aut_near(gr):
    P_ = gr.nppm
    w, h = int((gr.nx1 - gr.nx0) * P_), int(gr.nz1 * P_)
    xs = ((np.arange(w) / P_ + gr.nx0 - gr.x0) * 40).astype(int)
    zs = (np.arange(h) / P_ * 40).astype(int)
    base = gr.far[zs][:, xs].copy()
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(123)
    for i in range(14000):                                                  # individual leaves on the ground
        z0, x0_ = rng.uniform(0, gr.nz1), rng.uniform(gr.nx0, gr.nx1)
        if x0_ > rx0_aut(z0):
            continue
        cx, cy = (x0_ - gr.nx0) * P_, z0 * P_
        c = C.Leaves.COLS[i % 5]
        r = rng.uniform(1.5, 3.5)
        d.polygon([(cx - r, cy), (cx, cy - r * 0.6), (cx + r, cy), (cx, cy + r * 0.6)], fill=tuple(int(v * rng.uniform(0.7, 1.05)) for v in c))
    return np.asarray(img).astype(np.float32)


GR_AUT = F.Ground(paint_aut_far, paint_aut_near, -16, 16, 50, 12, nx=(-6, 5), nppm=120)
FOG_AUT = (226, 214, 196)
AWATER = V.aniso_noise(1280, 2000, 124, cx=36, cy=6)


def make_aut_water(backdrop):
    def water(row, X, Zw, z, y, t):
        x0 = rx0_aut(Zw)
        m = X > x0
        if not m.any():
            return row
        dpt = np.clip((X - x0) * 0.3, 0, 0.7)
        u = ((X + 16) * 40).astype(int) % 1280
        v = int((Zw + t * 0.9) * 40) % 2000
        n = AWATER[v, u]
        k = np.clip(0.15 + dpt, 0, 0.8)[:, None]
        out = row * (1 - k) + np.array([44, 88, 96]) * k
        ym = int(np.clip(2 * backdrop["hor"] - y, 0, H - 1))
        fr = float(np.clip(0.1 + (z - 2) / 20, 0.08, 0.5))
        out = out * (1 - fr) + backdrop["a"][ym] * 0.85 * fr
        out = out * (0.93 + 0.13 * n[:, None])
        out[(n > 0.73)] = (255, 236, 200)
        return np.where(m[:, None], out, row)
    return water


def make_aut_world():
    rng = np.random.default_rng(125)

    def xfun(r, z):
        x = r.uniform(-16, rx0_aut(z) - 0.8)
        return None if abs(x - trail_a(z)) < 1.3 else x
    objs = []
    for x, z in F.scatter(rng, 150, 1.0, 50, xfun, minsep=1.5):
        r = rng.random()
        kind = "maple" if r < 0.62 else "birch" if r < 0.85 else "spruce"
        objs.append(("tree", z, x, kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    for i in range(40):                                                     # far bank, across the river
        objs.append(("tree", rng.uniform(14, 48), rng.uniform(9, 22), ["maple", "maple", "birch", "spruce"][i % 4], int(rng.integers(0, 14)), rng.random() < 0.5))
    return objs


AUT_OBJS = make_aut_world()
LEAVES = C.Leaves(W, H, 70, 8)


def aut_sky(cam):
    a = V.grad(W, H, [(0, (92, 150, 206)), (0.35, (170, 196, 214)), (0.55, FOG_AUT), (1, FOG_AUT)])
    V.glow(a, 120, cam.hor - 150, 260, (255, 236, 200), 0.5, 1.6)
    for base, amp, sd, top, bot in [(cam.hor - 54, 16, 131, (170, 130, 110), (156, 120, 100)), (cam.hor - 22, 10, 132, (140, 96, 70), (126, 86, 62))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 226, 180), rim_k=0.3)
    return a


def s13(t):
    zc = 3.6 + P2.SPEED * t
    X = trail_a(zc)
    cam = Camera(x=X + 1.05 + 0.03 * np.sin(t), z=zc - 2.9, h=1.75, f=340, hor=560)
    bd = aut_sky(cam)
    a = bd.copy()
    render_ground_fog(a, cam, GR_AUT, t, make_aut_water({"a": bd, "hor": cam.hor}), fogcol=FOG_AUT, start=6, span=50)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    LEAVES.draw(img, t, wind=26, near=0.6)                                  # far leaves behind the trees too
    items = [(o[1], "t", o) for o in AUT_OBJS] + [(zc, "c", None)]
    shadows = Image.new("RGBA", (W, H))
    pr = Proj(f=cam.f, h=cam.h, z=zc - cam.z)
    ph = (t / P2.RIG_CAL.stride_t) % 1
    P2.draw_walker(None, shadows, P2.RIG_CAL, ph, X, zc, cam, pr, t, "cal")
    for Z, k, o in sorted(items, key=lambda q: -q[0]):
        if k == "t":
            draw_tree(img, o, cam, "autumn", FOG_AUT, start=6, span=50)
        else:
            img.alpha_composite(shadows)
            P2.draw_walker(img, None, P2.RIG_CAL, ph, X, zc, cam, pr, t, "cal", rod=True)
    LEAVES.draw(img, t + 3.0, wind=34, near=1.3)
    return img


# ================================================================== 14 friends on the river
IDLE_B = WalkRig("brody", scale=S, step=0.001, stride_t=1.0, lift=0, bob=0, sway=0, hip_tilt=0, shoulder_tilt=0, arm=0)


def stranger(i):
    """Other anglers: Cal's build with their own clothes (palette swap by region)."""
    base = cal_back(False)
    a = np.array(base).astype(np.float32)
    jackets = [(168, 52, 44), (96, 112, 60), (54, 84, 140)]
    hats = [(40, 40, 44), (190, 160, 100), (150, 40, 40)]
    rgb = a[..., :3]
    grey = (np.abs(rgb[..., 0] - rgb[..., 1]) < 22) & (np.abs(rgb[..., 1] - rgb[..., 2]) < 22) & (rgb.mean(-1) > 90) & (a[..., 3] > 0)
    rows = np.arange(a.shape[0])[:, None]
    lum = rgb.mean(-1, keepdims=True) / 135
    for (r0, r1), col in (((0, 30), hats[i]), ((56, 118), jackets[i])):
        m = grey & (rows >= r0) & (rows < r1)
        rgb[m] = np.clip(np.array(col) * lum[m], 0, 255)
    a[..., :3] = rgb
    im = Image.fromarray(a.astype(np.uint8))
    return im.resize((int(im.width * S), int(im.height * S)), Image.NEAREST)


STRANGERS = [stranger(i) for i in range(3)]


def golden_backdrop(cam):
    a = V.grad(W, H, [(0, (110, 150, 196)), (0.35, (220, 200, 170)), (0.52, (255, 206, 140)), (1, (255, 206, 140))])
    V.glow(a, 460, cam.hor - 60, 300, (255, 214, 150), 0.7, 1.5)
    for base, amp, sd, top, bot in [(cam.hor - 64, 18, 141, (150, 140, 130), (136, 128, 118)), (cam.hor - 26, 9, 142, (96, 100, 70), (80, 88, 60))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 210, 150), rim_k=0.45)
    return a


def friends_scene(cam, t):
    bd = golden_backdrop(cam)
    a = bd.copy()
    P2.render_ground(a, cam, P2.GR_R, t, P2.make_water_fn({"a": bd, "hor": cam.hor}))
    a = a * 0.86 + np.array([255, 190, 120]) * 0.14
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    rng = np.random.default_rng(17)
    far = [("tree", rng.uniform(25, 42), rng.uniform(-30, 34), ["birch", "birch", "maple", "pine"][i % 4], int(rng.integers(0, 14)), rng.random() < 0.5)
           for i in range(80)]
    for o in sorted(far, key=lambda q: -q[1]):
        draw_tree(img, o, cam, "gold", (255, 214, 160))
    return img


def wade_static(img, cam, spr, X, Zc, t, ph, who="cal"):
    """A figure standing in the river: legs under the surface, rings at the shins, a gentle sway."""
    sx, gy = cam.sx(X, Zc), cam.sy(0, Zc)
    s = (Zc - cam.z)
    k = 2.6 / s
    im = spr if abs(k - 1) < 0.02 else spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.NEAREST)
    im = P2.light_char(im, t, who, key=(255, 200, 140), dapple=False)
    ox, oy = int(sx - im.width / 2 + np.sin(t * 0.8 + ph) * 0.6), int(gy - im.height + 2)
    ws = int(cam.sy(float(E.depth(Zc)), Zc)) - oy
    E.water_char(img, im, ox, oy, ws, t + ph)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(sx - im.width * 0.32, oy + ws), (sx + im.width * 0.32, oy + ws)], fill=(240, 246, 244, 190))
    age = (t * 0.7 + ph) % 1
    r = im.width * (0.35 + age * 0.6)
    d.ellipse([sx - r, oy + ws - r * 0.14, sx + r, oy + ws + r * 0.14], outline=(240, 246, 244, int(110 * (1 - age))))
    return ox, oy, im


def s14(t):
    u = t / 2.0
    cam = Camera(x=1.1 + 0.5 * ease(u), z=2.2 - 0.4 * u, h=2.0, f=330, hor=560)
    img = friends_scene(cam, t)
    people = [("s", 7.2, 13.6, 2, 0.2), ("s", 3.6, 11.2, 1, 1.4), ("s", -3.6, 12.2, 0, 2.2),
              ("brody", 1.3, 6.4, None, 0.7), ("cal", -0.4, 6.0, None, 0.0)]
    for kind, X, Z, i, ph in sorted(people, key=lambda q: -q[2]):
        if kind == "s":
            ox, oy, im = wade_static(img, cam, STRANGERS[i], X, Z, t, ph)
            hx, hy = ox + im.width * 0.82, oy + im.height * 0.5
            pitch = 34 + 3 * np.sin(t * 1.3 + ph)
            fz = Z + 6
            E.rod3d(img, cam, (hx, hy), (X + 0.3, 0.5, Z), pitch, yaw=0.3 + 0.1 * i, L=3.2,
                    line_to=(cam.sx(X + 2.2, fz), cam.sy(0, fz)), sag=6, alpha_line=90)
        elif kind == "brody":
            pr = Proj(f=cam.f, h=cam.h, z=Z - cam.z)
            spr, anchor, feet, hands, info = IDLE_B.frame(0.25, pr)
            ox, oy, im = wade_static(img, cam, spr, X, Z, t, ph, who="brody")
            k = im.width / spr.width
            hx, hy = ox + hands[1][0] * k, oy + hands[1][1] * k
            E.rod3d(img, cam, (hx, hy), (X + 0.3, 0.5, Z), 40 + 2 * np.sin(t * 1.1), yaw=0.15, L=3.2,
                    line_to=(cam.sx(X + 1.2, Z + 6), cam.sy(0, Z + 6)), sag=6, alpha_line=110)
        else:
            pr = Proj(f=cam.f, h=cam.h, z=Z - cam.z)
            spr, anchor, feet, hands, info = E.IDLE.frame(0.25, pr, arm_angle=30)
            spr_a = spr.copy()
            _, px, py = hands[1]
            hand = E.draw_arm(spr_a, (px, py), 30, -30)
            ox, oy, im = wade_static(img, cam, spr_a, X, Z, t, ph)
            k = im.width / spr.width
            fX, fZ = X + 0.6 + t * 0.25, Z + 6.5
            E.rod3d(img, cam, (ox + hand[0] * k, oy + hand[1] * k), (X + 0.3, 0.55, Z), 32, yaw=0.08, L=3.3,
                    line_to=(cam.sx(fX, fZ), cam.sy(0, fZ) - 2), sag=8, alpha_line=120)
            E.float_sprite(img, cam.sx(fX, fZ), cam.sy(0, fZ), 5)
    return img


# ================================================================== 15 the good days
def driftwood(w, h, seed=3):
    """A weathered driftwood log lying along the bank: lumpy silvered bark, a broken end, root stubs."""
    rng = np.random.default_rng(seed)
    w, h = int(w), int(h)
    im = Image.new("RGBA", (w + 24, h + 16))
    d = ImageDraw.Draw(im)
    top = [(12 + x, 8 + h * (0.06 + 0.1 * (1 - np.sin(np.pi * x / w))) + np.sin(x * 0.05 + seed) * h * 0.05 + rng.uniform(-1, 1)) for x in np.linspace(0, w, 40)]
    bot = [(12 + x, 8 + h + rng.uniform(-1, 1)) for x in np.linspace(w, 0, 40)]
    d.polygon(top + bot, fill=(124, 108, 96, 255), outline=(40, 30, 26, 255))
    arr = np.array(im).astype(np.float32)                                              # round it: lit top, shaded belly
    v = np.clip((np.arange(arr.shape[0])[:, None] - 8) / h, 0, 1)
    shade = (1.18 - 0.75 * v ** 1.3)
    arr[..., :3] *= shade[..., None]
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for k in range(int(w / 5)):                                                       # long weathering cracks
        x = rng.uniform(16, w + 6)
        y = rng.uniform(8 + h * 0.3, 8 + h * 0.95)
        d.line([(x, y), (x + rng.uniform(8, 26), y + rng.uniform(-1, 1))], fill=(86, 72, 64, 255))
    for k in range(int(w / 9)):
        x = rng.uniform(16, w + 6)
        d.line([(x, 8 + h * 0.2), (x + rng.uniform(5, 14), 8 + h * 0.22)], fill=(170, 154, 138, 255))
    d.line(top, fill=(255, 196, 140, 255), width=2)                                    # sunset rim along the top
    d.polygon([(w + 10, 8 + h * 0.15), (w + 22, 8 + h * 0.3), (w + 16, 8 + h * 0.5), (w + 23, 8 + h * 0.7), (w + 12, 8 + h)],
              fill=(150, 126, 100, 255), outline=(40, 30, 26, 255))                    # broken end
    d.line([(12, 8 + h * 0.4), (0, 8 + h * 0.1)], fill=(96, 80, 70, 255), width=4)     # root stubs
    d.line([(12, 8 + h * 0.7), (2, 8 + h * 0.9)], fill=(96, 80, 70, 255), width=3)
    d.line([(w * 0.62, 8 + h * 0.1), (w * 0.66, -2)], fill=(110, 94, 82, 255), width=3)  # branch stub
    return im


LOG = None
GRASS = [(int(x), float(h), float(ph)) for x, h, ph in zip(np.linspace(-10, 550, 130), np.random.default_rng(5).uniform(40, 130, 130),
                                                           np.random.default_rng(6).uniform(0, 6.28, 130))]


def s15(t, u=None):
    u = ease(t / 2.5) if u is None else u
    zc = P2.EDGE - 0.4
    dist = 1.85 + 1.25 * u
    cam = Camera(x=-0.15 + 0.25 * u, z=zc - dist, h=1.05 + 0.08 * u, f=340, hor=630 + int(20 * u))
    img = E.river_scene(cam, t + 14, sunset=True, far_seed=19)
    d = ImageDraw.Draw(img, "RGBA")
    gy = cam.sy(0, zc)
    sc = cam.f / dist
    lw, lh = 2.5 * sc, 0.48 * sc
    log = driftwood(lw, lh, 4)
    lx = cam.sx(-1.15, zc)
    d.ellipse([lx - 10, gy - 6, lx + lw + 30, gy + 10], fill=(28, 14, 14, 150))           # contact shadow
    img.alpha_composite(log, (int(lx - 12), int(gy - lh - 8)))
    seat_y = gy - lh * 0.86
    k = (2.4 / dist)
    for who, X, spr, ph, hr in [("brody", 0.42, E.BRO_SEAT, 0.4, int(68 * S)), ("cal", -0.42, E.CAL_SEAT, 0.0, int(56 * S))]:
        fr = E.seat_frame(spr, t, ph, hr)
        fr = fr.resize((max(1, int(fr.width * k)), max(1, int(fr.height * k))), Image.NEAREST)
        fr = P2.light_char(fr, t, who, key=(255, 170, 110), dapple=False)
        a = np.array(fr).astype(np.float32)
        a[..., :3] = a[..., :3] * 0.82 + np.array([255, 150, 100]) * 0.18 * (a[..., 3:4] > 0)
        sx = cam.sx(X, zc)
        img.alpha_composite(V.to_img(a), (int(sx - fr.width / 2), int(seat_y - fr.height + 4 * k)))
    for kk, (bx, pit) in enumerate([(1.35, 24), (1.45, 19)]):                              # rods propped on a forked stick
        base = (cam.sx(bx, zc + 0.1), cam.sy(0.3, zc + 0.1))
        tip_s, tip = E.rod3d(img, cam, base, (bx, 0.3, zc + 0.1), pit, yaw=0.5 + kk * 0.12, L=3.2)
        ex, ey = cam.sx(tip[0] + 0.4, tip[2] + 1.5), cam.sy(0, tip[2] + 1.5)
        E.rod3d(img, cam, base, (bx, 0.3, zc + 0.1), pit, yaw=0.5 + kk * 0.12, L=3.2, line_to=(ex, ey), sag=6, alpha_line=90)
    sxk, syk = cam.sx(1.42, zc + 0.1), cam.sy(0, zc + 0.1)
    d.line([(sxk, syk), (sxk, syk - 0.42 * sc)], fill=(40, 26, 22, 255), width=3)
    d.line([(sxk, syk - 0.42 * sc), (sxk - 6, syk - 0.5 * sc)], fill=(40, 26, 22, 255), width=2)
    # tall bank grass in the foreground, backlit, swaying (reveals more as we pull back)
    gl = ImageDraw.Draw(img)
    base_y = H + 4
    for x, hgt, ph in GRASS:
        hh = hgt * (1.3 - 0.5 * u)
        sw = np.sin(t * 1.4 + ph) * 4
        for j in range(3):
            xb = x + j * 3
            gl.line([(xb, base_y), (xb + sw * 0.5 + j, base_y - hh * 0.6), (xb + sw + j * 2, base_y - hh)], fill=(40, 20, 22), width=2)
            gl.point((xb + sw + j * 2, base_y - hh), fill=(255, 190, 130))
    return img


# ================================================================== frame
DRAW = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15]
GRADES = {11: dict(sat=0.7, shadow=(22, 28, 34), light=(210, 220, 230), amt=0.16, levels=40),
          10: dict(sat=0.95, shadow=(10, 30, 36), light=(220, 240, 236), amt=0.10, levels=40),
          0: dict(sat=0.9, shadow=(20, 16, 18), light=(255, 210, 150), amt=0.12, levels=40),
          12: dict(sat=0.95, shadow=(34, 22, 16), light=(255, 220, 170), amt=0.14, levels=40)}


def title(img, T):
    k = ease(T / 0.35) * (1 - ease((T - 2.6) / 0.4))
    if k <= 0:
        return img
    lay = img.copy()
    P2.title(lay)
    return Image.blend(img, lay, k)


def frame(T):
    i = max(k for k, (a, b) in enumerate(SHOTS) if T >= a)
    t = T - SHOTS[i][0]
    img = DRAW[i](t)
    if i == 14:                                                                          # sunset light
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        a = a * np.array([1.0, 0.82, 0.70]) + np.array([30, 10, 0])
        img = V.to_img(a).convert("RGBA")
    g = GRADES.get(i, dict(sat=0.9, shadow=(30, 24, 22), light=(255, 196, 140) if i == 14 else (255, 222, 170), amt=0.14, levels=40))
    img = grade(img, **g)
    return title(img.convert("RGB"), T)


# ================================================================== sound
def music(n, sr):
    """Original cue: felt piano over a pad, a breath of silence at the take, settling at sunset."""
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    out = np.zeros(n, np.float32)
    beat = 60 / 78
    prog = [(50, [62, 66, 69]), (45, [61, 64, 69]), (47, [62, 66, 71]), (43, [62, 67, 71])]
    t = 0.0
    c = 0
    while t < n / sr - 1:
        bass, tones = prog[c % 4]
        V1.place(out, V1.pad([V1.hz(m) for m in tones], 2 * beat + 0.4, 0.014), t)
        V1.place(out, V1.piano(V1.hz(bass), 2.4, 0.06), t)
        for k, m in enumerate(tones + [tones[1] + 12]):
            V1.place(out, V1.piano(V1.hz(m), 1.6, 0.03), t + k * beat / 2)
        t += 2 * beat
        c += 1
    mel = [74, 76, 78, 76, 74, 73, 71, 73, 74, 76, 78, 79, 78, 76, 73, 74, 76, 74]
    for k, m in enumerate(mel):
        V1.place(out, V1.piano(V1.hz(m), 2.0, 0.045), 0.6 + k * beat * 1.65)
    tt = np.arange(n) / sr
    env = np.clip(tt / 0.4, 0, 1) * np.clip((n / sr - tt) / 1.8, 0, 1)
    env *= np.where((tt > 11.9) & (tt < 12.35), 0.35, 1.0)
    env *= np.where((tt > 15.0) & (tt < 16.5), 0.6, 1.0)                                     # underwater: hold back
    return (out * env).astype(np.float32)


def sound(n, sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    au = np.zeros(n, np.float32)
    nz = V1._noise
    lp = V1.fast_lp

    def seg(a, b, clip, fade=0.08):
        i0, i1 = int(a * sr), int(b * sr)
        c = clip[: i1 - i0].copy()
        m = int(fade * sr)
        c[:m] *= np.linspace(0, 1, m); c[-m:] *= np.linspace(1, 0, m)
        au[i0:i1] += c

    def hit(at, dur, seed, k, decay, hp=False, vol=1.0):
        m = int(dur * sr)
        x = nz(m, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        V1.place(au, x * np.exp(-np.arange(m) / sr * decay) * vol, at)

    tt = np.arange(int(1.5 * sr)) / sr
    seg(0.0, 1.5, (np.sin(2 * np.pi * 120 * tt) * 0.004 + lp(nz(len(tt), 1), 2) * 0.05).astype(np.float32))     # garage: bulb hum, room
    hit(0.45, 0.06, 2, 6, 60, vol=0.25)                                                       # float plucked from the box
    hit(1.05, 0.08, 3, 5, 40, vol=0.25)                                                       # dropped in the pocket
    zl = int(0.3 * sr)
    zz = nz(zl, 4) * (np.sin(np.arange(zl) / sr * 2 * np.pi * 70) > 0)                        # zipper
    V1.place(au, (zz - lp(zz, 6)) * 0.18 * np.sin(np.linspace(0, np.pi, zl)), 1.2)
    te = np.arange(int(1.5 * sr)) / sr                                                        # road: engine + tyres
    eng = (np.sin(2 * np.pi * 46 * te) + 0.5 * np.sin(2 * np.pi * 92 * te + 1)) * 0.05 * (1 + 0.1 * np.sin(te * 9))
    seg(1.5, 3.0, (eng + lp(nz(len(te), 5), 3) * 0.16).astype(np.float32))
    seg(3.0, 4.5, V1.river(int(1.5 * sr), 6, 0.5) * 0.1 + V1.wind(int(1.5 * sr), 4, 0.2) * 0.1)
    seg(4.5, 6.0, V1.wind(int(1.5 * sr), 3, 0.3) * 0.2)
    for rig, ph, vol in [(P2.RIG_CAL, 0.0, 0.45), (P2.RIG_BRO, 0.35, 0.6)]:
        for tc, side in rig.contacts(1.5, ph + 1.2 / rig.stride_t):
            hit(4.5 + tc, 0.09, int(tc * 1000) + side, 4, 45, vol=vol)
    seg(6.0, 12.0, V1.river(int(6 * sr), 5, 1.0) * 0.2)
    seg(6.0, 7.5, V1.river(int(1.5 * sr), 7, 1.0) * 0.12)                                     # the river swelling in
    for tc, side in P2.RIG_WADE.contacts(1.5 * 1.2):
        hit(7.5 + tc / 1.2, 0.3, int(tc * 1000), 6, 12, hp=True, vol=0.32)
    hit(9.0 + 0.85, 0.35, 40, 3, 6, hp=True, vol=0.2)                                         # rod swish
    hit(9.0 + 1.85, 0.12, 41, 5, 30, vol=0.3)                                                 # float lands
    seg(10.5, 12.0, lp(nz(int(1.5 * sr), 6), 3) * 0.05)
    hit(12.12, 0.3, 43, 3, 7, hp=True, vol=0.28)                                              # hookset
    for k in range(int(1.2 * 18)):
        V1.place(au, nz(int(0.012 * sr), 50 + k) * 0.1, 12.3 + k / 18)                        # drag
    seg(12.0, 15.0, V1.river(int(3 * sr), 8, 1.0) * 0.2)
    for b in (12.75, 13.35):
        hit(b, 0.5, int(b * 10), 5, 7, hp=True, vol=0.45)
    hit(13.5 + 0.8, 0.5, 60, 5, 8, hp=True, vol=0.35)                                          # into the net
    seg(15.0, 16.5, lp(nz(int(1.5 * sr), 9), 1) * 0.3)                                         # underwater rumble
    for k in range(6):
        hit(15.2 + k * 0.17, 0.05, 70 + k, 9, 70, vol=0.08)                                    # bubbles
    seg(16.5, 18.0, (nz(int(1.5 * sr), 11) - lp(nz(int(1.5 * sr), 11), 4)) * 0.16 + V1.river(int(1.5 * sr), 12, 0.6) * 0.1)   # rain
    seg(18.0, 19.5, V1.river(int(1.5 * sr), 13, 0.5) * 0.1 + V1.wind(int(1.5 * sr), 14, 0.4) * 0.14)
    for tc, side in P2.RIG_CAL.contacts(1.5, 0.0):
        hit(18.0 + tc, 0.12, int(tc * 999) + side, 7, 30, hp=True, vol=0.22)                   # leaves underfoot
    seg(19.5, 21.5, V1.river(int(2 * sr), 15, 1.0) * 0.2)
    seg(21.5, 24.0, V1.river(int(2.5 * sr), 16, 0.6) * 0.12 + V1.crickets(int(2.5 * sr), 3, 0.012))
    for at, sd, vv in [(3.2, 31, 0.05), (4.8, 32, 0.05), (6.6, 33, 0.04), (18.4, 35, 0.04), (20.4, 36, 0.03)]:
        V1.place(au, V1.songbird(sd, vv), at)
    return au


# ================================================================== main
def sheet(path_):
    th = []
    for a, b in SHOTS:
        T = a + (b - a) * 0.55
        th.append(frame(T).resize((180, 320), Image.NEAREST))
    sh = Image.new("RGB", (5 * 184 + 4, 3 * 324 + 4), (20, 18, 20))
    for k, im in enumerate(th):
        sh.paste(im, (4 + (k % 5) * 184, 4 + (k // 5) * 324))
    sh.save(path_)


if __name__ == "__main__":
    if "--still" in sys.argv:
        os.makedirs("/tmp/x2", exist_ok=True)
        for T in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).save(f"/tmp/x2/x_{T:05.2f}.png")
        sys.exit()
    if "--sheet" in sys.argv:
        sheet(os.path.join(OUT, "EXPANDED_V2_STORYBOARD.png"))
        sys.exit()
    base = os.path.join(OUT, "_x2_video.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(P2.finish(frame(k / FPS)).tobytes())
        if k % 90 == 0:
            print("frame", k, flush=True)
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    sr = V1.SR
    n = int(sr * DUR)
    nat = sound(n, sr)
    mus = music(n, sr)
    for name, mix, lufs in [("FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2", nat + mus, -14),
                            ("FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_NO_MUSIC", nat, -18)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(base, wav, os.path.join(OUT, f"{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    P2.finish(frame(19.0)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_COVER.jpg"), quality=94)
    sheet(os.path.join(OUT, "EXPANDED_V2_STORYBOARD.png"))
    print("done")
