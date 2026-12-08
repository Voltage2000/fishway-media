"""Reusable Cal front rig (canonical cal_idle only): alive while 'doing nothing', plus a front walk.

    import cal_rig as CR
    img, (fx, fy) = CR.cal(t, look=0, mood=CR.Mood(...), walk=None)   # 1x RGBA incl. his rod, feet centre

Everything is drawn at 1x on the canonical sprite (nearest-neighbour), so callers can scale it like any sprite.
  * blink           eyes painted shut for ~0.1 s on an irregular schedule (or forced by mood.lids)
  * breathing       upper body rises 1 px on each in-breath (legs stay planted)
  * weight shift    hips/upper body drift 1 px side to side, slowly
  * head            independent head moves: look (x), nod (y), shake (fast x)
  * face            mouth: 'smile' (canonical) / 'flat'; lids 0 open .. 0.5 half .. 1 shut; brow -1 down .. +1 up
  * walk            front walk cycle: alternating leg lifts with knee bend, 1 px body bob, slight sway
  * rod             his float rod in his left hand (screen left), drawn at 1x, fingers back over the grip
"""
import math
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SPR = os.path.join(ROOT, "library", "characters", "sprites")
BASE = np.asarray(Image.open(os.path.join(SPR, "cal_idle.png")).convert("RGBA")).copy()
H, W = BASE.shape[:2]
NECK, HIP, FOOT = 56, 100, 134
HAND = (11.7, 104.6)
EYES = ((35, 33, 41, 42), (51, 33, 56, 42))          # x0, y0, x1, y1
BROWS = (33, 27, 58, 33)                              # band holding both brows
MOUTH = (38, 47, 52, 53)
SKIN_C = tuple(int(v) for v in BASE[48, 46, :3])
LID = (34, 22, 18)
PAD_L, PAD_T = 40, 40                                 # room for the rod


@dataclass
class Mood:
    mouth: str = "smile"
    lids: float = 0.0
    brow: float = 0.0


def _rgb(a):
    return (a[..., i].astype(int) for i in range(4))


def _legs_mask(a):
    r, g, b, al = _rgb(a)
    skin = (r > 140) & (r - b > 45) & (r > g) & (al > 0)
    near = ndimage.binary_dilation(skin, iterations=1)
    y = np.arange(a.shape[0])[:, None] * np.ones(a.shape[1], int)[None, :]
    leg = (al > 0) & (((y >= HIP) & ~near) | (y >= FOOT))
    lab, n = ndimage.label(leg)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        for i, sz in enumerate(sizes, 1):
            if sz < 40:
                leg[lab == i] = False
    return leg


LEGM = _legs_mask(BASE)
_occ = (LEGM[FOOT:, :]).sum(0)
_xs = np.nonzero(_occ)[0]
_mid = int((_xs.min() + _xs.max()) / 2)
_win = _occ[_mid - 6:_mid + 7]
CROTCH = int(round(np.mean([_mid - 6 + i for i in range(len(_win)) if _win[i] == _win.min()])))


def _blink(t):
    """Irregular natural blinks (~every 2-4 s), 0.1 s long."""
    for t0 in (0.7, 3.1, 5.2, 7.9, 9.15, 11.3, 13.6, 16.0):
        if t0 <= t < t0 + 0.1:
            return 1.0
    return 0.0


def face(a, mood, blink):
    a = a.copy()
    lids = max(mood.lids, blink)
    if mood.brow:
        x0, y0, x1, y1 = BROWS
        band = a[y0:y1, x0:x1].copy()
        dy = -1 if mood.brow > 0 else 1
        if abs(mood.brow) >= 0.5:
            a[y0 + max(0, dy):y1 + min(0, dy), x0:x1] = band[max(0, -dy):band.shape[0] - max(0, dy)]
    if lids > 0.25:
        for x0, y0, x1, y1 in EYES:
            if lids >= 0.75:                                          # shut
                reg = a[y0:y1, x0:x1]
                reg[reg[..., 3] > 0, :3] = SKIN_C
                cy = (y0 + y1) // 2 + 1
                a[cy, x0 + 1:x1 - 1, :3] = LID
            else:                                                     # half-lidded: top half of the eye covered
                mid = (y0 + y1) // 2
                reg = a[y0:mid, x0:x1]
                reg[reg[..., 3] > 0, :3] = SKIN_C
                a[mid, x0:x1, :3] = LID
    if mood.mouth == "flat":
        x0, y0, x1, y1 = MOUTH
        reg = a[y0:y1, x0:x1]
        r, g, b, al = _rgb(reg)
        dark = (al > 0) & (r + g + b < 520) & (r > g)
        reg[dark, :3] = SKIN_C
        a[50, 42:49, :3] = (120, 56, 40)
    return a


def _line(a, p0, p1, col):
    x0, y0 = p0
    x1, y1 = p1
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        u = i / max(1, n - 1)
        x, y = int(round(x0 + (x1 - x0) * u)), int(round(y0 + (y1 - y0) * u))
        if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
            a[y, x] = col


def cal(t, look=0.0, nod=0.0, shake=0.0, mood=None, walk=None, breathe=True, sway=True, rod=True):
    """Returns (1x RGBA, (feet centre x, sole y)). walk = phase 0..1 of a front walk cycle, or None."""
    mood = mood or Mood()
    a = face(BASE, mood, _blink(t))
    legs = np.where(LEGM[..., None], a, 0).astype(np.uint8)
    up = np.where(LEGM[..., None], 0, a).astype(np.uint8)
    breath = 1 if (breathe and math.sin(2 * math.pi * t / 3.4) > 0.35) else 0
    hipx = int(round(1.0 * math.sin(2 * math.pi * t / 5.3))) if sway else 0
    bob, liftL, liftR = 0, 0, 0
    if walk is not None:
        s = math.sin(2 * math.pi * walk)
        liftL, liftR = max(0.0, s) * 6, max(0.0, -s) * 6
        bob = 1 if abs(s) < 0.5 else 0                                 # body rises as the legs pass
        hipx += int(round(1.2 * s))
    can = np.zeros((H + PAD_T + 10, W + PAD_L + 30, 4), np.uint8)
    ox, oy = PAD_L, PAD_T
    under = a[HIP - 4:HIP + 2].copy()                                 # waist underlay, so a 1 px breath never
    _blit(can, under, ox + hipx, oy + HIP - 4 - bob)                  # opens a see-through line at the belt
    for side, lift in ((-1, liftL), (1, liftR)):                      # legs: hip follows the body, boots planted
        src = legs.copy()
        if side < 0:
            src[:, CROTCH:] = 0
        else:
            src[:, :CROTCH] = 0
        lift = int(round(lift))
        h0 = FOOT - HIP
        h1 = h0 - lift
        for j in range(h1):
            u = j / max(1, h1 - 1)
            sy = HIP + int(round(j * (h0 - 1) / max(1, h1 - 1)))
            xo = int(round(hipx * (1 - u) + side * (1 if lift else 0) * math.sin(math.pi * u)))
            _blit_row(can, oy + HIP - bob + j, src[sy], ox + xo)
        for j, sy in enumerate(range(FOOT, H)):
            _blit_row(can, oy + HIP - bob + h1 + j - (lift if lift else 0) + lift, src[sy], ox)
    U = np.zeros_like(can)
    dy = breath + bob
    _blit(U, up, ox + hipx, oy - dy)
    hx, hy = ox + hipx + HAND[0], oy - dy + HAND[1]
    hl = np.zeros_like(U)
    nyc = oy - dy + NECK
    hl[:nyc] = U[:nyc]
    U[:nyc - 3] = 0                                                   # keep 3 rows of overlap at the collar
    dxh = int(round(look + shake))
    dyh = int(round(nod))
    if dxh or dyh:
        hl = np.roll(np.roll(hl, dxh, 1), dyh, 0)
    U = _over(U, hl)
    if rod:                                                           # float rod in his left hand, held in front
        L = 116
        lean = -0.17
        n = math.hypot(lean, 1)
        tip = (hx + lean / n * L, hy - L / n)
        butt = (hx - (tip[0] - hx) * 0.15, hy - (tip[1] - hy) * 0.15)
        rodl = np.zeros_like(U)
        _line(rodl, (butt[0] + 1, butt[1]), (tip[0] + 1, tip[1]), (70, 56, 46, 255))   # 2 px blank, lit edge
        _line(rodl, butt, tip, (28, 24, 24, 255))
        g = (hx + (tip[0] - hx) * 0.13, hy + (tip[1] - hy) * 0.13)
        _line(rodl, butt, g, (156, 108, 64, 255))                     # cork grip
        rx, ry = int(round(hx - 1)), int(round(hy + 5))
        rodl[ry:ry + 4, rx - 2:rx + 2] = (52, 52, 58, 255)            # centrepin reel
        rodl[ry, rx - 2:rx + 2] = (18, 18, 20, 255)
        for uu in (0.42, 0.64, 0.86):
            gx, gy = hx + (tip[0] - hx) * uu, hy + (tip[1] - hy) * uu
            if 0 <= int(gy) < rodl.shape[0]:
                rodl[int(gy), int(gx) - 1] = (200, 200, 206, 255)
        U = _over(U, rodl)
        fist = np.zeros_like(U)                                       # fingers back over the grip
        y0, y1, x0, x1 = int(hy - 8), int(hy + 8), int(hx - 8), int(hx + 8)
        reg = np.zeros_like(U)
        _blit(reg, up, ox + hipx, oy - dy)
        r, g, b, al = _rgb(reg)
        sk = (r > 140) & (r - b > 45) & (r > g) & (al > 0)
        box = np.zeros(sk.shape, bool)
        box[max(0, y0):y1, max(0, x0):x1] = True
        fist[sk & box] = reg[sk & box]
        U = _over(U, fist)
    out = _over(can, U)
    return Image.fromarray(out), (ox + CROTCH, oy + H - 1)


def _blit_row(dst, y, row, xo):
    if not 0 <= y < dst.shape[0]:
        return
    w = row.shape[0]
    x0, x1 = max(0, xo), min(dst.shape[1], xo + w)
    if x1 <= x0:
        return
    seg = row[x0 - xo:x1 - xo]
    m = seg[:, 3] > 0
    dst[y, x0:x1][m] = seg[m]


def _blit(dst, src, x, y):
    for j in range(src.shape[0]):
        _blit_row(dst, y + j, src[j], x)


def _over(a, b):
    m = b[..., 3] > 0
    out = a.copy()
    out[m] = b[m]
    return out


def export_assets(out_dir, fps=60):
    """Cal reaction set as transparent 1x PNGs: neutral, unimpressed build, head shake, look back, walk cycle."""
    os.makedirs(out_dir, exist_ok=True)
    clips = {
        "cal_idle_alive": [dict(t=f / fps) for f in range(int(4 * fps))],
        "cal_unimpressed": [dict(t=f / fps, mood=Mood("flat" if f > fps * 0.6 else "smile", 0.5 if f > fps else 0.0, -1 if f > fps * 0.4 else 0)) for f in range(int(2 * fps))],
        "cal_head_shake": [dict(t=f / fps, mood=Mood("flat", 1.0, -1), shake=2 * math.sin(2 * math.pi * 2.2 * f / fps)) for f in range(int(1.2 * fps))],
        "cal_walk_front": [dict(t=f / fps, walk=(f / fps / 0.9) % 1) for f in range(int(0.9 * fps))],
    }
    n = 0
    for name, frames in clips.items():
        d = os.path.join(out_dir, name)
        os.makedirs(d, exist_ok=True)
        for i, kw in enumerate(frames):
            im, _ = cal(**kw)
            im.save(os.path.join(d, f"{name}_{i:03d}.png"))
            n += 1
    return n
