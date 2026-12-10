"""FISHWAY | When Life Sounds Like GTA 6 - V2: Composition A with a real, continuous Shield shoreline.

What changed from the V1 composition (scene.py, kept as is):
  * The anglers stand on the shore itself. The land is a true ground surface (land.py) that the camera stands on
    and then rises away from, so the shoreline is one connected place: it runs from under our feet to the point
    where Cal and Brody fish, and out along both shores to the cliffs.
  * Trees, boulders, shrubs and sedge stand on that ground; everything casts a long evening shadow toward us.
  * Fuller white pine, more varied cliff rock, more mist between the islands, foam and shallows at the waterline.

  python3 reels/gta_lake/scene_v2.py --still 0 7 14      -> /tmp/e2/gta2_still.png (+ full-size frames)
"""
import math
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)

import cv2
import numpy as np
from PIL import Image, ImageDraw

import art
import land
import scene as S
from world import W, H, HOR, F, Layer, Cam, blit, draw_layer, place, smooth, lerp, fbm2, rng0, to_img, quant, dither

DUR = 14.0
Z0, Z1 = 300.0, 900.0
Y0, Y1 = 152.0, 410.0
YG = land.YG


def cam_at(t):
    u = smooth((t - 0.4) / (DUR - 1.0))
    return Cam(lerp(Z0, Z1, u), lerp(Y0, Y1, u), 0.0)


# ------------------------------------------------------------------ painters for things standing on the land
def spruce_img(h, seed, look, w_ratio=0.36):
    m = art.spruce(h, seed, w_ratio)
    hh, ww = m.shape
    n = fbm2(hh, ww, seed, scale=2.5, octaves=2)
    rgb = np.zeros((hh, ww, 3), np.float32) + np.array((24, 40, 38), np.float32)
    rgb[n > 0.2] = (34, 56, 48)
    rgb[n < -0.25] = (16, 28, 30)
    rows = np.arange(hh)[:, None] / hh
    rgb *= (0.9 + 0.2 * rows)[..., None] * 0 + 1
    rgb = art.rim(rgb, m * 255, look.rim, -1, top=0.6, sidek=0.45)
    trunk = np.zeros_like(m)
    trunk[int(hh * 0.9):, ww // 2] = True
    rgb[trunk] = (60, 36, 30)
    return to_img(rgb, m * 255)


def boulder_img(w, h, seed, look):
    img, _ = art.whaleback(w, h, seed, look, [(w / 2, h, w / 2 - 1, h - 1)], wet=False, shrubs=0.8)
    return img


def juniper_img(w, h, seed, look):
    r = rng0(seed)
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for k in range(int(w * 1.2)):
        x, y = r.uniform(2, w - 2), r.uniform(h * 0.3, h - 1)
        rr = r.uniform(1.5, 3.5)
        d.ellipse([x - rr, y - rr * 0.7, x + rr, y + rr * 0.7], fill=tuple(int(c) for c in r.choice(
            [(30, 54, 44), (40, 70, 52), (22, 40, 36), (120, 40, 42), (60, 88, 60)])) + (255,))
    a = np.asarray(im).astype(np.float32)
    rgb = art.rim(a[..., :3], a[..., 3], look.rim, -1, top=0.5, sidek=0.2)
    return to_img(rgb, a[..., 3])


class Prop:
    """A billboard standing on the ground at (X, d)."""

    def __init__(self, img, X, d, base_frac=1.0, shadow=0.0, sink=0, sway=0.0):
        self.img, self.X, self.d, self.shadow, self.sink, self.sway = img, X, d, shadow, sink, sway
        self.layer = Layer(img, d, 1.0, img.width / 2, img.height - sink, refl=False, xoff=X)
        self.layer.ry = img.height + YG - sink


# ------------------------------------------------------------------ the world
class World2(S.World):
    def __init__(self):
        S.World.__init__(self, "A")
        L = self.look
        s = self.o["seed"]
        # more mist between the islands, drifting slowly
        self.layers = [l for l in self.layers if l.name != "mist" and not (l.name in ('cliff0', 'forest4'))]
        self.mists = []
        for i, (d, a) in enumerate([(1700, 120), (2500, 165), (3600, 185), (5200, 200), (7600, 210), (10500, 215)]):
            p = S.p_far(d)
            wid = int((W + 500) * (S.Z1 + d) / F / p)
            img = art.mist(wid, 40, s + 300 + i, L.haze, a)
            ml = Layer(img, d - 60, p, wid / 2, 33, refl=False, name="mist")
            ml.base_x, ml.speed = 0.0, (14 + 9 * i) * (1 if i % 2 else -1)
            self.mists.append(ml)
        self.ground = land.Ground(s + 1000, L)
        # the forest edge along both shores, standing back from the shore rock, running toward the cliffs
        sh = np.array(land.SHORE, float)
        left, right = sh[sh[:, 0] < -100], sh[sh[:, 0] > 120]
        for j, d in enumerate([300, 460, 650, 880, 1150]):
            for side, pts in ((-1, left), (1, right)):
                order = np.argsort(pts[:, 1])
                xs_ = np.interp(d, pts[order, 1], pts[order, 0])
                p = max(1.0, S.p_far(d) * 0.8)
                th = int((150 + 40 * j) / p)
                wid = int(1100 / p)
                img = art.forest_edge(wid, int(th * 1.5) + 6, s + 1200 + j * 2 + (side > 0), L, d, side, th)
                x0 = xs_ + side * (70 + 25 * j)                       # trees start a little back from the water
                lay = Layer(img, d, p, 0, img.height, refl=False, name=f"edge{j}{side}",
                            xoff=x0 if side > 0 else x0 - wid * p)
                lay.ry = img.height + YG / p
                self.layers.append(lay)
        r = rng0(s + 1100)
        props = []
        pine = art.white_pine(430, s + 706, L, lean=-1)
        props.append(Prop(pine, 252, -70, shadow=0.55, sink=2))
        props[-1].layer.cx = pine.width * 0.70
        # spruce lining both shores, running away toward the cliffs (the forest edge connects to them)
        for X, d, hgt in [(-232, 40, 150), (-262, -20, 176), (-214, -96, 120), (-330, 140, 190), (-360, 260, 170),
                          (-440, 400, 210), (-480, 560, 220), (-300, 200, 96), (-196, -38, 70), (-520, 760, 230),
                          (248, 60, 140), (300, 180, 180), (230, -30, 110), (380, 300, 190), (450, 470, 200),
                          (296, -110, 168), (368, -40, 196), (520, 700, 220), (270, 130, 80),
                          (-380, -260, 210), (-300, -420, 230), (-420, -520, 190), (380, -300, 220), (330, -470, 200),
                          (460, -180, 180), (-460, -120, 200)]:
            props.append(Prop(spruce_img(hgt, int(r.integers(1e9)), L), X, d, shadow=0.4, sink=2))
        for X, d, w_, h_ in [(-112, -64, 54, 24), (112, -118, 44, 20), (-46, -134, 30, 12), (150, 8, 36, 16),
                             (-160, 20, 40, 18), (-150, -300, 70, 30), (120, -380, 80, 34), (-40, -470, 60, 24),
                             (210, -260, 50, 22), (-240, -500, 90, 36), (40, -300, 34, 14)]:
            props.append(Prop(boulder_img(w_, h_, int(r.integers(1e9)), L), X, d, shadow=0.3, sink=3))
        for X, d in [(-84, -30), (62, -58), (128, -34), (-148, -12), (20, -96), (-20, 10), (176, -70), (-190, 64),
                     (-100, -240), (60, -220), (-200, -380), (180, -420), (0, -400), (-60, -560), (130, -560),
                     (240, -360), (-260, -300)]:
            props.append(Prop(juniper_img(int(r.integers(18, 30)), 9, int(r.integers(1e9)), L), X, d, sink=2))
        self.props = props
        # exposed roots snaking over the rock around each tree (painted into the ground map)
        g0 = self.ground.levels[0]
        for p in props[:27]:
            for k in range(int(r.integers(4, 8))):
                ang = r.uniform(0, 2 * math.pi)
                x, dd = p.X - land.X0, p.d - land.D0
                ln = r.uniform(10, 30) * (2.0 if p is props[0] else 1.0)
                for i in range(int(ln)):
                    ang += r.uniform(-0.25, 0.25)
                    x += math.cos(ang)
                    dd += math.sin(ang) * 0.8
                    xi, di = int(x), int(dd)
                    if 0 <= xi < land.MW - 1 and 0 <= di < land.MH - 1:
                        g0[di, xi] = (92, 58, 44) if i % 5 else (150, 100, 70)
                        g0[di + 1, xi] = (52, 34, 34)
        self.ground.levels = [g0]
        for _ in range(6):
            self.ground.levels.append(cv2.pyrDown(self.ground.levels[-1]))
        # sedge clumps scattered over the land near the anglers
        self.sedge = []
        while len(self.sedge) < 150:
            X, d = r.uniform(-300, 320), r.uniform(-560, 40)
            if self.ground.is_land(np.array([X]), np.array([d - 6]))[0] and abs(X + 55) + abs(d + 4) > 16 and abs(X - 48) + abs(d - 14) > 16:
                blades = [(r.uniform(-3, 3), r.integers(5, 11), tuple(int(c) for c in r.choice(
                    [(196, 168, 92), (164, 140, 72), (222, 192, 112), (128, 112, 62), (96, 116, 64)])))
                          for _ in range(r.integers(4, 9))]
                self.sedge.append((X, d, blades))
        self.calP, self.broP = (-55.0, -4.0), (48.0, 14.0)      # near the waterline of the point

    # ---------------------------------------------------------------- the ground + the lake in one pass
    def ground_water(self, canvas, refl, cam, t):
        ys = np.arange(HOR + 1, H, dtype=np.float32)
        dy = ys - HOR
        xs = np.arange(W, dtype=np.float32)
        Xs = (xs[None, :] - W / 2)
        dist_l = (cam.Y - YG) * F / dy
        Xl = cam.X + Xs * dist_l[:, None] / F
        dl = (dist_l - cam.Z)[:, None] + 0 * Xs
        dist_w = cam.Y * F / dy
        Xw = cam.X + Xs * dist_w[:, None] / F
        dw = (dist_w - cam.Z)[:, None] + 0 * Xs
        land_hit = self.ground.is_land(Xl, dl)
        wall = ~land_hit & self.ground.is_land(Xw, dw)
        # ---- water (reflections, ripples, glitter), as in V1
        amp = np.clip(dy / 70.0, 0.4, 4.0)
        ph = dist_w[:, None] * 0.05 - t * 1.8
        mx = xs[None, :] + amp[:, None] * (np.sin(ph + xs[None, :] * 0.015) * 0.8 + np.sin(ph * 2.3 + 1.1) * 0.5)
        my = ys[:, None] + np.sin(ph * 1.7) * np.clip(dy / 160, 0.2, 1.6)[:, None] + 0 * xs[None, :]
        r_ = np.asarray(refl.convert("RGB"))
        rw = cv2.remap(r_, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_NEAREST,
                       borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        fres = np.clip(0.94 - dy / 560.0, 0.30, 0.94)[:, None, None]
        deep = np.array(self.look.water_deep, np.float32)
        col = rw * fres + deep * (1 - fres)
        n = S._NOISE
        u = (Xw * 0.05) % 256
        v = (ys[:, None] * 0.55 + 0 * xs[None, :] + np.log(np.maximum(dw + cam.Z, 1)) * 30 - t * 6) % 256
        nv = cv2.remap(n, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        sunx = W * self.look.sun_x
        width = 4 + dy * 0.13
        g = np.exp(-((xs[None, :] - sunx) / width[:, None]) ** 2)
        su = (xs[None, :] * 0.34 + Xw * 0.004) % 512
        sv = (ys[:, None] * 1.0 + math.floor(t * 7) * 53 + 0 * xs[None, :]) % 512
        sp = cv2.remap(S._SPARK, su.astype(np.float32), sv.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)
        spark = (sp > (1.0 - 0.13 * g * np.clip(1.4 - dy / 400, 0.2, 1)[:, None])) & (g > 0.05)
        col = np.where(spark[..., None], col * 0.15 + np.array((255, 226, 160), np.float32) * 0.85, col)
        col = col + (np.array((255, 190, 120), np.float32) - col) * (g * 0.22)[..., None]
        col = np.where((nv > 0.78)[..., None], col * 0.9 + np.array((250, 180, 150), np.float32) * 0.1, col)
        col = np.where((nv < 0.18)[..., None], col * 0.86, col)
        # shallows and a lapping foam line along the shore
        dout = self.ground.dist_out(Xw, dw)
        shallow = np.clip(1 - dout / 16, 0, 1)
        col = col * (1 - 0.35 * shallow[..., None]) + np.array((74, 58, 62), np.float32) * (0.35 * shallow[..., None])
        lap = 1.6 + 1.0 * np.sin(t * 2.2 + Xw * 0.08 + dw * 0.05)
        foam = (dout < lap) & (dout > 0.2)
        col = np.where(foam[..., None], col * 0.35 + np.array((250, 214, 180), np.float32) * 0.65, col)
        # ---- land and the low rock wall where the shelf drops into the lake
        footprint = dist_l / F
        lc = self.ground.sample(Xl, dl, footprint).astype(np.float32)
        wc = self.ground.sample(Xw, dw, dist_w / F).astype(np.float32) * 0.42 + np.array((26, 18, 34), np.float32) * 0.3
        out = np.where(land_hit[..., None], lc, np.where(wall[..., None], wc, col))
        # distance haze over the land too
        hz = np.clip(1 - np.exp(-(dist_l + 0) / 4200.0), 0, 0.6)[:, None, None]
        out = np.where(land_hit[..., None], out * (1 - hz) + np.array(self.look.haze, np.float32) * hz, out)
        a = np.asarray(canvas).copy()
        a[HOR + 1:, :, :3] = np.clip(out, 0, 255).astype(np.uint8)
        a[HOR + 1:, :, 3] = 255
        self._land_rows = (land_hit, dist_l)
        return Image.fromarray(a)

    # ---------------------------------------------------------------- shadows on the ground
    def shadow(self, canvas, X, d, wid, hgt, strength, cam):
        """Long evening shadow from the sun ahead (slightly right): it falls back toward the camera."""
        if cam.Z + d < 50:
            return
        L = hgt * 0.75
        sk = -0.22 * L
        quad = [(X - wid / 2, d + 2), (X + wid / 2, d + 2), (X + wid * 0.12 + sk, d - L), (X - wid * 0.12 + sk, d - L)]
        pts = []
        for qx, qd in quad:
            k = F / max(cam.Z + qd, 20)
            pts.append((W / 2 + (qx - cam.X) * k, HOR - (YG - cam.Y) * k))
        lay = Image.new("RGBA", canvas.size)
        ImageDraw.Draw(lay).polygon(pts, fill=(30, 18, 44, int(95 * strength)))
        canvas.alpha_composite(lay)

    def draw_sedge(self, canvas, cam, t, dmin, dmax):
        dr = ImageDraw.Draw(canvas, "RGBA")
        for X, d, blades in self.sedge:
            if not (dmin <= d < dmax) or cam.Z + d < 40:
                continue
            k = F / (cam.Z + d)
            bx, by = W / 2 + (X - cam.X) * k, HOR - (YG - cam.Y) * k
            for i, (lean, ln, colr) in enumerate(blades):
                sw = math.sin(t * 1.7 + X * 0.21 + i) * 1.2
                dr.line([(bx + i * 0.7 * k, by), (bx + (i * 0.7 + lean + sw) * k, by - ln * k)], fill=colr + (255,),
                        width=max(1, int(round(k * 0.9))))

    def draw_char2(self, canvas, who, t, cam):
        X, d = self.calP if who == "cal" else self.broP
        shift = 1.2 * math.sin(2 * math.pi * t / 7.5 + (0 if who == "cal" else 2.0))
        img = self.char_layer(who, t)
        self.shadow(canvas, X + shift, d, img.width * 0.7, img.height, 0.9, cam)
        Lc = Layer(img, d, 1.0, img.width / 2, img.height + YG, refl=False, xoff=X + shift)
        draw_layer(canvas, Lc, cam, t)
        k = F / (cam.Z + d)
        side = -1 if who == "cal" else 1
        adj = 0.5 + 0.5 * math.sin(2 * math.pi * (t / (9.0 if who == "cal" else 11.0)) + (0.6 if who == "cal" else 2.4))
        hand = (X + shift + side * 26, YG + 62, d + 8)
        tip = (X + shift + side * (58 + 10 * adj), YG + 136 + 14 * adj, d + 230)
        lake = (X + side * 80, 0, d + 640)

        def pr(p3):
            kk = F / (cam.Z + p3[2])
            return (W / 2 + (p3[0] - cam.X) * kk, HOR - (p3[1] - cam.Y) * kk)

        dr = ImageDraw.Draw(canvas, "RGBA")
        a, b, c = pr(hand), pr(tip), pr(lake)
        dr.line([a, b], fill=(26, 20, 22, 255), width=max(1, int(round(2.2 * k))))
        dr.line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], fill=(255, 196, 130, 150), width=1)
        pts = [(b[0] + (c[0] - b[0]) * u, b[1] + (c[1] - b[1]) * u + math.sin(math.pi * u) * 10 * k)
               for u in np.linspace(0, 1, 13)]
        dr.line(pts, fill=(255, 226, 190, 110), width=1)

    # ---------------------------------------------------------------- one frame
    def frame(self, t):
        cam = cam_at(t)
        S.cam_at = cam_at
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        canvas.alpha_composite(self.sky_frame(t), (0, 0))
        self.birds(canvas, t)
        refl = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        sk = np.asarray(canvas)[:HOR + 1][::-1]
        ra = np.asarray(refl).copy()
        n = min(H - HOR, sk.shape[0])
        ra[HOR:HOR + n] = sk[:n]
        ra[HOR + n:] = sk[n - 1]
        refl = Image.fromarray(ra)
        for m in self.mists:
            m.xoff = m.base_x + m.speed * t
        far = sorted(self.layers + self.mists, key=lambda L: -L.d)
        for L in far:
            if L.refl:
                draw_layer(refl, L, cam, t, flip=True)
        canvas = self.ground_water(canvas, refl, cam, t)
        items = [(L.d, "layer", L) for L in far] + [(p.d, "prop", p) for p in self.props] + \
                [(self.calP[1], "cal", None), (self.broP[1], "bro", None)]
        items.sort(key=lambda v: -v[0])
        # shadows first (they lie on the ground under everything standing on it)
        for p in self.props:
            if p.shadow:
                self.shadow(canvas, p.X, p.d, p.img.width * 0.5, p.img.height, p.shadow, cam)
        last_d = 1e9
        for d, kind, obj in items:
            self.draw_sedge(canvas, cam, t, d, last_d)
            last_d = d
            if kind == "layer":
                draw_layer(canvas, obj, cam, t)
            elif kind == "prop":
                draw_layer(canvas, obj.layer, cam, t)
            else:
                self.draw_char2(canvas, kind, t, cam)
        self.draw_sedge(canvas, cam, t, -1e9, last_d)
        return canvas


def final(world, t):
    c = world.frame(t)
    return S.caption(c.resize((W * 2, H * 2), Image.NEAREST)).convert("RGB")


if __name__ == "__main__":
    if "--still" in sys.argv:
        w = World2()
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        fulls = [final(w, t) for t in ts]
        for t, im in zip(ts, fulls):
            im.save(f"/tmp/e2/gta2_t{t:04.1f}.png")
        s = Image.new("RGB", (540 * len(fulls), 960))
        for i, im in enumerate(fulls):
            s.paste(im.resize((540, 960)), (540 * i, 0))
        s.save("/tmp/e2/gta2_still.png")
        print("ok")
