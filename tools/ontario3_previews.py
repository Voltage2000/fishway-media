import sys, os, math, time
import numpy as np
from PIL import Image
sys.path[:0] = ['tools', 'reels/feels_ep02', 'reels/skilltree', 'reels/feels_ep03']
import ontario3 as O
import ep02_v2 as EV
from walkrig import Proj
OUT = 'library/environments/ontario/v3/r2/'
os.makedirs(OUT, exist_ok=True)


class Shim:
    """Old forward-only camera interface for one actor, built from the yaw camera."""
    def __init__(self, cam, X, Z):
        self.c = cam
        d, _ = cam.dl(X, Z)
        self.f, self.h, self.z, self.hor = cam.f, cam.h, Z - d, cam.hor
    def sx(self, X, Z): return self.c.sx(X, Z)
    def sy(self, Y, Z, X=None): return self.c.sy(Y, Z, self._x)


def walker(cam, rig, ph, X, Z, t, who, tod, net=False):
    def fn(img):
        sh = Shim(cam, X, Z); sh._x = X
        pr = Proj(f=cam.f, h=cam.h, z=Z - sh.z)
        spr, anchor, feet, hands, info = rig.frame(ph, pr)
        sx, gy = sh.sx(X, Z), sh.sy(0, Z)
        ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
        EV.cast_shadow(img, spr, ox, gy, tod)
        lit = EV.light(spr, t, who, tod)
        img.alpha_composite(lit, (ox, oy))
        if net:   # scene prop only: net strapped on the backpack, hoop up behind the left shoulder
            bb = spr.getbbox(); hgt = bb[3] - bb[1]; cx = ox + (bb[0] + bb[2]) / 2
            top = oy + bb[1]
            EV.C.landing_net(img, (cx - hgt * 0.10, top + hgt * 0.06), hgt * 0.10, hgt * 0.035,
                             (cx + hgt * 0.07, top + hgt * 0.52), sag=0.55, t=0.0)
    return ((X, Z), fn)


def truck(cam, X, Z, t, tod):
    def fn(img):
        sh = Shim(cam, X, Z); sh._x = X
        EV.draw_truck(img, sh, X, Z, t, side=0.0, moving=False, tod=tod)
    return ((X, Z), fn)


def omd(Z): return O.road_y(Z=Z, which='omd')
R = math.radians
CAMS = {
 '1_old_mill_dr_down_the_hill': (lambda: O.Cam(153.5, -70, 1.3 + omd(-70), 0.0, f=330, hor=500), 'morning', []),
 '2_catherine_st_west_to_bridge': (lambda: O.Cam(122, 6.5, 1.3 + O.road_y(122), R(-80), f=360, hor=520), 'morning', []),
 '3_tight_arrival_tailgate': (lambda: O.Cam(62.0, 34.4, 1.3, R(-3), f=500, hor=640), 'morning', ['truck']),
 '4_trail_walk_three_quarter': (lambda: O.Cam(23.6, 24.0, 1.7, R(-6), f=360, hor=470), 'morning', ['walk']),
 '5_downstream_bridge_stairs': (lambda: O.Cam(15, 50, 1.6, math.pi + 0.14, f=320, hor=480), 'midday', []),
 '6_upstream_weir_plaques': (lambda: O.Cam(15.5, 52, 1.6, -0.05, f=340, hor=480), 'afternoon', []),
 '7_water_level_float': (lambda: O.Cam(9, 45, 0.25, -0.5, f=380, hor=520), 'golden', []),
 '8_sunset_west_bank': (lambda: O.Cam(17, 48, 1.2, R(-95), f=300, hor=500), 'sunset', []),
 '9_ep03_teaser_first_person': (lambda: O.Cam(12.6, 30, 1.55, R(-48), f=300, hor=455), 'morning', []),
}
only = sys.argv[1:]
for k, (mk, tod, acts) in CAMS.items():
    if only and not any(o in k for o in only): continue
    t0 = time.time(); cam = mk(); A = []
    if 'truck' in acts:
        A.append(truck(cam, 61.5, 40.2, 0.0, tod))
        A.append(walker(cam, EV.IDLE_BRO, 0.25, 60.6, 38.3, 1.0, 'brody', tod, net=True))
        A.append(walker(cam, EV.IDLE_CAL, 0.25, 63.0, 39.0, 1.0, 'cal', tod))
    if 'walk' in acts:
        A.append(walker(cam, EV.P2.RIG_CAL, 0.15, 21.0, 33.2, 1.0, 'cal', tod))
        A.append(walker(cam, EV.P2.RIG_BRO, 0.55, 20.0, 30.0, 1.0, 'brody', tod, net=True))
    im = O.World().render(cam, 1.0, tod, actors=A)
    EV.P2.finish(im.convert('RGB')).save(OUT + f'V3R2_{k}.png') if hasattr(EV.P2, 'finish') else None
    print(k, round(time.time() - t0, 1), flush=True)
