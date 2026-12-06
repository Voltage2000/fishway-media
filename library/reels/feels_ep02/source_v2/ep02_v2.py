"""FISHWAY - WHAT FISHING FEELS LIKE  EP02 V2.1: "...when you get skunked."   32 s, 1080x1920, 30 fps
(V2.1 = V2 + a 4 s opening: the drive into the park lot and gearing up at the tailgate; V2 28 s render kept.)

V2 correction pass + real-world location. Everything happens on ONE stretch of the Humber River at Old Mill,
Toronto (Etienne Brule Park), always looking upstream toward the three-arch 1916 Old Mill Bridge
(tools/ontario.py). Characters use the breakout Reel's rigs (walk/wade rear views, seated backs) plus the
front-facing poses for the one face-to-camera beat; close-ups use articulated first-person arms (tools/fparm.py).
V1 (ep02.py) is untouched.

 01  0.0- 3.6  Optimism       dawn on the paved park trail: Cal and Brody walk upstream (rear), the bridge ahead.
                              Title.
 02  3.6- 6.0  The cast       rear three-quarter: Cal knee-deep on the riffle casts across; Brody rigs up on the bar
 03  6.0- 7.6  The drift      water level: the float rides the current toward us... nothing
 04  7.6-10.6  Bead change    first person: the old bead slides off the tag end and joins four others on the lid;
                              hover, pick chartreuse, thread, peg, glint
 05 10.6-14.6  Hours pass     midday wide from downstream (cloud shadows, time-lapse) / afternoon side-track past
                              Brody wading / golden hour: Cal recasts closer to the bridge
 06 14.6-18.6  Defeat         the bar below the bridge, late light: Brody looks into his empty net; Cal reels up,
                              breaks down, nods, points downstream to the log
 07 18.6-24.6  Still good     sunset: Cal on a driftwood log, Brody on a rock a metre away, gear beside them,
                              both facing the river; they laugh; crane up and back to the bridge and valley
 08 24.6-28.0  Next cast      EP03 footage (teaser_v2): rod loads, bucks, slack, springback - cut. NEXT card.

python3 reels/feels_ep02/ep02_v2.py [--still t1,t2,...] [--sheet]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "reels", "skilltree"))
sys.path.insert(0, os.path.join(ROOT, "reels", "feels_ep03"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import skilltree as ST
from skilltree import V, F, C, P2, E, A, X, Camera, W, H, S, ease, lerp, grade, front, rod2d
from walkrig import WalkRig, Proj
import ontario as O
import fparm as FA
import fwtitle as TT
import teaser_v2 as TZ

FPS = 30
DUR = 32.0
OPEN = 4.0                                            # the drive-in + tailgate opening added in front of the original cut
OUT = os.path.join(ROOT, "library", "reels", "feels_ep02")
SHOTS0 = [(0.0, 3.6), (3.6, 6.0), (6.0, 7.6), (7.6, 10.6), (10.6, 11.9), (11.9, 13.2), (13.2, 14.6), (14.6, 18.6),
          (18.6, 24.6), (24.6, 28.0)]
SHOTS = [(0.0, 2.0), (2.0, OPEN)] + [(a + OPEN, b + OPEN) for a, b in SHOTS0]
TITLE = ["what fishing feels like", "when you get skunked."]
WORLD = O.HumberWorld()
IDLE_CAL = WalkRig("cal", scale=S, step=0.001, stride_t=1.0, lift=0, bob=0, sway=0, hip_tilt=0, shoulder_tilt=0, arm=0)
IDLE_BRO = WalkRig("brody", scale=S, step=0.001, stride_t=1.0, lift=0, bob=0, sway=0, hip_tilt=0, shoulder_tilt=0, arm=0)


class BlendDraw:
    """ImageDraw that really blends translucent shapes into an RGBA frame (PIL replaces RGBA pixels instead of
    blending, which turned soft shadows and exhaust puffs into opaque blobs). Each call composites at once, so
    drawing order is preserved."""

    def __init__(self, img):
        self.img = img

    def __getattr__(self, name):
        def call(*a, **k):
            lay = Image.new("RGBA", self.img.size)
            getattr(ImageDraw.Draw(lay), name)(*a, **k)
            self.img.alpha_composite(lay)
        return call


def pace(t, a, b):
    return ease((t - a) / max(1e-6, b - a))


# ================================================================== characters in the world
def light(spr, t, who, tod):
    """Key/rim light from the sun's side (right at dawn/morning, left in the evening) + the scene's tint."""
    flip = O.sun_dir(tod) < 0
    im = spr.transpose(Image.FLIP_LEFT_RIGHT) if flip else spr
    kt, ka = O.light_tint(tod)
    im = P2.light_char(im, t, who, key=kt, dapple=False)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.array(im).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - ka * 0.8) + np.array(kt) * ka * 0.8
    return V.to_img(a)


def cast_shadow(img, spr, ox, foot_y, tod, alpha=90, length=0.35):
    """Contact + cast shadow: the silhouette flipped onto the ground, squashed and sheared away from the sun."""
    al = (np.array(spr)[..., 3] > 0)
    rows = np.nonzero(al.any(1))[0]
    if len(rows) == 0:
        return
    al = al[rows[0]:rows[-1] + 1][::-1]
    hh = max(1, int(al.shape[0] * length))
    al = al[np.linspace(0, al.shape[0] - 1, hh).astype(int)]
    sd = -O.sun_dir(tod)
    shear = sd * 1.6
    pad = int(abs(shear) * hh) + 2
    out = np.zeros((hh, al.shape[1] + pad, 4), np.uint8)
    for r in range(hh):
        off = int(round(shear * r)) + (pad if shear < 0 else 0)
        out[r, off:off + al.shape[1], 3] = al[r] * int(alpha * (1 - 0.5 * r / hh))
    out[..., :3] = (24, 18, 14)
    img.alpha_composite(Image.fromarray(out), (int(ox - (pad if shear < 0 else 0)), int(foot_y - 2)))
    d = BlendDraw(img)
    cx = ox + al.shape[1] / 2
    d.ellipse([cx - al.shape[1] * 0.38, foot_y - 3, cx + al.shape[1] * 0.38, foot_y + 3], fill=(20, 14, 10, 120))


def walker(img, cam, rig, phase, X_, Z, t, who, tod, rod=False):
    pr = Proj(f=cam.f, h=cam.h, z=Z - cam.z)
    spr, anchor, feet, hands, info = rig.frame(phase, pr)
    sx, gy = cam.sx(X_, Z), cam.sy(0, Z)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    cast_shadow(img, spr, ox, gy, tod)
    img.alpha_composite(light(spr, t, who, tod), (ox, oy))
    if rod:
        P2.draw_rod(img, ox, oy, hands[1], X_, Z, cam, t)


def wader(img, cam, X_, Z, t, tod, who="cal", arm=None, lean=0):
    """Standing knee-deep (depth from the river profile). Returns (hand_px, hand_world)."""
    rig = IDLE_CAL if who == "cal" else IDLE_BRO
    pr = Proj(f=cam.f, h=cam.h, z=Z - cam.z)
    kw = {} if arm is None else dict(arm_angle=arm[0])
    spr, anchor, feet, hands, info = rig.frame(0.25, pr, lean=lean, **kw)
    sx, gy = cam.sx(X_, Z), cam.sy(0, Z)
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    spr_a = spr.copy()
    px, py = hands[1][-2], hands[1][-1]
    if arm is not None:
        hand = E.draw_arm(spr_a, (px, py), arm[0], arm[1])
        hw = (X_ + 0.32, 0.45 + 0.75 * (1 - np.cos(np.radians(arm[0]))) / 2, Z + 0.05)
    else:
        hand = (px + 2, py + 5)
        hw = (X_ + 0.3, 0.55, Z + 0.05)
    spr_a = light(spr_a, t, who, tod)
    dh = float(O.depth(X_))
    ws = int(round(cam.sy(dh, Z))) - oy
    keep = P2.WCOL
    P2.WCOL = O.WCOL
    E.water_char(img, spr_a, ox, oy, ws, t)
    P2.WCOL = keep
    E.leg_water(img, feet, ox, oy + ws, t)
    return (ox + hand[0], oy + hand[1]), hw


def line_seg(img, a, b, sag=0.0, alpha=170):
    lay = Image.new("RGBA", img.size)
    pts = [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + sag * 4 * u * (1 - u)) for u in np.linspace(0, 1, 20)]
    ImageDraw.Draw(lay).line(pts, fill=(250, 246, 236, alpha))
    img.alpha_composite(lay)


def float_on(img, cam, X_, Z, t, size_k=1.0):
    fz = Z - cam.z
    fx, fy = cam.sx(X_, Z), cam.sy(0, Z)
    sz = max(4, 0.16 * cam.f / fz * size_k)
    bob = np.sin(t * 2.6) * 0.6
    E.float_sprite(img, fx, fy + bob, sz, lean=0.04)
    d = BlendDraw(img)
    for k in range(2):
        age = (t * 0.8 + k / 2) % 1
        r = sz * 0.3 + age * sz * 1.4
        d.ellipse([fx - r, fy - r * 0.22, fx + r, fy + r * 0.22], outline=(240, 246, 244, int(120 * (1 - age))))
    return fx, fy - sz + bob


MIST = V.Mist(W, H, 41, (250, 236, 226), 0.45, (470, 640), cell=40, speed=7)


# ================================================================== 00 the drive in and the tailgate (dawn)
TRUCK_STOP = (22.9, -21.6)


def truck_path(t):
    """North up the access road, swing left into the lot, roll into a stall and stop (t in 0..2)."""
    if t < 1.1:
        u = t / 1.1
        return 26.3, -37.0 + 9.5 * u - 1.2 * u * u, 0.0
    u = pace(t, 1.1, 1.95)
    x = 26.3 + (TRUCK_STOP[0] - 26.3) * u
    z = -28.7 + (TRUCK_STOP[1] + 28.7) * (1 - (1 - u) ** 2)
    steer = -np.sin(np.pi * min(1, u * 1.2)) * 0.7
    return x, z, steer


def draw_truck(img, cam, X_, Z, t, side=0.0, moving=True, tod="dawn"):
    dist = Z - cam.z
    if dist < 1:
        return
    w = 2.0 * cam.f / dist
    hs = w / 130
    heads = [(X.HEAD_CAL.resize((max(1, int(X.HEAD_CAL.width * hs * 0.5)), max(1, int(X.HEAD_CAL.height * hs * 0.5))), Image.NEAREST), 0.3),
             (X.HEAD_BRO.resize((max(1, int(X.HEAD_BRO.width * hs * 0.5)), max(1, int(X.HEAD_BRO.height * hs * 0.5))), Image.NEAREST), 0.72)] if moving else []
    tr, gh, ox = C.truck_rear(w, t if moving else 0.0, heads, side=side, speed=1.0 if moving else 0.0)
    tr = light(tr, t, "cal", tod)
    bounce = int(round(np.sin(t * 13) * 0.8 + np.sin(t * 5.3) * 0.6)) if moving else 0
    sx, gy = cam.sx(X_, Z), cam.sy(0, Z)
    d = BlendDraw(img)
    d.ellipse([sx - w * 0.62, gy - 4, sx + w * 0.62, gy + 6], fill=(20, 16, 20, 150))
    d.polygon([(sx - w * 0.5, gy), (sx + w * 0.5, gy), (sx - w * 0.2, gy + w * 0.16), (sx - w * 0.9, gy + w * 0.14)], fill=(20, 16, 20, 45))
    img.alpha_composite(tr, (int(sx - w / 2 - ox), int(gy - gh + bounce)))
    for k in range(4):                                                       # exhaust in the cold air
        age = (t * 1.4 + k / 4) % 1
        px, py = sx - w * 0.36 - age * 30, gy - 6 - age * 18
        r = 2 + age * 6
        d.ellipse([px - r, py - r, px + r, py + r], fill=(200, 190, 196, int(26 * (1 - age))))
    for xl in (sx - w * 0.44, sx + w * 0.44):                                # brake lights as it rolls into the stall
        if moving and t > 1.4:
            d.ellipse([xl - 5, gy - gh * 0.62 - 5, xl + 5, gy - gh * 0.62 + 5], fill=(255, 70, 60, 70))
    return sx, gy, w, gh


def s00a(t):
    x, z, steer = truck_path(t)
    cam = Camera(x=x * 0.6 + 26.0 * 0.4 + 0.3, z=z - 4.8, h=2.2, f=340, hor=470)
    acts = [(z, lambda im: draw_truck(im, cam, x, z, t, side=float(np.clip(steer + (x - cam.x) / 6.0 * 0.4, -1, 1))))]
    img = WORLD.render(cam, t, "dawn", actors=acts)
    img.alpha_composite(MIST.layer(t))
    V.rays(img, (560, 260), [150, 160, 170, 182], 900, 0.03, (255, 220, 180), 24, t)
    return img


def s00b(t):
    cam = Camera(x=23.15, z=TRUCK_STOP[1] - 4.6 + 0.5 * pace(t, 0, 2.0), h=1.45, f=340, hor=470)   # slow push-in
    zc = TRUCK_STOP[1] - 0.9                                                 # standing just behind the tailgate
    def truck(im):
        draw_truck(im, cam, TRUCK_STOP[0], TRUCK_STOP[1], 2.0 + t, moving=False)
    def cal(im):                                                            # Cal: rod out of the tube, talking, nods
        cp = "cal_idle" if t < 0.7 else ("cal_talk_a" if t < 1.45 else "cal_nod")
        hc = front(im, cam, cp, 21.75, zc, t, key=(255, 214, 190))
        if cp == "cal_idle" and hc:
            hx, hy, k = hc
            rod2d(im, (hx, hy), (hx + 26 * k, hy - 104 * k), line_to=(hx + 28 * k, hy - 40 * k), k=k)
            E.float_sprite(im, hx + 28 * k, hy - 34 * k, 7)
    def bro(im):                                                            # Brody: tackle box open on the asphalt, then the fist pump
        bp = "brody_gear_open" if t < 1.2 else "brody_pump"
        lift = 6 * np.sin(np.pi * pace(t, 1.2, 1.55)) if bp == "brody_pump" else 0
        front(im, cam, bp, 24.15, zc - 0.1, t, lift=lift, key=(255, 214, 190))
    img = WORLD.render(cam, 2.0 + t, "dawn", actors=[(TRUCK_STOP[1], truck), (zc, cal), (zc - 0.1, bro)])
    img.alpha_composite(MIST.layer(2.0 + t))
    return img


def tx_open(img, T):
    k = pace(T, 0.15, 0.6) * (1 - pace(T, 3.5, 3.9))
    return TT.title(img, TITLE, k)


# ================================================================== 01 optimism: dawn on the trail
TRAIL_C = (O.TRAIL_X[0] + O.TRAIL_X[1]) / 2


def s01(t):
    zc = O.LOT[3] + 0.8 + P2.SPEED * t
    cam = Camera(x=TRAIL_C - 0.35 + 0.05 * np.sin(t * 0.8), z=zc - 3.1, h=1.85 + 0.03 * np.sin(t * 0.7), f=340, hor=500)
    acts = [(zc + 0.15, lambda im: walker(im, cam, P2.RIG_BRO, (t / P2.RIG_BRO.stride_t + 0.35) % 1, TRAIL_C + 0.5, zc + 0.15, t, "brody", "dawn")),
            (zc, lambda im: walker(im, cam, P2.RIG_CAL, (t / P2.RIG_CAL.stride_t) % 1, TRAIL_C - 0.45, zc, t, "cal", "dawn", rod=True))]
    img = WORLD.render(cam, t, "dawn", actors=acts)
    img.alpha_composite(MIST.layer(t))
    V.rays(img, (560, 300), [150, 160, 170, 182], 900, 0.03, (255, 220, 180), 26, t)
    return img


def tx01(img, t):
    k = pace(t, 0.15, 0.6) * (1 - pace(t, 3.05, 3.45))
    return TT.title(img, TITLE, k)


# ================================================================== 02 the cast (rear three-quarter)
CAL_X, CAL_Z = 10.6, 12.0
LAND = (5.4, 20.5)


def cast_view(t, cam, tod, Xc, Zc, land, t_off=0.0, extra=None):
    a_sh, a_el, pitch, bend, mode, u = E.cast_state(t + t_off)
    out = {}

    def cal(im):
        hand, hw = wader(im, cam, Xc, Zc, t, tod, "cal", arm=(a_sh, a_el))
        yaw = -0.38
        if mode in ("hang", "back"):
            tip_s, tip = E.rod3d(im, cam, hand, hw, pitch, yaw=yaw, bend=bend)
            fx, fy = tip_s[0] + (6 if mode == "hang" else -12), tip_s[1] + (30 if mode == "hang" else 22)
            E.rod3d(im, cam, hand, hw, pitch, yaw=yaw, bend=bend, line_to=(fx, fy), sag=2)
            E.float_sprite(im, fx, fy + 7, 8)
        elif mode == "fly":
            tip_s, tip = E.rod3d(im, cam, hand, hw, pitch, yaw=yaw, bend=bend)
            k = min(1.0, u)
            Xf = tip[0] + (land[0] - tip[0]) * k
            Zf = tip[2] + (land[1] - tip[2]) * k
            Yf = tip[1] * (1 - k) + 1.6 * np.sin(np.pi * k) * (1 - 0.3 * k)
            fx, fy = cam.sx(Xf, Zf), cam.sy(max(0, Yf), Zf)
            E.rod3d(im, cam, hand, hw, pitch, yaw=yaw, bend=bend, line_to=(fx, fy), sag=-6)
            E.float_sprite(im, fx, fy, max(4, 9 * 2.5 / (Zf - cam.z)))
        else:
            fx, fy = cam.sx(land[0] - 0.3 * u, land[1] - 0.4 * u), cam.sy(0, land[1] - 0.4 * u)
            E.rod3d(im, cam, hand, hw, pitch, yaw=yaw, line_to=(fx, fy - 3), sag=10, alpha_line=130)
            float_on(im, cam, land[0] - 0.3 * u, land[1] - 0.4 * u, t)
            age = t + t_off - 2.2
            if age < 0.3:
                dd = BlendDraw(im)
                rr = np.random.default_rng(3)
                for k in range(10):
                    vx, vy = rr.uniform(-40, 40), rr.uniform(-90, -40)
                    px, py = fx + vx * age, fy + vy * age + 300 * age * age
                    if py <= fy:
                        dd.point((px, py), fill=(240, 250, 250, 230))
    acts = [(Zc, cal)]
    if extra:
        acts += extra
    return WORLD.render(cam, t + 10, tod, actors=acts)


def s02(t):
    cam = Camera(x=11.5 - 0.12 * t / 2.4, z=CAL_Z - 2.6, h=1.45, f=340, hor=500)
    def brody(im):                                   # Brody on the bar behind, digging in the tackle box (face to us)
        front(im, cam, "brody_gear_open", 13.9, 14.6, t, key=(255, 236, 210))
    return cast_view(t, cam, "morning", CAL_X, CAL_Z, LAND, t_off=0.3, extra=[(14.6, brody)])


# ================================================================== 03 the drift (water level)
def s03(t):
    Zf = 18.4 - 0.42 * t                               # the float rides the current toward the camera
    Xf = 5.6 + 0.05 * t
    cam = Camera(x=Xf + 0.22, z=Zf - 1.1, h=0.3, f=340, hor=540)
    img = WORLD.render(cam, t + 20, "morning")
    sx, sy = cam.sx(Xf, Zf), cam.sy(0, Zf)
    size = 0.16 * cam.f / (Zf - cam.z)
    bob = np.sin(t * 2.6) * 1.2 + np.sin(t * 5.1) * 0.5
    lay = Image.new("RGBA", img.size)                  # line up and to the right, toward Cal's rod
    ImageDraw.Draw(lay).line([(sx, sy - size + bob), (W + 60, -80)], fill=(250, 246, 236, 150))
    img.alpha_composite(lay)
    refl = Image.new("RGBA", img.size)
    ImageDraw.Draw(refl).rectangle([sx - size * 0.08, sy + 2, sx + size * 0.08, sy + 2 + size * 0.7], fill=(243, 233, 210, 70))
    img.alpha_composite(refl)
    E.float_sprite(img, sx, sy + bob, size, lean=0.05)
    d = BlendDraw(img)
    for k in range(3):
        age = (t * 0.8 + k / 3) % 1
        r = size * 0.25 + age * size * 1.6
        d.ellipse([sx - r, sy - r * 0.22 + bob, sx + r, sy + r * 0.22 + bob], outline=(240, 246, 244, int(150 * (1 - age))))
    lx = sx + 150 - t * 120                            # a single leaf drifts past, faster than nothing happening
    d.polygon([(lx, sy + 30), (lx + 9, sy + 27), (lx + 14, sy + 31), (lx + 5, sy + 34)], fill=(196, 150, 60, 255))
    return img


# ================================================================== 04 bead change: first person, articulated arms
BEADS = [(244, 178, 140), (240, 120, 70), (236, 110, 140), (255, 150, 170), (210, 60, 50), (250, 200, 120), (190, 220, 60),
         (230, 90, 40), (250, 230, 200), (180, 40, 60), (255, 120, 100), (140, 200, 120)]
CHART = 6                                            # chartreuse compartment (middle row, easy reach)
TRIED = [(240, 120, 70), (236, 110, 140), (250, 200, 120), (210, 60, 50)]
OLD = (244, 178, 140)
BOX = (196, 440, 510, 730)                            # tray body; lid lies open above it
LID = (196, 200, 510, 420)


def slot_c(i):
    x0, y0, x1, y1 = BOX
    cw, ch = (x1 - x0 - 24) / 4, (y1 - y0 - 24) / 3
    return x0 + 12 + cw * (i % 4) + cw / 2, y0 + 12 + ch * (i // 4) + ch / 2


def lid_slot(k):
    return LID[0] + 56 + k * 48, LID[1] + 150


_GRAVEL = None


def close_gravel():
    global _GRAVEL
    if _GRAVEL is None:
        rng = np.random.default_rng(88)
        a = np.zeros((H, W, 3), np.float32) + np.array([120, 112, 98])
        img = V.to_img(a).convert("RGB")
        d = ImageDraw.Draw(img)
        SH = [(150, 144, 132), (124, 120, 112), (170, 164, 150), (108, 104, 98), (156, 140, 118), (186, 178, 164)]
        for i in range(900):
            x, y, r = rng.uniform(-30, W + 30), rng.uniform(-30, H + 30), rng.uniform(14, 46)
            c = np.array(SH[i % len(SH)], np.float32) * rng.uniform(0.85, 1.08)
            d.ellipse([x - r + 4, y - r * 0.62 + 5, x + r + 4, y + r * 0.62 + 5], fill=(70, 64, 56))      # contact shade
            d.ellipse([x - r, y - r * 0.62, x + r, y + r * 0.62], fill=tuple(int(v) for v in c))
            d.ellipse([x - r * 0.5, y - r * 0.55, x + r * 0.7, y - r * 0.05], fill=tuple(int(min(255, v * 1.1)) for v in c))
        _GRAVEL = img.convert("RGBA")
    return _GRAVEL.copy()


def draw_tray(img, beads_lid, taken):
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0, x1, y1 = BOX
    d.rounded_rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 10], 10, fill=(40, 36, 30, 120))        # shadow on the gravel
    d.rounded_rectangle([x0, y0, x1, y1], 10, fill=(214, 222, 226), outline=(60, 66, 72), width=3)
    for i in range(12):
        cx, cy = slot_c(i)
        cw, ch = (x1 - x0 - 24) / 4, (y1 - y0 - 24) / 3
        d.rectangle([cx - cw / 2 + 3, cy - ch / 2 + 3, cx + cw / 2 - 3, cy + ch / 2 - 3], fill=(190, 200, 206), outline=(150, 160, 168))
        rng = np.random.default_rng(i)
        n = 7 - (1 if (i == CHART and taken) else 0)
        for k in range(n):
            bx, by = cx + rng.uniform(-cw / 2 + 12, cw / 2 - 12), cy + rng.uniform(-ch / 2 + 12, ch / 2 - 12)
            bead(d, bx, by, BEADS[i])
    lx0, ly0, lx1, ly1 = LID
    d.rounded_rectangle([lx0, ly0, lx1, ly1], 10, fill=(226, 232, 236, 230), outline=(60, 66, 72), width=3)
    d.rectangle([lx0 + 30, y0 - 18, lx1 - 30, y0 - 4], fill=(170, 176, 182), outline=(60, 66, 72))   # hinge
    d.line([(lx0 + 40, ly0 + 60), (lx1 - 40, ly0 + 60)], fill=(150, 160, 168), width=2)
    for k, c in enumerate(beads_lid):
        x, y = lid_slot(k)
        bead(d, x, y, c)


def bead(d, x, y, c, r=8):
    d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,), outline=(40, 30, 30, 255))
    d.ellipse([x - r * 0.5, y - r * 0.6, x - r * 0.05, y - r * 0.15], fill=(255, 255, 255, 220))
    d.point((x, y), fill=(60, 40, 40, 255))


LINE_TOP = (70, 120)
PINCH = (118, 560)
TAG = (134, 690)


def on_line(u):
    """u = 0 at the left-hand pinch, 1 at the tag end."""
    return PINCH[0] + (TAG[0] - PINCH[0]) * u, PINCH[1] + (TAG[1] - PINCH[1]) * u


R_KEYS = [  # time, tip target, grip
    (0.00, (430, 780), "open"), (0.35, None, "pinch"), (0.75, None, "pinch"), (1.15, None, "pinch"), (1.40, (330, 470), "open"),
    (1.65, (250, 460), "open"), (1.85, (390, 440), "open"), (2.05, None, "pinch"), (2.45, None, "pinch"), (2.70, None, "pinch"),
    (3.00, (420, 700), "open")]


def right_tip(t):
    """Where the right fingertips are, and what they hold."""
    old_u = 0.45
    if t < 0.35:
        u = pace(t, 0, 0.35)
        a, b = np.array((430, 840)), np.array(on_line(old_u))
        return a + (b - a) * u, "open" if u < 0.8 else "pinch", None
    if t < 0.75:                                     # slide the old bead down and off the tag end
        u = pace(t, 0.35, 0.75)
        p = np.array(on_line(old_u + (1.18 - old_u) * u))
        return p, "pinch", ("old", p)
    if t < 1.15:                                     # carry it to the lid: the fifth tried bead
        u = pace(t, 0.75, 1.15)
        a, b = np.array(on_line(1.18)), np.array(lid_slot(4))
        p = a + (b - a) * u + np.array([0, -40 * np.sin(np.pi * u)])
        return p, "pinch", ("old", p) if u < 0.95 else None
    if t < 1.85:                                     # hover: this one? that one?
        u = (t - 1.15) / 0.7
        p = np.array((360 + 100 * np.sin(u * 5.2), 540 + 40 * np.sin(u * 3.1)))
        return p, "open", None
    if t < 2.05:                                     # dip into the chartreuse
        u = pace(t, 1.85, 2.05)
        a, b = np.array((360 + 100 * np.sin(5.2), 540 + 40 * np.sin(3.1))), np.array(slot_c(CHART))
        return a + (b - a) * u, "pinch", ("new", a + (b - a) * u) if u > 0.85 else None
    if t < 2.45:                                     # bring it to the tag end and thread it
        u = pace(t, 2.05, 2.45)
        a, b = np.array(slot_c(CHART)), np.array(on_line(1.0))
        p = a + (b - a) * u + np.array([0, -30 * np.sin(np.pi * u)])
        return p, "pinch", ("new", p)
    if t < 2.70:                                     # slide it up the line; peg it (double tap)
        u = pace(t, 2.45, 2.62)
        p = np.array(on_line(1.0 - (1.0 - old_u) * u))
        tap = 6 * max(0, np.sin((t - 2.55) * 40)) if t > 2.55 else 0
        return p + np.array([0, -tap]), "pinch", ("new_on", p)
    u = pace(t, 2.7, 3.0)
    a, b = np.array(on_line(old_u)), np.array((430, 840))
    return a + (b - a) * u, "open", ("new_on", np.array(on_line(old_u)))


def s04(t):
    img = close_gravel()
    jx, jy = np.sin(t * 1.1) * 2, np.sin(t * 0.8) * 2                 # handheld breathing
    tip, grip, held = right_tip(t)
    lid = TRIED + ([OLD] if t >= 1.12 else [])
    draw_tray(img, lid, taken=t >= 2.0)
    d = ImageDraw.Draw(img, "RGBA")
    # rod lying across the gravel (top-left, off the tray) with the leader coming to Brody's left hand
    d.line([(-20, 330), (110, -10)], fill=(30, 26, 28), width=6)
    d.line([(-18, 326), (108, -12)], fill=(90, 84, 86), width=1)
    lay = Image.new("RGBA", img.size)
    ld = ImageDraw.Draw(lay)
    ld.line([LINE_TOP, (96, 330), PINCH], fill=(250, 248, 240, 220), width=1)
    ld.line([PINCH, TAG], fill=(250, 248, 240, 230), width=1)
    img.alpha_composite(lay)
    # beads on the line
    if t < 0.35:
        bead(d, *on_line(0.45), OLD)
    if held and held[0] == "new_on":
        bead(d, *held[1], BEADS[CHART])
        if t > 2.6:                                                     # toothpick peg pushed in beside the bead
            px, py = held[1]
            d.line([(px - 3, py + 10), (px + 9, py + 26)], fill=(236, 214, 170), width=2)
        if t > 2.72:
            g = (t - 2.72) / 0.28
            gx, gy = held[1][0] - 3, held[1][1] - 4
            r = 4 + 10 * np.sin(np.pi * min(1, g))
            d.line([(gx - r, gy), (gx + r, gy)], fill=(255, 255, 230, 230))
            d.line([(gx, gy - r), (gx, gy + r)], fill=(255, 255, 230, 230))
    # left arm: shoulder off the bottom-left, pinching the line
    FA.arm_to(img, (-170, 1130), (PINCH[0] - 4, PINCH[1] + 26), 300, 290, (150, 120, 78), FA.BRODY, side=-1, grip="pinch",
              light_side=1, reach=1.25, wrist=0.35, curl=0.2)
    # right arm, solved so the fingertips land on the target
    if held and held[0] in ("old", "new"):
        bead(d, held[1][0], held[1][1], OLD if held[0] == "old" else BEADS[CHART])
    tgt = np.array(tip) + np.array([16, 40])
    FA.arm_to(img, (780, 1020), tgt, 340, 320, (150, 120, 78), FA.BRODY, side=1, grip=grip, light_side=-1,
              reach=1.35 if grip == "pinch" else 1.5)
    lay = Image.new("RGBA", img.size)                                   # the line passes between the left finger and thumb
    ImageDraw.Draw(lay).line([(PINCH[0] - 3, PINCH[1] - 22), PINCH, TAG], fill=(250, 248, 240, 230), width=1)
    img.alpha_composite(lay)
    if held and held[0] == "new_on":
        bead(ImageDraw.Draw(img, "RGBA"), *held[1], BEADS[CHART])
    if held and held[0] in ("old", "new"):                             # the bead sits between finger and thumb
        bead(ImageDraw.Draw(img, "RGBA"), held[1][0], held[1][1], OLD if held[0] == "old" else BEADS[CHART])
    out = Image.new("RGBA", img.size)
    out.alpha_composite(img, (int(jx), int(jy)))
    return out


# ================================================================== 05 hours pass
CLOUDS = [(float(x), float(z), float(r)) for x, z, r in zip(np.random.default_rng(4).uniform(-30, 40, 7),
                                                           np.random.default_rng(5).uniform(0, 60, 7),
                                                           np.random.default_rng(6).uniform(5, 10, 7))]


def cloud_shadows(img, cam, t, speed=9.0):
    """Soft cloud shadows sliding across the valley floor (time-lapse)."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    for x, z, r in CLOUDS:
        Z = z + t * speed
        Z = (Z % 70) + cam.z + 2
        X_ = x - t * speed * 0.4
        pts = [(cam.sx(X_ + np.cos(a) * r, Z + np.sin(a) * r * 0.7), cam.sy(0, Z + np.sin(a) * r * 0.7)) for a in np.linspace(0, 2 * np.pi, 20)]
        if all(Z + np.sin(a) * r * 0.7 - cam.z > 0.5 for a in np.linspace(0, 2 * np.pi, 20)):
            d.polygon(pts, fill=(20, 26, 30, 60))
    img.alpha_composite(lay)


def s05a(t):
    cam = Camera(x=13.6, z=3.0, h=3.0, f=360, hor=430)
    jump = int(t / 0.33)                                       # time-lapse: poses and float jump between beats
    pitch = [30, 36, 26, 33][jump % 4]
    fz = [19.5, 17.0, 20.5, 16.0][jump % 4]
    def cal(im):
        hand, hw = wader(im, cam, CAL_X, CAL_Z, t, "midday")
        tip_s, tip = E.rod3d(im, cam, hand, hw, pitch, yaw=-0.38)
        fx, fy = float_on(im, cam, 5.6, fz, t * 3)
        E.rod3d(im, cam, hand, hw, pitch, yaw=-0.38, line_to=(fx, fy), sag=6, alpha_line=120)
    def bro(im):
        walker(im, cam, IDLE_BRO, 0.25, 14.4, 10.2, t, "brody", "midday", rod=True)
    img = WORLD.render(cam, t * 3 + 40, "midday", actors=[(CAL_Z, cal), (10.2, bro)])
    cloud_shadows(img, cam, t)
    return img


GRASS_FG = [(float(x), float(h), float(p)) for x, h, p in zip(np.linspace(380, 660, 16), np.random.default_rng(15).uniform(50, 130, 16),
                                                             np.random.default_rng(16).uniform(0, 6.28, 16))]


def s05b(t):
    cam = Camera(x=13.6 - 0.9 * pace(t, 0, 1.3), z=17.0, h=1.1, f=340, hor=520)
    land = (6.6, 27.5 - 0.3 * t)
    def bro(im):
        hand, hw = wader(im, cam, 11.9, 21.0, t, "afternoon", who="brody")
        tip_s, tip = E.rod3d(im, cam, hand, hw, 30 + np.sin(t * 1.4) * 1.5, yaw=-0.42)
        fx, fy = float_on(im, cam, *land, t)
        E.rod3d(im, cam, hand, hw, 30 + np.sin(t * 1.4) * 1.5, yaw=-0.42, line_to=(fx, fy), sag=8, alpha_line=120)
    img = WORLD.render(cam, t + 60, "afternoon", actors=[(21.0, bro)])
    d = ImageDraw.Draw(img)                                     # foreground grass at the bar's edge, passing the lens
    shift = -pace(t, 0, 1.3) * 120
    for x, hgt, ph in GRASS_FG:
        bx = x + shift
        sw = np.sin(t * 1.8 + ph) * 6
        d.line([(bx, H + 4), (bx + sw * 0.5, H - hgt * 0.5), (bx + sw, H - hgt)], fill=(46, 66, 30), width=4)
        d.line([(bx + 1, H + 4), (bx + 1 + sw, H - hgt + 6)], fill=(110, 130, 56), width=1)
    return img


def s05c(t):
    cam = Camera(x=12.2, z=26.9, h=1.3, f=340, hor=500)
    return cast_view(t, cam, "golden", 10.9, 29.6, (5.8, 37.0), t_off=0.9)


# ================================================================== 06 defeat: face to camera, bridge behind them
def net_glow(img, c, rx, ry):
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=(255, 226, 180, 60))
    for k in range(-4, 5):
        x = c[0] + k * rx / 5
        d.line([(x, c[1] - ry * 0.95), (x, c[1] + ry * 0.95 + ry * 1.2)], fill=(255, 236, 200, 80))
    for k in range(1, 5):
        y = c[1] - ry + k * ry * 0.5
        d.line([(c[0] - rx * 0.9, y), (c[0] + rx * 0.9, y)], fill=(255, 236, 200, 80))
    d.ellipse([c[0] - rx - 2, c[1] - ry - 2, c[0] + rx + 2, c[1] + ry + 2], outline=(255, 210, 150, 230), width=2)
    img.alpha_composite(lay)


BZ, CZ, BX, CX = 36.0, 36.4, 14.0, 15.7


def s06(t):
    cam = Camera(x=14.85, z=33.6 + 0.2 * pace(t, 0, 4), h=1.15, f=400, hor=520)
    key = (255, 200, 150)

    def brody(im):
        bp = "brody_idle" if t < 1.7 else ("brody_think" if t < 3.0 else "brody_agree")
        slump = 2 if 1.4 < t < 3.0 else 0
        front(im, cam, bp, BX, BZ, t, lift=-slump, key=key)
        kb = S * (cam.f / 340) * (2.6 / (BZ - cam.z))
        sxb, gyb = cam.sx(BX, BZ), cam.sy(0, BZ)
        if t < 1.9:
            up_ = pace(t, 0.1, 0.6) * (1 - pace(t, 1.3, 1.9))
            hc = (sxb + 46 * kb, gyb - (60 + 40 * up_) * kb)
            tilt = 0.25 + 0.6 * up_
            net_glow(im, hc, 40 * kb, 40 * kb * tilt)
            C.landing_net(im, hc, 40 * kb, 40 * kb * tilt, (sxb + 16 * kb, gyb - 44 * kb), sag=0.35 + 0.3 * up_, t=t)
        else:
            net_glow(im, (sxb + 40 * kb, gyb - 22 * kb), 34 * kb, 10 * kb)
            C.landing_net(im, (sxb + 40 * kb, gyb - 22 * kb), 34 * kb, 10 * kb, (sxb + 18 * kb, gyb - 56 * kb), sag=0.2, t=t)

    def cal(im):
        cp = "cal_idle" if t < 1.9 else ("cal_nod" if t < 2.4 else "cal_point")
        hc_ = front(im, cam, cp, CX, CZ, t, key=key)        # never mirrored: the hip pack stays on the same side
        kc = S * (cam.f / 340) * (2.6 / (CZ - cam.z))
        if cp == "cal_idle" and hc_:
            hx, hy, _ = hc_
            two = t > 1.2
            L = 104 if not two else 54
            tip = (hx + 24 * kc, hy - L * kc)
            reel = pace(t, 0.0, 0.9)
            fl = (tip[0] + 2, tip[1] + (60 - 52 * reel) * kc) if not two else None
            rod2d(im, (hx, hy), tip, line_to=fl, k=kc)
            if fl:
                E.float_sprite(im, fl[0], fl[1] + 6, 7)
            if two:
                rod2d(im, (hx + 6 * kc, hy + 2), (hx + 30 * kc, hy - 52 * kc), k=kc, reel=False)
        else:
            sxc, gyc = cam.sx(CX, CZ), cam.sy(0, CZ)
            rod2d(im, (sxc + 22 * kc, gyc - 40 * kc), (sxc + 34 * kc, gyc - 110 * kc), k=kc)

    img = WORLD.render(cam, t + 70, "golden", actors=[(BZ, brody), (CZ, cal)])
    m = C.Motes(W, H, 40, 7)
    m.draw(img, t, col=(255, 230, 170), alpha=140, flow=(6, -2), box=(0, 300, W, 700))
    return img


# ================================================================== 07 sunset: separate seats, gear beside them
SEAT_Z = 44.0
CAL_SX, BRO_SX = 14.1, 15.5                              # 1.4 m between centres: about a metre of gravel between them


def seated_sprite(spr, t, ph, head_rows, k, turn=0.0, laugh=0.0):
    fr = E.seat_frame(spr, t, ph, head_rows)
    a = np.array(fr)
    if turn:                                              # head turned toward the other (whole pixels only)
        a[:head_rows] = np.roll(a[:head_rows], int(round(turn)), axis=1)
    if laugh:                                             # laugh: shoulders and head bounce a pixel
        b = int(round(laugh))
        if b:
            a = np.roll(a, -b, axis=0)
    im = Image.fromarray(a)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)


def s07(t):
    u = pace(t, 0.3, 5.6)
    cam = Camera(x=14.8 + 0.3 * u, z=SEAT_Z - 2.4 - 2.4 * u, h=1.15 + 1.35 * u, f=340, hor=575 - int(30 * u))
    tod = "sunset"

    def gear_and_seats(im):
        d = BlendDraw(im)
        zc = SEAT_Z
        s_ = cam.f / (zc - cam.z)
        gy = cam.sy(0, zc)
        # Cal's driftwood log (left) and Brody's rock (right), each with a shadow toward the camera-right
        lx0, lx1 = cam.sx(CAL_SX - 0.75, zc), cam.sx(CAL_SX + 0.55, zc)
        lh = 0.34 * s_
        d.ellipse([lx0 - 4, gy - 3, lx1 + 10, gy + 6], fill=(30, 16, 14, 150))
        d.rounded_rectangle([lx0, gy - lh, lx1, gy], max(2, int(lh / 2)), fill=(98, 70, 56, 255), outline=(36, 22, 20, 255))
        d.line([(lx0 + 3, gy - lh + 1), (lx1 - 3, gy - lh + 1)], fill=(255, 176, 120, 255))
        for i in range(max(1, int(lx1 - lx0) // 7)):
            x = lx0 + 5 + i * 7
            d.line([(x, gy - lh + 4), (x + 4, gy - lh + 5)], fill=(66, 44, 36, 255))
        d.ellipse([lx0 - lh * 0.4, gy - lh, lx0 + lh * 0.4, gy], fill=(150, 118, 90, 255), outline=(60, 40, 32, 255))
        rx0, rx1 = cam.sx(BRO_SX - 0.42, zc), cam.sx(BRO_SX + 0.42, zc)
        rh = 0.44 * s_
        d.ellipse([rx0 - 4, gy - 3, rx1 + 12, gy + 6], fill=(30, 16, 14, 150))
        boulder = [(rx0, gy), (rx0 - 2, gy - rh * 0.5), (rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh),
                   (rx0 + (rx1 - rx0) * 0.88, gy - rh * 0.9), (rx1 + 2, gy - rh * 0.45), (rx1, gy)]
        d.polygon(boulder, fill=(112, 104, 98, 255), outline=(40, 34, 34, 255))
        d.polygon([(rx0 + 3, gy - rh * 0.55), (rx0 + (rx1 - rx0) * 0.14, gy - rh * 0.88), (rx0 + (rx1 - rx0) * 0.5, gy - rh * 0.96),
                   (rx0 + (rx1 - rx0) * 0.45, gy - rh * 0.7)], fill=(150, 128, 112, 255))
        d.line([(rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh)], fill=(255, 170, 120, 255), width=2)
        kseat = 2.4 / (zc - cam.z)
        laugh = 1 if (2.4 < t < 3.3 and int(t * 10) % 2 == 0) else 0
        turn_c = 2 if 1.6 < t < 3.6 else -1                     # Cal glances over, then back to the river
        turn_b = -2 if 2.0 < t < 3.4 else 0
        for who, X_, spr, ph, hr, turn, top in [("cal", CAL_SX, E.CAL_SEAT, 0.0, int(56 * S), turn_c, gy - lh + 2),
                                                ("brody", BRO_SX, E.BRO_SEAT, 0.4, int(68 * S), turn_b, gy - rh + 4)]:
            fr = seated_sprite(spr, t, ph, hr, kseat, turn=turn, laugh=laugh)
            fr = light(fr, t, who, tod)
            sx = cam.sx(X_, zc)
            im.alpha_composite(fr, (int(sx - fr.width / 2), int(top - fr.height)))
        # gear: Cal's rod laid along the log, tackle box at his feet; Brody's net against his rock, rod propped
        d = BlendDraw(im)
        d.line([(cam.sx(CAL_SX - 0.7, zc), gy - lh - 1), (cam.sx(CAL_SX - 2.6, zc + 1.2), cam.sy(0.25, zc + 1.2))], fill=(26, 22, 24, 255), width=2)
        bx0, by0 = cam.sx(CAL_SX + 0.62, zc - 0.2), cam.sy(0, zc - 0.2)
        bw, bh = 0.34 * cam.f / (zc - 0.2 - cam.z), 0.16 * cam.f / (zc - 0.2 - cam.z)
        d.rectangle([bx0, by0 - bh, bx0 + bw, by0], fill=(150, 156, 160, 255), outline=(40, 42, 46, 255))
        d.line([(bx0, by0 - bh * 0.6), (bx0 + bw, by0 - bh * 0.6)], fill=(90, 94, 100, 255))
        hx, hy = cam.sx(BRO_SX + 0.62, zc), cam.sy(0.55, zc)
        C.landing_net(im, (hx, hy), 0.22 * s_, 0.12 * s_, (cam.sx(BRO_SX + 0.5, zc), gy), sag=0.4, t=t)
        tipx, tipy = cam.sx(BRO_SX + 1.1, zc + 2.4), cam.sy(2.2, zc + 2.4)
        d.line([(cam.sx(BRO_SX + 0.75, zc - 0.1), cam.sy(0, zc - 0.1)), (tipx, tipy)], fill=(26, 22, 24, 255), width=2)

    img = WORLD.render(cam, t + 90, tod, actors=[(SEAT_Z, gear_and_seats)])
    m = C.Motes(W, H, 30, 11)
    m.draw(img, t, col=(255, 210, 160), alpha=120, flow=(5, -2), box=(0, 200, W, 700))
    return img


def tx07(img, t):
    k = pace(t, 3.9, 4.4) * (1 - pace(t, 5.6, 6.0))
    return TT.closing(img, "Still a good day.", k, y=150)


# ================================================================== 08 the next cast (EP03 footage)
T8_CUT = 2.5


def s08(t):
    if t < T8_CUT:
        return TZ.frame(t)
    im = TZ.frame(T8_CUT - 1 / 30)
    a = np.asarray(im.convert("RGB")).astype(np.float32) * 0.42
    return V.to_img(a).convert("RGBA")


def tx08(img, t):
    return TT.next_card(img, pace(t, T8_CUT, T8_CUT + 0.2), pace(t, T8_CUT + 0.35, T8_CUT + 0.55), y=380)


# ================================================================== assembly
DRAW = [s00a, s00b, s01, s02, s03, s04, s05a, s05b, s05c, s06, s07, s08]
TEXT = {10: tx07, 11: tx08}
G = lambda sat, sh, li, amt: dict(sat=sat, shadow=sh, light=li, amt=amt, levels=40)
GRADES = [G(0.92, (30, 24, 36), (255, 214, 190), 0.12), G(0.92, (30, 24, 36), (255, 214, 190), 0.12), G(0.92, (30, 24, 36), (255, 214, 190), 0.12), G(0.95, (26, 28, 30), (255, 238, 210), 0.10),
          G(0.95, (24, 30, 30), (255, 238, 210), 0.10), G(0.95, (30, 26, 22), (255, 232, 200), 0.08),
          G(0.95, (24, 30, 34), (255, 248, 230), 0.08), G(0.95, (30, 28, 24), (255, 230, 190), 0.10),
          G(0.92, (40, 26, 20), (255, 206, 150), 0.14), G(0.92, (40, 24, 18), (255, 200, 146), 0.14),
          G(0.9, (44, 22, 30), (255, 190, 130), 0.12), G(0.95, (24, 30, 34), (230, 236, 236), 0.10)]


def shot_of(T):
    return max(k for k, (a, b) in enumerate(SHOTS) if T >= a)


def frame(T):
    i = shot_of(T)
    t = T - SHOTS[i][0]
    img = grade(DRAW[i](t), **GRADES[i]).convert("RGB")
    if i in TEXT:
        img = TEXT[i](img, t)
    if T < 3.95:
        img = tx_open(img, T)
    return img.convert("RGB")


# ================================================================== sound (music-free master)
def sound_core(n, sr):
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
    # 01 dawn trail: river below, birds, footsteps on asphalt (both walkers' heel-strikes)
    seg(0.0, 3.6, F1.river(L(0, 3.6), 1, 0.5) * 0.12 + F1.wind(L(0, 3.6), 2, 0.2) * 0.07)
    for at, sd in [(0.4, 11), (1.5, 12), (2.7, 13)]:
        put(F1.songbird(sd, 0.05), at)
    for rig, ph, vol in [(P2.RIG_CAL, 0.0, 0.18), (P2.RIG_BRO, 0.35, 0.24)]:   # (01 now starts at the trailhead)
        for k in range(12):
            at = (k * 0.5 - ph % 0.5) * rig.stride_t
            if 0 <= at < 3.55:
                hit(at, 0.06, 700 + k + int(ph * 10), 6, 70, vol=vol)
    # 02 cast: riffle close, swish back and forward, line off the spool, float lands
    seg(3.6, 7.6, F1.river(L(3.6, 7.6), 3, 0.9) * 0.16)
    t2 = 3.6 - 0.3
    hit(t2 + 0.75, 0.3, 40, 3, 7, hp=True, vol=0.22)
    hit(t2 + 1.3, 0.35, 41, 3, 6, hp=True, vol=0.3)
    for k in range(10):
        put(nz(int(0.01 * sr), 50 + k) * 0.08, t2 + 1.45 + k * 0.04)
    hit(t2 + 2.2, 0.15, 42, 5, 30, vol=0.3)
    seg(6.0, 7.6, lp(nz(L(6.0, 7.6), 4), 3) * 0.08)                       # water close at float level
    # 04 bead change: tray rattle, bead clicks, the peg
    seg(7.6, 10.6, F1.river(L(7.6, 10.6), 5, 0.4) * 0.07)
    for at in (7.95, 8.35, 8.72, 9.5, 9.65, 10.05, 10.2, 10.32):
        hit(at, 0.04, int(at * 100), 9, 90, hp=True, vol=0.13)
    # 05 hours pass: wind rises and falls, a far cast, cicada at midday
    seg(10.6, 11.9, F1.river(L(10.6, 11.9), 6, 1.2) * 0.12 + F1.wind(L(10.6, 11.9), 7, 0.6) * 0.18)
    seg(11.9, 13.2, F1.river(L(11.9, 13.2), 8, 0.9) * 0.16)
    seg(13.2, 14.6, F1.river(L(13.2, 14.6), 9, 0.8) * 0.13)
    t5 = 13.2 - 0.9
    hit(t5 + 1.3, 0.35, 43, 3, 6, hp=True, vol=0.24)
    hit(t5 + 2.2, 0.15, 44, 5, 30, vol=0.22)
    # 06 defeat: reeling up, rod sections pulled apart, crickets begin
    seg(14.6, 18.6, F1.river(L(14.6, 18.6), 10, 0.6) * 0.12 + F1.crickets(L(14.6, 18.6), 2, 0.006))
    for k in range(16):
        put(nz(int(0.012 * sr), 60 + k) * 0.06, 14.6 + 0.1 + k * 0.05)
    hit(14.6 + 1.2, 0.06, 61, 7, 60, hp=True, vol=0.2)
    for k in range(3):                                                     # gravel underfoot as they shift
        hit(14.6 + 2.6 + k * 0.3, 0.09, 63 + k, 4, 45, vol=0.2)
    # 07 sunset: quiet river, crickets, a last bird, a soft laugh is NOT voiced (no dialogue)
    seg(18.6, 24.6, F1.river(L(18.6, 24.6), 11, 0.4) * 0.08 + F1.wind(L(18.6, 24.6), 12, 0.3) * 0.1 + F1.crickets(L(18.6, 24.6), 3, 0.01))
    for at, sd in [(19.6, 14), (22.4, 15)]:
        put(F1.songbird(sd, 0.03), at)
    # 08 teaser
    t8 = 24.6
    tz = TZ.sound(sr)
    put(tz[: int(T8_CUT * sr)], t8)
    seg(t8 + T8_CUT, 28.0, F1.river(L(t8 + T8_CUT, 28.0), 16, 0.5) * 0.08)
    return au


def sound(n, sr):
    """Opening (engine, tyres, doors, tailgate, tackle box) + the original 28 s soundtrack shifted by OPEN."""
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    au = np.zeros(n, np.float32)
    core = sound_core(int(28.0 * sr), sr)
    i0 = int(OPEN * sr)
    au[i0:i0 + len(core)] += core[: n - i0]
    nz, lp = F1._noise, F1.fast_lp
    tt = np.arange(int(2.0 * sr)) / sr
    eng = (np.sin(2 * np.pi * (38 + 6 * np.sin(tt * 2)) * tt) * 0.5 + np.sin(2 * np.pi * 76 * tt) * 0.25) * np.clip(1.9 - tt, 0, 1) ** 0.6
    au[:len(tt)] += eng.astype(np.float32) * 0.08 + lp(nz(len(tt), 801), 3) * 0.08 * np.clip(1.95 - tt, 0, 1)   # engine + tyres
    m = int(4.0 * sr)
    au[:m] += (F1.river(m, 802, 0.3) * 0.05 + F1.wind(m, 803, 0.2) * 0.05)[:m]
    for at, sd in [(0.6, 811), (2.6, 812)]:
        F1.place(au, F1.songbird(sd, 0.04), at)
    def hit(at, dur, seed, k, decay, vol, hp=False):
        mm = int(dur * sr)
        x = nz(mm, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        F1.place(au, (x * np.exp(-np.arange(mm) / sr * decay) * vol).astype(np.float32), at)
    hit(1.96, 0.08, 820, 4, 30, 0.25)                                       # handbrake / stop
    hit(2.15, 0.12, 821, 3, 25, 0.35)                                       # door thunk
    hit(2.45, 0.12, 822, 3, 25, 0.32)                                       # second door
    hit(2.75, 0.18, 823, 6, 18, 0.3, hp=True)                               # tailgate clank
    for k in range(5):                                                      # tackle box latches and rattle
        hit(2.9 + k * 0.12, 0.04, 830 + k, 9, 90, 0.12, hp=True)
    hit(3.3, 0.05, 840, 8, 70, 0.14, hp=True)                               # rod tube cap
    return au


def sheet(path_, ts=None):
    ts = ts or [1.0, 3.0, 5.8, 8.9, 10.8, 13.0, 15.2, 16.5, 18.0, 20.6, 27.2, 31.4]
    th = [frame(T).resize((180, 320), Image.NEAREST) for T in ts]
    cols = 6
    rows = (len(th) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 184 + 4, rows * 324 + 4), (20, 18, 20))
    for k, im in enumerate(th):
        sh.paste(im, (4 + (k % cols) * 184, 4 + (k // cols) * 324))
    sh.save(path_)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        os.makedirs("/tmp/e2", exist_ok=True)
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).resize((W, H), Image.NEAREST).save(f"/tmp/e2/v2_{T:05.2f}.png")
        sys.exit()
    if "--sheet" in sys.argv:
        sheet(os.path.join(OUT, "EP02_V2_1_CONTACT_SHEET.png"))
        sys.exit()
    frames_dir = "/tmp/e2/v21frames"
    os.makedirs(frames_dir, exist_ok=True)
    base = os.path.join(OUT, "_v2.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                          base], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        fr = P2.finish(frame(k / FPS))
        p.stdin.write(fr.tobytes())
        fr.resize((W // 3, H // 3), Image.NEAREST).save(os.path.join(frames_dir, f"f{k:04d}.png"))   # for the 840-frame review
        if k % 90 == 0:
            print("frame", k, flush=True)
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    sr = F1.SR
    wav = os.path.join(OUT, "_a2.wav")
    F1.write_wav(wav, sound(int(sr * DUR), sr))
    F1.loud_mux(base, wav, os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2_1.mp4"), -16)
    os.remove(wav); os.remove(base)
    P2.finish(frame(2.9)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2_1_COVER.png"))
    sheet(os.path.join(OUT, "EP02_V2_1_CONTACT_SHEET.png"))
    print("done")
