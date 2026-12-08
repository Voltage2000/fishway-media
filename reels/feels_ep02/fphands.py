"""fphands.py - first-person pixel-art hands for the EP02 V3 bead close-up (Brody, yellow jacket).

Drawn on the native 540x960 canvas. Each hand comes with a visible sleeve and wrist (never a floating hand),
shows the back of the hand (knuckles, nails), and has two grips:
  pinch - index fingertip and thumb tip meet on the target point; middle/ring/little fingers curled under
  open  - fingers relaxed and slightly curled, thumb out
fparm.py (used by the EP03 teaser) is not changed.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

OUT = (46, 28, 20)
SKIN, SKIN_D, SKIN_L, NAIL = (236, 174, 128), (198, 132, 94), (252, 204, 164), (250, 218, 196)
SLV, SLV_D, SLV_L, CUFF = (228, 168, 42), (180, 118, 28), (252, 210, 104), (150, 96, 24)


def _xf(w, d, n):
    def f(u, v):
        return (w[0] + d[0] * u + n[0] * v, w[1] + d[1] * u + n[1] * v)
    return f


def _cap_line(dr, a, b, wd, col):
    dr.line([a, b], fill=col, width=int(wd))
    r = wd / 2
    for p in (a, b):
        dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def _finger(dr, P, base, tip, wd, nail=True):
    """A finger from local base to local tip: outline, skin, shaded underside, a knuckle crease and a nail."""
    a, b = P(*base), P(*tip)
    _cap_line(dr, a, b, wd + 3, OUT)
    _cap_line(dr, a, b, wd, SKIN)
    m = (base[0] + (tip[0] - base[0]) * 0.5, base[1] + (tip[1] - base[1]) * 0.5)
    sh0 = P(base[0], base[1] + wd * 0.28)
    sh1 = P(tip[0], tip[1] + wd * 0.28)
    dr.line([sh0, sh1], fill=SKIN_D, width=max(1, int(wd * 0.3)))
    hi0 = P(base[0] + 2, base[1] - wd * 0.25)
    hi1 = P(tip[0] - 3, tip[1] - wd * 0.25)
    dr.line([hi0, hi1], fill=SKIN_L, width=1)
    c = P(*m)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    dr.line([(c[0] - nx * wd * 0.35, c[1] - ny * wd * 0.35), (c[0] + nx * wd * 0.2, c[1] + ny * wd * 0.2)], fill=SKIN_D, width=1)
    if nail:
        t = P(tip[0] - wd * 0.45, tip[1])
        r = wd * 0.28
        dr.ellipse([t[0] - r, t[1] - r, t[0] + r, t[1] + r], fill=NAIL, outline=SKIN_D)


def _finger2(dr, P, base, mid, tip, wd):
    """Two-segment finger (bent at the middle knuckle)."""
    for a, b in ((base, mid), (mid, tip)):
        _cap_line(dr, P(*a), P(*b), wd + 3, OUT)
    for a, b in ((base, mid), (mid, tip)):
        _cap_line(dr, P(*a), P(*b), wd, SKIN)
    dr.line([P(base[0], base[1] + wd * 0.3), P(mid[0], mid[1] + wd * 0.3)], fill=SKIN_D, width=max(1, int(wd * 0.3)))
    dr.line([P(mid[0], mid[1] + wd * 0.3), P(tip[0], tip[1] + wd * 0.3)], fill=SKIN_D, width=max(1, int(wd * 0.3)))
    dr.line([P(base[0] + 2, base[1] - wd * 0.25), P(mid[0], mid[1] - wd * 0.25)], fill=SKIN_L, width=1)
    m = P(*mid)
    dr.ellipse([m[0] - 2, m[1] - 2, m[0] + 2, m[1] + 2], fill=SKIN_L)
    dx, dy = tip[0] - mid[0], tip[1] - mid[1]
    Lm = math.hypot(dx, dy) or 1
    t = P(tip[0] - dx / Lm * wd * 0.45, tip[1] - dy / Lm * wd * 0.45)
    r = wd * 0.28
    dr.ellipse([t[0] - r, t[1] - r, t[0] + r, t[1] + r], fill=NAIL, outline=SKIN_D)


def sleeve(dr, start, wrist, wd0, wd1):
    """Jacket sleeve from off-screen start to the wrist, with cuff, fold lines and a lit edge."""
    dx, dy = wrist[0] - start[0], wrist[1] - start[1]
    L = math.hypot(dx, dy)
    d = (dx / L, dy / L)
    n = (-d[1], d[0])
    p = [(start[0] + n[0] * wd0 / 2, start[1] + n[1] * wd0 / 2), (wrist[0] + n[0] * wd1 / 2, wrist[1] + n[1] * wd1 / 2),
         (wrist[0] - n[0] * wd1 / 2, wrist[1] - n[1] * wd1 / 2), (start[0] - n[0] * wd0 / 2, start[1] - n[1] * wd0 / 2)]
    dr.polygon(p, fill=SLV, outline=OUT)
    dr.polygon([p[0], p[1], (p[1][0] - n[0] * wd1 * 0.3, p[1][1] - n[1] * wd1 * 0.3), (p[0][0] - n[0] * wd0 * 0.3, p[0][1] - n[1] * wd0 * 0.3)], fill=SLV_D)
    dr.line([(p[3][0] + n[0] * 4, p[3][1] + n[1] * 4), (p[2][0] + n[0] * 4, p[2][1] + n[1] * 4)], fill=SLV_L, width=3)
    for k in (0.35, 0.55, 0.72):                                     # soft folds
        c = (start[0] + dx * k, start[1] + dy * k)
        w_ = wd0 + (wd1 - wd0) * k
        dr.line([(c[0] - n[0] * w_ * 0.35 - d[0] * 6, c[1] - n[1] * w_ * 0.35 - d[1] * 6), (c[0] + n[0] * w_ * 0.1, c[1] + n[1] * w_ * 0.1)], fill=SLV_D, width=2)
    cb = 14
    c0 = (wrist[0] - d[0] * cb, wrist[1] - d[1] * cb)
    dr.polygon([(c0[0] + n[0] * wd1 / 2, c0[1] + n[1] * wd1 / 2), (wrist[0] + n[0] * wd1 / 2, wrist[1] + n[1] * wd1 / 2),
                (wrist[0] - n[0] * wd1 / 2, wrist[1] - n[1] * wd1 / 2), (c0[0] - n[0] * wd1 / 2, c0[1] - n[1] * wd1 / 2)], fill=CUFF, outline=OUT)


def hand(img, start, target, grip="pinch", side=1, s=1.7, sleeve_w=(72, 50), husky=1.0):
    """Draws sleeve + hand. start: off-screen sleeve end; target: the pinch point / fingertip area.
    side=+1 right hand (thumb on the left of the hand, seen from above), -1 left hand.
    husky > 1 = a bigger man's hand: broader palm and wrist, thicker and slightly shorter fingers (Brody uses 1.35)."""
    dr = ImageDraw.Draw(img)
    dx, dy = target[0] - start[0], target[1] - start[1]
    L = math.hypot(dx, dy)
    d = (dx / L, dy / L)
    n = (d[1] * side * (0.25 + 0.75 * husky), -d[0] * side * (0.25 + 0.75 * husky))   # +v toward the thumb side; wider when husky
    fw = husky ** 1.25                                               # finger thickness multiplier
    reach = (68 if grip == "pinch" else 66) * s
    w = (target[0] - d[0] * reach, target[1] - d[1] * reach)        # wrist
    sleeve(dr, start, (w[0] + d[0] * 4, w[1] + d[1] * 4), sleeve_w[0] * s * husky ** 0.6, sleeve_w[1] * s * husky ** 0.8)
    P = _xf(w, d, n)
    k = s
    # curled fingers first (they sit under the index in pinch)
    if grip == "pinch":
        for i, v in enumerate((-6, -15, -23)):                       # middle, ring, little: curled knuckle row
            _finger(dr, P, (36 * k, v * k), (50 * k - i * 3 * k, (v + 4) * k), (11 - i) * k * fw, nail=False)
    # palm / back of hand
    palm = [P(0, -19 * k), P(18 * k, -24 * k), P(40 * k, -22 * k), P(46 * k, -8 * k), P(44 * k, 10 * k), P(26 * k, 22 * k), P(4 * k, 19 * k)]
    dr.polygon(palm, fill=SKIN, outline=OUT)
    dr.polygon([P(4 * k, -17 * k), P(18 * k, -22 * k), P(38 * k, -20 * k), P(30 * k, -12 * k), P(10 * k, -10 * k)], fill=SKIN_D)
    dr.line([P(8 * k, 6 * k), P(34 * k, 2 * k)], fill=SKIN_L, width=2)
    for v in (-14, -4, 6):                                           # tendons on the back of the hand
        dr.line([P(10 * k, v * 0.6 * k), P(36 * k, v * k)], fill=SKIN_D, width=1)
    if grip == "pinch":
        _finger2(dr, P, (14 * k, 17 * k), (36 * k, 15 * k), (reach - 4 * k, 6 * k), 13 * k * fw)   # thumb comes up from below
        _finger2(dr, P, (40 * k, 2 * k), (56 * k, -8 * k), (reach - 1 * k, 1 * k), 12 * k * fw)    # index bends down onto it
    else:
        for i, v in enumerate((6, -4, -13, -21)):                    # index..little, relaxed, slightly curled
            Lf = (30, 32, 29, 23)[i] * k / husky ** 0.5
            base = (42 * k, v * k)
            tip = (42 * k + Lf, (v + (2 - i) * 2.2) * k)
            _finger(dr, P, base, tip, (12, 12, 11, 10)[i] * k * fw)
        _finger(dr, P, (16 * k, 18 * k), (40 * k, 30 * k), 13 * k * fw)                       # thumb out to the side
    for v in (4, -6, -15):                                           # knuckle bumps
        c = P(41 * k, v * k)
        r = 2 * husky
        dr.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=SKIN_L)
    return P(reach, 1 * k)
