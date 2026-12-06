"""FISHWAY - WHAT FISHING FEELS LIKE  EP02 V3: "...when you get skunked."   32 s, 1080x1920, 30 fps

V3 = the approved final look (tools/humber.py) on the approved shared Humber / Old Mill map (tools/ontario3.py).
Same story beats and pacing as V2.1; V1, V2 and V2.1 files are untouched.

 00  0.0- 4.0  Arrival        tight on the parked truck: Cal pulls his rod out, Brody opens the tackle box. Title.
 01  4.0- 7.6  Optimism       the paved river trail through mature woodland, side by side (~1 m apart)
 02  7.6-10.0  The cast       upstream, rear three-quarter: Cal knee-deep casts; Brody digs in the box on the bank
 03 10.0-11.6  The drift      water level: the float rides toward us... nothing
 04 11.6-14.6  Bead change    first person close-up: swap to chartreuse
 05 14.6-15.9  Hours pass     Old Mill Bridge from the natural east bank, midday time-lapse
    15.9-17.2                 afternoon: track past Brody wading
    17.2-18.6                 golden hour: Cal recasts upstream
 06 18.6-22.6  Defeat         face to camera: Cal reels up, nods, points to the log; Brody shrugs (net stays on his pack)
 07 22.6-28.6  Still good     sunset: Cal on a log, Brody on a rock ~1.7 m apart; glance, laugh; slow pull back
 08 28.6-32.0  Next cast      EP03 footage, then NEXT card + "Follow for the next cast."

Upstream shots reuse V2.1's animation through OldWorld, which hands their forward-looking cameras to the new world
(shifted 14 m north and onto the river's bend), keeping every angler inside FISH_ZONE (16-60 m north of the bridge,
>=35 m below the weir; Ontario's 23 m no-fishing rule below an obstruction). The weir position is an estimate.

python3 reels/feels_ep02/ep02_v3.py [--still t1,t2,...] [--worker i n] [--encode]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools"), os.path.join(ROOT, "reels", "skilltree"),
                os.path.join(ROOT, "reels", "feels_ep03"), os.path.join(ROOT, "reels", "feels_anim")]
import ep02_v2 as EV                    # V2.1 shots, rigs, props and sound (imported, never modified)
import humber as Hm
import ontario3 as O3
from walkrig import Proj
from crewlook import grade

W, H, FPS, DUR = EV.W, EV.H, 30, 37.0
OUT = os.path.join(ROOT, "library", "reels", "feels_ep02")
FR = "/tmp/e2/v3frames"
R = math.radians
DZ = 14.0                               # V2.1 upstream action moved 14 m north on the new map
pace, P2, C, E, S, front, rod2d = EV.pace, EV.P2, EV.C, EV.E, EV.S, EV.front, EV.rod2d
WORLD = Hm.World()


class OldWorld:
    """Lets V2.1 shot code (forward-looking cameras, actors keyed by depth z) render in the new world."""
    def render(self, cam, t, tod, actors=()):
        zn = cam.z + DZ
        dx = float(Hm.centre(zn + 8))
        c = O3.Cam(cam.x + dx, zn, cam.h, 0.0, f=cam.f, hor=cam.hor)
        return WORLD.render(c, t, tod, actors=[((c.x, z + DZ), fn) for z, fn in actors])


EV.WORLD = OldWorld()
import teaser_v2 as TZ
TZ.WORLD = OldWorld()


class Shim:
    """Forward-only camera interface for one actor, from the turning camera."""
    def __init__(self, cam, X, Z):
        self.c, self._x = cam, X
        d, _ = cam.dl(X, Z)
        self.f, self.h, self.z, self.hor = cam.f, cam.h, Z - d, cam.hor
    def sx(self, X, Z): return self.c.sx(X, Z)
    def sy(self, Y, Z, X=None): return self.c.sy(Y, Z, self._x)


def net_on_pack(img, spr, ox, oy):
    """Scene prop only: Brody's landing net strapped to his backpack (canonical sprite untouched)."""
    bb = spr.getbbox()
    hgt = bb[3] - bb[1]
    cx, top = ox + (bb[0] + bb[2]) / 2, oy + bb[1]
    C.landing_net(img, (cx - hgt * 0.10, top + hgt * 0.06), hgt * 0.10, hgt * 0.035, (cx + hgt * 0.07, top + hgt * 0.52), sag=0.55, t=0.0)


def walker(cam, rig, ph, X, Z, t, who, tod, net=False, rod=False):
    def fn(img):
        sh = Shim(cam, X, Z)
        spr, anchor, feet, hands, info = rig.frame(ph, Proj(f=cam.f, h=cam.h, z=Z - sh.z))
        sx, gy = sh.sx(X, Z), sh.sy(0, Z)
        ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
        EV.cast_shadow(img, spr, ox, gy, tod)
        img.alpha_composite(EV.light(spr, t, who, tod), (ox, oy))
        if rod:
            P2.draw_rod(img, ox, oy, hands[1], X, Z, sh, t)
        if net:
            net_on_pack(img, spr, ox, oy)
    return ((X, Z), fn)


# ================================================================== 00 arrival (tight; no lot layout in frame)
TX, TZ_ = 70.0, 53.0


def s00(t):
    tod = "morning"
    u = pace(t, 0, 4.0)
    cam = O3.Cam(70.2, 49.5 + 0.35 * u, 1.35, R(-2), f=360, hor=610)
    zc = TZ_ - 0.9

    def truck(im):
        EV.draw_truck(im, Shim(cam, TX, TZ_), TX, TZ_, 3.0 + t, moving=False, tod=tod)

    def cal(im):
        cp = "cal_idle" if t < 1.6 else ("cal_talk_a" if t < 2.6 else "cal_nod")
        hc = front(im, Shim(cam, 69.35, zc), cp, 69.35, zc, t, key=(255, 214, 190))
        if cp == "cal_idle" and hc:
            hx, hy, k = hc
            out = pace(t, 0.2, 1.2)                                     # rod slides up out of the truck bed
            rod2d(im, (hx, hy), (hx + 26 * k, hy - (40 + 64 * out) * k), line_to=(hx + 28 * k, hy - 40 * k) if out > 0.95 else None, k=k)
            if out > 0.95:
                E.float_sprite(im, hx + 28 * k, hy - 34 * k, 7)

    def bro(im):
        bp = "brody_gear_open" if t < 2.4 else "brody_pump"
        lift = 6 * np.sin(np.pi * pace(t, 2.4, 2.8)) if bp == "brody_pump" else 0
        lay = Image.new("RGBA", im.size)
        front(lay, Shim(cam, 71.0, zc - 0.1), bp, 71.0, zc - 0.1, t, lift=lift, key=(255, 214, 190))
        bb = lay.getbbox()
        im.alpha_composite(lay)
        if bb and bp == "brody_gear_open":                               # net strapped to the pack (crouched, pack left)
            w_, h_ = bb[2] - bb[0], bb[3] - bb[1]
            C.landing_net(im, (bb[0] + w_ * 0.10, bb[1] - h_ * 0.06), h_ * 0.13, h_ * 0.045, (bb[0] + w_ * 0.26, bb[1] + h_ * 0.42), sag=0.45, t=0.0)
        elif bb:                                                       # standing: hoop above the shoulder from behind
            w_, h_ = bb[2] - bb[0], bb[3] - bb[1]
            C.landing_net(im, (bb[0] + w_ * 0.82, bb[1] + h_ * 0.02), h_ * 0.10, h_ * 0.035, (bb[0] + w_ * 0.70, bb[1] + h_ * 0.30), sag=0.3, t=0.0)

    acts = [((TX, TZ_), truck), ((69.35, zc), cal), ((71.0, zc - 0.1), bro)]
    return WORLD.render(cam, 3.0 + t, tod, actors=acts)


# ================================================================== 01 trail through woodland
TC = (O3.TRAILS[0][0] + O3.TRAILS[0][1]) / 2


def s01(t):
    tod = "morning"
    zc = 74.0 + P2.SPEED * t
    cam = O3.Cam(TC - 0.05 + 0.05 * np.sin(t * 0.8), zc - 5.6, 1.75 + 0.03 * np.sin(t * 0.7), 0.0, f=340, hor=500)
    acts = [walker(cam, P2.RIG_CAL, (t / P2.RIG_CAL.stride_t) % 1, TC - 0.88, zc + 0.5, t, "cal", tod, rod=True),
            walker(cam, P2.RIG_BRO, (t / P2.RIG_BRO.stride_t + 0.47) % 1, TC + 0.74, zc, t, "brody", tod, net=True)]
    return WORLD.render(cam, t, tod, actors=acts)


# ================================================================== 05a bridge, midday time-lapse
def s05a(t):
    u = pace(t, 0, 1.3)
    cam = O3.Cam(16.5 - 0.3 * u, 30.0, 1.25, math.pi + R(22), f=330, hor=470)
    img = WORLD.render(cam, t * 4 + 40, "midday")
    return img


# ================================================================== 06 defeat (no net in hand: it rides on Brody's pack)
BZ, CZ, BX, CX = EV.BZ, EV.CZ, EV.BX, EV.CX


def s06(t):
    cam = EV.Camera(x=14.85, z=33.6 + 0.2 * pace(t, 0, 4), h=1.15, f=400, hor=520)
    key = (255, 200, 150)

    def brody(im):
        bp = "brody_idle" if t < 1.7 else ("brody_think" if t < 3.0 else "brody_agree")
        slump = 2 if 1.4 < t < 3.0 else 0
        lay = Image.new("RGBA", im.size)
        front(lay, cam, bp, BX, BZ, t, lift=-slump, key=key)
        bb = lay.getbbox()
        if bb:                                                        # net hoop peeking over his shoulder from the pack
            w_, h_ = bb[2] - bb[0], bb[3] - bb[1]
            C.landing_net(im, (bb[0] + w_ * 0.84, bb[1] + h_ * 0.03), h_ * 0.10, h_ * 0.035, (bb[0] + w_ * 0.72, bb[1] + h_ * 0.32), sag=0.3, t=0.0)
        im.alpha_composite(lay)

    def cal(im):
        cp = "cal_idle" if t < 1.9 else ("cal_nod" if t < 2.4 else "cal_point")
        hc_ = front(im, cam, cp, CX, CZ, t, key=key)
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

    img = EV.WORLD.render(cam, t + 70, "golden", actors=[(BZ, brody), (CZ, cal)])
    C.Motes(W, H, 40, 7).draw(img, t, col=(255, 230, 170), alpha=140, flow=(6, -2), box=(0, 300, W, 700))
    return img


# ================================================================== 07 sunset, sitting separately
SX, SCZ, SBZ = 17.3, 45.9, 44.2


def _seats_at(im, cam, t):
    """Cal's log and Brody's rock with both seated, for any camera (sunset shot and drone-out)."""
    tod = "sunset"
    laugh = 1 if (2.4 < t < 3.3 and int(t * 10) % 2 == 0) else 0
    turn_c = 2 if 1.6 < t < 3.6 else -1
    turn_b = -2 if 2.0 < t < 3.4 else 0
    for who, Z_, spr, ph, hr, kind, turn in (("cal", SCZ, E.CAL_SEAT, 0.0, int(56 * S), "log", turn_c),
                                             ("brody", SBZ, E.BRO_SEAT, 0.4, int(68 * S), "rock", turn_b)):
        sx, gy, dd = cam.proj(SX, 0, Z_)
        sx, gy, dd = float(sx), float(gy), float(dd)
        if dd < 0.5:
            continue
        s_ = cam.f / dd
        d = EV.BlendDraw(im)
        if kind == "log":
            lx0, lx1, lh = sx - 0.7 * s_, sx + 0.6 * s_, 0.34 * s_
            d.ellipse([lx0 - 4, gy - 3, lx1 + 10, gy + 6], fill=(30, 16, 14, 150))
            d.rounded_rectangle([lx0, gy - lh, lx1, gy], max(1, int(lh / 2)), fill=(98, 70, 56, 255), outline=(36, 22, 20, 255))
            d.line([(lx0 + 3, gy - lh + 1), (lx1 - 3, gy - lh + 1)], fill=(255, 176, 120, 255))
            for i in range(max(1, int(lx1 - lx0) // 7)):
                x = lx0 + 5 + i * 7
                d.line([(x, gy - lh + 4), (x + 4, gy - lh + 5)], fill=(66, 44, 36, 255))
            top = gy - lh + 2
        else:
            rx0, rx1, rh = sx - 0.42 * s_, sx + 0.42 * s_, 0.44 * s_
            d.ellipse([rx0 - 4, gy - 3, rx1 + 12, gy + 6], fill=(30, 16, 14, 150))
            b = [(rx0, gy), (rx0 - 2, gy - rh * 0.5), (rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh),
                 (rx0 + (rx1 - rx0) * 0.88, gy - rh * 0.9), (rx1 + 2, gy - rh * 0.45), (rx1, gy)]
            d.polygon(b, fill=(112, 104, 98, 255), outline=(40, 34, 34, 255))
            d.polygon([(rx0 + 3, gy - rh * 0.55), (rx0 + (rx1 - rx0) * 0.14, gy - rh * 0.88), (rx0 + (rx1 - rx0) * 0.5, gy - rh * 0.96),
                       (rx0 + (rx1 - rx0) * 0.45, gy - rh * 0.7)], fill=(146, 126, 110, 255))
            d.line([(rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh)], fill=(255, 170, 120, 255), width=2)
            top = gy - rh + 4
        k = max(0.08, 2.4 / dd)
        fr = EV.seated_sprite(spr, t, ph, hr, k, turn=turn, laugh=laugh)
        fr = EV.light(fr, t, who, tod)
        ox, oy = int(sx - fr.width / 2), int(top - fr.height)
        im.alpha_composite(fr, (ox, oy))
        if who == "brody" and fr.width > 6:
            net_on_pack(im, fr, ox, oy)
        elif who == "cal" and dd < 25:
            tx, ty, _ = cam.proj(SX - 2.6, 0.3, Z_ + 1.0)
            EV.BlendDraw(im).line([(sx - 0.6 * s_, gy - 0.36 * s_), (float(tx), float(ty))], fill=(26, 22, 24, 255), width=2)


def s07(t):
    tod = "sunset"
    u = pace(t, 0.3, 5.8)
    cam = O3.Cam(SX + 2.7 + 1.6 * u, 45.05, 1.35 + 0.9 * u, R(-90), f=340, hor=540 - int(24 * u))
    laugh = 1 if (2.4 < t < 3.3 and int(t * 10) % 2 == 0) else 0
    turn_c = 2 if 1.6 < t < 3.6 else -1
    turn_b = -2 if 2.0 < t < 3.4 else 0

    def seats(im):
        _seats_at(im, cam, t)

    def _unused(im):
        for who, Z_, spr, ph, hr, kind, turn in (("cal", SCZ, E.CAL_SEAT, 0.0, int(56 * S), "log", turn_c),
                                                 ("brody", SBZ, E.BRO_SEAT, 0.4, int(68 * S), "rock", turn_b)):
            sx, gy, dd = cam.proj(SX, 0, Z_)
            sx, gy, dd = float(sx), float(gy), float(dd)
            s_ = cam.f / dd
            d = EV.BlendDraw(im)
            if kind == "log":
                lx0, lx1, lh = sx - 0.7 * s_, sx + 0.6 * s_, 0.34 * s_
                d.ellipse([lx0 - 4, gy - 3, lx1 + 10, gy + 6], fill=(30, 16, 14, 150))
                d.rounded_rectangle([lx0, gy - lh, lx1, gy], max(2, int(lh / 2)), fill=(98, 70, 56, 255), outline=(36, 22, 20, 255))
                d.line([(lx0 + 3, gy - lh + 1), (lx1 - 3, gy - lh + 1)], fill=(255, 176, 120, 255))
                for i in range(max(1, int(lx1 - lx0) // 7)):
                    x = lx0 + 5 + i * 7
                    d.line([(x, gy - lh + 4), (x + 4, gy - lh + 5)], fill=(66, 44, 36, 255))
                top = gy - lh + 2
            else:
                rx0, rx1, rh = sx - 0.42 * s_, sx + 0.42 * s_, 0.44 * s_
                d.ellipse([rx0 - 4, gy - 3, rx1 + 12, gy + 6], fill=(30, 16, 14, 150))
                b = [(rx0, gy), (rx0 - 2, gy - rh * 0.5), (rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh),
                     (rx0 + (rx1 - rx0) * 0.88, gy - rh * 0.9), (rx1 + 2, gy - rh * 0.45), (rx1, gy)]
                d.polygon(b, fill=(112, 104, 98, 255), outline=(40, 34, 34, 255))
                d.polygon([(rx0 + 3, gy - rh * 0.55), (rx0 + (rx1 - rx0) * 0.14, gy - rh * 0.88), (rx0 + (rx1 - rx0) * 0.5, gy - rh * 0.96),
                           (rx0 + (rx1 - rx0) * 0.45, gy - rh * 0.7)], fill=(146, 126, 110, 255))
                d.line([(rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh)], fill=(255, 170, 120, 255), width=2)
                top = gy - rh + 4
            fr = EV.seated_sprite(spr, t, ph, hr, 2.4 / dd, turn=turn, laugh=laugh)
            fr = EV.light(fr, t, who, tod)
            ox, oy = int(sx - fr.width / 2), int(top - fr.height)
            im.alpha_composite(fr, (ox, oy))
            if who == "brody":
                net_on_pack(im, fr, ox, oy)
            else:                                                      # Cal's rod resting along the log
                tx, ty, _ = cam.proj(SX - 2.6, 0.3, Z_ + 1.0)
                EV.BlendDraw(im).line([(sx - 0.6 * s_, gy - 0.36 * s_), (float(tx), float(ty))], fill=(26, 22, 24, 255), width=2)

    img = WORLD.render(cam, t + 90, tod, actors=[((SX, (SCZ + SBZ) / 2), seats)])
    C.Motes(W, H, 30, 11).draw(img, t, col=(255, 210, 160), alpha=110, flow=(5, -2), box=(0, 200, W, 700))
    return img


# ================================================================== timeline
SHOTS = [(0.0, 4.0), (4.0, 7.6), (7.6, 10.0), (10.0, 11.6), (11.6, 14.6), (14.6, 15.9), (15.9, 17.2), (17.2, 18.6),
         (18.6, 22.6), (22.6, 28.6), (28.6, 37.0)]
DRAW = [s00, s01, EV.s02, EV.s03, EV.s04, s05a, EV.s05b, EV.s05c, s06, s07, EV.s08]
TODS = ["morning"] * 9 + ["sunset", "morning"]
TEXT = {9: EV.tx07, 10: EV.tx08}


def shot_of(T):
    return max(i for i, (a, b) in enumerate(SHOTS) if T >= a)


def frame(T):
    i = shot_of(T)
    t = T - SHOTS[i][0]
    img = DRAW[i](t)
    if TODS[i] == "sunset":
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        img = Hm.V.to_img(a * np.array([1.0, 0.9, 0.82]) + np.array([18, 4, 0])).convert("RGBA")
    light = (255, 196, 140) if TODS[i] == "sunset" else (255, 222, 170)
    img = grade(img, sat=0.9, shadow=(30, 24, 22), light=light, amt=0.14, levels=40).convert("RGB")
    if i in TEXT:
        img = TEXT[i](img, t)
    if T < 3.95:
        img = EV.tx_open(img, T)
    return img.convert("RGB")


# ================================================================== sound: V2.1's soundtrack, opening without the drive
def sound(n, sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    au = np.zeros(n, np.float32)
    core = EV.sound_core(int(28.0 * sr), sr)
    i0 = int(4.0 * sr)
    au[i0:i0 + len(core)] += core[: n - i0]
    nz, lp = F1._noise, F1.fast_lp
    m = int(4.0 * sr)
    au[:m] += (F1.river(m, 802, 0.25) * 0.04 + F1.wind(m, 803, 0.2) * 0.05)[:m]
    for at, sd in [(0.5, 811), (2.9, 812)]:
        F1.place(au, F1.songbird(sd, 0.04), at)

    def hit(at, dur, seed, k, decay, vol, hp=False):
        mm = int(dur * sr)
        x = nz(mm, seed)
        x = (x - lp(x, k)) if hp else lp(x, k)
        F1.place(au, (x * np.exp(-np.arange(mm) / sr * decay) * vol).astype(np.float32), at)
    hit(0.25, 0.18, 823, 6, 18, 0.26, hp=True)                         # tailgate already down: rod scrapes out
    for k in range(4):                                                 # tackle box latches and rattle
        hit(0.7 + k * 0.13, 0.04, 830 + k, 9, 90, 0.12, hp=True)
    hit(1.25, 0.05, 840, 8, 70, 0.14, hp=True)                         # rod tube cap
    hit(2.45, 0.06, 841, 8, 60, 0.10, hp=True)                         # box lid snaps
    return au


def contact_sheet(path_):
    ts = [0.6, 3.0, 5.0, 7.0, 8.6, 10.8, 13.0, 15.2, 16.4, 18.0, 20.0, 24.0, 26.5, 29.4, 32.0, 35.5]
    th = [Image.open(os.path.join(FR, f"f{int(round(T * FPS)):04d}.png")).resize((180, 320), Image.NEAREST) for T in ts]
    sh = Image.new("RGB", (180 * 8 + 9 * 6, 320 * 2 + 3 * 6), (14, 14, 18))
    for k, im in enumerate(th):
        sh.paste(im, (6 + (k % 8) * 186, 6 + (k // 8) * 326))
    sh.save(path_)


# ================================================================== V3 hands fix: bead close-up redrawn with fphands
import fphands as FH


def s04(t):
    """V2.1 bead change (same timing and props) with redrawn first-person hands: visible sleeves and wrists,
    back-of-hand knuckles and nails, a real index-and-thumb pinch."""
    img = EV.close_gravel()
    jx, jy = np.sin(t * 1.1) * 2, np.sin(t * 0.8) * 2
    tip, grip, held = EV.right_tip(t)
    lid = EV.TRIED + ([EV.OLD] if t >= 1.12 else [])
    EV.draw_tray(img, lid, taken=t >= 2.0)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(-20, 330), (110, -10)], fill=(30, 26, 28), width=6)                # rod lying on the gravel
    d.line([(-18, 326), (108, -12)], fill=(90, 84, 86), width=1)
    lay = Image.new("RGBA", img.size)
    ImageDraw.Draw(lay).line([EV.LINE_TOP, (96, 330), EV.PINCH], fill=(250, 248, 240, 220), width=1)
    img.alpha_composite(lay)
    if t < 0.35:
        EV.bead(d, *EV.on_line(0.45), EV.OLD)
    # left hand pinches the leader, sleeve coming in from the bottom-left
    FH.hand(img, (-130, 1090), EV.PINCH, "pinch", side=-1)
    lay = Image.new("RGBA", img.size)                                          # tag end hangs below the pinch
    ImageDraw.Draw(lay).line([EV.PINCH, EV.TAG], fill=(250, 248, 240, 235), width=1)
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img, "RGBA")
    if held and held[0] == "new_on":
        EV.bead(d, *held[1], EV.BEADS[EV.CHART])
        if t > 2.6:
            px, py = held[1]
            d.line([(px - 3, py + 10), (px + 9, py + 26)], fill=(236, 214, 170), width=2)
        if t > 2.72:
            g = (t - 2.72) / 0.28
            gx, gy = held[1][0] - 3, held[1][1] - 4
            r = 4 + 10 * np.sin(np.pi * min(1, g))
            d.line([(gx - r, gy), (gx + r, gy)], fill=(255, 255, 230, 230))
            d.line([(gx, gy - r), (gx, gy + r)], fill=(255, 255, 230, 230))
    # right hand: fingertips on the target (the pinch point carries the bead)
    tgt = (float(tip[0]), float(tip[1]))
    FH.hand(img, (700, 1080), tgt, "pinch" if grip == "pinch" else "open", side=1)
    if held and held[0] in ("old", "new"):
        EV.bead(ImageDraw.Draw(img, "RGBA"), held[1][0], held[1][1], EV.OLD if held[0] == "old" else EV.BEADS[EV.CHART])
    out = Image.new("RGBA", img.size)
    out.alpha_composite(img, (int(jx), int(jy)))
    return out


DRAW[4] = s04


# ================================================================== longer end card: NEXT + CTA, then logo, slogan, handle
from PIL import ImageFont
T8_CUT = EV.T8_CUT                                                    # 2.5 s of EP03 footage, then the card holds ~5.9 s
LOGO = Image.open(os.path.join(ROOT, "library", "brand", "FISHWAY_logo_official.jpg")).convert("RGBA").resize((220, 220), Image.LANCZOS)
SLOGAN, HANDLE = "LESS SEARCHING. MORE FISHING.", "@fishwaygear"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_BG = {}


def s08(t):
    if t < T8_CUT:
        return TZ.frame(t)
    if "bg" not in _BG:                                               # the last teaser frame, dimmed, held under the card
        im = TZ.frame(T8_CUT - 1 / 30)
        _BG["bg"] = np.asarray(im.convert("RGB")).astype(np.float32)
    a = _BG["bg"] * (0.42 - 0.1 * pace(t, T8_CUT + 2.5, T8_CUT + 4.0))
    return Hm.V.to_img(a).convert("RGBA")


def _text(img, s_, y, size, col, k):
    if k <= 0:
        return img
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"
    f = ImageFont.truetype(FONT, size)
    x = int((W - d.textlength(s_, font=f)) / 2)
    for dx, dy in ((2, 3), (1, 2), (-1, 1), (1, 0)):
        d.text((x + dx, y + dy), s_, font=f, fill=(20, 14, 10, int(255 * k)))
    d.text((x, y), s_, font=f, fill=col + (int(255 * k),))
    img = img.convert("RGBA")
    img.alpha_composite(lay)
    return img


def tx08(img, t):
    img = EV.TT.next_card(img, pace(t, T8_CUT, T8_CUT + 0.2), pace(t, T8_CUT + 0.35, T8_CUT + 0.55), y=380).convert("RGBA")
    k = pace(t, T8_CUT + 1.3, T8_CUT + 2.2)                           # official logo (unchanged artwork, scaled only)
    if k > 0:
        y0 = int(118 - (1 - k) * 10)
        sh = Image.new("RGBA", img.size)
        ImageDraw.Draw(sh).rectangle([W / 2 - 110 + 6, y0 + 8, W / 2 + 110 + 6, y0 + 220 + 8], fill=(10, 6, 8, int(110 * k)))
        img.alpha_composite(sh)
        lg = np.array(LOGO)
        lg[..., 3] = (lg[..., 3] * k).astype(np.uint8)
        img.alpha_composite(Image.fromarray(lg), (int(W / 2 - 110), y0))
    img = _text(img, SLOGAN, 532, 21, (255, 244, 226), pace(t, T8_CUT + 2.1, T8_CUT + 2.7))
    img = _text(img, HANDLE, 568, 19, (255, 200, 120), pace(t, T8_CUT + 2.6, T8_CUT + 3.2))
    fade = pace(t, 8.4 - 0.6, 8.4)                                    # soft dip at the very end
    if fade > 0:
        img = Image.blend(img.convert("RGBA"), Image.new("RGBA", img.size, (8, 6, 10, 255)), fade * 0.6)
    return img.convert("RGB")


DRAW[10] = s08
TEXT[10] = tx08
_sound_32 = sound


def sound(n, sr):
    """V3 soundtrack (first 32 s) + room tone held under the card + a rolled D-major chord when the logo lands."""
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    base = _sound_32(int(32.0 * sr), sr)
    au = np.zeros(n, np.float32)
    au[:len(base)] += base
    tail = n - int(31.0 * sr)
    au[int(31.0 * sr):] += (F1.river(tail, 902, 0.25) * 0.035 + F1.wind(tail, 903, 0.2) * 0.03)[:tail] * np.linspace(1, 0.2, tail)
    at = 28.6 + T8_CUT + 1.3
    for k, m in enumerate([50, 57, 62, 66, 69, 74]):
        F1.place(au, F1.piano(F1.hz(m), 4.2, 0.05 if m > 55 else 0.07), at + k * 0.09)
    F1.place(au, F1.pad([F1.hz(m) for m in (62, 66, 69)], 4.6, 0.016), at)
    return au


if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True)
    if "--still" in sys.argv:
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).save(f"/tmp/e2/v3_{T:05.2f}.png")
        sys.exit()
    if "--worker" in sys.argv:                                         # render every n-th frame starting at i (2 cores)
        i, n = int(sys.argv[sys.argv.index("--worker") + 1]), int(sys.argv[sys.argv.index("--worker") + 2])
        order = list(range(i, int(DUR * FPS), n))
        for k in order:
            fn = os.path.join(FR, f"f{k:04d}.png")
            if os.path.exists(fn):
                continue
            P2.finish(frame(k / FPS)).save(fn + ".tmp.png")
            os.replace(fn + ".tmp.png", fn)
            if k % 60 < n:
                print("worker", i, "frame", k, flush=True)
        sys.exit()
    if "--encode" in sys.argv:
        base = "/tmp/e2/_v3.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f%04d.png"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", base], check=True)
        sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
        import feels as F1
        sr = F1.SR
        wav = "/tmp/e2/_a3.wav"
        F1.write_wav(wav, sound(int(sr * DUR), sr))
        F1.loud_mux(base, wav, os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3.mp4"), -16)
        Image.open(os.path.join(FR, f"f{int(1.0 * FPS):04d}.png")).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3_COVER.png"))
        contact_sheet(os.path.join(OUT, "EP02_V3_CONTACT_SHEET.png"))
        print("done")
