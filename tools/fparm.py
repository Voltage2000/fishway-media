"""fparm.py - first-person arms for FISHWAY close-ups (pixel art, drawn at native resolution).

Two-bone arms (upper arm + forearm) solved with IK from an off-screen shoulder to a target hand position, so the
elbow always bends naturally and the limbs never stretch: lengths are fixed in pixels for a given shot scale.
Sleeves taper (thicker toward the camera), have a shadow side, a lit rim and fabric folds at the elbow; cuffs,
wrists and hands are drawn with fingers in a few grips:

    open   relaxed hand, fingers slightly curled
    pinch  thumb and index meeting (holding a bead or a line); returns the pinch point
    fist   fingers wrapped round something thin (line, hook, rod blank) along the forearm axis
    rod    fist round a rod grip that runs across the hand (knuckles on top, thumb along the grip)

    pts = arm(img, shoulder, target, L1, L2, widths=(w_sh, w_el, w_wr), palette=BRODY, side=-1, grip="pinch",
              wrist=0.0)        ->  dict(elbow, wrist, tip)
"""
import numpy as np
from PIL import ImageDraw

OUT = (18, 14, 16)
BRODY = dict(sleeve=(232, 170, 40), shade=(184, 120, 26), light=(255, 214, 110), cuff=(150, 96, 24),
             skin=(236, 172, 124), skin_d=(196, 128, 90), skin_l=(255, 206, 166), nail=(250, 214, 190))
CAL = dict(sleeve=(139, 125, 130), shade=(100, 90, 98), light=(178, 166, 172), cuff=(84, 76, 84),
           skin=(232, 168, 122), skin_d=(190, 124, 88), skin_l=(255, 204, 164), nail=(248, 212, 188))


def _ik(sh, tg, L1, L2, side):
    sh, tg = np.array(sh, float), np.array(tg, float)
    v = tg - sh
    d = float(np.hypot(*v))
    d = min(max(d, abs(L1 - L2) + 1), L1 + L2 - 0.5)
    u = v / max(1e-6, np.hypot(*v))
    tg = sh + u * d
    a = np.arccos(np.clip((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
    ang = np.arctan2(u[1], u[0]) + side * a
    el = sh + L1 * np.array([np.cos(ang), np.sin(ang)])
    return el, tg


def _seg(d, p0, p1, w0, w1, pal, light_side, bulge=0.12):
    """Sleeve segment with a soft muscle/fabric bulge (not a straight-sided bar), shadow side, lit rim, creases."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    L = max(1e-6, np.hypot(*v))
    u = v / L
    n = np.array([-v[1], v[0]]) / L
    ss = np.linspace(0, 1, 12)
    wid = lambda s, k=1.0: (w0 + (w1 - w0) * s) / 2 * (1 + bulge * np.sin(np.pi * s) * k)
    left = [p0 + u * L * s + n * wid(s, 1.0) for s in ss]
    right = [p0 + u * L * s - n * wid(s, 0.6) for s in ss]
    d.polygon([tuple(x) for x in left + right[::-1]], fill=OUT)
    li = [p0 + u * L * s + n * (wid(s, 1.0) - 1.5) for s in ss]
    ri = [p0 + u * L * s - n * (wid(s, 0.6) - 1.5) for s in ss]
    d.polygon([tuple(x) for x in li + ri[::-1]], fill=pal["sleeve"])
    sg = -light_side
    sh = [p0 + u * L * s + sg * n * (wid(s, 1.0 if sg > 0 else 0.6) - 1.5) for s in ss]
    mid = [p0 + u * L * s + sg * n * wid(s) * 0.15 for s in ss]
    d.polygon([tuple(x) for x in sh + mid[::-1]], fill=pal["shade"])
    lt = [p0 + u * L * s + light_side * n * (wid(s, 1.0 if light_side > 0 else 0.6) - 2) for s in ss]
    lt2 = [p0 + u * L * s + light_side * n * (wid(s, 1.0 if light_side > 0 else 0.6) - 5) for s in ss]
    d.polygon([tuple(x) for x in lt + lt2[::-1]], fill=pal["light"])
    for k, s0 in enumerate((0.3, 0.52, 0.74)):                           # diagonal fabric creases
        c = p0 + u * L * s0
        a = c + n * wid(s0) * 0.7 * sg
        b = c + u * L * 0.07 - n * wid(s0) * 0.1 * sg
        d.line([tuple(a), tuple(b)], fill=pal["shade"], width=2)
    return n


def arm(img, shoulder, target, L1, L2, widths, palette, side=1, grip="open", wrist=0.0, light_side=1, curl=0.0):
    d = ImageDraw.Draw(img)
    pal = palette
    el, tg = _ik(shoulder, target, L1, L2, side)
    w_sh, w_el, w_wr = widths
    # forearm stops at the cuff; the hand starts at the wrist
    fv = tg - el
    fl = np.hypot(*fv)
    fu = fv / max(1e-6, fl)
    cuff_end = el + fu * (fl - w_wr * 0.15)
    _seg(d, shoulder, el, w_sh, w_el, pal, light_side)
    r = w_el / 2                                                         # elbow joint, rounded
    d.ellipse([el[0] - r, el[1] - r, el[0] + r, el[1] + r], fill=OUT)
    d.ellipse([el[0] - r + 1.5, el[1] - r + 1.5, el[0] + r - 1.5, el[1] + r - 1.5], fill=pal["sleeve"])
    n = _seg(d, el, cuff_end, w_el, w_wr * 1.05, pal, light_side)
    for k in (0.18, 0.3):                                                # folds where the sleeve bunches at the elbow
        c = el + fu * fl * k
        d.line([tuple(c + n * w_el * 0.32), tuple(c + fu * 4 - n * w_el * 0.1)], fill=pal["shade"], width=2)
    # cuff band
    c0, c1 = cuff_end - fu * w_wr * 0.35, cuff_end
    q = [c0 + n * w_wr * 0.56, c1 + n * w_wr * 0.56, c1 - n * w_wr * 0.56, c0 - n * w_wr * 0.56]
    d.polygon([tuple(x) for x in q], fill=OUT)
    q = [c0 + n * (w_wr * 0.56 - 1.5), c1 + n * (w_wr * 0.56 - 1.5), c1 - n * (w_wr * 0.56 - 1.5), c0 - n * (w_wr * 0.56 - 1.5)]
    d.polygon([tuple(x) for x in q], fill=pal["cuff"])
    tip = hand(d, cuff_end, fu, w_wr, pal, grip, wrist, light_side, curl)
    return dict(elbow=tuple(el), wrist=tuple(cuff_end), tip=tip)


def _rot(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])


def _blob(d, c, rx, ry, ang, fill, outline=OUT):
    pts = [tuple(c + _rot(np.array([np.cos(a) * rx, np.sin(a) * ry]), ang)) for a in np.linspace(0, 2 * np.pi, 18)]
    d.polygon(pts, fill=fill, outline=outline)


def _finger(d, base, direction, length, width, pal, bend=0.0, segs=3):
    """A finger as a chain of rounded segments that curls by `bend` radians per joint."""
    p = np.array(base, float)
    u = np.array(direction, float) / max(1e-6, np.hypot(*direction))
    pts = [p.copy()]
    for k in range(segs):
        u = _rot(u, bend)
        p = p + u * length / segs
        pts.append(p.copy())
    for k in range(segs):
        a, b = pts[k], pts[k + 1]
        d.line([tuple(a), tuple(b)], fill=OUT, width=int(width + 2))
    for k in range(segs + 1):
        r = width / 2 + 1
        d.ellipse([pts[k][0] - r, pts[k][1] - r, pts[k][0] + r, pts[k][1] + r], fill=OUT)
    for k in range(segs):
        a, b = pts[k], pts[k + 1]
        d.line([tuple(a), tuple(b)], fill=pal["skin"], width=int(width))
    for k in range(segs + 1):
        r = width / 2
        d.ellipse([pts[k][0] - r, pts[k][1] - r, pts[k][0] + r, pts[k][1] + r], fill=pal["skin"])
    d.line([tuple(pts[-2] + _rot(u, 1.57) * width * 0.25), tuple(pts[-1] + _rot(u, 1.57) * width * 0.25)], fill=pal["skin_l"])
    nl = pts[-1] - u * width * 0.25
    d.ellipse([nl[0] - width * 0.25, nl[1] - width * 0.25, nl[0] + width * 0.25, nl[1] + width * 0.25], fill=pal["nail"])
    return pts[-1]


def hand(d, wrist, fu, w, pal, grip="open", wrist_ang=0.0, light_side=1, curl=0.0):
    """Hand at the end of the forearm. fu = forearm direction (points toward the fingers)."""
    u = _rot(fu, wrist_ang)
    n = np.array([-u[1], u[0]])
    palm_len, palm_w = w * 1.3, w * 1.2
    pc = np.array(wrist) + u * palm_len * 0.55
    ang = np.arctan2(u[1], u[0])
    fw = max(3.0, w * 0.25)
    if grip == "rod":                                                     # fist round a grip crossing the hand
        _blob(d, pc, palm_len * 0.6, palm_w * 0.55, ang, pal["skin"])
        for k in range(4):                                               # knuckle row across the top
            c = pc + u * palm_len * 0.42 + n * (k - 1.5) * palm_w * 0.24
            _blob(d, c, fw * 0.75, fw * 0.6, ang, pal["skin"])
            d.point(tuple(c - u * 1), fill=pal["skin_d"])
        th = pc - n * light_side * palm_w * 0.5 + u * palm_len * 0.1
        _finger(d, th, u * 0.6 + n * light_side * 0.2, palm_len * 0.55, fw * 1.1, pal, 0.0, 2)
        d.line([tuple(pc - n * palm_w * 0.4 - u * palm_len * 0.2), tuple(pc + n * palm_w * 0.3 - u * palm_len * 0.25)], fill=pal["skin_d"])
        return tuple(pc + u * palm_len * 0.5)
    wr = np.array(wrist)
    poly = [wr + n * palm_w * 0.36, wr + u * palm_len * 0.5 + n * palm_w * 0.5, wr + u * palm_len * 0.9 + n * palm_w * 0.46,
            wr + u * palm_len * 0.98, wr + u * palm_len * 0.9 - n * palm_w * 0.46, wr + u * palm_len * 0.5 - n * palm_w * 0.5,
            wr - n * palm_w * 0.36]
    d.polygon([tuple(x) for x in poly], fill=pal["skin"], outline=OUT)
    for k in range(4):                                                    # tendons / knuckle highlights on the back of the hand
        a0 = wr + u * palm_len * 0.25 + n * (k - 1.5) * palm_w * 0.12
        a1 = wr + u * palm_len * 0.8 + n * (k - 1.5) * palm_w * 0.24
        d.line([tuple(a0), tuple(a1)], fill=pal["skin_d"])
        d.point(tuple(a1), fill=pal["skin_l"])
    d.line([tuple(pc - n * palm_w * 0.35 + u * palm_len * 0.3), tuple(pc + n * palm_w * 0.35 + u * palm_len * 0.3)], fill=pal["skin_d"])
    d.line([tuple(pc - n * light_side * palm_w * 0.42), tuple(pc - n * light_side * palm_w * 0.42 + u * palm_len * 0.3)], fill=pal["skin_l"])
    base = np.array(wrist) + u * palm_len * 0.9
    if grip == "pinch":
        bends = (0.9 + curl, 1.0 + curl, 1.05 + curl)
        for k, b in zip((0.5, 1.5, 2.3), bends):                         # middle/ring/little fingers curled under
            _finger(d, base + n * (k - 0.6) * palm_w * 0.24 * light_side, u, palm_len * 0.5, fw, pal, b * light_side, 3)
        ix = _finger(d, base - n * 0.55 * palm_w * 0.24 * light_side, _rot(u, -0.2 * light_side), palm_len * 0.66, fw, pal, 0.34 * light_side, 3)
        th0 = pc - n * light_side * palm_w * 0.48
        thd = (ix - th0)
        tl = np.hypot(*thd)
        _finger(d, th0, thd, tl * 0.92, fw * 1.15, pal, 0.0, 2)
        return tuple(ix)
    if grip == "fist":
        for k in range(4):
            _finger(d, base + n * (k - 1.5) * palm_w * 0.24, u, palm_len * 0.55, fw, pal, 1.0, 3)
        th0 = pc - n * light_side * palm_w * 0.5
        _finger(d, th0, u + n * light_side * 0.6, palm_len * 0.55, fw * 1.15, pal, 0.25 * light_side, 2)
        return tuple(base + u * palm_len * 0.15)
    # open
    tip = None
    for k in range(4):
        L = palm_len * (0.78 if k in (1, 2) else 0.66)
        tip_k = _finger(d, base + n * (k - 1.5) * palm_w * 0.24, _rot(u, (k - 1.5) * 0.07), L, fw, pal, 0.18 + curl, 3)
        if k == 1:
            tip = tip_k
    th0 = pc - n * light_side * palm_w * 0.48
    _finger(d, th0, _rot(u, -0.7 * light_side), palm_len * 0.6, fw * 1.15, pal, 0.15 * light_side, 2)
    return tuple(tip)


def arm_to(img, shoulder, point, L1, L2, widths, palette, side=1, grip="rod", wrist=0.0, light_side=1, curl=0.0, reach=0.6):
    """Like arm(), but places the hand so its palm centre (reach ~0.6 of the palm length past the wrist) lands on
    `point` (a rod grip, a line): the wrist target is solved in three passes along the forearm direction."""
    w = widths[2]
    pl = w * 1.3 * reach
    tgt = np.array(point, float)
    for _ in range(3):
        el, tg = _ik(shoulder, tgt, L1, L2, side)
        u = _rot((tg - el) / max(1e-6, np.hypot(*(tg - el))), wrist)
        tgt = np.array(point, float) - u * pl
    return arm(img, shoulder, tgt, L1, L2, widths, palette, side, grip, wrist, light_side, curl)
