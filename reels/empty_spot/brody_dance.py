"""Reusable Brody dance rig (canonical Master Sprite Sheet V2 art only). No world, no rendering: pure 1x sprites.

    import brody_dance as BD
    img, (fx, fy) = BD.dance_frame(t_since_dance_start)     # 1x RGBA + where his feet centre sits in it
    img, (fx, fy) = BD.rig("brody_react", squat=4, head=3)   # any single pose

How it works (see README in this folder):
  * Legs are cut from brody_idle and bent per frame (squat, knees out, steps, foot lifts); the boots are
    copied row-for-row, never squashed, so planted feet stay planted. The hip can shift over planted feet.
  * The upper body is the canonical pose that matches each dance-sheet pose (laugh / cheer / pump / point),
    aligned over the idle legs, rotated at the hip; the head tilts separately at the neck.
  * All transforms happen at 1x with nearest-neighbour, so the pixel grid never changes; callers scale up.
"""
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SPR = os.path.join(ROOT, "library", "characters", "sprites")
BEAT = 60.0 / 158.0          # one step every 0.38 s (even grid; not synced to any particular audio excerpt)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _load(n):
    return np.asarray(Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")).copy()


def _keep_big(mask, min_px):
    lab, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        for i, sz in enumerate(sizes, 1):
            if sz < min_px:
                mask[lab == i] = False
    return mask


def _main_only(a):
    """Drops the little excitement marks baked into some poses (anything not touching the body)."""
    lab, n = ndimage.label(a[..., 3] > 0)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        keep = 1 + int(np.argmax(sizes))
        a[(lab != keep) & (lab > 0)] = 0
    return a


def _rgb(a):
    return (a[..., i].astype(int) for i in range(4))


def _leg_mask(a):
    """Khaki trousers + boots (+ their outline), below the jacket hem. Hands, jacket and pack stay upper body."""
    r, g, b, al = _rgb(a)
    y = np.arange(a.shape[0])[:, None] * np.ones(a.shape[1], int)[None, :]
    black = (r < 45) & (g < 45) & (b < 45)
    orange = (r > 150) & (b < 40) & (g < 120)
    navy = b > r + 8
    leg = (al > 0) & (((y >= 100) & (r < 190) & ~orange & ~navy & ~black) | (y >= 136))
    skin = (r > 200) & (g > 120) & (r - b > 60) & (al > 0)
    near_hand = ndimage.binary_dilation(skin, iterations=2)
    for _ in range(2):
        leg = leg | (ndimage.binary_dilation(leg) & black & (al > 0) & (y >= 104) & ~near_hand)
    return _keep_big(leg, 60)


IDLE = _load("brody_idle")
LEGM = _leg_mask(IDLE)
LEGS = np.where(LEGM[..., None], IDLE, 0).astype(np.uint8)
BOT = int(np.nonzero(IDLE[..., 3].any(1))[0].max())
HIP, FOOT = 100, 136


def _boot_cx(a):
    return float(np.nonzero(a[FOOT:, :, 3] > 0)[1].mean())


def _crotch(legs):
    occ = (legs[FOOT - 6:BOT + 1, :, 3] > 0).sum(0)
    xs = np.nonzero(occ)[0]
    mid = int((xs.min() + xs.max()) / 2)
    win = occ[mid - 8:mid + 9]
    return int(round(np.mean([mid - 8 + i for i in range(len(win)) if win[i] == win.min()])))


CROTCH = _crotch(LEGS)
_fill = ndimage.binary_closing(LEGM, iterations=3) & ~LEGM            # trouser cloth the idle hands covered
_fill[:104] = False
_fill[FOOT - 8:] = False
_fill[:, CROTCH - 3:CROTCH + 4] = False
LEGS[_fill] = (144, 110, 66, 255)
IDLE_CX = _boot_cx(IDLE)


def _tidy_upper(a, name):
    a = a.copy()
    r, g, b, al = _rgb(a)
    skin = (r > 200) & (g > 120) & (r - b > 60) & (al > 0)
    near = ndimage.binary_dilation(skin, iterations=2)
    low = np.zeros(skin.shape, bool)
    low[108:] = True
    a[low & (al > 0) & ~near & ~((b > r + 8) & (al > 0))] = 0
    if name == "brody_point":
        w = a.shape[1]
        cut = np.zeros(skin.shape, bool)
        cut[:, w - 5:] = True
        a[cut & ((r + g + b > 600) | (r + g + b < 200))] = 0
    return a


POSES = {}
for _n in ("brody_idle", "brody_react", "brody_laugh", "brody_cheer", "brody_pump", "brody_point", "brody_think"):
    _a = _load(_n)
    _up = np.where(_leg_mask(_a)[..., None], 0, _a).astype(np.uint8)
    _up = _main_only(_tidy_upper(_up, _n))
    POSES[_n] = (_up, int(round(IDLE_CX - _boot_cx(_a))), BOT - int(np.nonzero(_a[..., 3].any(1))[0].max()))


def _paste_row(out, y, row, xo):
    if not 0 <= y < out.shape[0]:
        return
    w = row.shape[0]
    x0, x1 = max(0, xo), min(out.shape[1], xo + w)
    if x1 <= x0:
        return
    seg = row[x0 - xo:x1 - xo]
    m = seg[:, 3] > 0
    out[y, x0:x1][m] = seg[m]


def _leg(side, squat, lift, step, knee, hipx):
    """One leg bent. Hip end follows the body (hipx), boot end stays at `step` (planted foot never slides)."""
    src = LEGS.copy()
    if side < 0:
        src[:, CROTCH:] = 0
    else:
        src[:, :CROTCH] = 0
    out = np.zeros((BOT + 40, LEGS.shape[1] + 60, 4), np.uint8)
    ox = 30
    h0 = FOOT - HIP
    h1 = max(14, h0 - squat - lift)
    top = HIP + squat
    for j in range(h1):
        u = j / max(1, h1 - 1)
        sy = HIP + int(round(j * (h0 - 1) / max(1, h1 - 1)))
        xo = int(round(step * u + hipx * (1 - u) + side * knee * math.sin(math.pi * u)))
        _paste_row(out, top + j, src[sy], ox + xo)
    for j, sy in enumerate(range(FOOT, BOT + 1)):
        _paste_row(out, top + h1 + j, src[sy], ox + int(round(step)))
    return out, ox


def _rot(img, ang, cx, cy):
    return img.rotate(ang, resample=Image.NEAREST, center=(cx, cy))


NECK, HEAD_X0 = 60, 30
CW, CH, OX, OY = 220, 210, 60, 40        # working canvas and where the rig origin sits in it


def rig(pose, squat=0, liftL=0, liftR=0, stepL=0, stepR=0, kneeL=0, kneeR=0, torso=0.0, head=0.0,
        sway=0, hop=0, headx=0):
    """Brody at 1x. Angles in degrees (+ = counter-clockwise). Returns (RGBA canvas, rest-pose feet centre)."""
    up, pdx, pdy = POSES[pose]
    squat, sway, hop, headx = int(round(squat)), int(round(sway)), int(round(hop)), int(round(headx))
    can = Image.new("RGBA", (CW, CH))
    for side, lift, step, knee in ((-1, liftL, stepL, kneeL), (1, liftR, stepR, kneeR)):
        lay, lox = _leg(side, squat, int(round(lift)), step, knee, sway)
        can.alpha_composite(Image.fromarray(lay), (OX - lox, OY))
    U = Image.new("RGBA", (CW, CH))
    U.alpha_composite(Image.fromarray(up), (OX + pdx + sway, OY + pdy + squat))
    hx, hy = OX + IDLE_CX + sway, OY + HIP + squat + 4
    if head or headx:
        a = np.asarray(U).copy()
        hl = np.zeros_like(a)
        nx0, ny = OX + pdx + sway + HEAD_X0, OY + pdy + squat + NECK
        hl[:ny, nx0:] = a[:ny, nx0:]                                  # body keeps its own head underneath,
        body = Image.fromarray(a)                                     # so a tilted head never opens a gap
        h = _rot(Image.fromarray(hl), head, nx0 + 30, ny)
        if headx:
            h = h.transform(h.size, Image.AFFINE, (1, 0, -headx, 0, 1, 0), resample=Image.NEAREST)
        body.alpha_composite(h)
        U = body
    if torso:
        U = _rot(U, torso, hx, hy)
    can.alpha_composite(U)
    if hop:
        can = can.transform(can.size, Image.AFFINE, (1, 0, 0, 0, 1, hop), resample=Image.NEAREST)   # +hop = up
    return can, (OX + IDLE_CX, OY + BOT)


# ------------------------------------------------------------------ choreography (dance sheet = reference only)
#   1 fists at chest, knees wide -> laugh      5 fist up, lean the other way -> pump
#   2 elbows out, bounce         -> cheer      6 fists at chest, deep squat  -> laugh
#   3 point, lunge               -> point      7 point low, deep lunge       -> point
#   4 fist pump, lean back       -> pump       8 both fists up, hop          -> cheer
MOVES = [
    dict(pose="brody_laugh", squat=7, kneeL=4, kneeR=4, torso=0, head=-3, sway=-2),
    dict(pose="brody_cheer", squat=2, liftR=6, stepR=2, torso=5, head=4, sway=2),
    dict(pose="brody_point", squat=6, stepR=7, kneeR=3, torso=-7, head=-2, sway=4),
    dict(pose="brody_pump", squat=1, liftL=6, stepL=-2, torso=7, head=5, sway=-2),
    dict(pose="brody_pump", squat=2, liftR=6, stepR=2, torso=-6, head=-4, sway=3),
    dict(pose="brody_laugh", squat=8, kneeL=5, kneeR=5, torso=2, head=3, sway=0),
    dict(pose="brody_point", squat=10, stepR=9, stepL=-3, kneeR=4, torso=-9, head=-3, sway=5),
    dict(pose="brody_cheer", squat=0, stepL=-3, stepR=3, torso=0, head=0, sway=0, hop=8),
]
KEYS = ("squat", "liftL", "liftR", "stepL", "stepR", "kneeL", "kneeR", "torso", "head", "sway", "hop", "headx")
REST = dict(pose="brody_idle", **{k: 0 for k in KEYS})
ARMS_OUT = {"brody_cheer", "brody_pump", "brody_point"}


def _mix(a, b, u):
    out = dict(pose=b["pose"] if u >= 0.5 else a["pose"])
    for k in KEYS:
        out[k] = a.get(k, 0) * (1 - u) + b.get(k, 0) * u
    return out


def dance_state(td):
    """Dance pose at td seconds after the first step. Continuous: every frame differs (no held frames)."""
    b = max(0.0, td) / BEAT
    i, u = int(b), b - int(b)
    prev = MOVES[(i - 1) % 8] if i > 0 else dict(REST, squat=5)
    cur = MOVES[i % 8]
    if (i // 8) % 2 == 1:                                             # second time round: feet swap
        cur = dict(cur, liftL=cur.get("liftR", 0), liftR=cur.get("liftL", 0))
    k = ease(u / 0.5)
    st = _mix(prev, cur, k)
    if prev["pose"] in ARMS_OUT and cur["pose"] in ARMS_OUT and prev["pose"] != cur["pose"] and 0.18 < u < 0.42:
        st["pose"] = "brody_laugh"                                    # breakdown pose between two big arm shapes
    if cur.get("hop"):
        st["hop"] = cur["hop"] * math.sin(math.pi * min(1.0, u / 0.7))
    # secondary motion that keeps going through the holds
    side = 1 if i % 2 else -1
    st["sway"] += 2.0 * math.sin(2 * math.pi * 2 * b)                 # shoulder shimmy, two per step
    st["squat"] += 2.0 * (0.5 - 0.5 * math.cos(2 * math.pi * b))     # knee bounce
    st["head"] += 3.0 * math.sin(2 * math.pi * b + 0.9) * side        # head bob, lags the body
    st["torso"] += 2.0 * math.sin(2 * math.pi * b + 0.4) * side
    st["headx"] = 1.0 * math.sin(2 * math.pi * b + 1.6)
    if u < 0.16:                                                      # landing compression on each step
        st["squat"] += 2.0 * (1 - u / 0.16)
    return st


def dance_frame(td):
    st = dict(dance_state(td))
    pose = st.pop("pose")
    return rig(pose, **st)


def export_assets(out_dir, fps=60, beats=16):
    """Writes the dance as transparent 1x PNGs (one full 16-step routine) + a contact sheet."""
    os.makedirs(out_dir, exist_ok=True)
    n = int(round(beats * BEAT * fps))
    tiles = []
    for f in range(n):
        im, _ = dance_frame(f / fps)
        im.save(os.path.join(out_dir, f"brody_dance_{f:03d}.png"))
        if f % max(1, n // 32) == 0:
            tiles.append(im)
    sheet = Image.new("RGBA", (CW * 8, CH * ((len(tiles) + 7) // 8)), (40, 44, 52, 255))
    for j, im in enumerate(tiles):
        sheet.alpha_composite(im, (CW * (j % 8), CH * (j // 8)))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(out_dir, "_brody_dance_sheet.png"))
    return n
