"""FISHWAY environment library - painted pixel-art river worlds, reusable for every reel.

    from envlib import RiverWorld
    world = RiverWorld(width=420, tod="dawn")      # tod: dawn | day | dusk | night | snow
    frame = world.render(t)                         # RGBA world image at time t (seconds)
    world.place(frame, sprite, x, t)                # character on the bank, lit + shadowed

What makes it look painted rather than generated:
  * depth by atmospheric perspective: 2 ridges + 2 conifer rows, each lighter/bluer with
    distance, conifers shaded on the sun side with 1 px rim light;
  * water is a REAL reflection of the sky/forest (mirrored, row-displaced by ripples,
    tinted and darkened with depth) plus current streaks and sun glints in the sun column;
  * light: sun disc + halo, soft god rays, warm rim light and long cast shadows on characters;
  * life: swaying grass/bush sprites from the master sheet in the foreground, drifting mist,
    snowfall (snow tod), birds, a leaping steelhead (see Steelhead).
Everything is drawn on the 270x480 game-pixel grid used by pixelstudio.
"""
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from pixelstudio import CH, BAYER, sprite, tint

HORIZON = 236            # far bank / waterline
BANK_Y = 386             # where characters' feet sit

TOD = {
    "dawn":  dict(expose=0.92, sky=[(0, (24, 30, 66)), (.25, (74, 62, 112)), (.40, (210, 124, 112)), (.49, (250, 186, 126))],
                  sun=(300, 176, 14, (255, 236, 186)), ridge=[(120, 92, 136), (78, 62, 102)],
                  pine=[(58, 56, 92), (30, 36, 52)], rim=(255, 186, 130), water=(46, 70, 104),
                  bank=(54, 46, 40), light=(255, 170, 120), light_amt=.12, rays=True, mist=60),
    "day":   dict(expose=1.0, sky=[(0, (80, 140, 206)), (.35, (130, 186, 228)), (.49, (206, 228, 238))],
                  sun=(220, 70, 12, (255, 252, 230)), ridge=[(150, 178, 196), (104, 136, 150)],
                  pine=[(64, 104, 96), (32, 66, 52)], rim=(255, 246, 210), water=(54, 104, 128),
                  bank=(92, 80, 62), light=(255, 248, 230), light_amt=.04, rays=False, mist=0),
    "dusk":  dict(expose=0.84, sky=[(0, (34, 26, 64)), (.28, (120, 56, 98)), (.42, (236, 112, 74)), (.49, (255, 170, 90))],
                  sun=(90, 196, 16, (255, 196, 120)), ridge=[(122, 70, 104), (74, 44, 76)],
                  pine=[(54, 38, 70), (26, 22, 40)], rim=(255, 150, 90), water=(52, 50, 86),
                  bank=(48, 38, 38), light=(255, 140, 90), light_amt=.16, rays=True, mist=30),
    "night": dict(expose=0.58, sky=[(0, (6, 10, 22)), (.35, (14, 22, 44)), (.49, (26, 38, 62))],
                  sun=(70, 96, 8, (226, 232, 240)), ridge=[(30, 40, 62), (20, 28, 46)],
                  pine=[(18, 26, 40), (10, 14, 24)], rim=(160, 180, 220), water=(16, 26, 44),
                  bank=(22, 22, 26), light=(110, 130, 180), light_amt=.30, rays=False, mist=40),
    "snow":  dict(expose=0.98, sky=[(0, (92, 104, 124)), (.30, (148, 158, 174)), (.49, (190, 198, 206))],
                  sun=(200, 90, 0, (230, 232, 236)), ridge=[(150, 160, 176), (118, 130, 146)],
                  pine=[(52, 66, 70), (28, 40, 44)], rim=(236, 240, 246), water=(36, 52, 66),
                  bank=(150, 150, 152), light=(220, 228, 236), light_amt=.10, rays=False, mist=50),
}


def dither_grad(w, h, stops, levels=9.0):
    ys = np.linspace(0, 1, h)[:, None]
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], np.float32)
    out = np.stack([np.interp(ys, pos, cols[:, c]).repeat(w, 1) for c in range(3)], -1)
    thr = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    return np.floor(out / levels + thr) * levels


def conifer(h, base_col, light_col, sun_right=True):
    """One pixel conifer: tiered silhouette, dark side / lit side, 1 px rim on the sun side."""
    w = int(h * 0.55) | 1
    img = Image.new("RGBA", (w, h + 3), (0, 0, 0, 0))
    px = img.load()
    cx = w // 2
    for y in range(h):
        tier = (y % 7) / 7.0
        half = int((y / h) * (w / 2) * (0.55 + 0.45 * tier)) + 1
        for x in range(cx - half, cx + half + 1):
            if 0 <= x < w:
                lit = (x > cx) == sun_right
                c = light_col if lit else base_col
                if (x == cx + half and sun_right) or (x == cx - half and not sun_right):
                    c = tuple(min(255, v + 26) for v in light_col)   # rim
                px[x, y] = c + (255,)
    for y in range(h, h + 3):                                          # trunk
        px[cx, y] = (40, 30, 26, 255)
    return img


def sway(img, t, amp=1.5, speed=1.4, phase=0.0):
    """Bend a vegetation sprite: top rows shift sideways most, roots stay put (integer px)."""
    a = np.array(img)
    out = np.zeros_like(a)
    h = a.shape[0]
    for y in range(h):
        dx = int(round(amp * (1 - y / h) ** 1.5 * np.sin(t * speed + phase)))
        out[y] = np.roll(a[y], dx, axis=0)
    return Image.fromarray(out)


class RiverWorld:
    """Composition options (environment library v2):
        horizon   y of the far bank (lower = more sky, higher = more water)
        bank_y    where characters on the near bank stand
        water     "riffle" (current seam, broken reflection) | "glassy" (slow pool, clear reflection)
        bank      "gravel" | "grass" | "snow"
        far       "pines" | "cedars" (taller, denser far bank) | "hills" (open, low treeline)
        props     list of (sprite_name, x, y, flip) dressing the near bank / water
        boulders  list of (x, y, r) mid-river rocks with foam
        weather   None | "fog" | "rain" | "snow"
    """

    def __init__(self, width=420, tod="dawn", seed=1, horizon=HORIZON, bank_y=BANK_Y, water="riffle",
                 bank="gravel", far="pines", props=(), boulders=(), weather=None):
        self.w, self.tod, self.p = width, tod, TOD[tod]
        self.rng = np.random.default_rng(seed)
        self.horizon, self.bank_y = horizon, bank_y
        self.water_mode, self.bank_kind, self.far = water, ("snow" if tod == "snow" else bank), far
        self.props, self.boulders, self.weather = list(props), list(boulders), weather
        self.back = self._build_back()          # everything above the waterline
        self.bank = self._build_bank()
        self.mist = self._mist_tex()
        # foreground clusters at the left and right edges only (frames the shot, keeps the middle clear)
        xs = [-14, 18, 52, width - 120, width - 84, width - 50, width - 18]
        self.fg = [(x, self.rng.random() * 6, n) for x, n in
                   zip(xs, ["env_bush", "env_grass", "env_grass", "env_grass", "env_bush", "env_grass", "env_bush"])]

    # ---------- static layers
    def _build_back(self):
        p, w = self.p, self.w
        a = dither_grad(w, self.horizon, p["sky"])
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        if self.tod == "night":                                         # stars
            for _ in range(70):
                d.point((self.rng.integers(0, w), self.rng.integers(0, 150)), fill=(220, 226, 240, 200))
        sx, sy, sr, sc = p["sun"]
        if sr:
            for r, al in [(sr * 4, 26), (sr * 2.4, 50), (sr * 1.5, 90)]:
                d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=sc + (al,))
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=sc + (255,))
        if self.tod not in ("night", "snow"):                           # pixel clouds
            n = gaussian_filter(self.rng.random((70, w)), (4, 40))          # long, flat cloud banks
            n = (n - n.min()) / (n.max() - n.min())
            n *= np.exp(-((np.arange(70) - 35) / 20.0) ** 2)[:, None]       # thicker mid-band
            lit = tuple(min(255, v + 36) for v in p["sky"][-1][1])
            body = tuple(int(v * 0.85 + 30) for v in p["sky"][1][1])
            cl = np.zeros((70, w, 4), np.uint8)
            cl[..., :3] = np.where((n > 0.62)[..., None], lit, body)       # lit tops, darker bellies
            cl[..., 3] = ((n > 0.48) * 110 + (n > 0.62) * 90).astype(np.uint8)
            img.alpha_composite(Image.fromarray(cl), (0, 50))
        H = self.horizon
        ridge = [(p["ridge"][0], H - 40, 14), (p["ridge"][1], H - 26, 10)]
        if self.far == "hills":
            ridge = [(p["ridge"][0], H - 30, 22), (p["ridge"][1], H - 14, 8)]
        for i, (col, base, amp) in enumerate(ridge):
            pts = [(0, self.horizon)] + [(x, base + amp * np.sin(x / (40 + i * 17) + i) + 5 * np.sin(x / 9 + i))
                                    for x in range(0, w + 1, 3)] + [(w, self.horizon)]
            d.polygon(pts, fill=col + (255,))
        sun_right = p["sun"][0] > w / 2
        sizes = {"pines": (22, 34), "cedars": (34, 52), "hills": (10, 16)}[self.far]
        for row, (dark, light), h0 in [(0, (p["pine"][0], tuple(min(255, v + 18) for v in p["pine"][0])), sizes[0]),
                                       (1, (p["pine"][1], tuple(min(255, v + 22) for v in p["pine"][1])), sizes[1])]:
            x = -10
            while x < w + 10:
                h = int(h0 + self.rng.integers(-6, 9))
                tr = conifer(h, dark, light, sun_right)
                img.alpha_composite(tr, (int(x), self.horizon - h - 1 + row * 2))
                gap = (14, 30) if self.far == "hills" else ((5, 11) if row else (6, 13))
                x += self.rng.integers(*gap)
        if self.tod == "snow":                                          # snow caps on the far bank
            for x in range(0, w, 2):
                d.point((x, self.horizon - 1), fill=(236, 238, 242, 255))
        return img

    def _build_bank(self):
        p, w = self.p, self.w
        h = CH - (self.bank_y - 14)
        if self.bank_kind == "grass":
            p = dict(p, bank=tuple(int(v * self.p["expose"]) for v in (58, 66, 40)))
        top = tuple(min(255, v + 18) for v in p["bank"])
        a = dither_grad(w, h, [(0, top), (0.15, p["bank"]), (1, tuple(int(v * 0.55) for v in p["bank"]))], 6)
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        if self.bank_kind == "grass":                                     # grassy bank: green tufts
            for _ in range(500):
                x, y = self.rng.integers(0, w), self.rng.integers(2, h)
                g = (int(46 + self.rng.integers(0, 30)), int(70 + self.rng.integers(0, 40)), 38)
                g = tuple(int(v * self.p["expose"]) for v in g)
                d.line([x, y, x + self.rng.integers(-1, 2), y - self.rng.integers(2, 5)], fill=g)
        for _ in range({"snow": 60, "grass": 70}.get(self.bank_kind, 260)):  # pebbles with a lit top edge
            x, y = self.rng.integers(0, w), self.rng.integers(6, h)
            s = self.rng.integers(1, 4)
            k = self.rng.uniform(0.8, 1.2)
            c = tuple(min(255, int(v * k)) for v in p["bank"])
            d.ellipse([x, y, x + s + 1, y + s], fill=c)
            d.point((x + 1, y), fill=tuple(min(255, v + 30) for v in c))
        d.line([0, 0, w, 0], fill=tuple(min(255, v + 40) for v in p["bank"]))   # wet edge highlight
        if self.tod == "snow":
            for _ in range(400):
                d.point((self.rng.integers(0, w), self.rng.integers(0, h)), fill=(240, 242, 246))
        rock = tint(sprite("env_rock"), p["light"], p["light_amt"])
        if not self.props:                                                # default dressing
            img.alpha_composite(rock, (int(w * 0.05), 22))
            img.alpha_composite(rock.transpose(Image.FLIP_LEFT_RIGHT), (int(w * 0.80), 40))
        return img

    def _dress(self, img):
        """Props on the near bank / far bank (trees, logs, rocks), graded to the scene."""
        for name, x, y, flip in self.props:
            s = sprite(name)
            s = s.transpose(Image.FLIP_LEFT_RIGHT) if flip else s
            s = tint(s, self.p["light"], self.p["light_amt"])
            a = np.array(s)
            a[..., :3] = (a[..., :3] * self.p["expose"]).astype(np.uint8)
            img.alpha_composite(Image.fromarray(a), (int(x), int(y - s.height)))

    def _boulders(self, img, t):
        """Mid-river rocks: the sheet's rock sprite, half submerged and wet-darkened, with a foam
        pillow upstream and a white tail downstream (current flows right -> left)."""
        rock = np.array(tint(sprite("env_rock"), self.p["light"], self.p["light_amt"]))
        d = ImageDraw.Draw(img, "RGBA")
        for x, y, keep in self.boulders:
            r = rock[: int(rock.shape[0] * keep / 10)].copy()
            r[..., :3] = (r[..., :3] * 0.62 * self.p["expose"]).astype(np.uint8)
            ri = Image.fromarray(r)
            img.alpha_composite(ri, (int(x - ri.width / 2), int(y - ri.height)))
            hw = ri.width / 2
            for k in range(7):
                u = (t * 1.4 + k / 7) % 1
                yy = y - 1 + (k % 3) * 2
                d.line([x - hw - u * 40, yy, x - hw - u * 40 + 7, yy], fill=(236, 240, 242, int(210 * (1 - u))))
            d.arc([x + hw - 6, y - 4, x + hw + 4, y + 2], 270, 90, fill=(244, 246, 248, 230))
            d.line([x - hw, y, x + hw, y], fill=(236, 242, 246, 200))

    def _mist_tex(self):
        n = gaussian_filter(self.rng.random((70, self.w * 2)), (5, 20))
        n = (n - n.min()) / (n.max() - n.min())
        band = np.exp(-((np.arange(70) - 34) / 18.0) ** 2)[:, None]
        return np.clip((n - 0.38) * 2.4, 0, 1) * band * self.p["mist"]

    # ---------- per-frame
    def water(self, t):
        p, w = self.p, self.w
        glassy = self.water_mode == "glassy"
        depth = self.bank_y - 14 - self.horizon
        src = np.array(self.back.convert("RGB")).astype(np.float32)[::-1]   # mirror
        src = np.concatenate([src, np.repeat(src[-1:], max(0, depth - len(src)), 0)])[:depth]
        rows = np.arange(depth)
        out = np.empty((depth, w, 3), np.float32)
        for y in rows:                                                  # ripple displacement grows with distance from horizon
            k = y / depth
            amp = (0.6 + 1.8 * k) if glassy else (2 + 7 * k)
            dx = int(round(amp * np.sin(y * 0.6 - t * (1.4 if glassy else 2.6))
                           + 3 * k * np.sin(y * 0.21 + t * 1.3) * (0.3 if glassy else 1)))
            out[y] = np.roll(src[y], dx, axis=0)
        if glassy:                                                      # slow pool: clear, deep reflection
            fade = (0.62 - 0.36 * (rows / depth))[:, None, None]
        else:                                                           # broken river reflection
            fade = (0.40 - 0.28 * (rows / depth))[:, None, None]
        out = out * fade + np.array(p["water"]) * (1 - fade)
        img = Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        sx = p["sun"][0]
        for i in range(40 if glassy else 90):                           # current streaks + sun glints
            y = (i * 37) % depth
            x = (i * 53 + t * (10 + i % 7 * 3) * (0.4 if glassy else 1)) % w
            near_sun = abs(x - sx) < 18 + y * 0.25 and p["sun"][2]
            if near_sun and (int(t * 6 + i) % 3):
                d.line([x, y, x + 2 + i % 3, y], fill=p["sun"][3] + (200,))
            elif i % 3 == 0:
                d.line([x, y, x + 3 + i % 5, y], fill=tuple(min(255, v + 34) for v in p["water"]) + (90,))
        if not glassy:   # the current seam: fast white riffle lines flowing downstream (right to left)
            for i in range(60):
                y = int(depth * 0.45 + (i * 7) % int(depth * 0.22) + 6 * np.sin(i))
                x = w - ((i * 47 + t * 70) % (w + 30))
                d.line([x, y, x + 5 + i % 6, y], fill=(232, 238, 240, 140))
        d.line([0, 0, w, 0], fill=tuple(int(v * 0.6) for v in p["pine"][1]) + (255,))   # contact line
        return img

    def render(self, t, snow=None):
        img = Image.new("RGBA", (self.w, CH))
        img.alpha_composite(self.back, (0, 0))
        img.alpha_composite(self.water(t), (0, self.horizon))
        if self.p["mist"]:
            off = int(t * 4) % self.w
            a = np.roll(self.mist, -off, axis=1)[:, : self.w]
            layer = np.zeros(a.shape + (4,), np.uint8)
            layer[..., :3] = tuple(min(255, v + 60) for v in self.p["ridge"][0])
            layer[..., 3] = a.astype(np.uint8)
            img.alpha_composite(Image.fromarray(layer), (0, self.horizon - 40))
        if self.p["rays"]:
            self._rays(img, t)
        if self.boulders:
            self._boulders(img, t)
        img.alpha_composite(self.bank, (0, self.bank_y - 14))
        if self.props:
            self._dress(img)
        if self.tod == "snow" or snow or self.weather == "snow":
            self._snow(img, t)
        if self.weather == "rain":
            self._rain(img, t)
        if self.weather == "fog":
            self._fog(img)
        return img

    def _rain(self, img, t):
        d = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(8)
        for i in range(180):
            x0, y0 = rng.uniform(0, self.w), rng.uniform(0, CH)
            y = (y0 + t * 260) % CH
            x = (x0 - t * 40 - y * 0.15) % self.w
            d.line([x, y, x - 1, y + 5], fill=(200, 212, 226, 120))
        for i in range(24):                                              # rain rings on the water
            age = (t * 1.7 + i * 0.37) % 1
            cx = (i * 71) % self.w
            cy = self.horizon + 8 + (i * 29) % max(8, self.bank_y - 30 - self.horizon)
            r = 1 + age * 5
            d.ellipse([cx - r, cy - r / 3, cx + r, cy + r / 3], outline=(220, 228, 236, int(150 * (1 - age))))

    def _fog(self, img):
        a = np.zeros((CH, self.w, 4), np.uint8)
        a[..., :3] = tuple(min(255, v + 70) for v in self.p["ridge"][0])
        prof = np.exp(-((np.arange(CH) - self.horizon) / 60.0) ** 2) * 120
        a[..., 3] = prof[:, None].astype(np.uint8)
        img.alpha_composite(Image.fromarray(a))

    def _rays(self, img, t):
        layer = Image.new("RGBA", img.size)
        d = ImageDraw.Draw(layer)
        sx, sy = self.p["sun"][0], self.p["sun"][1]
        for k in range(5):
            ang = -0.9 + k * 0.42 + 0.03 * np.sin(t * 0.5 + k)
            ex, ey = sx + np.cos(ang + np.pi / 2) * 520, sy + np.sin(ang + np.pi / 2) * 520
            d.polygon([(sx, sy), (ex - 18, ey), (ex + 18, ey)], fill=self.p["sun"][3] + (14,))
        img.alpha_composite(layer)

    def _snow(self, img, t):
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(5)
        for i in range(160):
            x0, y0, sp = rng.uniform(0, self.w), rng.uniform(0, CH), rng.uniform(0.5, 1.4)
            x = (x0 + t * 12 * sp + 6 * np.sin(t + i)) % self.w
            y = (y0 + t * 30 * sp) % CH
            d.point((x, y), fill=(244, 246, 250))
            if sp > 1.1:
                d.point((x + 1, y), fill=(244, 246, 250))

    def foreground(self, img, t, cam_x=0, parallax=1.25):
        """Swaying grass/bush silhouettes along the bottom, moving faster than the world (depth)."""
        for i, (x, ph, name) in enumerate(self.fg):
            s = sway(tint(sprite(name), (12, 16, 18), 0.78), t, amp=1.6, phase=ph)
            xx = int(x - cam_x * (parallax - 1))
            img.alpha_composite(s, (xx, CH - s.height + 8))

    def place(self, img, spr, x, t=0, y=None, face_left=False):
        """Put a character on the bank: dawn/dusk grading, rim light on the sun side, cast shadow."""
        y = self.bank_y if y is None else y
        s = self.grade(spr.transpose(Image.FLIP_LEFT_RIGHT) if face_left else spr)
        sun_right = self.p["sun"][0] > self.w / 2
        # long soft shadow cast away from the sun
        sh = Image.new("RGBA", (s.width * 2, 10))
        ImageDraw.Draw(sh).ellipse([0, 2, s.width * 1.6, 8], fill=(0, 0, 0, 80))
        img.alpha_composite(sh, (int(x - s.width * (0.2 if sun_right else 1.4)), int(y - 6)))
        img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height)))

    def grade(self, s):
        """Scene lighting on a sprite: tint, exposure, rim light on the sun side."""
        s = tint(s, self.p["light"], self.p["light_amt"])
        a = np.array(s)
        a[..., :3] = (a[..., :3] * self.p["expose"]).astype(np.uint8)   # match scene exposure
        alpha = a[..., 3] > 0
        sun_right = self.p["sun"][0] > self.w / 2
        edge = alpha & ~np.roll(alpha, -1 if sun_right else 1, axis=1)   # silhouette edge facing the sun
        a[edge, :3] = (a[edge, :3] * 0.4 + np.array(self.p["rim"]) * 0.6).astype(np.uint8)
        return Image.fromarray(a)

    def place_wading(self, img, spr, x, t, waterline, feet_y, face_left=False):
        """Character standing in the river: legs below `waterline` are seen through the water
        (darkened, tinted, broken by ripples) and a ring of current wraps around the legs."""
        s = self.grade(spr.transpose(Image.FLIP_LEFT_RIGHT) if face_left else spr)
        a = np.array(s)
        top = int(feet_y - s.height)
        wl = int(waterline) - top
        if 0 < wl < a.shape[0]:
            sub = a[wl:]
            for r in range(sub.shape[0]):                                  # refraction wobble
                sub[r] = np.roll(sub[r], int(round(np.sin(t * 6 + r * 0.8) * (1 if r > 2 else 0))), axis=0)
            sub[..., :3] = (sub[..., :3] * 0.30 + np.array(self.p["water"]) * 0.70).astype(np.uint8)
            sub[..., 3] = (sub[..., 3] * 0.65).astype(np.uint8)
            sub[sub.shape[0] * 2 // 3:, 3] = 0                              # feet lost in the depth
            a[wl:] = sub
        img.alpha_composite(Image.fromarray(a), (int(x - s.width / 2), top))
        d = ImageDraw.Draw(img, "RGBA")
        hw = s.width * 0.32
        for k in range(3):                                                  # current wrapping the legs
            ph = (t * 1.6 + k / 3) % 1
            r = hw + ph * 14
            d.arc([x - r, waterline - 2 - ph * 2, x + r, waterline + 3 + ph * 2], 0, 180,
                  fill=(230, 238, 242, int(170 * (1 - ph))))
        d.line([x - hw, waterline, x + hw, waterline], fill=(236, 242, 246, 200))
        for k in range(4):                                                  # downstream wake (current flows left)
            u = ((t * 1.2 + k / 4) % 1)
            d.line([x - hw - u * 30, waterline + 1 + k, x - hw - u * 30 + 6, waterline + 1 + k],
                   fill=(230, 238, 242, int(150 * (1 - u))))


class Steelhead:
    """Original pixel steelhead (chrome body, pink lateral stripe, spotted back) + leap arc."""

    @staticmethod
    @lru_cache(None)
    def frame(bend=0):
        w, h = 50, 16
        img = Image.new("RGBA", (w, h))
        px = img.load()
        for x in range(w):
            u = x / (w - 1)
            thick = 6.6 * np.sin(np.pi * min(1, u * 1.15)) + (1.6 if u > 0.9 else 0)
            cy = h / 2 + bend * 2.2 * (u - 0.5) ** 2 * 4
            for y in range(h):
                dy = y - cy
                if abs(dy) <= thick:
                    if dy < -thick * 0.35:
                        c = (78, 98, 96)                                 # dark olive back
                    elif dy < thick * 0.15:
                        c = (214, 120, 128) if abs(dy + thick * 0.08) < 1 else (196, 206, 214)  # pink stripe
                    else:
                        c = (236, 240, 244)                              # silver belly
                    px[x, y] = c + (255,)
            if 0.15 < u < 0.85 and x % 3 == 0:
                yy = int(cy - thick * 0.6)
                if 0 <= yy < h:
                    px[x, yy] = (40, 46, 44, 255)                        # spots
        for y in range(2, 14):                                           # tail fin
            px[w - 1, y] = (120, 136, 136, 255)
        px[3, int(h / 2) - 1] = (20, 20, 20, 255)                        # eye
        return img

    @staticmethod
    def leap(img, t, x0, y0, dur=1.1, height=70, length=60):
        """Draw the fish at time t (0..dur) on a leap arc with spray at entry and exit."""
        if not 0 <= t <= dur:
            return
        u = t / dur
        x = x0 + length * u
        y = y0 - height * 4 * u * (1 - u)
        fr = Steelhead.frame(bend=int(np.sign(np.sin(u * 9))))
        ang = -40 + 80 * u                                               # nose up, then nose down
        fish = fr.rotate(-ang, expand=True, resample=Image.NEAREST)
        img.alpha_composite(fish, (int(x - fish.width / 2), int(y - fish.height / 2)))
        Steelhead.last = (x, y)
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(14):                                              # spray droplets
            for side, base in ((0, x0), (1, x0 + length)):
                age = (u if side == 0 else u - 0.85) * dur
                if 0 < age < 0.45:
                    a = k * 0.45
                    dx, dy = np.cos(a) * 14 * age * 3, -abs(np.sin(a)) * 22 * age * 3 + 40 * age ** 2 * 3
                    d.point((base + dx, y0 + dy), fill=(236, 244, 250, 220))


def birds(img, t, x0=150, y0=200, n=14, dark=(26, 24, 36)):
    """A flock flushing up and away from the tree line (2-frame wing flap, 2 px wings)."""
    d = ImageDraw.Draw(img)
    for k in range(n):
        x = x0 + (k % 7) * 22 - t * (40 + k * 6) + (k // 7) * 11
        y = y0 - t * (34 + k * 3) + (k % 4) * 7 + (k // 7) * 10
        flap = int(t * 12 + k) % 2
        d.line([x - 5, y - 3 * flap, x, y + 1, x + 5, y - 3 * flap], fill=dark, width=2)


def vwake(img, t, x0, y0, dx, dy, dur=1.2, colour=(225, 232, 236)):
    """A spooked fish bolting just under the surface: a moving bulge with a V-shaped wake."""
    if not 0 <= t <= dur:
        return
    d = ImageDraw.Draw(img, "RGBA")
    u = t / dur
    hx, hy = x0 + dx * u, y0 + dy * u
    fade = int(230 * (1 - u))
    for k in range(1, 12):                                           # long, bright wake arms
        bx, by = hx - dx * 0.05 * k, hy - dy * 0.05 * k
        spread = k * 2.2
        a = max(0, fade - k * 16)
        d.line([bx - spread, by + spread * 0.25, bx - spread + 3, by + spread * 0.25], fill=colour + (a,))
        d.line([bx + spread, by - spread * 0.25, bx + spread + 3, by - spread * 0.25], fill=colour + (a,))
    d.ellipse([hx - 4, hy - 2, hx + 4, hy + 2], fill=colour + (fade,))


def ring(img, cx, cy, age, max_r=24, life=1.6, colour=(240, 232, 222)):
    if 0 <= age < life:
        r = 3 + age / life * max_r
        ImageDraw.Draw(img, "RGBA").ellipse([cx - r, cy - r / 3, cx + r, cy + r / 3],
                                            outline=colour + (int(170 * (1 - age / life)),))



def hand_point(spr, facing_left=False):
    """Front-most hand pixel of a pose: outermost opaque pixel in the arm band (35-62% height)."""
    a = np.array(spr)[..., 3] > 0
    h = a.shape[0]
    band = a[int(h * 0.35): int(h * 0.62)]
    cols = np.where(band.any(0))[0]
    x = int(cols.min() if facing_left else cols.max())
    y = int(np.where(band[:, x])[0].mean()) + int(h * 0.35)
    return x, y


def fishing(img, spr, feet_x, t, beat, float_land=(230, 300), drift=50, y_feet=BANK_Y,
            facing_left=False, hooked_to=None):
    """Draw a rod in the character's hand + line + float through one cast cycle per `beat` s.
    Cycle: backswing (0-15%), forward cast (15-30%) with the float flying out, then drift.
    facing_left: character is flipped (rod points left). hooked_to=(x, y): fish on - the rod
    bends high and the line runs tight to that point instead of a float."""
    s_ = spr.transpose(Image.FLIP_LEFT_RIGHT) if facing_left else spr
    hx, hy = hand_point(s_, facing_left)
    ox = feet_x - s_.width / 2 + hx
    oy = y_feet - s_.height + hy
    sgn = -1 if facing_left else 1
    if hooked_to is not None:                                           # fish on: bent rod, tight line
        d = ImageDraw.Draw(img, "RGBA")
        L = 60
        pts = [(ox + sgn * np.cos(np.radians(75 - 40 * k)) * L * k, oy - np.sin(np.radians(75 - 40 * k)) * L * k)
               for k in np.linspace(0, 1, 6)]
        d.line(pts, fill=(44, 34, 30, 255), width=2)
        d.line([pts[-1], hooked_to], fill=(235, 235, 225, 230), width=1)
        return hooked_to
    u = (t % beat) / beat
    if u < 0.15:
        ang = np.radians(60 + 70 * u / 0.15)              # swing back over the shoulder
    elif u < 0.30:
        ang = np.radians(130 - 85 * (u - 0.15) / 0.15)    # whip forward
    else:
        ang = np.radians(45 + 3 * np.sin(t * 3))          # rest, tip nodding with the drift
    L = 64
    tip = (ox + sgn * np.cos(ang) * L, oy - np.sin(ang) * L)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(ox, oy), tip], fill=(44, 34, 30, 255), width=2)
    d.line([(ox + 1, oy - 1), (tip[0] + 1, tip[1])], fill=(120, 100, 84, 255), width=1)   # lit edge
    if facing_left:
        float_land = (float_land[0], float_land[1])
        drift = -drift
    fx0, fy0 = float_land
    if u < 0.30:                                          # float on the line near the tip / in flight
        k = max(0.0, (u - 0.15) / 0.15)
        fx = tip[0] + (fx0 - tip[0]) * k
        fy = tip[1] + 10 + (fy0 - tip[1] - 10) * k - 40 * np.sin(np.pi * k)
    else:
        k = (u - 0.30) / 0.70
        fx, fy = fx0 + drift * k, fy0 + np.sin(t * 5) * 0.8
    mx, my = (tip[0] + fx) / 2, max(tip[1], fy) + 6      # line with a little sag
    d.line([tip, (mx, my), (fx, fy)], fill=(225, 225, 215, 200), width=1)
    d.rectangle([fx - 1, fy - 5, fx + 1, fy - 2], fill=(232, 110, 96, 255))   # float tip
    d.rectangle([fx - 1, fy - 2, fx + 1, fy], fill=(243, 233, 210, 255))      # float body
    if u >= 0.30:
        d.ellipse([fx - 3, fy, fx + 3, fy + 1], outline=(220, 230, 235, 120))
    return (fx, fy)



def closeup(img, bust, cx, cy_bottom):
    """Close-up insert: a frameless expression bust from the sheet, shoulders leaving the bottom of
    a 2x camera window, so it renders at the same pixel density as the zoomed scene behind it."""
    img.alpha_composite(bust, (int(cx - bust.width / 2), int(cy_bottom - bust.height + 2)))
