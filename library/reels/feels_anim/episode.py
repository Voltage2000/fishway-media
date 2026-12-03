"""FISHWAY - WHAT FISHING FEELS LIKE (game-cinematic edition)   ~21 s, 1080x1920, 30 fps

Built on the approved POC 01/02 engine: tools/fwworld.py (world, camera, ground, forest, props)
and tools/walkrig.py v2 (articulated rigs), with scene pieces from poc02.py.

 S1  0.0- 4.0  Heading to the river: Cal and Brody on the forest trail; the river opens up ahead
 S2  4.0- 7.5  Entering the river: Cal wades off the gravel into knee-deep water
 S3  7.5-10.5  The cast: rear three-quarter. Ready, back cast, load, forward stroke, release, follow-through, float lands
 S4 10.5-14.0  The drift: water-level camera tracking the float downstream... it goes under
 S5 14.0-17.0  Fish on: hookset, rod loaded, tight line, a steelhead breaks the surface
 S6 17.0-21.0  The good days: Cal and Brody sitting by the river at sunset, the camera trucks behind them

python3 reels/feels_anim/episode.py [--still t1,t2] [--no-music]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import vista as V
import fwworld as F
from fwworld import Camera, W, H, PPM
from walkrig import WalkRig, Proj, CAL_WADE
from backview import cal_back, brody_back
from crewlook import grade
import poc02 as P2

FPS = 30
OUT = os.path.join(ROOT, "library", "reels", "feels_anim")
SHOTS = [(0.0, 4.0), (4.0, 7.5), (7.5, 10.5), (10.5, 14.0), (14.0, 17.0), (17.0, 21.0)]
DUR = 21.0
S = 1.3


def depth(Z):
    """Shallow water rising to Cal's knees and capped there. The figures have chunky game
    proportions (legs are about a quarter of their height), so depth is in character-scaled metres."""
    return np.clip((Z - P2.EDGE) * 0.22, 0, 0.23)


P2.depth = depth
IDLE = WalkRig("cal", scale=S, step=0.001, stride_t=1.0, lift=0, bob=0, sway=0, hip_tilt=0, shoulder_tilt=0, arm=0)

SLEEVE, SLEEVE_D, SLEEVE_L, SKIN, OUTC = (139, 125, 130), (98, 88, 96), (176, 164, 170), (240, 170, 120), (16, 14, 18)


def draw_arm(img, pivot, a_sh, a_el, s=S):
    """Cal's casting arm from behind (drawn to match the hoodie sleeve): shoulder angle a_sh
    (0 = hanging, 180 = straight up), elbow bend a_el. Returns the hand point."""
    d = ImageDraw.Draw(img)
    x, y = pivot
    Lu, Lf = 19 * s, 18 * s
    r1 = np.radians(a_sh)
    ex, ey = x + np.sin(r1) * Lu, y + np.cos(r1) * Lu
    r2 = np.radians(a_sh + a_el)
    hx, hy = ex + np.sin(r2) * Lf, ey + np.cos(r2) * Lf
    wu, wf = int(13 * s), int(11 * s)
    d.line([(x, y), (ex, ey)], fill=OUTC, width=wu + 2)
    d.line([(ex, ey), (hx, hy)], fill=OUTC, width=wf + 2)
    d.ellipse([ex - wu / 2 - 1, ey - wu / 2 - 1, ex + wu / 2 + 1, ey + wu / 2 + 1], fill=OUTC)
    for p0, p1, wd in (((x, y), (ex, ey), wu), ((ex, ey), (hx, hy), wf)):
        d.line([p0, p1], fill=SLEEVE, width=wd)
        d.line([(p0[0] + wd / 3, p0[1]), (p1[0] + wd / 3, p1[1])], fill=SLEEVE_D, width=max(1, wd // 3))
        d.line([(p0[0] - wd / 3, p0[1]), (p1[0] - wd / 3, p1[1])], fill=SLEEVE_L, width=1)
    d.ellipse([ex - wu / 2, ey - wu / 2, ex + wu / 2, ey + wu / 2], fill=SLEEVE)
    d.ellipse([x - wu / 2, y - wu / 2, x + wu / 2, y + wu / 2], fill=SLEEVE)
    hr = int(5.5 * s)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=SKIN, outline=OUTC)
    d.line([(hx - hr + 2, hy), (hx + hr - 2, hy)], fill=(200, 130, 90))            # knuckles round the cork
    return hx, hy


def rod3d(img, cam, hand_px, hand_w, pitch, yaw=0.15, L=3.3, bend=0.0, line_to=None, sag=0.0, alpha_line=150):
    """An 11 ft float rod in 3D: butt in the hand (screen point), tip at hand_w + L along (pitch, yaw),
    projected with the shot camera. bend curves the blank toward the line (fish / loading)."""
    hx, hy = hand_px
    X, Y, Z = hand_w
    p = np.radians(pitch)
    tip = (X + np.sin(yaw) * np.cos(p) * L, Y + np.sin(p) * L, Z + np.cos(yaw) * np.cos(p) * L)
    if tip[2] - cam.z < 0.3:
        tip = (tip[0], tip[1], cam.z + 0.3)
    tx, ty = cam.sx(tip[0], tip[2]), cam.sy(tip[1], tip[2])
    d = ImageDraw.Draw(img)
    nx, ny = -(ty - hy), (tx - hx)
    nn = max(1e-6, np.hypot(nx, ny))
    pts = []
    for u in np.linspace(0, 1, 18):
        off = bend * 60 * u * u
        pts.append((hx + (tx - hx) * u + nx / nn * off, hy + (ty - hy) * u + ny / nn * off))
    d.line([(hx - (tx - hx) * 0.08, hy - (ty - hy) * 0.08), (hx, hy)], fill=(70, 52, 40), width=5)     # cork + butt
    for i in range(17):
        d.line([pts[i], pts[i + 1]], fill=(26, 22, 24), width=3 if i < 5 else 2 if i < 11 else 1)
    for i in range(4, 16, 3):
        d.point((pts[i][0] + 1, pts[i][1]), fill=(200, 170, 130))
    d.ellipse([hx - 6, hy + 3, hx + 5, hy + 13], fill=(40, 40, 46), outline=(12, 12, 16))           # reel
    d.point((hx, hy + 7), fill=(236, 120, 40))
    if line_to is not None:
        lay = Image.new("RGBA", img.size)
        ex, ey = line_to
        lp = [(pts[-1][0] + (ex - pts[-1][0]) * u, pts[-1][1] + (ey - pts[-1][1]) * u + sag * 4 * u * (1 - u)) for u in np.linspace(0, 1, 20)]
        ImageDraw.Draw(lay).line(lp, fill=(250, 246, 236, alpha_line))
        img.alpha_composite(lay)
    return pts[-1], tip


def float_sprite(img, x, y, size, sink=0.0, lean=0.0):
    """FISHWAY balsa stick float at any size (geometry, so it stays crisp): red tip, black band, cream body."""
    d = ImageDraw.Draw(img, "RGBA")
    h = size
    w = max(2, size * 0.16)
    top = y - h + sink
    lx = lean * h
    segs = [(0.0, 0.2, (236, 86, 58)), (0.2, 0.26, (20, 18, 18)), (0.26, 1.0, (243, 233, 210))]
    for a, b, c in segs:
        ya, yb = top + a * h, min(y, top + b * h)
        if ya < y:
            d.polygon([(x - w / 2 + lx * (1 - a), ya), (x + w / 2 + lx * (1 - a), ya), (x + w / 2 + lx * (1 - b), yb), (x - w / 2 + lx * (1 - b), yb)], fill=c + (255,))
    if top < y:
        d.line([(x + w / 2 + lx, top), (x + w / 2, min(y, top + h))], fill=(255, 250, 236, 200))
    return (x + lx, top)


def water_char(img, spr, ox, oy, ws, t):
    """Composite a rig frame standing in water: below the surface row the legs are tinted, wobbled and fade."""
    lit = np.array(spr)
    if 0 < ws < lit.shape[0]:
        sub = lit[ws:].astype(np.float32)
        sub[..., :3] = sub[..., :3] * 0.42 + P2.WCOL * 0.58
        for r in range(sub.shape[0]):
            sub[r] = np.roll(sub[r], int(np.sin(r * 0.9 + t * 7) * 1.2), axis=0)
        sub[..., 3] *= np.clip(0.9 - np.arange(sub.shape[0])[:, None] / 70, 0.35, 0.9)
        lit[ws:] = sub.clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(lit), (ox, oy))


def leg_water(img, feet, ox, surf_y, t, k=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    for fx, fy, lift, stance, i in feet:
        lx = ox + fx
        d.line([(lx - 11, surf_y), (lx + 11, surf_y)], fill=(236, 246, 244, int(210 * k)))
        for kk in range(3):
            age = (t * 1.1 + kk / 3 + i * 0.5) % 1
            r = 10 + age * 36
            d.ellipse([lx - r, surf_y - r * 0.18, lx + r, surf_y + r * 0.18], outline=(236, 246, 244, int(140 * (1 - age) * k)))
        for kk in range(3):
            u = (t * 1.4 + kk / 3) % 1
            a_ = int(170 * (1 - u) * k)
            d.line([(lx + 8 + u * 18, surf_y - u * 2), (lx + 14 + u * 40, surf_y - u * 6)], fill=(236, 246, 244, a_))
            d.line([(lx + 8 + u * 18, surf_y + 1 + u * 2), (lx + 14 + u * 40, surf_y + 2 + u * 7)], fill=(236, 246, 244, a_))


def river_scene(cam, t, sunset=False, rocks=True, far_seed=5):
    bd = river_backdrop(cam, sunset)
    a = bd.copy()
    P2.render_ground(a, cam, P2.GR_R, t, P2.make_water_fn({"a": bd, "hor": cam.hor}))
    if sunset:
        a = a * 0.78 + np.array([255, 150, 90]) * 0.22
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    rng = np.random.default_rng(far_seed)
    far = []
    for i in range(70):
        far.append(("tree", rng.uniform(25, 42), rng.uniform(-24, 26), ["spruce", "pine", "maple", "birch"][i % 4],
                    int(rng.integers(0, 14)), rng.random() < 0.5))
    if rocks:
        for i in range(14):
            far.append(("rock", rng.uniform(6.5, 16), rng.uniform(-6, 10), int(rng.integers(0, 8)), round(rng.uniform(0.2, 0.5), 1), False))
    for o in sorted(far, key=lambda q: -q[1]):
        if o[1] - cam.z < 1.5:
            continue
        if o[0] == "rock":
            P2.draw_wet_rock(img, o, cam, t)
        else:
            P2.draw_obj(img, o, cam, t)
    return img


def river_backdrop(cam, sunset=False):
    if not sunset:
        return P2.river_backdrop(cam)
    a = V.grad(W, H, [(0, (70, 60, 120)), (0.25, (200, 100, 120)), (0.45, (255, 150, 90)), (0.55, (255, 200, 120)), (1, (255, 200, 120))])
    V.glow(a, 330, cam.hor - 30, 280, (255, 200, 130), 0.7, 1.4)
    V.glow(a, 330, cam.hor - 30, 26, (255, 240, 200), 1.0, 1.0)
    for base, amp, sd, top, bot in [(cam.hor - 60, 14, 91, (150, 90, 110), (130, 76, 100)), (cam.hor - 26, 8, 92, (80, 50, 70), (66, 40, 60))]:
        V.ridge(a, base, amp, sd, top, bot, rim=(255, 190, 130), rim_k=0.4)
    return a


# ================================================================== S1 heading to the river
def s1(t):
    return P2.shot_forest(t * 0.75 + 0.0) if False else forest(t)


def forest(t):
    zc = 4.0 + P2.SPEED * t
    dist = 3.05 - 0.2 * (t / 4)
    off = 0.8 - 0.35 * (t / 4)
    tx = P2.trail_x(zc)
    cam = Camera(x=tx + off + 0.04 * np.sin(t * 0.9), z=zc - dist, h=1.85 + 0.03 * np.sin(t * 0.7), f=340, hor=560)
    a = P2.forest_backdrop(cam)
    V.glow(a, cam.sx(P2.trail_x(16), 16), cam.hor - 10, 120, (255, 246, 214), 0.6, 1.3)   # the river's light ahead
    P2.render_ground(a, cam, P2.GR_F, t, P2.forest_water)
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    V.rays(img, (440, 60), [108, 118, 128, 138, 150], 1100, 0.026, (255, 232, 180), 30, t)
    walkers = [("brody", tx + 0.48, zc + 0.15, P2.RIG_BRO, 0.35), ("cal", tx - 0.42, zc, P2.RIG_CAL, 0.0)]
    shadows = Image.new("RGBA", (W, H))
    for who, X, Zc, rig, ph in walkers:
        P2.draw_walker(None, shadows, rig, (t / rig.stride_t + ph) % 1, X, Zc, cam, Proj(f=cam.f, h=cam.h, z=Zc - cam.z), t, who)
    items = [(o[1], "o", o) for o in P2.FOREST] + [(w_[2], "w", w_) for w_ in walkers]
    done = False
    for Z, k, o in sorted(items, key=lambda q: -q[0]):
        if k == "o":
            P2.draw_obj(img, o, cam, t)
        else:
            if not done:
                img.alpha_composite(shadows)
                done = True
            who, X, Zc, rig, ph = o
            P2.draw_walker(img, None, rig, (t / rig.stride_t + ph) % 1, X, Zc, cam, Proj(f=cam.f, h=cam.h, z=Zc - cam.z), t, who,
                           rod=(who == "cal"))
    return img


# ================================================================== S2 entering the river
WADE_V = 2 * CAL_WADE["step"] / CAL_WADE["stride_t"]


def s2(t):
    zc = 3.75 + WADE_V * t * 1.2
    dist = 2.7 - 0.2 * (t / 3.5)
    off = 0.55 - 0.25 * (t / 3.5)
    cam = Camera(x=off, z=zc - dist, h=1.35, f=340, hor=610)
    img = river_scene(cam, t)
    pr = Proj(f=cam.f, h=cam.h, z=dist)
    phase = (t * 1.2 / CAL_WADE["stride_t"]) % 1
    spr, anchor, feet, hands, info = P2.RIG_WADE.frame(phase, pr)
    sx, gy = cam.sx(0, zc), cam.sy(0, zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    dh = float(depth(zc))
    ws = int(round(cam.sy(dh, zc))) - oy
    spr = P2.light_char(spr, t, "cal", dapple=False)
    if dh < 0.01:
        ImageDraw.Draw(img).ellipse([sx - 28, gy - 3, sx + 28, gy + 4], fill=(30, 22, 16, 120))
    water_char(img, spr, ox, oy, ws if dh > 0.01 else 10 ** 6, t)
    if dh > 0.01:
        leg_water(img, feet, ox, oy + ws, t, min(1, dh / 0.1))
        d = ImageDraw.Draw(img, "RGBA")
        for tc, side in P2.RIG_WADE.contacts(t * 1.2):
            age = t - tc / 1.2
            if 0 <= age < 0.45 and float(depth(3.75 + WADE_V * tc)) > 0.01:
                fx = [f for f in feet if f[4] == side]
                lx = ox + (fx[0][0] if fx else anchor[0])
                rr = np.random.default_rng(int(tc * 100))
                for k in range(12):
                    vx, vy = rr.uniform(-60, 60), rr.uniform(-160, -70)
                    px, py = lx + vx * age, oy + ws + vy * age + 380 * age * age
                    if py <= oy + ws + 2:
                        d.rectangle([px, py, px + 1, py + 1], fill=(240, 250, 250, int(230 * (1 - age / 0.45))))
    hx, hy = ox + hands[1][0] + 2, oy + hands[1][1] + 5
    rod3d(img, cam, (hx, hy), (0.3, 0.45, zc + 0.05), 34 + np.sin(t * 2.6) * 1.5, yaw=0.3, line_to=(hx + 6, hy - 8), sag=0, alpha_line=0)
    return img


# ================================================================== S3 the cast
CAL_Z3 = P2.EDGE + 1.1
LAND = (1.6, CAL_Z3 + 8.5)                    # where the float lands (world X, Z)


def cast_state(t):
    """Arm (shoulder angle, elbow), rod pitch and bend, float position over the cast."""
    def lerp(a, b, u):
        u = min(1, max(0, u)); u = u * u * (3 - 2 * u)
        return a + (b - a) * u
    if t < 0.6:                                           # ready, float hanging under the tip
        return 22, -30, 38, 0.0, "hang", 0
    if t < 1.0:                                           # lift into the back cast
        u = (t - 0.6) / 0.4
        return lerp(22, 158, u), lerp(-30, -20, u), lerp(38, 112, u), -0.05 * u, "hang", u
    if t < 1.2:                                           # rod loads behind him
        return 160, -18, 114, -0.12, "back", 0
    if t < 1.45:                                          # forward stroke
        u = (t - 1.2) / 0.25
        return lerp(160, 70, u), lerp(-18, -30, u), lerp(114, 48, u), lerp(-0.12, 0.10, u), "back", u
    if t < 2.2:                                           # release + follow-through, float in the air
        u = (t - 1.45) / 0.75
        return lerp(70, 30, u), -30, lerp(48, 24, u), lerp(0.10, 0.0, u), "fly", u
    u = (t - 2.2) / 0.8                                   # recovery: tip lifted to mend the line
    return 30, -32, lerp(24, 34, u), 0.0, "land", u


def stand_in_water(img, cam, zc, t, arm, rig=IDLE, lean=0):
    pr = Proj(f=cam.f, h=cam.h, z=zc - cam.z)
    spr, anchor, feet, hands, info = rig.frame(0.25, pr, arm_angle=arm[0], lean=lean)
    sx, gy = cam.sx(0, zc), cam.sy(0, zc)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    spr_a = spr.copy()
    _, px, py = hands[1]
    hand = draw_arm(spr_a, (px, py), arm[0], arm[1])
    spr_a = P2.light_char(spr_a, t, "cal", dapple=False)
    dh = float(depth(zc))
    ws = int(round(cam.sy(dh, zc))) - oy
    water_char(img, spr_a, ox, oy, ws, t)
    leg_water(img, feet, ox, oy + ws, t)
    hw = (0.32, 0.45 + 0.75 * (1 - np.cos(np.radians(arm[0]))) / 2, zc + 0.05)
    return (ox + hand[0], oy + hand[1]), hw


def s3(t):
    zc = CAL_Z3
    cam = Camera(x=0.8 - 0.12 * t / 3, z=zc - 2.5, h=1.4, f=340, hor=600)
    img = river_scene(cam, t + 3.5)
    a_sh, a_el, pitch, bend, mode, u = cast_state(t)
    hand, hw = stand_in_water(img, cam, zc, t, (a_sh, a_el))
    # where the line goes
    if mode in ("hang", "back"):
        tip_s, tip = rod3d(img, cam, hand, hw, pitch, bend=bend)
        fx, fy = tip_s[0] + (8 if mode == "hang" else -14), tip_s[1] + (36 if mode == "hang" else 26)
        rod3d(img, cam, hand, hw, pitch, bend=bend, line_to=(fx, fy), sag=2)
        float_sprite(img, fx, fy + 8, 9)
    elif mode == "fly":
        tip_s, tip = rod3d(img, cam, hand, hw, pitch, bend=bend)
        k = min(1.0, u * 1.0)
        X = tip[0] + (LAND[0] - tip[0]) * k
        Z = tip[2] + (LAND[1] - tip[2]) * k
        Y = tip[1] * (1 - k) + 1.6 * np.sin(np.pi * k) * (1 - k * 0.3)
        fx, fy = cam.sx(X, Z), cam.sy(max(0, Y), Z)
        rod3d(img, cam, hand, hw, pitch, bend=bend, line_to=(fx, fy), sag=-6)
        float_sprite(img, fx, fy, max(4, 9 * 2.5 / (Z - cam.z)))
    else:
        fz = LAND[1] - cam.z
        fx, fy = cam.sx(LAND[0] + 0.3 * u, LAND[1]), cam.sy(0, LAND[1])
        rod3d(img, cam, hand, hw, pitch, line_to=(fx, fy - 3), sag=10, alpha_line=130)
        float_sprite(img, fx, fy, max(4, 0.16 * cam.f / fz))
        age = (t - 2.2)
        P2.ring if False else None
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(3):
            aa = (age * 0.9 + k * 0.3)
            if aa < 1.2:
                r = 3 + aa * 20
                d.ellipse([fx - r, fy - r * 0.25, fx + r, fy + r * 0.25], outline=(240, 246, 244, int(170 * (1 - aa / 1.2))))
        if age < 0.25:                                               # touchdown splash
            rr = np.random.default_rng(3)
            for k in range(10):
                vx, vy = rr.uniform(-40, 40), rr.uniform(-90, -40)
                px, py = fx + vx * age, fy + vy * age + 300 * age * age
                if py <= fy:
                    d.point((px, py), fill=(240, 250, 250, 230))
    return img


# ================================================================== S4 the drift (water level)
def s4(t):
    vx = 0.32                                                         # surface current (m/s), the camera rides with the float
    fX = 2.0 + vx * t
    cam = Camera(x=fX - 0.25, z=8.0, h=0.32, f=340, hor=560)
    keep = P2.depth
    P2.depth = lambda Z: 0.7                                          # mid-river: deep enough that the bed is dim
    img = river_scene(cam, t + 6.5, rocks=False, far_seed=7)
    P2.depth = keep
    Zf = cam.z + 1.15
    sx, sy = cam.sx(fX, Zf), cam.sy(0, Zf)
    bob = np.sin(t * 2.6) * 1.2 + np.sin(t * 5.1) * 0.5
    sink = 0.0
    if t > 2.55:
        sink = 6 * max(0, np.sin((t - 2.55) * 22)) if t < 2.95 else 0
    if t > 3.0:
        sink = min(200, (t - 3.0) * 600)
    d = ImageDraw.Draw(img, "RGBA")
    size = 0.16 * cam.f / (Zf - cam.z)
    # the line rising out of frame toward the rod (upstream, up-left), its touch point dimpling the surface
    lay = Image.new("RGBA", img.size)
    top = sy - size + bob + sink
    ImageDraw.Draw(lay).line([(sx, max(top, sy - size)), (sx - 160, -40)], fill=(250, 246, 236, 150))
    img.alpha_composite(lay)
    refl = Image.new("RGBA", img.size)
    rd = ImageDraw.Draw(refl)
    rd.rectangle([sx - size * 0.08, sy + 2, sx + size * 0.08, sy + 2 + size * 0.7], fill=(243, 233, 210, 70))
    img.alpha_composite(refl)
    float_sprite(img, sx, sy + bob, size, sink=sink + 0.0, lean=0.06)
    for k in range(3):
        age = (t * 0.8 + k / 3) % 1
        r = size * 0.25 + age * size * 1.6
        d.ellipse([sx - r + age * 12, sy - r * 0.22 + bob, sx + r + age * 12, sy + r * 0.22 + bob], outline=(240, 246, 244, int(150 * (1 - age))))
    if t > 3.0:
        u = t - 3.0
        r = 8 + u * 140
        d.ellipse([sx - r, sy - r * 0.2, sx + r, sy + r * 0.2], outline=(250, 252, 252, int(220 * max(0, 1 - u / 0.5))))
    return img


# ================================================================== S5 fish on
def s5(t):
    zc = CAL_Z3
    cam = Camera(x=0.75, z=zc - 2.15, h=1.3, f=340, hor=590)
    img = river_scene(cam, t + 10, far_seed=5)
    def lerp(a, b, u):
        u = min(1, max(0, u)); u = u * u * (3 - 2 * u)
        return a + (b - a) * u
    hs = (t - 0.15) / 0.25                                           # the hookset: a fast sweep up
    a_sh = lerp(30, 150, hs)
    pitch = lerp(24, 78, hs)
    run = np.sin(t * 2.2) * 0.5 + t * 0.25                            # the fish runs downstream and across
    lean = 1 if t > 0.3 else 0
    hand, hw = stand_in_water(img, cam, zc, t, (a_sh, -24), lean=lean)
    eX, eZ = 0.7 + run, CAL_Z3 + 4.6
    ex, ey = cam.sx(eX, eZ), cam.sy(0, eZ)
    bend = 0.0 if t < 0.25 else 0.34 + 0.06 * np.sin(t * 9)            # rod loaded by the fish, pulsing
    rod3d(img, cam, hand, hw, pitch, bend=bend, line_to=(ex, ey), sag=0, alpha_line=200)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([ex - 5, ey - 1, ex + 5, ey + 2], outline=(240, 246, 244, 200))   # line cutting the surface
    jt = t - 1.2                                                      # the steelhead breaks the surface once
    if 0 <= jt < 0.7:
        u = jt / 0.7
        fz = eZ - cam.z
        scale = cam.f / fz
        fx = ex + (u - 0.5) * 0.6 * scale
        fy = ey - np.sin(np.pi * u) * 0.6 * scale
        L = 0.7 * scale
        ang = (u - 0.5) * 1.6
        body = [(fx + np.cos(ang) * L / 2 * k, fy + np.sin(ang) * L / 2 * k) for k in (-1, 1)]
        d.line(body, fill=(196, 206, 214, 255), width=max(3, int(0.16 * scale)))
        d.line([(body[0][0], body[0][1] + 1), (body[1][0], body[1][1] + 1)], fill=(214, 120, 130, 255), width=max(1, int(0.05 * scale)))
        d.line([(body[0][0], body[0][1] - 2), (body[1][0], body[1][1] - 2)], fill=(90, 110, 100, 255), width=max(1, int(0.04 * scale)))
        tx_, ty_ = body[0]
        d.polygon([(tx_, ty_), (tx_ - np.cos(ang) * L * 0.2 - 4, ty_ - 6), (tx_ - np.cos(ang) * L * 0.2 - 4, ty_ + 6)], fill=(170, 180, 186, 255))
    for burst in (1.2, 1.85):                                         # splash as it leaves and re-enters
        a_ = t - burst
        if 0 <= a_ < 0.5:
            rr = np.random.default_rng(int(burst * 10))
            for k in range(26):
                vx, vy = rr.uniform(-90, 90), rr.uniform(-200, -60)
                px, py = ex + vx * a_, ey + vy * a_ + 420 * a_ * a_
                if py <= ey + 1:
                    d.rectangle([px, py, px + 1, py + 1], fill=(245, 250, 250, int(240 * (1 - a_ / 0.5))))
            r = 6 + a_ * 70
            d.ellipse([ex - r, ey - r * 0.22, ex + r, ey + r * 0.22], outline=(245, 250, 250, int(200 * (1 - a_ / 0.5))))
    return img


# ================================================================== S6 the good days
def seated(who):
    im = cal_back(True) if who == "cal" else brody_back(True)
    return im.resize((int(im.width * S), int(im.height * S)), Image.NEAREST)


CAL_SEAT, BRO_SEAT = seated("cal"), seated("brody")


def seat_frame(spr, t, ph, head_rows):
    """Breathing (upper body lifts a pixel on the in-breath) and a slow, small head turn."""
    a = np.array(spr)
    out = a.copy()
    if np.sin(2 * np.pi * (t / 3.6 + ph)) > 0.35:
        cut = int(a.shape[0] * 0.8)
        out[:cut - 1] = a[1:cut]
    hd = int(round(np.sin(t * 0.6 + ph * 5) * 1.0))
    if hd:
        out[:head_rows] = np.roll(out[:head_rows], hd, axis=1)
    return Image.fromarray(out)


def s6(t):
    u = t / 4.0
    zc = P2.EDGE - 0.4                                               # on the gravel at the water's edge
    cam = Camera(x=-1.3 + 2.4 * (u * u * (3 - 2 * u)), z=zc - 2.4, h=1.15 + 0.35 * u, f=340, hor=640 - int(50 * u))
    img = river_scene(cam, t + 14, sunset=True, far_seed=9)
    d = ImageDraw.Draw(img, "RGBA")
    gy = cam.sy(0, zc)
    lx0, lx1 = cam.sx(-0.95, zc), cam.sx(0.95, zc)                    # driftwood log on the gravel, its shadow beneath
    lh = 0.34 * cam.f / (zc - cam.z)
    d.ellipse([lx0 - 6, gy - 4, lx1 + 8, gy + 6], fill=(30, 16, 14, 140))
    d.rounded_rectangle([lx0, gy - lh, lx1, gy], 6, fill=(92, 62, 50, 255), outline=(36, 22, 20, 255))
    d.line([(lx0 + 4, gy - lh + 1), (lx1 - 4, gy - lh + 1)], fill=(255, 190, 130, 255))
    for i in range(int(lx1 - lx0) // 9):
        x = lx0 + 6 + i * 9
        d.line([(x, gy - lh + 5), (x + 5, gy - lh + 6)], fill=(66, 44, 36, 255))
    seat_y = gy - lh + 2
    for who, X, spr, ph, hr in [("brody", 0.42, BRO_SEAT, 0.4, int(68 * S)), ("cal", -0.42, CAL_SEAT, 0.0, int(56 * S))]:
        fr = seat_frame(spr, t, ph, hr)
        fr = P2.light_char(fr, t, who, key=(255, 170, 110), dapple=False)
        a = np.array(fr).astype(np.float32)
        a[..., :3] = a[..., :3] * 0.82 + np.array([255, 150, 100]) * 0.18 * (a[..., 3:4] > 0)
        sx = cam.sx(X, zc)
        img.alpha_composite(V.to_img(a), (int(sx - fr.width / 2), int(seat_y - fr.height)))
    for k, (bx, pit) in enumerate([(1.25, 26), (1.32, 21)]):          # rods resting in a forked stick, tips out over the water
        base = (cam.sx(bx, zc + 0.1), cam.sy(0.35, zc + 0.1))
        tip_s, tip = rod3d(img, cam, base, (bx, 0.35, zc + 0.1), pit, yaw=0.55 + k * 0.12, L=3.2)
        ex, ey = cam.sx(tip[0] + 0.4, tip[2] + 1.5), cam.sy(0, tip[2] + 1.5)
        rod3d(img, cam, base, (bx, 0.35, zc + 0.1), pit, yaw=0.55 + k * 0.12, L=3.2, line_to=(ex, ey), sag=6, alpha_line=90)
    sxk, syk = cam.sx(1.3, zc + 0.1), cam.sy(0, zc + 0.1)
    d.line([(sxk, syk), (sxk, syk - 0.4 * cam.f / 2.5)], fill=(40, 26, 22, 255), width=3)
    return img


# ================================================================== frame
DRAW = [forest, s2, s3, s4, s5, s6]


def frame(T):
    i = max(k for k, (a, b) in enumerate(SHOTS) if T >= a)
    t = T - SHOTS[i][0]
    img = DRAW[i](t)
    if i == 5:                                                          # sunset light over everything
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        a = a * np.array([1.0, 0.82, 0.70]) + np.array([30, 10, 0])
        img = V.to_img(a).convert("RGBA")
    warm = (255, 196, 140) if i == 5 else (255, 222, 170)
    img = grade(img, sat=0.9, shadow=(30, 24, 22), light=warm, amt=0.14, levels=40)
    P2.title(img)
    return img


def music(n, sr):
    """Original cue, gentle and hopeful: felt piano over a pad, lifting at the hookset, settling at sunset."""
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    out = np.zeros(n, np.float32)
    beat = 60 / 76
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
    mel = [74, 76, 78, 76, 74, 73, 71, 73, 74, 76, 78, 79, 78, 76, 73, 74]
    for k, m in enumerate(mel):
        V1.place(out, V1.piano(V1.hz(m), 2.0, 0.045), 0.8 + k * beat * 1.7)
    tt = np.arange(n) / sr
    env = np.clip(tt / 0.4, 0, 1) * np.clip((n / sr - tt) / 1.5, 0, 1)
    env *= np.where((tt > 13.9) & (tt < 14.4), 0.35, 1.0)            # a breath of silence at the take
    return (out * env).astype(np.float32)


def sound(n, sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    au = np.zeros(n, np.float32)
    def seg(a, b, clip):
        i0, i1 = int(a * sr), int(b * sr)
        au[i0:i1] += clip[: i1 - i0]
    seg(0, 4, V1.wind(int(4 * sr), 3, 0.3) * 0.22)
    seg(4, 17, V1.river(int(13 * sr), 5, 1.0) * 0.2)
    seg(10.5, 14, V1.fast_lp(V1._noise(int(3.5 * sr), 6), 3) * 0.04)          # close water at the float
    seg(17, 21, V1.river(int(4 * sr), 8, 0.6) * 0.12 + V1.crickets(int(4 * sr), 3, 0.012))
    for rig, ph, vol in [(P2.RIG_CAL, 0.0, 0.45), (P2.RIG_BRO, 0.35, 0.6)]:
        for tc, side in rig.contacts(4.0, ph):
            m = int(0.09 * sr)
            V1.place(au, V1.fast_lp(V1._noise(m, int(tc * 1000) + side), 4) * np.exp(-np.arange(m) / sr * 45) * vol, tc)
    for tc, side in P2.RIG_WADE.contacts(3.5 * 1.2):
        T = 4 + tc / 1.2
        m = int(0.3 * sr)
        nz = V1._noise(m, int(tc * 1000))
        V1.place(au, (nz - V1.fast_lp(nz, 6)) * np.exp(-np.arange(m) / sr * 12) * 0.32, T)
    m = int(0.35 * sr)
    V1.place(au, (V1._noise(m, 40) - V1.fast_lp(V1._noise(m, 40), 3)) * np.sin(np.linspace(0, np.pi, m)) * 0.18, 7.5 + 1.2)   # rod swish
    V1.place(au, V1.fast_lp(V1._noise(int(0.12 * sr), 41), 5) * np.exp(-np.arange(int(0.12 * sr)) / sr * 30) * 0.3, 7.5 + 2.2)   # float lands
    V1.place(au, V1.fast_lp(V1._noise(int(0.2 * sr), 42), 8) * np.exp(-np.arange(int(0.2 * sr)) / sr * 16) * 0.4, 10.5 + 3.0)   # it goes under
    sw = int(0.3 * sr)
    V1.place(au, (V1._noise(sw, 43) - V1.fast_lp(V1._noise(sw, 43), 3)) * np.sin(np.linspace(0, np.pi, sw)) * 0.25, 14.15)    # hookset swish
    for k in range(int(2.4 * 18)):                                    # reel drag ticking as the fish runs
        tk = 14.4 + k / 18
        cl = V1._noise(int(0.012 * sr), 50 + k) * 0.10
        V1.place(au, cl, tk)
    for b in (15.2, 15.85):
        m = int(0.5 * sr)
        nz = V1._noise(m, int(b * 10))
        V1.place(au, (nz - V1.fast_lp(nz, 5)) * np.exp(-np.arange(m) / sr * 7) * 0.45, b)
    for at, sd, vv in [(0.3, 31, 0.06), (1.6, 32, 0.05), (2.8, 33, 0.05), (5.0, 34, 0.04), (18.0, 35, 0.03)]:
        V1.place(au, V1.songbird(sd, vv), at)
    return au


if __name__ == "__main__":
    if "--still" in sys.argv:
        for T in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).save(f"/tmp/tor/ep_{T:05.2f}.png")
        sys.exit()
    base = os.path.join(OUT, "_ep_video.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(P2.finish(frame(k / FPS)).tobytes())
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    sr = V1.SR
    n = int(sr * DUR)
    nat = sound(n, sr)
    mus = music(n, sr)
    for name, mix, lufs in [("FISHWAY_WHAT_FISHING_FEELS_LIKE_GAME_FINAL", nat + mus, -14),
                            ("FISHWAY_WHAT_FISHING_FEELS_LIKE_GAME_NO_MUSIC", nat, -18)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(base, wav, os.path.join(OUT, f"{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    P2.finish(frame(2.5)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_GAME_COVER.jpg"), quality=94)
    print("done")
