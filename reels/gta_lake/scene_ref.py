"""FISHWAY | When Life Sounds Like GTA 6 - built from the owner's reference artwork (ref/reference_v1.png).

The reference is split into independent layers (ref_layers.py) and recomposed here for 9:16:
  * every layer sits at a distance; the lake and the grass are true ground planes (each row has its own distance),
    so pulling the camera back shrinks near rows more than far rows - real parallax, reflections stay aligned;
  * the sky is extended upward (same gradient, more clouds), the grass is extended downward (the reference's own
    grass, tiled with seams hidden), and the land/lake are extended sideways for the end of the pull-back;
  * clouds drift, the water ripples and glitters, the grass and pine sway, birds cross the sky;
  * Cal and Brody are separate transparent sprites cut from the reference, planted on the grass at fixed foot
    anchors, with breathing and weight shift; their rods and lines are separate and redrawn every frame.

Units: 'ref px' = pixels of the 1536 x 1024 reference. Output 1080 x 1920, 30 fps, 14 s.
  python3 reels/gta_lake/scene_ref.py --still 0 7 14 [--env] [--nochars]
  python3 reels/gta_lake/scene_ref.py --render
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from rig import Rig
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
LAY = os.path.join(D, "ref", "layers")
OUT = os.path.join(ROOT, "library", "reels", "gta_lake")

W, H = 1080, 1920
FPS, DUR = 30, 14.0
S0 = 0.703                                  # ref px -> output px at the start of the shot
HX, HY = 0.0, 411.0                         # the camera pivots on the left edge of the horizon (the pine side) ...
VX, VY = 0.0, 1130.0                        # ... so the pull-back reveals more lake and shore to the right
PULL = 0.42                                 # how far the camera pulls back (in units of the anglers' distance)
RISE = 34.0                                 # how much the camera rises (screen px at unit distance)
PAD = 300                                   # sideways extension of the lake and far layers (ref px)
GPAD = 700                                  # sideways extension of the grass (ref px)
SKY_UP = 1350                               # sky extension above the reference (ref px)
GROUND_DOWN = 1200                          # grass extension below the reference (ref px)
CAPTION = "When you're out fishing and the view sounds like the GTA 6 pause menu music"


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def dist_of_row(yr):
    """Relative distance from the start camera to the lake / ground plane seen at reference row yr
    (floored for the closest grass so the bottom of the frame never runs out of ground)."""
    return np.maximum(744.0 / np.maximum(np.asarray(yr, np.float64) - 388.0, 1.0), 0.85)


def load(name):
    a = cv2.imread(os.path.join(LAY, name + ".png"), cv2.IMREAD_UNCHANGED)
    return a[..., [2, 1, 0, 3]].astype(np.float32)          # RGBA float


def premul(a):
    out = a.copy()
    out[..., :3] *= a[..., 3:4] / 255.0
    return out


# ================================================================== building the extended layers (once)
def extend_sky(sky, clouds):
    h, w = sky.shape[:2]
    top = cv2.blur(sky[0:6, :, :3].mean(0)[None], (301, 1))[0]          # smooth: no streaks going up
    ext = np.zeros((SKY_UP, w, 4), np.float32)
    deep = np.array([46, 28, 82], np.float32)
    for i in range(SKY_UP):
        u = 1 - i / SKY_UP                                    # 1 at the very top, 0 next to the reference
        band = math.floor(u * 26) / 26                          # gentle pixel-art banding
        ext[i, :, :3] = top * (1 - band) + deep * band
    # soft checker dithering on band edges
    yy, xx = np.mgrid[0:SKY_UP, 0:w]
    ext[..., 3] = 255
    sky_e = np.concatenate([ext, sky], 0)
    cl_e = np.concatenate([np.zeros((SKY_UP, w, 4), np.float32), clouds], 0)
    # more clouds higher up: the reference's own clouds, re-placed, flipped and cooled (further from the sun)
    src = clouds[0:270]
    for (oy, ox, flip, tint) in [(SKY_UP - 520, -380, True, (0.86, 0.78, 0.96)), (SKY_UP - 980, 260, False, (0.78, 0.70, 0.95)),
                                 (SKY_UP - 1300, -150, True, (0.72, 0.64, 0.92))]:
        piece = src[:, ::-1] if flip else src
        piece = piece.copy()
        piece[..., :3] *= np.array(tint, np.float32)
        piece = np.roll(piece, ox, axis=1)
        y0 = max(0, oy)
        region = cl_e[y0:y0 + piece.shape[0]]
        m = piece[: region.shape[0], ..., 3:4] / 255.0
        region[:] = region * (1 - m) + piece[: region.shape[0]] * m
    return sky_e, cl_e


def pad_x(a, mode="reflect"):
    if mode == "reflect":
        return cv2.copyMakeBorder(a, 0, 0, PAD, PAD, cv2.BORDER_REFLECT)
    return cv2.copyMakeBorder(a, 0, 0, PAD, PAD, cv2.BORDER_CONSTANT, value=0)


def extend_ground(ground):
    """Grass below the reference: the reference's own grass band, tiled with random offsets and flips and blended
    seams; sideways: reflected on the left (behind the pine), fresh grass + a rock on the right."""
    h, w = ground.shape[:2]
    rng = np.random.default_rng(7)
    band = ground[922:1020, 0:1160].copy()                    # grass + flowers, no characters, no big rocks
    bh = band.shape[0]
    rows = [ground]
    acc = ground.copy()
    out = np.zeros((h + GROUND_DOWN, w, 4), np.float32)
    out[:h] = ground
    y = h - 24
    while y < h + GROUND_DOWN:
        strip = np.zeros((bh, w, 4), np.float32)
        x = -int(rng.integers(0, 400))
        while x < w:
            seg = band[:, ::-1] if rng.random() < 0.5 else band
            take = min(seg.shape[1], w - x)
            x0, s0 = max(x, 0), max(-x, 0)
            piece = seg[:, s0:take]
            n = piece.shape[1]
            if n > 0:
                # crossfade the first 60 px into what is already there, so tiles have no hard vertical seam
                fade = np.clip(np.arange(n) / 60.0, 0, 1)[None, :, None] if x0 > 0 else 1.0
                strip[:, x0:x0 + n] = strip[:, x0:x0 + n] * (1 - fade) + piece * fade
            x += seg.shape[1] - 60
        y1 = min(y + bh, h + GROUND_DOWN)
        seg_h = y1 - y
        blend = np.clip(np.arange(seg_h) / 24.0, 0, 1)[:, None, None]
        out[y:y1] = out[y:y1] * (1 - blend) + strip[:seg_h] * blend
        out[y:y1, :, 3] = 255
        y += bh - 24
    out[:h] = ground                                # the artwork itself is never blended with the extension
    left = cv2.copyMakeBorder(out, 0, 0, GPAD, 0, cv2.BORDER_REFLECT)
    parts = [left, out[:, 560:860], out[:, 1300:1536][:, ::-1], out[:, 200:400],
             out[:, 900:1200][:, ::-1], out[:, 400:560], out[:, 600:900][:, ::-1]]
    return xjoin(parts)   # right side is wider: the camera pivots on the left edge


def xjoin(parts, ov=48):
    """Join image strips left to right, crossfading ov px at every join (no hard seams)."""
    res = parts[0]
    ramp = np.linspace(0, 1, ov, dtype=np.float32)[None, :, None]
    for p in parts[1:]:
        mid = res[:, -ov:] * (1 - ramp) + p[:, :ov] * ramp
        res = np.concatenate([res[:, :-ov], mid, p[:, ov:]], 1)
    return res


PINE_UP = 900


def extend_pine(p):
    """The reference crops the pine at the top. Continue it upward with its own trunk and branch whorls:
    the top branch block is repeated, smaller each time, and the trunk tapers to a crown."""
    h, w = p.shape[:2]
    out = np.zeros((h + PINE_UP, w, 4), np.float32)
    out[PINE_UP:] = p
    trunk = p[120:520, 0:72]                                   # a clean run of trunk
    block = p[0:205, 0:420]                                    # trunk + the top branch whorl
    y = PINE_UP
    k = 0
    while y > 0:
        k += 1
        sc = 0.9 ** k
        bh = int(block.shape[0] * sc)
        bw = int(block.shape[1] * sc)
        piece = cv2.resize(block, (bw, bh), interpolation=cv2.INTER_AREA)
        tw = max(10, int(72 * (0.93 ** k)))
        tpiece = cv2.resize(trunk[:, :72], (tw, trunk.shape[0]), interpolation=cv2.INTER_AREA)
        y0 = y - bh
        x0 = int((72 - tw) * 0.5)                               # the trunk stays centred as it thins
        ys0 = max(0, y0)
        # trunk segment behind the whorl
        seg = tpiece[: y - ys0] if y - ys0 <= tpiece.shape[0] else cv2.resize(tpiece, (tw, y - ys0))
        reg = out[ys0:y, x0:x0 + tw]
        a = seg[..., 3:4] / 255.0
        reg[:] = reg * (1 - a) + seg * a
        reg = out[ys0:y, x0:x0 + bw]
        pc = piece[bh - (y - ys0):, :reg.shape[1]]
        a = pc[..., 3:4] / 255.0
        reg[:] = reg * (1 - a) + pc * a
        y = y0 + int(bh * 0.18)
        if k > 7:
            break
    return out


class Scene:
    def __init__(self):
        sky, clouds = load("sky"), load("clouds")
        sky_e, cl_e = extend_sky(sky, clouds)
        self.sky = premul(pad_x(sky_e))
        self.clouds = premul(pad_x(cl_e, "const"))
        self.far = premul(pad_x(load("far")))
        cl = load("cliffs")
        clean = cl[:, 0:PAD][:, ::-1]
        self.cliffs = premul(np.concatenate([clean, cl, np.zeros((cl.shape[0], PAD, 4), np.float32)], 1))
        lake = load("lake")
        lake = np.concatenate([lake, np.repeat(lake[-1:], GROUND_DOWN, 0)], 0)
        self.lake = premul(cv2.copyMakeBorder(lake, 0, 0, PAD, PAD, cv2.BORDER_REFLECT))
        gr = extend_ground(load("ground"))
        self.ground = premul(gr)
        self.pine = premul(pad_x(extend_pine(load("pine")), "const"))
        self.pine_up = PINE_UP
        rgb = self.ground[..., :3]
        g_mask = ((rgb[..., 2] < 0.32 * 255) & (self.ground[..., 3] > 0)).astype(np.float32)
        self.grass_mask = cv2.GaussianBlur(g_mask, (0, 0), 1.2)
        lk = self.lake[..., :3].mean(-1)
        yy, xx = np.mgrid[0:self.lake.shape[0], 0:self.lake.shape[1]]
        self.glitter = ((lk > 190) & (np.abs(xx - PAD - 870) < 150) & (yy > 412) & (yy < 760)).astype(np.float32)
        self.cal = premul(load("cal"))
        self.bro = premul(load("brody"))
        # cut-out rigs (sprite px): head pivots at the neck, rod forearm at the elbow
        self.rig_cal = Rig(load("cal"), feet=(117, 520), hand=(208, 209), neck=(112, 108), elbow=(172, 232),
                           head_poly=[(30, 0), (200, 0), (200, 50), (172, 58), (165, 100), (152, 116), (120, 110),
                                      (70, 106), (30, 92)],
                           arm_poly=[(168, 172), (205, 180), (240, 165), (240, 265), (178, 262), (165, 240)],
                           phase=0.0, breath_period=3.7, look_period=6.3, arm_period=4.4, lift_at=2.0)
        self.rig_bro = Rig(load("brody"), feet=(155, 525), hand=(270, 200), neck=(150, 115), elbow=(242, 254),
                           head_poly=[(80, 0), (235, 0), (235, 95), (210, 128), (175, 124), (150, 113), (92, 113),
                                      (78, 80)],
                           arm_poly=[(235, 175), (262, 180), (300, 150), (300, 272), (255, 272), (232, 250)],
                           phase=1.9, breath_period=4.2, look_period=7.1, arm_period=5.0, lift_at=5.5)
        self.cal_box = (345, 385)                       # top-left of each sprite in the reference
        self.bro_box = (830, 380)
        # anchors (reference px): where the feet stand and where the rod hand is
        self.cal_feet, self.bro_feet = (462.0, 905.0), (985.0, 905.0)
        self.cal_hand, self.bro_hand = (553.0, 594.0), (1100.0, 580.0)
        self.cal_tip, self.bro_tip = (724.0, 427.0), (1253.0, 413.0)
        self.font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 46)

    # ------------------------------------------------------------------ camera
    def cam(self, t):
        u = ease((t - 0.3) / (DUR - 0.6))
        return PULL * u, u

    def scale(self, dist, pull):
        return dist / (dist + pull)

    def to_screen(self, xr, yr, dist, pull, u):
        s = S0 * self.scale(dist, pull)
        return VX + (xr - HX) * s, VY + (yr - HY) * s + RISE * u / dist, s

    # ------------------------------------------------------------------ drawing helpers
    def blit_plane(self, canvas, layer, oy, dist, pull, u, t=0.0, sway=None):
        """A flat billboard at one distance. layer origin: ref (-PAD, oy)."""
        s = S0 * self.scale(dist, pull)
        dy = RISE * u / dist
        M = np.float32([[s, 0, VX + (-PAD - HX) * s], [0, s, VY + (oy - HY) * s + dy]])
        src = layer if sway is None else sway(layer)
        warped = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = warped[..., 3:4] / 255.0
        canvas[:] = canvas * (1 - a) + warped[..., :3]

    def blit_ground_plane(self, canvas, layer, pull, u, y_top=None, pad=PAD):
        """A ground/water plane: each reference row has its own distance (dist_of_row)."""
        hL = layer.shape[0]
        yr = np.arange(0, hL, 0.5)
        dist = dist_of_row(yr)
        s = S0 * dist / (dist + pull)
        yo = VY + (yr - HY) * s + RISE * u / dist
        if y_top is not None:
            keep = yr >= y_top
            yr, s, yo = yr[keep], s[keep], yo[keep]
        rows = np.arange(H, dtype=np.float64)
        ok = (rows >= yo[0]) & (rows <= yo[-1])
        yrow = np.interp(rows, yo, yr)
        srow = np.interp(rows, yo, s)
        xs = np.arange(W, dtype=np.float64)
        map_x = (HX + pad + (xs[None, :] - VX) / srow[:, None]).astype(np.float32)
        map_y = np.repeat(yrow[:, None], W, 1).astype(np.float32)
        map_y[~ok] = -10
        warped = cv2.remap(layer, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = warped[..., 3:4] / 255.0
        canvas[:] = canvas * (1 - a) + warped[..., :3]

    def sway_ground(self, t):
        g = self.ground
        h, w = g.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx = (np.sin(t * 1.5 + xx * 0.018 + yy * 0.006) * 1.3 + np.sin(t * 2.7 + xx * 0.05) * 0.4) * self.grass_mask
        return cv2.remap(g, xx + dx, yy, cv2.INTER_LINEAR)

    def ripple_lake(self, t):
        L = self.lake
        h, w = L.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        amp = np.clip((yy - 411) / 120.0, 0, 1) * 1.4
        dx = amp * np.sin(t * 1.1 + yy * 0.42 + np.sin(xx * 0.01 + t * 0.3) * 1.5)
        out = cv2.remap(L, xx + dx, yy, cv2.INTER_LINEAR)
        tw = (np.sin(t * 9.0 + xx * 0.37 + yy * 1.7) > 0.55).astype(np.float32) * self.glitter
        out[..., :3] = np.minimum(out[..., :3] + tw[..., None] * 45, 255)
        return out

    def sway_pine(self, t):
        P = self.pine
        h, w = P.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        reach = np.clip((xx - PAD - 60) / 340.0, 0, 1)        # branch tips move, the trunk does not
        dx = reach * (np.sin(t * 0.9 + yy * 0.01) * 1.6)
        dy = reach * (np.sin(t * 1.3 + xx * 0.02) * 0.9)
        return cv2.remap(P, xx - dx, yy - dy, cv2.INTER_LINEAR)

    def char(self, canvas, which, t, pull, u):
        big, sx, sy, dist = self.char_ref(which, t)
        s = S0 * self.scale(dist, pull)
        X0 = VX + (sx - HX) * s
        Y0 = VY + (sy - HY) * s + RISE * u / dist
        M = np.float32([[s, 0, X0], [0, s, Y0]])
        warped = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        al = warped[..., 3:4] / 255.0
        canvas[:] = canvas * (1 - al) + warped[..., :3]

    def char_ref(self, which, t):
        """The animated sprite + rod + line at reference scale (premultiplied RGBA) and its top-left in ref px."""
        rig = self.rig_cal if which == "cal" else self.rig_bro
        ox, oy = self.cal_box if which == "cal" else self.bro_box
        fx, fy = self.cal_feet if which == "cal" else self.bro_feet
        hx, hy = self.cal_hand if which == "cal" else self.bro_hand
        tx, ty = self.cal_tip if which == "cal" else self.bro_tip
        h, w = rig.h, rig.w
        dist = float(dist_of_row(fy))
        # idle from the rig: breathing, weight shift, head look-around, elbow adjustments; feet stay planted
        moved, hand_s, rod_ang, ws, br = rig.pose(t)
        hand = (hand_s[0] + ox, hand_s[1] + oy)
        ph = rig.ph
        ang = math.radians(rod_ang)
        vx, vy = tx - hx, ty - hy
        rx, ry = vx * math.cos(ang) + vy * math.sin(ang), -vx * math.sin(ang) + vy * math.cos(ang)
        tip = (hand[0] + rx, hand[1] + ry)
        # draw the rod and line on a reference-scale overlay around the sprite, then project with the sprite
        pad = 260
        ov = Image.new("RGBA", (w + 2 * pad, h + 2 * pad))
        d = ImageDraw.Draw(ov)
        sx, sy = ox - pad, oy - pad
        pts = []
        for i in range(25):                                    # a gently bent blank
            k = i / 24
            bx = hand[0] + (tip[0] - hand[0]) * k
            by = hand[1] + (tip[1] - hand[1]) * k + math.sin(math.pi * k) * 10 * (1 - k) + 6 * k * k
            pts.append((bx - sx, by - sy))
        for i in range(len(pts) - 1):
            wdt = 5 - 3 * i / 24
            d.line([pts[i], pts[i + 1]], fill=(58, 34, 26, 255), width=max(2, int(round(wdt))))
        for i in range(len(pts) - 1):
            d.line([(pts[i][0], pts[i][1] - 1), (pts[i + 1][0], pts[i + 1][1] - 1)], fill=(232, 150, 78, 255), width=1)
        line_bottom = (tip[0] + 2 * math.sin(t * 0.8 + ph), (790 if which == "cal" else 805))
        d.line([(tip[0] - sx, tip[1] - sy), (line_bottom[0] - sx, line_bottom[1] - sy)], fill=(255, 238, 206, 170), width=1)
        ovr = np.asarray(ov).astype(np.float32)
        ovr = premul(ovr)
        # composite sprite + overlay in reference space, then place on screen at the feet anchor
        big = ovr.copy()
        region = big[pad:pad + h, pad:pad + w]
        a = moved[..., 3:4] / 255.0
        region[:] = region * (1 - a) + moved
        return big, sx, sy, dist

    def birds(self, img, t):
        d = ImageDraw.Draw(img, "RGBA")
        for i, (x0, y0, sp, ph) in enumerate([(120, 640, 26, 0.0), (160, 660, 26, 1.3), (60, 690, 25, 2.2),
                                              (720, 560, 18, 0.7), (760, 585, 18, 2.9)]):
            x = x0 + sp * t
            y = y0 + 5 * math.sin(t * 0.7 + ph)
            up = math.sin(t * 6.5 + ph) > 0
            wy = -3 if up else 3
            d.line([(x - 7, y + wy), (x, y), (x + 7, y + wy)], fill=(62, 34, 60, 235), width=3)

    def caption(self, img):
        f = self.font
        words = CAPTION.split()
        best = min(range(1, len(words)), key=lambda i: max(f.getlength(" ".join(words[:i])), f.getlength(" ".join(words[i:]))))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
        y = 250
        sh = Image.new("RGBA", img.size)
        sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            sd.text((540 - f.getlength(l) / 2, y + i * 60 + 3), l, font=f, fill=(24, 10, 34, 170))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(img)
        for i, l in enumerate(lines):
            d.text((540 - f.getlength(l) / 2, y + i * 60), l, font=f, fill=(255, 255, 255, 255))

    # ------------------------------------------------------------------ one frame
    def frame(self, t, chars=True, text=True):
        pull, u = self.cam(t)
        c = np.zeros((H, W, 3), np.float32)
        self.blit_plane(c, self.sky, -SKY_UP, 1e6, pull, 0)
        drift = 0.9 * t                                         # ref px: clouds drifting slowly right
        cl = np.roll(self.clouds, int(drift), axis=1)
        frac = drift - int(drift)
        cl = cl * (1 - frac) + np.roll(cl, 1, axis=1) * frac
        self.blit_plane(c, cl, -SKY_UP, 1e6, pull, 0)
        img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGBA")
        self.birds(img, t)
        c = np.asarray(img)[..., :3].astype(np.float32)
        self.blit_plane(c, self.cliffs, 0, 11.0, pull, u)
        self.blit_ground_plane(c, self.ripple_lake(t), pull, u, y_top=410)
        self.blit_ground_plane(c, self.sway_ground(t), pull, u, y_top=430, pad=GPAD)
        if chars:
            self.char(c, "cal", t, pull, u)
            self.char(c, "bro", t, pull, u)
        self.blit_plane(c, self.sway_pine(t), -PINE_UP, 1.6, pull, u)
        img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGBA")
        if text:
            self.caption(img)
        return img.convert("RGB")


if __name__ == "__main__":
    sc = Scene()
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:] if not x.startswith("--")]
        env = "--env" in sys.argv
        ims = [sc.frame(t, chars=not env, text=not env) for t in ts]
        tag = "env" if env else "t"
        for t, im in zip(ts, ims):
            im.save(f"/tmp/e2/gref_{tag}{t:04.1f}.png")
        s = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims):
            s.paste(im.resize((540, 960)), (540 * i, 0))
        s.save("/tmp/e2/gref_still.png")
        print("ok")
