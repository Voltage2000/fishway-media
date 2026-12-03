"""Back views of Cal and Brody, derived from Master Sprite Sheet V2 (the sheet has no back view).

Nothing is redesigned. Each figure keeps the master sprite's exact silhouette, size, legs,
boots, hands and palette. Only what the camera can't see from behind is repainted:
  Cal   - face -> back of the head (hair, ears, neck); the cap's logo patch and brim -> the
          back of the grey cap with its strap opening; drawstrings and the front neckline ->
          the hood lying on his back. The black hip pack with the orange zipper is worn
          rotated to the back, the way anglers wear it while wading, so it stays fully visible.
  Brody - face -> hair, with the beard showing at the jaw; brown cap from behind; the jacket
          front -> his navy backpack centred on his back, with rods and net above it.

cal_back() / brody_back()               standing, full body (native size)
cal_back(seated=True) / brody_back(...) torso only, cut at the seat line, for sitting on a log
"""
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "characters", "sprites")
OUT = (0, 0, 0, 255)


def _load(name):
    return Image.open(os.path.join(LIB, f"{name}.png")).convert("RGBA")


def _mask_rows(a, y0, y1):
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1] = True
    return m & (a[..., 3] > 0)


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def shade(img, box, colour, lo=0.72, hi=1.12):
    """Top-left lit, bottom-right in shadow, quantised to 3 tones with ordered dither - the way
    the master sprites are shaded. Only pixels of exactly `colour` inside box are touched."""
    a = np.array(img).astype(np.float32)
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    m = (np.abs(a[..., :3] - np.array(colour)).sum(-1) < 3) & (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    u = ((xx - x0) / max(1, x1 - x0) * 0.55 + (yy - y0) / max(1, y1 - y0) * 0.45)
    u = np.clip(u + (BAYER4[yy % 4, xx % 4] - 0.5) * 0.35, 0, 1)
    k = np.where(u < 0.3, hi, np.where(u < 0.7, 1.0, lo))
    a[m, :3] *= k[m, None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def _head(img, box, cap, cap_d, cap_l, hair, hair_l, skin, skin_d, beard=None):
    """Back of a head with a cap, inside box = (x0, y0, x1, y1). Returns the new image."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    w = x1 - x0
    rim = y0 + int(w * 0.46)                                        # where the cap meets the hair
    # hair: wide under the cap, tufts at the sides, tapering to the nape
    d.polygon([(x0 + 1, rim - 2), (x1 - 1, rim - 2), (x1 - 2, rim + 8), (x1 - 5, rim + 12), (x1 - 8, y1 - 8),
               (cx + 7, y1), (cx - 7, y1), (x0 + 8, y1 - 8), (x0 + 5, rim + 12), (x0 + 2, rim + 8)],
              fill=hair, outline=OUT)
    for tx, ty, sgn in [(x0 + 2, rim + 6, -1), (x1 - 2, rim + 6, 1)]:  # tufts sticking out past the ears
        d.polygon([(tx, ty), (tx + sgn * 4, ty + 3), (tx, ty + 6)], fill=hair, outline=OUT)
    for ex in (x0 + 2, x1 - 8):                                      # ears
        d.ellipse([ex, rim + 6, ex + 6, rim + 16], fill=skin, outline=OUT)
        d.point((ex + 3, rim + 11), fill=skin_d)
    if beard:
        for sgn, ex in ((1, x0 + 6), (-1, x1 - 6)):
            d.polygon([(ex, rim + 16), (ex + sgn * 5, y1 - 2), (ex + sgn * 10, y1 + 3), (ex + sgn * 1, y1 - 8)], fill=beard, outline=OUT)
    for k in range(7):                                               # strand clumps, sweeping to the nape
        sx = x0 + 9 + k * (w - 18) / 6
        d.line([(sx, rim + 2), (sx + (cx - sx) * 0.35, rim + 9 + (k % 3) * 3)], fill=hair_l)
    # cap dome from behind
    d.chord([x0, y0, x1, y0 + w * 0.92], 180, 360, fill=cap, outline=OUT)
    d.rectangle([x0 + 1, rim - 4, x1 - 1, rim - 1], fill=cap_d)
    d.line([(x0, rim), (x1, rim)], fill=OUT)
    for sx in (cx - w * 0.24, cx + w * 0.24):
        d.line([(cx, y0 + 1), (sx, rim - 4)], fill=cap_d)
    d.rectangle([cx - 1, y0, cx + 1, y0 + 1], fill=cap_d)
    ow = w * 0.12                                                    # strap opening at the rim
    d.chord([cx - ow, rim - 9, cx + ow, rim + 3], 180, 360, fill=hair, outline=OUT)
    d.line([(cx - ow + 1, rim - 3), (cx + ow - 1, rim - 3)], fill=cap_l)
    img = shade(img, (x0, y0, x1, rim), cap)
    img = shade(img, (x0, rim, x1, y1), hair, lo=0.7, hi=1.35)
    return img


@lru_cache(None)
def cal_back(seated=False):
    im = _load("cal_idle")
    a = np.array(im)
    # clear the head (rows 0-58) and repaint it from behind
    a[:59] = 0
    keep = Image.fromarray(a)
    d = ImageDraw.Draw(keep)
    # hood bunched on his back + neck
    d.rectangle([31, 48, 42, 60], fill=(214, 140, 96), outline=OUT)
    d.chord([14, 52, 60, 78], 180, 360, fill=(156, 144, 152), outline=OUT)
    d.arc([20, 57, 54, 78], 200, 340, fill=(96, 88, 100))
    keep = shade(keep, (14, 52, 60, 66), (156, 144, 152))
    keep = _head(keep, (11, 2, 63, 54), (153, 143, 155), (110, 102, 116), (196, 188, 198),
          (32, 21, 20), (62, 46, 40), (252, 176, 120), (200, 120, 84))
    a = np.array(keep)
    # drawstrings and the front neckline: hoodie grey
    m = _mask_rows(a, 60, 92)
    yellow = m & (a[..., 0] > 140) & (a[..., 1] > 90) & (a[..., 0] - a[..., 2] > 80)
    a[yellow, :3] = (139, 125, 130)
    neck_v = _mask_rows(a, 76, 92) & (np.abs(np.arange(a.shape[1]) - 38)[None, :] < 9) & (a[..., :3].sum(-1) < 40)
    a[neck_v, :3] = (128, 116, 122)
    a[64:92, 24:55, :3] = (139, 125, 130)                           # plain hoodie back (no front details)
    a[64:92, 24:55, 3] = 255
    for y in range(78, 92, 4):                                     # back seam / fabric folds
        a[y, 22:30, :3] = (118, 106, 114)
        a[y + 1, 46:54, :3] = (118, 106, 114)
    img = shade(Image.fromarray(a), (10, 60, 64, 96), (139, 125, 130), lo=0.8, hi=1.1)
    if seated:
        img = img.crop((0, 0, img.width, 110))
    return img


@lru_cache(None)
def brody_back(seated=False):
    im = _load("brody_idle")
    a = np.array(im)
    src = a.copy()
    a[:62] = 0
    a[:, :18][62:122] = 0                                           # the side-on pack: redrawn on his back
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    # rods + net above the pack (the master's own pixels, moved to sit behind the pack top)
    gear = Image.fromarray(src[0:62, 0:34])
    img.alpha_composite(gear, (22, 6))
    img = _head(img, (30, 8, 92, 68), (188, 124, 80), (140, 84, 50), (220, 160, 110),
          (35, 19, 11), (72, 44, 26), (223, 166, 117), (170, 110, 74), beard=(42, 24, 14))
    d = ImageDraw.Draw(img)
    # jacket shoulders under the head, then the backpack
    d.chord([20, 58, 96, 84], 180, 360, fill=(244, 163, 5), outline=OUT)
    d.rounded_rectangle([30, 60, 84, 114], 8, fill=(44, 60, 92), outline=OUT)
    d.rounded_rectangle([36, 82, 78, 110], 5, fill=(36, 50, 78), outline=OUT)          # front pocket
    d.line([(40, 86), (74, 86)], fill=(232, 150, 30))                                    # zipper
    d.rectangle([54, 84, 58, 89], fill=(232, 150, 30))
    d.line([(38, 66), (76, 66)], fill=(70, 92, 128))                                     # top seam highlight
    d.rectangle([52, 54, 62, 62], outline=OUT, fill=(30, 40, 60))                        # carry handle
    for sx in (26, 88):                                                                  # straps over the jacket
        d.line([(sx, 66), (sx + (4 if sx < 50 else -4), 110)], fill=(30, 40, 60), width=3)
    for c in [(244, 163, 5), (44, 60, 92), (36, 50, 78)]:
        img = shade(img, (18, 56, 96, 116), c)
    if seated:
        img = img.crop((0, 0, img.width, 118))
    return img


if __name__ == "__main__":
    ims = [_load("cal_idle"), cal_back(), _load("brody_idle"), brody_back(), cal_back(True), brody_back(True)]
    W = sum(i.width for i in ims) + 60
    H = max(i.height for i in ims)
    c = Image.new("RGBA", (W, H), (120, 140, 150, 255))
    x = 0
    for i in ims:
        c.alpha_composite(i, (x, H - i.height))
        x += i.width + 10
    c.resize((W * 4, H * 4), Image.NEAREST).save("/tmp/backview.png")
