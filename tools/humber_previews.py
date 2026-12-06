"""Four final-look environment previews for EP02 V3 (approval checkpoint). Run from the repo root."""
import os, sys, math, time
import numpy as np
from PIL import Image, ImageDraw
sys.path[:0] = ['tools', 'reels/feels_ep02', 'reels/skilltree', 'reels/feels_ep03', 'reels/feels_anim']
import humber as Hm
import ontario3 as O3
import ep02_v2 as EV
from walkrig import Proj
OUT = 'library/environments/ontario/v3/final_look/'
os.makedirs(OUT, exist_ok=True)
R = math.radians


class Shim:
    """Forward-only camera interface for one actor, from the turning camera."""
    def __init__(self, cam, X, Z):
        self.c, self._x = cam, X
        d, _ = cam.dl(X, Z)
        self.f, self.h, self.z, self.hor = cam.f, cam.h, Z - d, cam.hor
    def sx(self, X, Z): return self.c.sx(X, Z)
    def sy(self, Y, Z, X=None): return self.c.sy(Y, Z, self._x)


def net_on_pack(img, spr, ox, oy, rear=True):
    """Scene prop only: Brody's landing net strapped to his backpack (canonical sprite untouched)."""
    bb = spr.getbbox(); hgt = bb[3] - bb[1]; cx = ox + (bb[0] + bb[2]) / 2; top = oy + bb[1]
    EV.C.landing_net(img, (cx - hgt * 0.10, top + hgt * 0.06), hgt * 0.10, hgt * 0.035,
                     (cx + hgt * 0.07, top + hgt * 0.52), sag=0.55, t=0.0)


def walker(cam, rig, ph, X, Z, t, who, tod, net=False):
    def fn(img):
        sh = Shim(cam, X, Z)
        pr = Proj(f=cam.f, h=cam.h, z=Z - sh.z)
        spr, anchor, feet, hands, info = rig.frame(ph, pr)
        sx, gy = sh.sx(X, Z), sh.sy(0, Z)
        ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
        EV.cast_shadow(img, spr, ox, gy, tod)
        img.alpha_composite(EV.light(spr, t, who, tod), (ox, oy))
        if net:
            net_on_pack(img, spr, ox, oy)
    return ((X, Z), fn)


# ---------------------------------------------------------------- 1 tight vehicle arrival
def shot_arrival():
    tod = 'morning'
    TX, TZ_ = 70.0, 53.0                                    # truck nosed into the north edge of the lot, facing north
    cam = O3.Cam(70.2, 49.5, 1.35, R(-2), f=360, hor=610)
    zc = TZ_ - 0.9
    def truck(im):
        EV.draw_truck(im, Shim(cam, TX, TZ_), TX, TZ_, 3.0, moving=False, tod=tod)
    def cal(im):                                            # Cal: rod out of the truck bed
        sh = Shim(cam, 69.35, zc)
        hc = EV.front(im, sh, 'cal_idle', 69.35, zc, 1.0, key=(255, 214, 190))
        if hc:
            hx, hy, k = hc
            EV.rod2d(im, (hx, hy), (hx + 26 * k, hy - 104 * k), line_to=(hx + 28 * k, hy - 40 * k), k=k)
            EV.E.float_sprite(im, hx + 28 * k, hy - 34 * k, 7)
    def bro(im):                                            # Brody: tackle box open on the tailgate side
        sh = Shim(cam, 71.0, zc - 0.1)
        lay = Image.new('RGBA', im.size)
        EV.front(lay, sh, 'brody_gear_open', 71.0, zc - 0.1, 1.0, key=(255, 214, 190))
        bb = lay.getbbox()
        im.alpha_composite(lay)
        if bb:                                              # net strapped to the backpack (he is crouched, pack on the left)
            w_, h_ = bb[2] - bb[0], bb[3] - bb[1]
            EV.C.landing_net(im, (bb[0] + w_ * 0.10, bb[1] - h_ * 0.06), h_ * 0.13, h_ * 0.045,
                             (bb[0] + w_ * 0.26, bb[1] + h_ * 0.42), sag=0.45, t=0.0)
    acts = [((TX, TZ_), truck), ((69.35, zc), cal), ((71.0, zc - 0.1), bro)]
    return Hm.World().render(cam, 3.0, tod, actors=acts), tod


# ---------------------------------------------------------------- 2 trail walk through woodland
def shot_trail():
    tod = 'morning'
    tc = (O3.TRAILS[0][0] + O3.TRAILS[0][1]) / 2
    zc = 78.0
    cam = O3.Cam(tc - 0.05, zc - 5.6, 1.75, 0.0, f=340, hor=500)
    acts = [walker(cam, EV.P2.RIG_CAL, 0.15, tc - 0.88, zc + 0.5, 1.0, 'cal', tod),
            walker(cam, EV.P2.RIG_BRO, 0.62, tc + 0.74, zc, 1.0, 'brody', tod, net=True)]
    return Hm.World().render(cam, 1.0, tod, actors=acts), tod


# ---------------------------------------------------------------- 3 Old Mill Bridge from the natural east bank
def shot_bridge():
    tod = 'morning'
    cam = O3.Cam(16.5, 30.0, 1.25, math.pi + R(22), f=330, hor=470)
    return Hm.World().render(cam, 2.0, tod), tod


# ---------------------------------------------------------------- 4 sunset, sitting separately
def shot_sunset():
    tod = 'sunset'
    SX = 17.3                                                # seats on the east bank clearing, looking west
    CZ, BZ = 45.9, 44.2                                      # ~1.7 m apart
    cam = O3.Cam(SX + 2.7, 45.05, 1.35, R(-90), f=340, hor=540)
    S = EV.S
    def seats(im):
        out = []
        for who, Z_, spr, ph, hr, kind in (('cal', CZ, EV.E.CAL_SEAT, 0.0, int(56 * S), 'log'), ('brody', BZ, EV.E.BRO_SEAT, 0.4, int(68 * S), 'rock')):
            sx, gy, dd = cam.proj(SX, 0, Z_)
            s_ = cam.f / dd
            d = EV.BlendDraw(im)
            if kind == 'log':
                lx0, lx1 = sx - 0.7 * s_, sx + 0.6 * s_
                lh = 0.34 * s_
                d.ellipse([lx0 - 4, gy - 3, lx1 + 10, gy + 6], fill=(30, 16, 14, 150))
                d.rounded_rectangle([lx0, gy - lh, lx1, gy], max(2, int(lh / 2)), fill=(98, 70, 56, 255), outline=(36, 22, 20, 255))
                d.line([(lx0 + 3, gy - lh + 1), (lx1 - 3, gy - lh + 1)], fill=(255, 176, 120, 255))
                for i in range(max(1, int(lx1 - lx0) // 7)):
                    x = lx0 + 5 + i * 7
                    d.line([(x, gy - lh + 4), (x + 4, gy - lh + 5)], fill=(66, 44, 36, 255))
                top = gy - lh + 2
            else:
                rx0, rx1 = sx - 0.42 * s_, sx + 0.42 * s_
                rh = 0.44 * s_
                d.ellipse([rx0 - 4, gy - 3, rx1 + 12, gy + 6], fill=(30, 16, 14, 150))
                b = [(rx0, gy), (rx0 - 2, gy - rh * 0.5), (rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh),
                     (rx0 + (rx1 - rx0) * 0.88, gy - rh * 0.9), (rx1 + 2, gy - rh * 0.45), (rx1, gy)]
                d.polygon(b, fill=(112, 104, 98, 255), outline=(40, 34, 34, 255))
                d.line([(rx0 + (rx1 - rx0) * 0.12, gy - rh * 0.92), (rx0 + (rx1 - rx0) * 0.5, gy - rh)], fill=(255, 170, 120, 255), width=2)
                top = gy - rh + 4
            fr = EV.seated_sprite(spr, 2.0, ph, hr, 2.4 / dd, turn=-1 if who == 'cal' else 0, laugh=0)
            fr = EV.light(fr, 2.0, who, tod)
            ox, oy = int(sx - fr.width / 2), int(top - fr.height)
            im.alpha_composite(fr, (ox, oy))
            if who == 'brody':
                net_on_pack(im, fr, ox, oy)
            if who == 'cal':                                 # Cal's rod resting along the log, tip toward the water
                d = EV.BlendDraw(im)
                tx, ty, _ = cam.proj(SX - 2.6, 0.3, Z_ + 1.0)
                d.line([(sx - 0.6 * s_, gy - 0.36 * s_), (tx, ty)], fill=(26, 22, 24, 255), width=2)
    acts = [((SX, (CZ + BZ) / 2), seats)]
    img = Hm.World().render(cam, 90.0, tod, actors=acts)
    m = EV.C.Motes(Hm.W, Hm.H, 30, 11)
    m.draw(img, 2.0, col=(255, 210, 160), alpha=110, flow=(5, -2), box=(0, 200, Hm.W, 700))
    return img, tod


SHOTS = {'1_tight_vehicle_arrival': shot_arrival, '2_trail_walk_woodland': shot_trail,
         '3_old_mill_bridge_riverbank': shot_bridge, '4_sunset_sitting_separately': shot_sunset}

if __name__ == '__main__':
    only = sys.argv[1:]
    for k, fn in SHOTS.items():
        if only and not any(o in k for o in only):
            continue
        t0 = time.time()
        img, tod = fn()
        Hm.finish(img, tod).save(OUT + f'V3_FINAL_{k}.png')
        print(k, round(time.time() - t0, 1), flush=True)
