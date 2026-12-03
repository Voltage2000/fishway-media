"""Acting variants of the master bust sprites (derived frames; the masters are never touched).

The sheet's busts only come as neutral (smiling), talk (open 'o') and a few big expressions. A
serious interrogation needs: Cal expressionless + a small controlled 'talk' mouth + a blink;
Brody nervous (no grin) + small talk mouth + blink + eyes lowered. Only the mouth / eyelid
pixels inside small boxes are changed; face, cap, hair, beard, clothing stay exactly as drawn.

    from expressions import bust      # bust("cal", "serious" | "talk" | "blink")
                                      # bust("brody", "nervous" | "talk" | "blink" | "down")
"""
from functools import lru_cache

import numpy as np
from PIL import Image

from pixelstudio import sprite

BOX = {"cal": dict(mouth=(40, 53, 60, 63), eyes=[(36, 35, 44, 47), (56, 35, 64, 47)]),
       "brody": dict(mouth=(45, 54, 64, 63), eyes=[(36, 35, 45, 45), (56, 35, 64, 45)])}


def _lum(a):
    return a[..., :3].astype(int).mean(-1)


def _base(who):
    a = np.array(sprite(f"{who}_bust_neutral"))
    a[:, :3] = 0                                         # sheet frame sliver on the left edge
    return a


def _skin(a, box):
    x0, y0, x1, y1 = box
    reg = a[y0:y1, x0:x1].reshape(-1, 4)
    r, g, b = reg[:, 0].astype(int), reg[:, 1].astype(int), reg[:, 2].astype(int)
    m = (r > 200) & (g > 140) & (g < 220) & (b > 80) & (b < 170) & (reg[:, 3] > 0)
    return np.median(reg[m, :3], axis=0).astype(np.uint8) if m.any() else np.array([248, 196, 150], np.uint8)


def _flatten_mouth(a, who):
    x0, y0, x1, y1 = BOX[who]["mouth"]
    reg = a[y0:y1, x0:x1]
    if who == "cal":
        r, g, b = reg[..., 0].astype(int), reg[..., 1].astype(int), reg[..., 2].astype(int)
        m = (r > 170) & (g < 150) & (b < 110) & (r - b > 90)             # the smile line
        reg[m, :3] = _skin(a, (38, 46, 62, 56))
    else:                                                # the grin sits inside the beard: beard over it
        h, w = reg.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        reg[..., :3] = np.where(((xx + yy) % 3 == 0)[..., None], (42, 28, 20), (60, 40, 28))
    return a


def _line(a, xs, y, c):
    for x in xs:
        a[y, x, :3] = c
        a[y, x, 3] = 255


def _eyes(a, who, part="all"):
    """Closed (blink) or lowered eyes: the eye box is painted with the face's own skin colour
    and an eyelid line is drawn - at the middle for a blink, lower for eyes cast down."""
    skin = _skin(a, (44, 38, 56, 50))
    for x0, y0, x1, y1 in BOX[who]["eyes"]:
        if part == "upper":                              # lids half down: keep the lower half of the eye
            cut = y0 + (y1 - y0) // 2
            a[y0:cut, x0:x1, :3] = skin
            _line(a, range(x0, x1), cut, (30, 20, 18))
        else:
            a[y0:y1, x0:x1, :3] = skin
            yy = y0 + (y1 - y0) // 2 + 2
            _line(a, range(x0, x1), yy, (30, 20, 18))
            _line(a, range(x0 + 1, x1 - 1), yy + 1, (120, 70, 50))
    return a


@lru_cache(None)
def bust(who, state):
    a = _flatten_mouth(_base(who), who)
    if who == "cal":
        if state in ("serious", "blink"):
            _line(a, range(46, 55), 58, (196, 104, 66))
        if state == "talk":
            a[56:60, 48:54, :3] = (96, 34, 28); a[56:60, 48:54, 3] = 255
            a[58:60, 49:53, :3] = (170, 70, 60)
        if state == "blink":
            _eyes(a, "cal")
    else:
        if state in ("nervous", "blink", "down"):                         # small, tight mouth in the beard
            _line(a, range(51, 58), 57, (156, 92, 78))
            _line(a, range(51, 58), 58, (24, 12, 10))
            a[59, 50, :3] = (24, 12, 10); a[59, 58, :3] = (24, 12, 10)          # worried corners
        if state == "talk":
            _line(a, range(51, 58), 55, (156, 92, 78))
            a[56:60, 51:58, :3] = (30, 10, 8); a[56:60, 51:58, 3] = 255
            a[59, 52:57, :3] = (160, 60, 54)
            _line(a, range(51, 58), 60, (156, 92, 78))
        if state == "blink":
            _eyes(a, "brody")
        if state == "down":
            _eyes(a, "brody", "upper")
    return Image.fromarray(a)
