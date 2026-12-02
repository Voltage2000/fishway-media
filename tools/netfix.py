"""Brody's landing net, made consistent across his frames.

The master-sheet cuts of brody_idle / brody_talk_a / brody_agree end at the sheet cell edge, so the
net on his backpack is sliced off by a hard vertical line, and every frame carries the net in a
slightly different place, so it jumps when frames change. This builds derived frames (the masters
are never touched): the net pixels are lifted out of each frame and ONE complete net (taken from
brody_think, where it is whole) is hung behind him at the same place on his backpack in every frame.

    from netfix import brody          # brody(name) -> (RGBA image, x offset of the original sprite)
"""
from functools import lru_cache

import numpy as np
from PIL import Image

from pixelstudio import sprite

PAD = 16                                         # room on the left for the full net
NET_BOX = {"brody_idle": (0, 34, 14, 86), "brody_talk_a": (0, 34, 20, 88), "brody_talk_b": (0, 32, 29, 90),
           "brody_think": (0, 36, 25, 88), "brody_agree": (0, 28, 13, 88)}
REF = "brody_think"


def _is_net(p):
    r, g, b, a = (int(v) for v in p)
    if a == 0:
        return False
    lum = (r + g + b) / 3
    neutral = max(r, g, b) - min(r, g, b) < 22
    return lum > 175 or lum < 48 or (neutral and 80 < lum <= 175)


def _is_jacket(p):
    r, g, b, a = (int(v) for v in p)
    return a > 0 and r > 170 and 100 < g < 200 and b < 90


def _strip(a, box):
    """Remove the frame's own net pixels inside its box. Dark outline pixels that border the
    yellow jacket are kept (they are the jacket's outline, not net), and any specks left over
    after the net is lifted out are cleared."""
    from scipy.ndimage import label
    out = a.copy()
    x0, y0, x1, y1 = box
    H, W = a.shape[:2]
    for y in range(y0, min(y1, H)):
        for x in range(x0, min(x1, W)):
            if not _is_net(a[y, x]):
                continue
            if int(a[y, x, :3].astype(int).sum()) / 3 < 48 and any(_is_jacket(a[yy, xx]) for yy in range(max(0, y - 1), min(H, y + 2))
                                                 for xx in range(max(0, x - 1), min(W, x + 2))):
                continue
            out[y, x] = 0
    lab, n = label(out[..., 3] > 0)
    sizes = np.bincount(lab.ravel())
    for k in range(1, n + 1):
        if sizes[k] < 12:
            out[lab == k] = 0
    return out


@lru_cache(None)
def _ref_net():
    a = np.array(sprite(REF))
    x0, y0, x1, y1 = NET_BOX[REF]
    net = np.zeros_like(a)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if _is_net(a[y, x]):
                net[y, x] = a[y, x]
    return net


def _align(name):
    """Offset that lays the reference frame's backpack/body onto this frame (silhouette match on
    the torso rows, ignoring the net columns)."""
    a, r = np.array(sprite(name))[..., 3] > 0, np.array(sprite(REF))[..., 3] > 0
    rows = slice(50, 110)
    ta = a[rows].copy(); ta[:, :NET_BOX[name][2] + 2] = False
    tr = r[rows].copy(); tr[:, :NET_BOX[REF][2] + 2] = False
    best, off = -1e9, (0, 0)
    for dy in range(-6, 7):
        for dx in range(-24, 25):
            sh = np.roll(np.roll(tr, dy, 0), dx, 1)
            w = min(sh.shape[1], ta.shape[1])
            s = (sh[:, :w] & ta[:, :w]).sum() - 0.5 * (sh[:, :w] ^ ta[:, :w]).sum()
            if s > best:
                best, off = s, (dx, dy)
    return off


@lru_cache(None)
def brody(name):
    """Derived Brody frame with the consistent net. Returns (image, PAD): the original sprite's
    pixel (0,0) sits at (PAD, 0) of the returned image."""
    if name not in NET_BOX:
        return sprite(name), 0
    a = np.array(sprite(name))
    body = _strip(a, NET_BOX[name])
    dx, dy = _align(name)
    canvas = Image.new("RGBA", (a.shape[1] + PAD, a.shape[0]))
    net = Image.fromarray(np.roll(_ref_net(), dy, 0))
    canvas.alpha_composite(net, (PAD + dx, 0))                  # the net hangs BEHIND the backpack
    canvas.alpha_composite(Image.fromarray(body), (PAD, 0))
    return canvas, PAD
