"""FISHWAY | When Life Sounds Like GTA 6 - a Northern Ontario lake at sunset, built from scratch as a 2.5D pixel world.

How it works (simple version):
  * Every piece of scenery is its own pixel-art layer (sky, clouds, far ridges, islands, mist, cliffs, forests,
    the rocks Cal and Brody stand on, the foreground white pine). Each layer sits at a real distance from the camera.
  * A pinhole camera projects every layer: things far away barely move, near things move a lot. That is the
    parallax, and it comes from geometry, not from sliding flat images by hand.
  * The water is a true ground plane: for every screen row we know how far away that water is, so ripples,
    sun glitter and reflections get smaller toward the horizon. Every layer that stands in the lake is drawn a
    second time, upside down, into the reflection.
  * The world is drawn on a 540 x 960 pixel canvas and scaled 2x (nearest neighbour) to 1080 x 1920.

Units: 1 world unit = 1 sprite pixel of Cal / Brody (Master Sprite Sheet V2). Y is height above the lake (up),
d is distance in front of the characters, X is sideways.
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(D, "../../tools")]

W, H = 540, 960          # working canvas (output is 2x)
HOR = 452                # horizon row (camera is level, so the horizon never moves)
F = 480.0                # focal length in canvas px

rng0 = np.random.default_rng


# ================================================================== small helpers
def lerp(a, b, u):
    return a + (b - a) * u


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def mix(c1, c2, u):
    return tuple(int(round(lerp(a, b, u))) for a, b in zip(c1, c2))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0 - 0.47


def dither(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def fbm1(n, seed, octaves=5, base=24):
    r = rng0(seed)
    out = np.zeros(n)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = max(2, int(n / base * 2 ** o) + 2)
        pts = r.uniform(-1, 1, k)
        out += amp * np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
        tot += amp
        amp *= 0.5
    return out / tot


def fbm2(h, w, seed, scale=32, octaves=4):
    r = rng0(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2.0, scale / 2 ** o)
        gh, gw = int(h / s) + 3, int(w / s) + 3
        g = r.uniform(-1, 1, (gh, gw)).astype(np.float32)
        up = cv2.resize(g, (int(gw * s), int(gh * s)), interpolation=cv2.INTER_CUBIC)[:h, :w]
        out += amp * up
        tot += amp
        amp *= 0.5
    return out / tot


def ramp(stops, v):
    """Map v (0..1, array) through colour stops [(pos, (r,g,b)), ...]."""
    v = np.clip(v, 0, 1)
    out = np.zeros(v.shape + (3,), np.float32)
    ps = [p for p, _ in stops]
    for c in range(3):
        out[..., c] = np.interp(v, ps, [col[c] for _, col in stops])
    return out


def quant(v, n, dith=None):
    if dith is not None:
        v = v + dith / n
    return np.clip(np.floor(v * n) / (n - 1), 0, 1)


def to_img(rgb, alpha):
    a = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def haze(rgb, amt, col):
    return rgb * (1 - amt) + np.array(col, np.float32) * amt


# ================================================================== the look (one palette for the whole world)
class Look:
    def __init__(self, sun_x=0.62, warm=1.0):
        self.sun_x = sun_x                       # sun position across the frame (0..1)
        self.sky = [(0.00, (30, 24, 70)), (0.28, (64, 40, 104)), (0.52, (132, 64, 126)), (0.70, (206, 96, 122)),
                    (0.84, (246, 146, 98)), (0.95, (255, 194, 116)), (1.00, (255, 218, 150))]
        self.haze = (242, 158, 120)              # warm sunset haze (atmospheric perspective)
        self.haze_far = (236, 170, 150)
        self.shadow = (46, 34, 66)               # purple shadows
        self.rim = (255, 196, 120)               # warm rim light
        self.tree = (22, 34, 38)
        self.water_deep = (26, 26, 52)


def atmos(d):
    """How much haze sits between the camera and something d units away (0..1)."""
    return 1 - math.exp(-d / 3600.0)


# ================================================================== layers
class Layer:
    """A pixel-art image standing at distance d. Column cx is at world X = 0, row ry is the waterline (Y = 0).
    p = world units per image pixel. refl: also drawn mirrored into the lake. sway: function(t, arr) -> arr."""

    def __init__(self, img, d, p, cx, ry, refl=True, name="", sway=None, xoff=0.0):
        self.img, self.d, self.p, self.cx, self.ry = img, d, p, cx, ry
        self.refl, self.name, self.sway, self.xoff = refl, name, sway, xoff
        self._flip = None

    def flipped(self):
        if self._flip is None:
            self._flip = ImageOps.flip(self.img)
        return self._flip


class Cam:
    def __init__(self, Z, Y, X=0.0):
        self.Z, self.Y, self.X = Z, Y, X        # distance behind the characters, height above the lake, sideways


def blit(canvas, img, s, sx0, sy0):
    """Draw img scaled by s with its top-left at (sx0, sy0) (floats). Pixel-art safe: integer nearest upscale,
    then a box filter to the exact size, so motion is smooth and pixels never crawl."""
    w, h = img.size
    x0, y0 = max(0, math.ceil(sx0)), max(0, math.ceil(sy0))
    x1, y1 = min(canvas.width, math.floor(sx0 + w * s)), min(canvas.height, math.floor(sy0 + h * s))
    if x1 - x0 < 1 or y1 - y0 < 1:
        return
    bx0, by0 = (x0 - sx0) / s, (y0 - sy0) / s
    bx1, by1 = (x1 - sx0) / s, (y1 - sy0) / s
    if s > 1.02:
        n = int(math.ceil(s))
        ix0, iy0 = int(math.floor(bx0)), int(math.floor(by0))
        ix1, iy1 = min(w, int(math.ceil(bx1)) + 1), min(h, int(math.ceil(by1)) + 1)
        crop = img.crop((ix0, iy0, ix1, iy1)).resize(((ix1 - ix0) * n, (iy1 - iy0) * n), Image.NEAREST)
        box = ((bx0 - ix0) * n, (by0 - iy0) * n, (bx1 - ix0) * n, (by1 - iy0) * n)
        part = crop.convert("RGBa").resize((x1 - x0, y1 - y0), Image.BOX, box=box).convert("RGBA")
    else:
        part = img.convert("RGBa").resize((x1 - x0, y1 - y0), Image.BOX, box=(bx0, by0, bx1, by1)).convert("RGBA")
    canvas.alpha_composite(part, (x0, y0))


def place(L, cam, flip=False):
    k = F / (cam.Z + L.d)
    s = k * L.p
    h = L.img.height
    ry = (h - L.ry) if flip else L.ry
    sx0 = W / 2 + ((0 - L.cx) * L.p + L.xoff - cam.X) * k
    sy0 = HOR - (ry * L.p - cam.Y) * k          # (the mirrored copy uses the same formula with the flipped waterline)
    return s, sx0, sy0


def draw_layer(canvas, L, cam, t, flip=False):
    if cam.Z + L.d < 40:
        return
    s, sx0, sy0 = place(L, cam, flip)
    img = L.flipped() if flip else L.img
    if L.sway is not None:
        img = L.sway(t, img, flip)
    blit(canvas, img, s, sx0, sy0)
