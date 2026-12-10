"""FISHWAY | When Life Sounds Like GTA 6 - V3 visual overhaul (Composition A direction).

  * Foreground: a gently sloping grassy shoreline (terrain.py) - smooth golden-hour grass, swaying tufts,
    wildflowers and taller grass by the water, a few large hand-shaped boulders at the waterline.
  * Scenery: an open, asymmetrical lake - a forested headland and cliff on the left only, the lake opening wide to
    the right, forested islands, distant mountain ranges, layered drifting mist, birds.
  * Backlit, near-silhouette pines with golden rims frame the shot.
  * Cal and Brody: refined copies of their rear sprites (sprite_refine.py; the masters are untouched), standing
    apart on the grass near the water. Elevated three-quarter-rear camera that rises and pulls back over 14 s.

  python3 reels/gta_lake/scene_v3.py --still 0 7 14 [--env]
"""
import math
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import art
import sprite_refine as SR
import terrain as T
import world
from world import W, H, F, Layer, Cam, Look, blit, smooth, lerp, fbm2, rng0, to_img, atmos

HOR = 500
world.HOR = HOR                                  # (the layer projection reads the horizon from world)
import scene as S                                # V1 painters (sky, clouds, islands, cliffs) - reused, not changed

DUR = 14.0
Z0, Z1 = 330.0, 920.0
Y0, Y1 = 158.0, 290.0
X0c, X1c = 45.0, 95.0                           # camera sits behind and to the right: three-quarter rear view
CAPTION = "When you're out fishing and the view sounds like the GTA 6 pause menu music"


def cam_at(t):
    u = smooth((t - 0.3) / (DUR - 0.8))
    return Cam(lerp(Z0, Z1, u), lerp(Y0, Y1, u), lerp(X0c, X1c, u))


def p_far(d):
    return max(1.0, (Z1 + d) / F)


def k_of(cam, d):
    return F / (cam.Z + d)


def proj(cam, X, Y, d):
    k = k_of(cam, d)
    return W / 2 + (X - cam.X) * k, HOR - (Y - cam.Y) * k


def draw_layer(canvas, L, cam, t, flip=False):
    world.HOR = HOR
    world.draw_layer(canvas, L, cam, t, flip)


def backlit_white_pine(height, seed, look, lean):
    im = art.white_pine(height, seed, look, lean=lean)
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3]
    m = al > 0
    rgb = np.zeros(a.shape[:2] + (3,), np.float32) + np.array((22, 28, 38), np.float32)
    n = fbm2(a.shape[0], a.shape[1], seed + 9, scale=2.5, octaves=1)
    rgb[(n > 0.35) & m] = (34, 42, 50)
    rgb = art.rim(rgb, al, (250, 182, 104), -lean, top=0.85, sidek=0.6)
    rgb = art.rim(rgb, al, (210, 130, 96), lean, top=0.0, sidek=0.3)
    return to_img(rgb, al)


class Thing:
    """Something standing on the terrain at (X, d)."""

    def __init__(self, img, X, d, ter, sink=2, refl=False, cx=None):
        self.img, self.X, self.d = img, X, d
        gy = float(ter.height(np.array([X]), np.array([d]))[0])
        self.layer = Layer(img, d, 1.0, img.width / 2 if cx is None else cx, img.height, refl=refl, xoff=X)
        self.layer.ry = img.height + gy - sink
        self.gy = gy


class World3:
    def __init__(self):
        o = S.OPTIONS["A"]
        self.look = L = Look(sun_x=0.50)
        s = 11
        self.sky = art.sky(L, s)
        self.cloud_hi = art.clouds(L, s + 1, W * 3, [(50, 0.45), (130, 0.35)], 40, 0.42, W * L.sun_x + W, scale=30, stretch=6)
        self.cloud_lo = art.clouds(L, s + 2, W * 3, [(250, 0.40), (330, 0.35)], 34, 0.36, W * L.sun_x + W, scale=22, stretch=5)
        layers = []
        # distant mountains: a big range rising on the left, a lower range far right (asymmetric skyline)
        for i, (d, peaks, col, hgt) in enumerate([
                (42000, [(0.10, 0.95, 0.30), (0.28, 0.70, 0.22), (0.42, 0.48, 0.18), (0.74, 0.34, 0.20), (0.92, 0.45, 0.16)],
                 (150, 100, 146), 84),
                (30000, [(0.02, 0.85, 0.24), (0.20, 0.55, 0.20), (0.66, 0.26, 0.16), (0.86, 0.38, 0.20)],
                 (120, 80, 124), 62)]):
            p = p_far(d)
            wid = W + 240
            img = art.mountains(wid, hgt, s + 40 + i, L, d, peaks, col, wid * L.sun_x)
            layers.append(Layer(img, d, p, wid / 2, hgt, refl=True, name=f"mtn{i}"))
        for i, (d, base, amp) in enumerate([(20000, 0.62, 16)]):
            p = p_far(d)
            img = art.ridge(W + 200, 40, s + 50 + i, 40 - 6 - amp * 0.4, amp * 0.5, (110, 70, 104), L, d, trees=3)
            layers.append(Layer(img, d, p, (W + 200) / 2, 40, refl=True, name="ridge"))
        # forested islands, placed off-balance: a big one right of centre, small ones scattered
        isl = [(2600, 150, 520, 30, 90), (4200, 560, 1300, 60, 130), (6500, -480, 900, 50, 120), (9800, 1500, 1600, 70, 170),
               (13000, -200, 700, 50, 150), (16000, 2600, 2400, 90, 220), (3300, -60, 200, 20, 60)]
        for j, (d, x, wd, rh, th) in enumerate(sorted(isl, key=lambda v: -v[0])):
            p = p_far(d)
            img = art.island(max(8, int(wd / p)), s + 100 + j, L, d, max(2, int(rh / p)), max(3, int(th / p)),
                             side=-1 if x > 0 else 1, cliff=(j % 3 == 1))
            layers.append(Layer(img, d, p, 0, img.height, name=f"isle{j}", xoff=x))
        # the left shore only: a forested Shield headland, far forest
        for j, (kind, side, d, a, b, top) in enumerate([("cliff", -1, 1500, -620, 2400, 900),
                                                        ("forest", -1, 2900, -2600, -900, 260),
                                                        ("forest", -1, 5200, -4400, -1500, 320)]):
            p = p_far(d)
            if kind == "forest":
                wid, hgt = int((b - a) / p), max(10, int(top / p) + 8)
                img = art.shore_forest(wid, hgt, s + 400 + j, L, d, side=side, tree_h=max(4, int(top * 0.6 / p)),
                                       rock_h=max(3, int(top * 0.3 / p)))
                layers.append(Layer(img, d, p, 0, hgt, name=f"forest{j}", xoff=a))
            else:
                wid, hgt = int(b / p), int(top / p * 1.12)
                img = art.cliff(wid, hgt, side, s + 500 + j, L, d, face_frac=0.55, top_frac=0.08, tree_h=max(5, int(55 / p)))
                face_col = wid * 0.55
                layers.append(Layer(img, d, p, 0, hgt, name=f"cliff{j}", xoff=a - face_col * p))
        self.layers = layers
        self.mists = []
        for i, (d, a) in enumerate([(1900, 110), (3000, 160), (4800, 185), (7200, 200), (11000, 210), (18000, 200)]):
            p = p_far(d)
            wid = int((W + 600) * (Z1 + d) / F / p)
            img = art.mist(wid, 40, s + 300 + i, L.haze, a)
            ml = Layer(img, d - 60, p, wid / 2, 33, refl=False, name="mist")
            ml.base_x, ml.speed = 0.0, (12 + 8 * i) * (1 if i % 2 else -1)
            self.mists.append(ml)
        # ---- the grassy shore
        self.ter = T.Terrain(s + 2000)
        r = rng0(s + 2100)
        things = []
        # forest edge along the left shore (backlit spruce), running toward the headland
        for X, d, hgt in [(-250, 160, 150), (-290, 240, 190), (-330, 330, 170), (-380, 420, 210), (-420, 520, 200),
                          (-470, 640, 230), (-520, 760, 220), (-560, 880, 240), (-610, 1000, 230), (-300, 120, 110),
                          (-360, 200, 200), (-420, 300, 220), (-480, 420, 240), (-540, 560, 250), (-600, 700, 240),
                          (-660, 860, 260), (-330, 60, 160), (-400, 130, 230)]:
            things.append(Thing(art.silhouette_spruce(hgt, int(r.integers(1e9)), L), X, d, self.ter))
        # framing trees: a big white pine front-left, spruces front-right
        for X, d, hgt in [(330, -230, 260), (372, -180, 210), (300, -300, 230), (-300, -260, 280), (-360, -180, 240),
                          (-230, -120, 300), (-262, -70, 220), (-200, -40, 150), (420, -300, 280)]:
            things.append(Thing(art.silhouette_spruce(hgt, int(r.integers(1e9)), L), X, d, self.ter))
        # boulders at the waterline, each shaped individually
        for X, d, w_, h_ in [(10, 30, 70, 34), (150, -8, 52, 26), (-150, 60, 90, 40), (238, -52, 44, 20), (-60, 36, 34, 14)]:
            img = art.backlit_rock(w_, h_, int(r.integers(1e9)), L)
            things.append(Thing(img, X, d, self.ter, sink=int(h_ * 0.25), refl=True))
        self.things = things
        # grass tufts, taller and flowering by the water
        self.tufts = []
        while len(self.tufts) < 1400:
            X, d = r.uniform(-420, 520), r.uniform(-620, 140)
            if not self.ter.is_land(np.array([X]), np.array([d]))[0]:
                continue
            din = float(self.ter.d_in[int(d - T.D0), int(X - T.X0)])
            if din < 2:
                continue
            near_w = np.clip(1 - din / 40, 0, 1)
            n_bl = int(r.integers(3, 7))
            tall = 5 + 10 * near_w + r.uniform(0, 4)
            lit = float(self.ter.lit[int(d - T.D0), int(X - T.X0)])
            base = np.array(T.GRASS[min(6, int(lit * 6) + 1)][1], float)
            blades = [(r.uniform(-2.5, 2.5), tall * r.uniform(0.6, 1.1),
                       tuple(int(c) for c in np.clip(base * r.uniform(0.85, 1.25), 0, 255))) for _ in range(n_bl)]
            flower = None
            if r.random() < 0.10 + 0.25 * near_w:
                flower = tuple(int(c) for c in r.choice([(244, 240, 226), (176, 132, 220), (246, 206, 84), (228, 118, 170)]))
            gy = float(self.ter.height(np.array([X]), np.array([d]))[0])
            self.tufts.append((X, d, gy, blades, flower))
        self.tufts.sort(key=lambda v: -v[1])
        # characters (refined copies; masters untouched)
        self.cal = Image.fromarray(SR.cal())
        self.bro = Image.fromarray(SR.brody())
        self.calP, self.broP = (-70.0, 4.0), (96.0, -18.0)

    # ------------------------------------------------------------------ per-frame
    def sky_frame(self, t):
        img = self.sky.crop((0, 0, W, HOR + 2)).copy() if self.sky.height >= HOR + 2 else self.sky.copy()
        canvas = Image.new("RGBA", (W, HOR + 2))
        # re-fit the sky gradient to the new horizon height
        sky = self.sky.resize((W, HOR + 2), Image.NEAREST)
        canvas.alpha_composite(sky)
        for cl, spd in ((self.cloud_hi, 2.0), (self.cloud_lo, 3.6)):
            c = cl.resize((cl.width, HOR), Image.NEAREST)
            off = (t * spd) % W
            canvas.alpha_composite(c.crop((int(W - off), 0, int(W - off) + W, HOR)), (0, 0))
        return canvas

    def birds(self, canvas, t):
        dr = ImageDraw.Draw(canvas, "RGBA")
        r = rng0(905)
        for i in range(9):
            x0, y0, sp, ph = r.uniform(-160, 260), r.uniform(HOR - 170, HOR - 50), r.uniform(10, 15), r.uniform(0, 6)
            x = x0 + t * sp + (i % 3) * 9
            y = y0 + math.sin(t * 0.6 + ph) * 3 + (i % 3) * 4
            c = (58, 36, 62, 230)
            if math.sin(t * 7 + ph) > 0:
                dr.line([(x - 2, y - 1), (x, y), (x + 2, y - 1)], fill=c)
            else:
                dr.line([(x - 2, y + 1), (x, y), (x + 2, y + 1)], fill=c)

    def water(self, refl, cam, t):
        ys = np.arange(HOR + 1, H, dtype=np.float32)
        dy = ys - HOR
        xs = np.arange(W, dtype=np.float32)
        dist = cam.Y * F / dy
        Xw = cam.X + (xs[None, :] - W / 2) * dist[:, None] / F
        dw = (dist - cam.Z)[:, None] + 0 * Xw
        amp = np.clip(dy / 70.0, 0.4, 3.5)
        ph = dist[:, None] * 0.05 - t * 1.6
        mx = xs[None, :] + amp[:, None] * (np.sin(ph + xs[None, :] * 0.015) * 0.8 + np.sin(ph * 2.3 + 1.1) * 0.5)
        my = ys[:, None] + np.sin(ph * 1.7) * np.clip(dy / 160, 0.2, 1.4)[:, None] + 0 * xs[None, :]
        r_ = np.asarray(refl.convert("RGB"))
        rw = cv2.remap(r_, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_NEAREST,
                       borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        fres = np.clip(0.95 - dy / 700.0, 0.35, 0.95)[:, None, None]
        col = rw * fres + np.array(self.look.water_deep, np.float32) * (1 - fres)
        n = S._NOISE
        u = (Xw * 0.05) % 256
        v = (ys[:, None] * 0.55 + 0 * xs[None, :] + np.log(dist)[:, None] * 30 - t * 6) % 256
        nv = cv2.remap(n, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        sunx = W * self.look.sun_x
        width = 4 + dy * 0.13
        g = np.exp(-((xs[None, :] - sunx) / width[:, None]) ** 2)
        su = (xs[None, :] * 0.34 + Xw * 0.004) % 512
        sv = (ys[:, None] * 1.0 + math.floor(t * 7) * 53 + 0 * xs[None, :]) % 512
        sp = cv2.remap(S._SPARK, su.astype(np.float32), sv.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)
        spark = (sp > (1.0 - 0.13 * g * np.clip(1.4 - dy / 400, 0.2, 1)[:, None])) & (g > 0.05)
        col = np.where(spark[..., None], col * 0.15 + np.array((255, 226, 160), np.float32) * 0.85, col)
        col = col + (np.array((255, 190, 120), np.float32) - col) * (g * 0.24)[..., None]
        col = np.where((nv > 0.80)[..., None], col * 0.9 + np.array((250, 180, 150), np.float32) * 0.1, col)
        # shallows and a soft lapping line at the shore
        dout = self.ter.dist_out(Xw, dw)
        shallow = np.clip(1 - dout / 14, 0, 1)
        col = col * (1 - 0.3 * shallow[..., None]) + np.array((92, 74, 70), np.float32) * (0.3 * shallow[..., None])
        lap = 1.3 + 0.8 * np.sin(t * 2.0 + Xw * 0.07 + dw * 0.05)
        foam = (dout < lap) & (dout > 0.15)
        col = np.where(foam[..., None], col * 0.4 + np.array((252, 222, 186), np.float32) * 0.6, col)
        return np.clip(col, 0, 255).astype(np.uint8)

    def tuft_draw(self, canvas, cam, t, dmin, dmax):
        dr = ImageDraw.Draw(canvas, "RGBA")
        for X, d, gy, blades, flower in self.tufts:
            if not (dmin <= d < dmax) or cam.Z + d < 30:
                continue
            k = k_of(cam, d)
            bx, by = proj(cam, X, gy, d)
            if not (-20 < bx < W + 20 and 0 < by < H + 30):
                continue
            wind = math.sin(t * 1.4 + X * 0.03 + d * 0.02) * 0.6 + math.sin(t * 3.1 + X * 0.11) * 0.25
            for i, (lean, ln, colr) in enumerate(blades):
                x0 = bx + (i - len(blades) / 2) * 0.8 * k
                tip = (x0 + (lean + wind * ln * 0.25) * k, by - ln * k)
                dr.line([(x0, by), tip], fill=colr + (255,), width=max(1, int(round(k * 0.8))))
            if flower is not None:
                fx, fy = bx + (wind * 3 + 0.5) * k, by - (blades[0][1] + 2) * k
                rr = max(0.6, 1.1 * k)
                dr.ellipse([fx - rr, fy - rr, fx + rr, fy + rr], fill=flower + (255,))

    def shadow(self, canvas, X, d, gy, wid, hgt, strength, cam):
        if cam.Z + d < 40:
            return
        L_ = hgt * 0.5
        sk = -0.2 * L_
        quad = [(X - wid / 2, d + 2), (X + wid / 2, d + 2), (X + wid * 0.15 + sk, d - L_), (X - wid * 0.15 + sk, d - L_)]
        pts = [proj(cam, qx, gy, max(qd, -cam.Z + 25)) for qx, qd in quad]
        lay = Image.new("RGBA", canvas.size)
        ImageDraw.Draw(lay).polygon(pts, fill=(28, 26, 48, int(80 * strength)))
        canvas.alpha_composite(lay.filter(ImageFilter.BoxBlur(1)))

    def draw_char(self, canvas, who, t, cam):
        X, d = self.calP if who == "cal" else self.broP
        img = self.cal if who == "cal" else self.bro
        gy = float(self.ter.height(np.array([X]), np.array([d]))[0])
        per = 3.6 if who == "cal" else 4.1
        a = np.asarray(img).copy()
        if math.sin(2 * math.pi * t / per + (0 if who == "cal" else 1.7)) > 0.35:     # breathing
            cut = int(a.shape[0] * 0.55)
            top = a[:cut].copy()
            a[:cut] = 0
            a[:cut - 1] = top[1:]
        img = Image.fromarray(a)
        shift = 1.0 * math.sin(2 * math.pi * t / 7.5 + (0 if who == "cal" else 2.0))
        self.shadow(canvas, X + shift, d, gy, img.width * 0.7, img.height, 0.9, cam)
        Lc = Layer(img, d, 1.0, img.width / 2, img.height + gy - 1, refl=False, xoff=X + shift)
        draw_layer(canvas, Lc, cam, t)
        # the rod comes from in front of him (rod hand tucked forward), angled up and out over the water
        side = -1 if who == "cal" else 1
        adj = 0.5 + 0.5 * math.sin(2 * math.pi * (t / (9.0 if who == "cal" else 11.0)) + (0.6 if who == "cal" else 2.4))
        k = k_of(cam, d)
        hand = (X + shift + side * 18, gy + 66, d + 10)
        tip = (X + shift + side * (118 + 10 * adj), gy + 128 + 12 * adj, d + 240)
        lake = (X + side * 150, 0, d + 560)
        a_, b_, c_ = proj(cam, *hand[:2], hand[2]), proj(cam, *tip[:2], tip[2]), proj(cam, *lake[:2], lake[2])
        dr = ImageDraw.Draw(canvas, "RGBA")
        dr.line([a_, b_], fill=(30, 22, 26, 255), width=max(1, int(round(1.8 * k))))
        dr.line([(a_[0] + 0.7, a_[1]), (b_[0] + 0.7, b_[1])], fill=(255, 200, 130, 170), width=1)
        pts = [(b_[0] + (c_[0] - b_[0]) * u, b_[1] + (c_[1] - b_[1]) * u + math.sin(math.pi * u) * 8 * k)
               for u in np.linspace(0, 1, 15)]
        dr.line(pts, fill=(255, 232, 196, 120), width=1)

    def frame(self, t, chars=True):
        cam = cam_at(t)
        world.HOR = HOR
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        canvas.alpha_composite(self.sky_frame(t), (0, 0))
        self.birds(canvas, t)
        # reflection buffer: mirrored sky + mirrored far layers + mirrored waterline boulders
        ra = np.zeros((H, W, 4), np.uint8)
        sk = np.asarray(canvas)[:HOR + 1][::-1]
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
        for th in self.things:
            if th.layer.refl:
                fl = Layer(th.img, th.d, 1.0, th.layer.cx, th.layer.ry, refl=True, xoff=th.X)
                draw_layer(refl, fl, cam, t, flip=True)
        a = np.asarray(canvas).copy()
        a[HOR + 1:, :, :3] = self.water(refl, cam, t)
        canvas = Image.fromarray(a)
        for L in far:
            draw_layer(canvas, L, cam, t)
        # the grassy shore, ray-marched over the lake
        rgb, cover, depth = self.ter.render(cam, HOR)
        a = np.asarray(canvas).copy()
        hz = np.clip(1 - np.exp(-depth / 5000.0), 0, 0.5)[..., None]
        g = rgb.astype(np.float32) * (1 - hz) + np.array(self.look.haze, np.float32) * hz
        a[..., :3] = np.where(cover[..., None], g.astype(np.uint8), a[..., :3])
        canvas = Image.fromarray(a)
        # everything standing on the shore, far to near; shadows first
        for th in self.things:
            self.shadow(canvas, th.X, th.d, th.gy, th.img.width * 0.5, th.img.height, 0.5, cam)
        items = [(th.d, "thing", th) for th in self.things]
        if chars:
            items += [(self.calP[1], "cal", None), (self.broP[1], "bro", None)]
        items.sort(key=lambda v: -v[0])
        last = 1e9
        for d, kind, obj in items:
            self.tuft_draw(canvas, cam, t, d, last)
            last = d
            if kind == "thing":
                draw_layer(canvas, obj.layer, cam, t)
            else:
                self.draw_char(canvas, kind, t, cam)
        self.tuft_draw(canvas, cam, t, -1e9, last)
        return canvas


FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 46)


def caption(img):
    d = ImageDraw.Draw(img)
    words = CAPTION.split()
    best = min(range(1, len(words)), key=lambda i: max(FONT.getlength(" ".join(words[:i])),
                                                        FONT.getlength(" ".join(words[i:]))))
    lines = [" ".join(words[:best]), " ".join(words[best:])]
    y = 200
    sh = Image.new("RGBA", img.size)
    sd = ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        sd.text((540 - FONT.getlength(l) / 2, y + i * 60 + 3), l, font=FONT, fill=(20, 10, 30, 160))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    for i, l in enumerate(lines):
        d.text((540 - FONT.getlength(l) / 2, y + i * 60), l, font=FONT, fill=(255, 255, 255, 255))
    return img


def final(w, t, chars=True, text=True):
    big = w.frame(t, chars).resize((W * 2, H * 2), Image.NEAREST)
    return (caption(big) if text else big).convert("RGB")


if __name__ == "__main__":
    if "--still" in sys.argv:
        w = World3()
        env = "--env" in sys.argv
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:] if not x.startswith("--")]
        fulls = [final(w, t, chars=not env, text=not env) for t in ts]
        tag = "env" if env else "t"
        for t, im in zip(ts, fulls):
            im.save(f"/tmp/e2/gta3_{tag}{t:04.1f}.png")
        s = Image.new("RGB", (540 * len(fulls), 960))
        for i, im in enumerate(fulls):
            s.paste(im.resize((540, 960)), (540 * i, 0))
        s.save("/tmp/e2/gta3_still.png")
        print("ok")
