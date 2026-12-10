"""Non-destructive refinement of Cal's and Brody's rear sprites for the sunset scene.
The Master Sprite Sheet V2 files are only read, never written. What this does:
  * thick black outlines -> selective outlines: the outer edge becomes a dark, warm-purple line and interior black
    lines take a deep shade of the colour they sit on (lighter, more painterly read);
  * backlighting: the sun is in front of them, so their backs fall into soft cool shade and a golden rim of light
    wraps the top and sides of the silhouette (cap, shoulders, arms);
  * the rod hand: the hand on the rod side is tucked forward (hidden by the body), so the rod can come out from
    in front of him instead of hanging from a dangling fist.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, "../../tools"))
import walkrig as WR

RIM = np.array((255, 200, 120), np.float32)
SHADE = np.array((0.88, 0.82, 0.92), np.float32)
OUTER = np.array((44, 26, 46), np.float32)


def _edges(al):
    a = al > 0
    up = np.zeros_like(a)
    up[1:] = a[:-1]
    left = np.zeros_like(a)
    left[:, 1:] = a[:, :-1]
    right = np.zeros_like(a)
    right[:, :-1] = a[:, 1:]
    down = np.zeros_like(a)
    down[:-1] = a[1:]
    return a & ~up, a & ~left, a & ~right, a & ~down


def refine(arr, rod_side=None):
    a = arr.astype(np.float32).copy()
    a[a[..., 3] < 128] = 0                      # drop stray half-transparent pixels around the sprite
    a[..., 3] = np.where(a[..., 3] > 0, 255, 0)
    al = a[..., 3]
    lab, n = ndimage.label(al > 0)
    if n > 1:                                   # keep the character, drop specks
        sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
        al[(lab > 0) & ~np.isin(lab, 1 + np.nonzero(sizes > 30)[0])] = 0
    rgb = a[..., :3]
    h, w = al.shape
    opaque = al > 0
    dark = opaque & (rgb.max(-1) < 46)
    outer = opaque & ~ndimage.binary_erosion(opaque)
    # interior dark lines take the colour of their non-dark neighbours, deepened
    src = np.where((opaque & ~dark)[..., None], rgb, 0)
    cnt = ndimage.uniform_filter((opaque & ~dark).astype(np.float32), 3)
    avg = np.stack([ndimage.uniform_filter(src[..., c], 3) for c in range(3)], -1) / np.maximum(cnt[..., None], 1e-3)
    inner_dark = dark & ~outer & (cnt > 0.1)
    rgb[inner_dark] = avg[inner_dark] * 0.42
    rgb[outer & dark] = OUTER
    # tuck the rod-side hand forward (remove the dangling fist below the sleeve)
    if rod_side is not None:
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        skin = opaque & (r > 170) & (g > 100) & (r - b > 50) & (g < 200)
        half = np.zeros_like(skin)
        if rod_side < 0:
            half[:, : int(w * 0.40)] = True
        else:
            half[:, 2 * w // 3:] = True
        hand = skin & half
        hand[: int(h * 0.45)] = False
        darkish = opaque & (rgb.max(-1) < 90)
        grow = hand.copy()
        for _ in range(4):                                   # take the hand's own outline with it
            grow = ndimage.binary_dilation(grow) & (skin | darkish) & half
        grow[: int(h * 0.45)] = False
        grow[int(h * 0.80):] = False
        al[grow] = 0
        lab, n = ndimage.label(al > 0)
        if n > 1:
            sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
            al[(lab > 0) & (lab != 1 + int(np.argmax(sizes)))] = 0
        opaque = al > 0
        outer = opaque & ~ndimage.binary_erosion(opaque)
        rgb[outer & (rgb.max(-1) < 60)] = OUTER
    # backlit: cool shade over the whole back, golden rim on the top and side edges
    rgb *= SHADE
    top, le, ri, _ = _edges(al)
    rows = np.arange(h)[:, None]
    upper = rows < h * 0.62                       # the low sun catches cap, head, shoulders and arms, not boots
    rim1 = top | ((le | ri) & upper)
    rim2 = np.zeros_like(rim1)
    rim2[1:] |= top[:-1]
    rgb[rim1] = rgb[rim1] * 0.35 + RIM * 0.65
    rgb[rim2 & opaque & ~rim1] = rgb[rim2 & opaque & ~rim1] * 0.7 + RIM * 0.3
    a[..., :3] = np.clip(rgb, 0, 255)
    a[..., 3] = al
    return a.astype(np.uint8)


def cal():
    return refine(WR.base("cal"), rod_side=-1)


def brody():
    return refine(WR.base("brody"), rod_side=None)   # his rod hand is mostly behind the pack: left as drawn


def comparison(path):
    """Side-by-side close-up: original (left) vs refined (right) for both characters, 5x, on a sunset swatch."""
    from PIL import ImageDraw, ImageFont
    pairs = [(WR.base("cal"), cal()), (WR.base("brody"), brody())]
    s = 5
    tiles = []
    for o, n in pairs:
        for im in (o, n):
            tiles.append(Image.fromarray(im).resize((im.shape[1] * s, im.shape[0] * s), Image.NEAREST))
    W_ = sum(t.width for t in tiles) + 60 * 5
    H_ = max(t.height for t in tiles) + 140
    bg = Image.new("RGBA", (W_, H_))
    d = ImageDraw.Draw(bg)
    for y in range(H_):
        u = y / H_
        d.line([(0, y), (W_, y)], fill=(int(70 + 170 * u), int(50 + 90 * u), int(110 - 10 * u), 255))
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 34)
    x = 60
    labels = ["Cal - original", "Cal - refined", "Brody - original", "Brody - refined"]
    for t, lab in zip(tiles, labels):
        bg.alpha_composite(t, (x, 110))
        d.text((x, 40), lab, font=f, fill=(255, 255, 255, 255))
        x += t.width + 60
    bg.convert("RGB").save(path)


if __name__ == "__main__":
    comparison("/tmp/e2/sprite_cmp.png")
    print("ok")
