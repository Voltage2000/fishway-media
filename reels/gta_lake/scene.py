"""FISHWAY | When Life Sounds Like GTA 6 - scene assembly, camera, water, characters, caption, render.

  python3 reels/gta_lake/scene.py --options          -> three composition options (start + end of the shot)
  python3 reels/gta_lake/scene.py --opt A --still 0 7 14
  python3 reels/gta_lake/scene.py --opt A --render   -> library/reels/gta_lake/...mp4
"""
import math
import os
import subprocess
import sys

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
sys.path[:0] = [D, os.path.join(ROOT, "tools")]

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import art
import walkrig as WR
from world import (W, H, HOR, F, Layer, Cam, Look, blit, draw_layer, place, smooth, lerp, fbm2, rng0, atmos, quant,
                   dither, to_img)

OUT = os.path.join(ROOT, "library", "reels", "gta_lake")
DUR, FPS = 14.0, 30
Z0, Z1 = 300.0, 880.0            # camera distance behind the characters: start -> end
Y0, Y1 = 105.0, 420.0            # camera height above the lake: start -> end
CAPTION = "When you're out fishing and the view sounds like the GTA 6 pause menu music"


def p_far(d):
    """Pixel size for distant layers: 1 image px = 1 canvas px at the end of the shot."""
    return max(1.0, (Z1 + d) / F)


def cam_at(t):
    u = smooth((t - 0.5) / (DUR - 1.2))
    return Cam(lerp(Z0, Z1, u), lerp(Y0, Y1, u), lerp(0, 0, u))


# ================================================================== options
# shores: (kind, side, d, a, b, top) - cliff: a = X of the cliff face, b = width; forest: a..b = X span
OPTIONS = {
    "A": dict(title="Golden Corridor", sun_x=0.53, seed=11,
              shores=[("cliff", -1, 520, -290, 1800, 560), ("cliff", -1, 1350, -560, 2200, 880),
                      ("cliff", -1, 2700, -980, 1700, 980), ("forest", -1, 4400, -3600, -1350, 300),
                      ("forest", 1, 760, 300, 2300, 170), ("cliff", 1, 1900, 640, 2400, 720),
                      ("forest", 1, 3800, 1150, 4400, 260)],
              islands=[(2300, -60, 420, 34, 95), (5600, 260, 600, 50, 110), (9000, -620, 900, 70, 150),
                       (14000, 520, 1400, 90, 200), (11500, -100, 420, 50, 120)],
              ridges=[(26000, 0.45, 26), (19000, 0.62, 18)],
              mist=[(2200, 110), (4600, 150), (8000, 180)]),
    "B": dict(title="Island Maze", sun_x=0.40, seed=23,
              shores=[("cliff", -1, 700, -360, 1200, 420), ("forest", -1, 2400, -2800, -760, 230),
                      ("forest", 1, 1100, 340, 2200, 200), ("cliff", 1, 3000, 1100, 1500, 520)],
              islands=[(1700, -120, 230, 26, 60), (2400, 280, 360, 36, 80), (3500, -430, 520, 46, 90),
                       (4800, 90, 420, 40, 100), (6400, -1000, 1000, 64, 140), (8000, 820, 900, 70, 150),
                       (11000, -260, 900, 80, 170), (15500, 1500, 1600, 100, 240), (6000, 420, 260, 30, 80)],
              ridges=[(26000, 0.50, 22), (20000, 0.35, 16)],
              mist=[(2900, 170), (5600, 190), (9500, 200)]),
    "C": dict(title="The Gap", sun_x=0.50, seed=37,
              shores=[("cliff", -1, 650, -280, 2200, 760), ("cliff", -1, 1900, -460, 2600, 1050),
                      ("cliff", 1, 900, 300, 2200, 820), ("cliff", 1, 2600, 560, 2800, 1150),
                      ("forest", -1, 5200, -3000, -600, 300), ("forest", 1, 5600, 700, 3400, 320)],
              islands=[(4300, -30, 360, 40, 90), (8200, 240, 560, 60, 120), (12500, -330, 900, 80, 170)],
              ridges=[(26000, 0.50, 34), (18000, 0.55, 24)],
              mist=[(1500, 90), (3400, 150), (7000, 190)]),
}


# ================================================================== world building
class World:
    def __init__(self, key):
        o = OPTIONS[key]
        self.o, self.key = o, key
        self.look = Look(sun_x=o["sun_x"])
        L = self.look
        s = o["seed"]
        self.sky = art.sky(L, s)
        self.cloud_hi = art.clouds(L, s + 1, W * 3, [(60, 0.45), (150, 0.35)], 40, 0.42, W * L.sun_x + W, scale=30, stretch=6)
        self.cloud_lo = art.clouds(L, s + 2, W * 3, [(290, 0.45), (370, 0.40)], 34, 0.40, W * L.sun_x + W, scale=22, stretch=5)
        layers = []
        # far ridges (purple, hazy, a tree skyline on the nearer one)
        for i, (d, base, amp) in enumerate(o["ridges"]):
            p = p_far(d)
            wid, hgt = W + 160, 60
            col = (150, 92, 120) if i == 0 else (110, 70, 104)
            img = art.ridge(wid, hgt, s + 50 + i, hgt - 6 - amp * 0.4, amp * 0.5, col, L, d, trees=(3 if i else 0),
                            side=1 if L.sun_x < 0.5 else -1)
            layers.append(Layer(img, d, p, wid / 2, hgt, refl=True, name=f"ridge{i}"))
        # islands, far to near
        for j, (d, x, wd, rock_h, tree_h) in enumerate(sorted(o["islands"], key=lambda v: -v[0])):
            p = p_far(d)
            wid = max(8, int(wd / p))
            img = art.island(wid, s + 100 + j, L, d, max(2, int(rock_h / p)), max(3, int(tree_h / p)),
                             side=1 if x < (L.sun_x - 0.5) * 2000 else -1, cliff=(j % 3 == 1))
            layers.append(Layer(img, d, p, 0, img.height, name=f"isle{j}", xoff=x))
        for d, a in o["mist"]:
            p = p_far(d)
            wid = int((W + 400) * (Z1 + d) / F / p)
            img = art.mist(wid, 40, s + 300 + d, L.haze, a)
            layers.append(Layer(img, d - 50, p, wid / 2, 34, refl=False, name="mist"))
        for j, (kind, side, d, a, b, top) in enumerate(o["shores"]):
            p = p_far(d)
            if kind == "forest":
                wid = int((b - a) / p)
                hgt = max(10, int(top / p) + 8)
                img = art.shore_forest(wid, hgt, s + 400 + j, L, d, side=side,
                                       tree_h=max(4, int(top * 0.6 / p)), rock_h=max(3, int(top * 0.3 / p)))
                layers.append(Layer(img, d, p, 0, hgt, name=f"forest{j}", xoff=a))
            else:
                wid = int(b / p)
                hgt = int(top / p * 1.12)
                img = art.cliff(wid, hgt, side, s + 500 + j, L, d, face_frac=0.55, top_frac=0.08,
                                tree_h=max(5, int(55 / p)))
                face_col = wid * 0.55
                xoff = (a - face_col * p) if side < 0 else (a - (wid - face_col) * p)
                layers.append(Layer(img, d, p, 0, hgt, name=f"cliff{j}", xoff=xoff))
        # the near shore: two granite whalebacks (Cal's and Brody's), the foreground shelf and the white pine
        rngs = rng0(s + 700)
        imgA, topA = art.whaleback(190, 72, s + 701, L, [(95, 74, 82, 48), (40, 76, 38, 24), (150, 76, 40, 30)])
        imgB, topB = art.whaleback(170, 64, s + 702, L, [(80, 66, 72, 44), (135, 68, 36, 22)])
        self.rockA = Layer(imgA, 0, 1.0, 155, 72, name="rockA")
        self.rockB = Layer(imgB, 70, 1.0, 50, 64, name="rockB")
        self.tuftsA = art.grass_tufts(190, 72, topA, s + 703, 12)
        self.tuftsB = art.grass_tufts(170, 64, topB, s + 704, 10)
        self.topA, self.topB = topA, topB
        fl, ftl = art.fore_shelf(420, 64, s + 705, L, boulders=4, base=24, amp=10)
        fl = _with_trees(fl, L, s + 707, [(250, 0.7), (285, 0.55), (318, 0.62), (230, 0.5), (350, 0.45),
                                          (380, 0.6), (402, 0.5), (190, 0.4)], 150)
        self.shelf = Layer(fl, -250, 1.0, 420, fl.height, refl=True, name="foreL", xoff=-180)
        self.tuftsF = art.grass_tufts(420, 64, ftl, s + 709, 20)
        self.tuftsF_shifted = [(x, y + int(150 * 1.2), b) for x, y, b in self.tuftsF]
        fr, frt = art.fore_shelf(420, 64, s + 711, L, boulders=4, base=22, amp=10)
        self.foreR = Layer(fr, -250, 1.0, 0, fr.height, refl=True, name="foreR", xoff=160)
        self.tuftsR = art.grass_tufts(420, 64, frt, s + 712, 20)
        pine = art.white_pine(420, s + 706, L, lean=-1)
        self.pine = Layer(pine, -252, 1.0, int(pine.width * 0.70), pine.height, refl=True, name="pine", xoff=245)
        self.pine.ry = pine.height + 34
        self.layers = layers
        # characters (canonical rear views)
        self.cal = Image.fromarray(WR.base("cal"))
        self.bro = Image.fromarray(WR.base("brody"))
        self.calX, self.broX = -60.0, 30.0

    # ---------------------------------------------------------------- per-frame pieces
    def sky_frame(self, t):
        img = self.sky.copy()
        for cl, spd in ((self.cloud_hi, 2.2), (self.cloud_lo, 4.0)):
            off = (t * spd) % W
            img.alpha_composite(cl.crop((int(W - off), 0, int(W - off) + W, HOR)), (0, 0))
        return img

    def char_layer(self, who, t):
        spr = self.cal if who == "cal" else self.bro
        a = np.asarray(spr).copy()
        h = a.shape[0]
        per = 3.6 if who == "cal" else 4.1
        breath = 1 if math.sin(2 * math.pi * t / per + (0 if who == "cal" else 1.7)) > 0.35 else 0
        if breath:                                          # chest/shoulders rise a pixel
            cut = int(h * 0.55)
            top = a[:cut].copy()
            a[:cut] = 0
            a[:cut - 1] = top[1:]
            a[cut - 1] = np.where(top[-1:, :, 3:4] > 0, top[-1], a[cut - 1])[0] if False else a[cut - 1]
            a[cut - 1] = np.where(a[cut - 1][:, 3:4] > 0, a[cut - 1], a[cut])
        return Image.fromarray(a)

    def draw_char(self, canvas, who, t, cam):
        if who == "cal":
            X, d, top, rock = self.calX, 0.0, self.topA, self.rockA
        else:
            X, d, top, rock = self.broX, 70.0, self.topB, self.rockB
        col = int(rock.cx + X / rock.p)
        footY = (rock.ry - top[col]) * rock.p - 2           # stands on the rock top
        shift = 1.2 * math.sin(2 * math.pi * t / 7.5 + (0 if who == "cal" else 2.0))   # weight shift
        img = self.char_layer(who, t)
        L = Layer(img, d, 1.0, img.width / 2, img.height, refl=False, xoff=X + shift)
        L.ry = img.height - 0
        k = F / (cam.Z + d)
        s, sx0, sy0 = place(L, cam)
        sy0 -= footY * k
        blit(canvas, img, s, sx0, sy0)
        # rod: from his hands (in front of him, hidden) up and out over the water; line drifting to the lake
        side = -1 if who == "cal" else 1
        adj = 0.5 + 0.5 * math.sin(2 * math.pi * (t / (9.0 if who == "cal" else 11.0)) + (0.6 if who == "cal" else 2.4))
        hand = (X + shift + side * 26, footY + 62, d + 8)
        tip = (X + shift + side * (60 + 10 * adj), footY + 140 + 14 * adj, d + 230)
        lake = (X + side * 90, 0, d + 700)

        def pr(p3):
            kk = F / (cam.Z + p3[2])
            return (W / 2 + (p3[0] - cam.X) * kk, HOR - (p3[1] - cam.Y) * kk)

        dr = ImageDraw.Draw(canvas, "RGBA")
        a, b, c = pr(hand), pr(tip), pr(lake)
        rodw = max(1, int(round(2.2 * k)))
        dr.line([a, b], fill=(26, 20, 22, 255), width=rodw)
        dr.line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], fill=(255, 196, 130, 150), width=1)   # warm glint along the blank
        pts = []
        for i in range(13):                                  # the line: a soft sag from tip to the water
            u = i / 12
            x = b[0] + (c[0] - b[0]) * u
            y = b[1] + (c[1] - b[1]) * u + math.sin(math.pi * u) * 10 * k
            pts.append((x, y))
        dr.line(pts, fill=(255, 226, 190, 110), width=1)

    def draw_tufts(self, canvas, rock, tufts, cam, t):
        k = F / (cam.Z + rock.d)
        s, sx0, sy0 = place(rock, cam)
        dr = ImageDraw.Draw(canvas, "RGBA")
        for x, y, blades in tufts:
            bx, by = sx0 + x * s, sy0 + y * s
            for i, (lean, ln, col) in enumerate(blades):
                sw = math.sin(t * 1.7 + x * 0.21 + i) * 1.3
                dr.line([(bx + i * 0.6 * s, by), (bx + (i * 0.6 + lean + sw) * s, by - ln * s)], fill=col + (255,),
                        width=max(1, int(s * 0.9)))

    def birds(self, canvas, t):
        dr = ImageDraw.Draw(canvas, "RGBA")
        r = rng0(self.o["seed"] + 900)
        for i in range(7):
            x0, y0, sp, ph = r.uniform(-120, 300), r.uniform(HOR - 190, HOR - 60), r.uniform(9, 14), r.uniform(0, 6)
            x = x0 + t * sp + (i % 3) * 9
            y = y0 + math.sin(t * 0.6 + ph) * 3 + (i % 3) * 4
            flap = math.sin(t * 7 + ph) > 0
            c = (54, 34, 58, 230)
            if flap:
                dr.line([(x - 2, y - 1), (x, y), (x + 2, y - 1)], fill=c)
            else:
                dr.line([(x - 2, y + 1), (x, y), (x + 2, y + 1)], fill=c)

    # ---------------------------------------------------------------- the lake
    def water(self, canvas, refl, cam, t):
        ys = np.arange(HOR + 1, H, dtype=np.float32)
        dy = ys - HOR
        dist = cam.Y * F / dy                                 # how far away each row of water is
        xs = np.arange(W, dtype=np.float32)
        amp = np.clip(dy / 70.0, 0.4, 4.0)
        ph = dist[:, None] * 0.05 - t * 1.8
        mx = xs[None, :] + amp[:, None] * (np.sin(ph + xs[None, :] * 0.015) * 0.8 + np.sin(ph * 2.3 + 1.1) * 0.5)
        my = ys[:, None] + np.sin(ph * 1.7) * np.clip(dy / 160, 0.2, 1.6)[:, None] + 0 * xs[None, :]
        r = np.asarray(refl.convert("RGB"))
        rw = cv2.remap(r, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)
        rw = rw.astype(np.float32)
        fres = np.clip(0.94 - dy / 560.0, 0.28, 0.94)[:, None, None]
        deep = np.array(self.look.water_deep, np.float32)
        col = rw * fres + deep * (1 - fres)
        # ripple highlights and sun glitter, tied to real lake coordinates so they shrink with distance
        wx = cam.X + (xs[None, :] - W / 2) * dist[:, None] / F
        wz = dist[:, None] + 0 * xs[None, :]
        n = _NOISE
        u = (wx * 0.05 + 0 * ys[:, None]) % 256
        v = (ys[:, None] * 0.55 + 0 * xs[None, :] + np.log(wz) * 30 - t * 6) % 256
        nv = cv2.remap(n, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        sunx = W * self.look.sun_x
        width = 4 + dy * 0.13
        g = np.exp(-((xs[None, :] - sunx) / width[:, None]) ** 2)
        su = (xs[None, :] * 0.34 + wx * 0.004) % 512
        sv = (ys[:, None] * 1.0 + math.floor(t * 7) * 53 + 0 * xs[None, :]) % 512
        sp = cv2.remap(_SPARK, su.astype(np.float32), sv.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)
        spark = (sp > (1.0 - 0.13 * g * np.clip(1.4 - dy / 400, 0.2, 1)[:, None])) & (g > 0.05)
        glint = np.array((255, 226, 160), np.float32)
        col = np.where(spark[..., None], col * 0.15 + glint * 0.85, col)
        col = col + (np.array((255, 190, 120), np.float32) - col) * (g * 0.22)[..., None]
        line = (nv > 0.78)
        col = np.where(line[..., None], col * 0.9 + np.array((250, 180, 150), np.float32) * 0.1, col)
        dk = (nv < 0.18)
        col = np.where(dk[..., None], col * 0.86, col)
        col = np.clip(col, 0, 255).astype(np.uint8)
        a = np.asarray(canvas).copy()
        a[HOR + 1:, :, :3] = col
        a[HOR + 1:, :, 3] = 255
        return Image.fromarray(a)

    # ---------------------------------------------------------------- one frame
    def frame(self, t):
        cam = cam_at(t)
        sky = self.sky_frame(t)
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        canvas.alpha_composite(sky, (0, 0))
        self.birds(canvas, t)
        # reflection buffer: mirrored sky, then every lake-standing layer mirrored, far to near
        refl = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        sk = np.asarray(canvas)[:HOR + 1][::-1]
        ra = np.asarray(refl).copy()
        n = min(H - HOR, sk.shape[0])
        ra[HOR:HOR + n] = sk[:n]
        ra[HOR + n:] = sk[n - 1]
        refl = Image.fromarray(ra)
        order = sorted(self.layers + [self.rockB, self.rockA], key=lambda L: -L.d)
        for L in (self.pine, self.shelf, self.foreR):
            draw_layer(refl, L, cam, t, flip=True)
        for L in order:
            if L.refl:
                draw_layer(refl, L, cam, t, flip=True)
        canvas = self.water(canvas, refl, cam, t)
        for L in order:
            draw_layer(canvas, L, cam, t)
            if L is self.rockB:
                self.draw_tufts(canvas, self.rockB, self.tuftsB, cam, t)
                self.draw_char(canvas, "bro", t, cam)
            if L is self.rockA:
                self.draw_tufts(canvas, self.rockA, self.tuftsA, cam, t)
                self.draw_char(canvas, "cal", t, cam)
        draw_layer(canvas, self.pine, cam, t)
        for Lf, tf in ((self.shelf, self.tuftsF_shifted), (self.foreR, self.tuftsR)):
            draw_layer(canvas, Lf, cam, t)
            if cam.Z + Lf.d > 40:
                self.draw_tufts(canvas, Lf, tf, cam, t)
        return canvas


_NOISE = None


def _with_trees(img, look, seed, trees, tree_h):
    """Add spruce standing on a foreground rock: (x, height factor) list. Grows the canvas upward."""
    a = np.asarray(img)
    top = np.argmax(a[..., 3] > 0, 0)
    extra = int(tree_h * 1.2)
    h, w = a.shape[:2]
    out = np.zeros((h + extra, w, 4), np.uint8)
    out[extra:] = a
    m = np.zeros((h + extra, w), bool)
    r = rng0(seed)
    for x, f in trees:
        art.plant(m, art.spruce(int(tree_h * f / 0.62 * 0.9), int(r.integers(1e9)), w_ratio=0.34), x, top[x] + extra + 3)
    rgb = out[..., :3].astype(np.float32)
    rgb[m] = look.tree
    rgb = art.rim(rgb, np.where(m | (out[..., 3] > 0), 255, 0), look.rim, 1, top=0.5, sidek=0.25)
    al = np.where(m, 255, out[..., 3])
    return to_img(rgb, al)



def _init_noise():
    global _NOISE
    n = fbm2(256, 256, 4242, scale=6, octaves=3)
    n = (n - n.min()) / (n.max() - n.min())
    n = cv2.resize(n, (256, 256))
    _NOISE = n.astype(np.float32)


_init_noise()
_SPARK = rng0(77).random((512, 512)).astype(np.float32)

FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 58)


def caption(img):
    d = ImageDraw.Draw(img)
    words, lines, cur = CAPTION.split(), [], ""
    for w_ in words:
        nx = (cur + " " + w_).strip()
        if FONT.getlength(nx) <= 900:
            cur = nx
        else:
            lines.append(cur)
            cur = w_
    lines.append(cur)
    y = 190
    shadow = Image.new("RGBA", img.size)
    sd = ImageDraw.Draw(shadow)
    for i, l in enumerate(lines):
        x = 540 - FONT.getlength(l) / 2
        sd.text((x, y + i * 74 + 4), l, font=FONT, fill=(20, 10, 30, 170))
    from PIL import ImageFilter
    shadow = shadow.filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(shadow)
    for i, l in enumerate(lines):
        x = 540 - FONT.getlength(l) / 2
        d.text((x, y + i * 74), l, font=FONT, fill=(255, 255, 255, 255))
    return img


def final(world, t):
    c = world.frame(t)
    big = c.resize((W * 2, H * 2), Image.NEAREST)
    return caption(big).convert("RGB")


if __name__ == "__main__":
    os.makedirs("/tmp/e2", exist_ok=True)
    if "--options" in sys.argv:
        for key in "ABC":
            w = World(key)
            a, b = final(w, 0.0), final(w, DUR)
            s = Image.new("RGB", (2160 + 40, 1920), (12, 12, 14))
            s.paste(a, (0, 0))
            s.paste(b, (1080 + 40, 0))
            s.save(f"/tmp/e2/gta_opt_{key}.png")
            print(key, flush=True)
    elif "--still" in sys.argv:
        key = sys.argv[sys.argv.index("--opt") + 1]
        w = World(key)
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        ims = [final(w, t).resize((540, 960)) for t in ts]
        s = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims):
            s.paste(im, (540 * i, 0))
        s.save("/tmp/e2/gta_still.png")
        print("ok")
