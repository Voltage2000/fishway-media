"""FISHWAY | The Empty Fishing Spot (standalone Cal & Brody comedy reel, 11.4 s, 30 fps, 1080x1920).

Hook: "When you get to your fishing spot and nobody's there". Brody dances, Cal does not.

How it is built (all local, no generation credits):
  * Environment: the existing Humber River world (tools/humber.py) at golden hour, with an autumn leaf palette
    swapped in at runtime (tools/humber.py itself is unchanged). Static camera, so only the water, light and
    leaves move.
  * Characters: ONLY the canonical Master Sprite Sheet V2 sprites (library/characters/sprites). The supplied
    dance sheet is used as choreography reference only; its off-model art (grey cap, olive hoodie, backpack on
    Cal) is never drawn.
  * Brody's dance: a cut-out rig built from the canonical sprites. His legs are cut from brody_idle and bent
    per frame (squat, knees out, steps, foot lifts, hops) with the boots kept undeformed; his upper body comes
    from the canonical pose that matches each dance pose (laugh / cheer / pump / point) and is rotated at the
    hip, with the head tilting separately at the neck. Everything is rotated at 1x and scaled 2x nearest, so the
    pixel grid stays consistent.
  * Music: 'I Must Apologise' (PinkPantheress) is a licensed track, so it is NOT in the file. The dance is timed
    to its tempo (79 BPM, felt in double time = 158 BPM, so one step every 0.38 s); add the song in Instagram.

Run:  python3 reels/empty_spot/empty_spot.py --worker   (renders missing frames)
      python3 reels/empty_spot/empty_spot.py --encode   (video + ambience mix)
      python3 reels/empty_spot/empty_spot.py --still T  (one test frame to /tmp/e2/es_still.png)
"""
import math
import os
import subprocess
import sys

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
sys.path[:0] = [os.path.join(D, p) for p in ("../skilltree", "../../tools", "../feels_anim", "../feels_ep03", "../feels_ep02", "../feels")]

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import humber as Hm
import fwtitle as TT

FPS, DUR = 30, 11.4
NF = int(round(FPS * DUR))
NW, NH = 540, 960
SPR = os.path.join(ROOT, "library", "characters", "sprites")
FR = "/tmp/e2/es_frames"
OUT = os.path.join(ROOT, "library", "reels", "empty_spot")
HOOK = ["When you get to your fishing spot", "and nobody's there"]
BEAT = 60.0 / 158.0                     # 'I Must Apologise': 79 BPM, danced in double time


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pace(t, a, b):
    return ease((t - a) / (b - a))


# ================================================================== environment: Humber bank, autumn
AUTUMN = {"oak": [(70, 38, 22), (112, 60, 28), (152, 92, 40), (196, 132, 64)],
          "maple": [(84, 26, 18), (140, 44, 24), (192, 76, 34), (232, 122, 54)],
          "ash": [(92, 70, 24), (146, 112, 34), (196, 158, 52), (232, 204, 96)],
          "cottonwood": [(70, 66, 26), (112, 104, 38), (160, 146, 58), (206, 190, 96)],
          "silvermaple": [(96, 44, 26), (156, 76, 34), (206, 116, 48), (238, 164, 84)],
          "basswood": [(88, 76, 28), (138, 118, 40), (186, 160, 58), (226, 200, 104)],
          "birch": [(104, 84, 20), (162, 130, 30), (212, 178, 50), (244, 216, 104)]}
Hm.PAL.update(AUTUMN)
WORLD = Hm.World()
CZ = 36.0
CAM = Hm.Cam(float(Hm.centre(CZ) + Hm.edge_e(CZ)) + 1.5, CZ, h=1.9, yaw=math.radians(-18), f=420, hor=520)
GROUND = 838                             # native y of the characters' feet (2.5 m in front of the camera)
K = 2                                    # every character pixel = 2x2 native pixels (4x4 in the 1080p output)


# ================================================================== canonical sprites -> rig parts
def _load(n):
    return np.asarray(Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")).copy()


def _main_only(a):
    """Drops the little yellow excitement marks baked into some poses (anything not touching the body)."""
    lab, n = ndimage.label(a[..., 3] > 0)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        keep = 1 + int(np.argmax(sizes))
        a[(lab != keep) & (lab > 0)] = 0
    return a


def _leg_mask(a):
    """Khaki trousers + boots (+ their black outline), below the jacket hem. Hands (skin), jacket (yellow/orange)
    and the navy pack stay with the upper body."""
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    y = np.arange(a.shape[0])[:, None] * np.ones(a.shape[1], int)[None, :]
    black = (r < 45) & (g < 45) & (b < 45)
    orange = (r > 150) & (b < 40) & (g < 120)
    navy = b > r + 8
    leg = (al > 0) & (((y >= 100) & (r < 190) & ~orange & ~navy & ~black) | (y >= 136))
    skin = (r > 200) & (g > 120) & (r - b > 60) & (al > 0)
    near_hand = ndimage.binary_dilation(skin, iterations=2)
    for _ in range(2):                                                # pick up the trouser outline (not the hands')
        grow = ndimage.binary_dilation(leg) & black & (al > 0) & (y >= 104) & ~near_hand
        leg = leg | grow
    lab, n = ndimage.label(leg)                                       # drop stray specks (hand/hem outline bits)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        for i, sz in enumerate(sizes, 1):
            if sz < 60:
                leg[lab == i] = False
    return leg


IDLE = _load("brody_idle")
LEGM = _leg_mask(IDLE)
LEGS = np.where(LEGM[..., None], IDLE, 0).astype(np.uint8)
_CROTCH0 = None                                                       # (set below, from the unfilled legs)
BOT = int(np.nonzero(IDLE[..., 3].any(1))[0].max())                  # sole row
HIP = 100                                                             # top of the trouser piece
FOOT = 136                                                            # boots below this row are never squashed


def _boot_cx(a):
    m = a[FOOT:, :, 3] > 0
    return float(np.nonzero(m)[1].mean())


def _crotch(legs):
    occ = (legs[FOOT - 6:BOT + 1, :, 3] > 0).sum(0)
    xs = np.nonzero(occ)[0]
    mid = (xs.min() + xs.max()) / 2
    cand = [x for x in range(int(mid) - 8, int(mid) + 9) if occ[x] == occ[int(mid) - 8:int(mid) + 9].min()]
    return int(round(np.mean(cand)))


CROTCH = _crotch(LEGS)
_closed = ndimage.binary_closing(LEGM, iterations=3) & ~LEGM          # trouser cloth the idle hands were covering
_closed[:104] = False
_closed[FOOT - 8:] = False
_closed[:, CROTCH - 3:CROTCH + 4] = False
LEGS[_closed] = (144, 110, 66, 255)


def _tidy_upper(a, name):
    """Below the jacket hem only the hands (skin + their outline) belong to the upper body; leftover trouser
    outline bits would otherwise float beside the bent legs."""
    a = a.copy()
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    skin = (r > 200) & (g > 120) & (r - b > 60) & (al > 0)
    near = ndimage.binary_dilation(skin, iterations=2)
    low = np.zeros(skin.shape, bool); low[108:] = True
    navy = (b > r + 8) & (al > 0)
    drop = low & (al > 0) & ~near & ~navy
    a[drop] = 0
    if name == "brody_point":                                         # a sliver of the next sheet tile at the edge
        w = a.shape[1]
        bright = (r + g + b > 600)
        cut = np.zeros(skin.shape, bool); cut[:, w - 5:] = True
        a[cut & (bright | ((r + g + b) < 200))] = 0
    return a
IDLE_CX = _boot_cx(IDLE)
POSES = {}
for _n in ("brody_idle", "brody_react", "brody_laugh", "brody_cheer", "brody_pump", "brody_point"):
    _a = _load(_n)
    _up = np.where(_leg_mask(_a)[..., None], 0, _a).astype(np.uint8)
    _up = _tidy_upper(_up, _n)
    _up = _main_only(_up)
    _dx = IDLE_CX - _boot_cx(_a)                                      # align each pose's body over the idle legs
    _dy = BOT - int(np.nonzero(_a[..., 3].any(1))[0].max())
    POSES[_n] = (_up, int(round(_dx)), _dy)


# ------------------------------------------------------------------ leg deformation
def _leg(side, squat, lift, step, knee):
    """One leg (side -1 = screen-left leg, +1 = screen-right), bent: returns an RGBA layer in rig space."""
    src = LEGS.copy()
    if side < 0:
        src[:, CROTCH:] = 0
    else:
        src[:, :CROTCH] = 0
    out = np.zeros((BOT + 40, LEGS.shape[1] + 60, 4), np.uint8)
    ox = 30
    h0 = FOOT - HIP                                                   # thigh + shin rows
    h1 = max(14, h0 - squat - lift)
    top = HIP + squat                                                 # where the hip now sits
    for j in range(h1):                                               # thigh + shin, compressed, knee pushed out
        u = j / max(1, h1 - 1)
        sy = HIP + int(round(j * (h0 - 1) / max(1, h1 - 1)))
        xo = int(round(step * u + side * knee * math.sin(math.pi * u)))
        y = top + j
        row = src[sy]
        _paste_row(out, y, row, ox + xo)
    for j, sy in enumerate(range(FOOT, BOT + 1)):                     # boot, rigid
        y = top + h1 + j
        _paste_row(out, y, src[sy], ox + int(round(step)))
    return out, ox


def _paste_row(out, y, row, xo):
    if not 0 <= y < out.shape[0]:
        return
    w = row.shape[0]
    x0, x1 = max(0, xo), min(out.shape[1], xo + w)
    if x1 <= x0:
        return
    seg = row[x0 - xo:x1 - xo]
    m = seg[:, 3] > 0
    tgt = out[y, x0:x1]
    tgt[m] = seg[m]


def _rot(img, ang, cx, cy):
    return img.rotate(ang, resample=Image.NEAREST, center=(cx, cy))


NECK = 60                                # chin/beard line (rig rows)
HEAD_X0 = 30                             # head layer starts right of the rods and net


def brody_rig(pose, squat=0, liftL=0, liftR=0, stepL=0, stepR=0, kneeL=0, kneeR=0, torso=0.0, head=0.0,
              sway=0, hop=0, face=None):
    """Brody at 1x: canonical pose upper body on bent idle legs. Angles in degrees (+ = counter-clockwise)."""
    up, pdx, pdy = POSES[pose]
    Wc, Hc = 220, 210
    ox, oy = 60, 40                                                   # rig origin inside the working canvas
    can = Image.new("RGBA", (Wc, Hc))
    for side, lift, step, knee in ((-1, liftL, stepL, kneeL), (1, liftR, stepR, kneeR)):
        lay, lox = _leg(side, squat, lift, step, knee)
        can.alpha_composite(Image.fromarray(lay), (ox - lox + sway // 3, oy))
    U = Image.new("RGBA", (Wc, Hc))
    U.alpha_composite(Image.fromarray(up), (ox + pdx + sway, oy + pdy + squat))
    hx, hy = ox + IDLE_CX + sway, oy + HIP + squat + 4                 # hip pivot
    if head:
        a = np.asarray(U).copy()
        hl = np.zeros_like(a)
        nx0 = ox + pdx + sway + HEAD_X0
        ny = oy + pdy + squat + NECK
        hl[:ny, nx0:] = a[:ny, nx0:]                                  # the body keeps its own head underneath,
        body = Image.fromarray(a)                                     # so the tilted head never opens a gap
        body.alpha_composite(_rot(Image.fromarray(hl), head, nx0 + 30, ny))
        U = body
    if torso:
        U = _rot(U, torso, hx, hy)
    can.alpha_composite(U)
    if hop:
        can = can.transform(can.size, Image.AFFINE, (1, 0, 0, 0, 1, hop), resample=Image.NEAREST)
    return can, (ox + IDLE_CX, oy + BOT)                              # canvas + where the rest-pose feet centre is


# ================================================================== Cal (canonical cal_idle, rod in left hand)
CAL = _load("cal_idle")
CAL_HAND = (11.7, 104.6)
CAL_NECK = 56
SKIN = (lambda a: (a[..., 0].astype(int) > 140) & (a[..., 0].astype(int) - a[..., 2].astype(int) > 45)
        & (a[..., 0] > a[..., 1]) & (a[..., 3] > 0))
CAL_SKIN_C = tuple(int(v) for v in CAL[48, 46, :3])                  # cheek colour for the closed-eye paint
EYES = ((35, 33, 41, 42), (51, 33, 56, 42))                           # x0, y0, x1, y1 (1x)


def cal_sprite(turn, eyes_closed, blink):
    """turn 0..1: head turns away from Brody (toward screen right) and dips. Returns 1x RGBA."""
    a = CAL.copy()
    if eyes_closed or blink:
        for x0, y0, x1, y1 in EYES:
            reg = a[y0:y1, x0:x1]
            rr, gg, bb = (reg[..., i].astype(int) for i in range(3))
            reg[reg[..., 3] > 0, :3] = CAL_SKIN_C                    # eye boxes sit inside the face
            cy = (y0 + y1) // 2 + (1 if eyes_closed else 0)
            a[cy, x0 + 1:x1 - 1, :3] = (34, 22, 18)                     # closed lid line
            if eyes_closed:
                a[cy - 1, x0 + 1, :3] = (34, 22, 18)                    # squeezed shut, a little pained
                a[cy - 1, x1 - 2, :3] = (34, 22, 18)
    if eyes_closed:                                                   # smile flattens into an awkward line
        reg = a[47:53, 38:52]
        rr, gg, bb = (reg[..., i].astype(int) for i in range(3))
        dark = (reg[..., 3] > 0) & (rr + gg + bb < 520) & (rr > gg)
        reg[dark, :3] = CAL_SKIN_C
        a[50, 42:49, :3] = (120, 56, 40)
        a[51, 41, :3] = (120, 56, 40)
    img = Image.fromarray(a)
    if turn > 0:
        hl = a.copy(); hl[CAL_NECK:] = 0                              # head slides away from Brody and dips:
        body = a.copy(); body[:CAL_NECK - 3] = 0                      # no rotation, so the pixel art stays crisp
        bi = Image.fromarray(body)
        dx, dy = round(3 * turn), round(1 * turn)
        h = Image.fromarray(hl).transform((a.shape[1], a.shape[0]), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.NEAREST)
        bi.alpha_composite(h)
        img = bi
    return img


def draw_cal(im, cx, t, turn, eyes_closed, blink):
    spr = cal_sprite(turn, eyes_closed, blink)
    big = spr.resize((spr.width * K, spr.height * K), Image.NEAREST)
    x0, y0 = int(cx - big.width / 2), GROUND - big.height
    lay = Image.new("RGBA", im.size)
    lay.alpha_composite(big, (x0, y0))
    im.alpha_composite(lay)
    hx, hy = x0 + CAL_HAND[0] * K, y0 + CAL_HAND[1] * K                # rod in his left hand, in front of him
    L = 112 * K
    lean = -0.16
    n = math.hypot(lean, 1)
    tip = (hx + lean / n * L, hy - L / n)
    butt = (hx - (tip[0] - hx) * 0.17, hy - (tip[1] - hy) * 0.17)
    d = ImageDraw.Draw(im)
    d.line([butt, tip], fill=(30, 24, 22), width=3)
    gx = (hx + (tip[0] - hx) * 0.16, hy + (tip[1] - hy) * 0.16)
    d.line([butt, gx], fill=(150, 104, 62), width=5)                  # cork grip
    d.ellipse([hx - 5, hy + 8, hx + 3, hy + 16], fill=(52, 52, 58), outline=(16, 16, 18))   # centrepin reel
    for u in (0.4, 0.62, 0.84):                                       # guides
        gxp, gyp = hx + (tip[0] - hx) * u, hy + (tip[1] - hy) * u
        d.point([(gxp - 2, gyp), (gxp - 1, gyp)], fill=(200, 200, 205))
    a = np.asarray(lay).copy()                                        # fingers back over the grip
    box = np.zeros(a.shape[:2], bool)
    box[int(hy - 9 * K):int(hy + 8 * K), int(hx - 9 * K):int(hx + 9 * K)] = True
    a[~(box & SKIN(a))] = 0
    im.alpha_composite(Image.fromarray(a))
    if eyes_closed:                                                   # one embarrassed sweat drop
        k = pace(t, 9.9, 10.2)
        if k > 0:
            sx, sy = x0 + 64 * K, y0 + 30 * K + int(6 * pace(t, 10.2, 11.0))
            dd = ImageDraw.Draw(im, "RGBA")
            al = int(230 * k)
            dd.polygon([(sx, sy - 7), (sx - 4, sy + 1), (sx, sy + 5), (sx + 4, sy + 1)], fill=(150, 200, 240, al), outline=(30, 50, 80, al))
            dd.point([(sx - 1, sy - 1)], fill=(240, 250, 255, al))


def shadow(im, cx, w):
    lay = Image.new("RGBA", im.size)
    ImageDraw.Draw(lay).ellipse([cx - w, GROUND - 7, cx + w, GROUND + 6], fill=(20, 16, 10, 90))
    im.alpha_composite(lay)


# ================================================================== choreography
# Dance-sheet poses 1-8 (reference only), each mapped to a canonical upper body:
#   1 fists at chest, knees bent wide -> laugh      5 other fist up, lean back  -> pump (mirror lean)
#   2 elbows out, bounce              -> cheer      6 fists at chest, squat      -> laugh
#   3 point, lunge                    -> point      7 point low, deep lunge      -> point
#   4 fist pump, lean                 -> pump       8 both fists up, hop         -> cheer
MOVES = [
    dict(pose="brody_laugh", squat=7, kneeL=4, kneeR=4, torso=0, head=-3, sway=-2),
    dict(pose="brody_cheer", squat=2, liftR=6, stepR=2, torso=4, head=4, sway=2),
    dict(pose="brody_point", squat=6, stepR=7, kneeR=3, torso=-6, head=-2, sway=4),
    dict(pose="brody_pump", squat=1, liftL=6, stepL=-2, torso=6, head=5, sway=-2),
    dict(pose="brody_pump", squat=2, liftR=6, stepR=2, torso=-5, head=-4, sway=3),
    dict(pose="brody_laugh", squat=8, kneeL=5, kneeR=5, torso=2, head=3, sway=0),
    dict(pose="brody_point", squat=10, stepR=9, stepL=-3, kneeR=4, torso=-8, head=-3, sway=5),
    dict(pose="brody_cheer", squat=0, stepL=-3, stepR=3, torso=0, head=0, sway=0, hop=-8),
]
KEYS = ("squat", "liftL", "liftR", "stepL", "stepR", "kneeL", "kneeR", "torso", "head", "sway", "hop")
REST = dict(pose="brody_idle", **{k: 0 for k in KEYS})
T_DANCE, T_END = 3.0, 10.75                                          # dance start; dance hands back to the loop pose


def _mix(a, b, u):
    out = dict(pose=b["pose"] if u >= 0.2 else a["pose"])
    for k in KEYS:
        out[k] = a.get(k, 0) * (1 - u) + b.get(k, 0) * u
    return out


def brody_state(t):
    if t < 2.0:                                                       # arrival: looks left, then right
        head = -5 * pace(t, 0.35, 0.65) * (1 - pace(t, 0.95, 1.2)) + 5 * pace(t, 1.2, 1.5) * (1 - pace(t, 1.75, 1.95))
        sway = -2 * pace(t, 0.35, 0.65) * (1 - pace(t, 0.95, 1.2)) + 2 * pace(t, 1.2, 1.5) * (1 - pace(t, 1.75, 1.95))
        return dict(REST, head=head, sway=sway, torso=0.6 * head)
    if t < T_DANCE:                                                   # realisation: eyes wide, grin, wind-up
        st = dict(REST, pose="brody_react")
        st["hop"] = -5 * math.sin(math.pi * min(1, (t - 2.0) / 0.25)) if t < 2.25 else 0
        st["squat"] = 5 * pace(t, 2.65, 2.95)                         # anticipation crouch before the first beat
        st["head"] = 3 * pace(t, 2.3, 2.5)
        return st
    if t >= T_END:                                                    # settle back to the opening stance
        return _mix(MOVES[7], REST, pace(t, T_END, T_END + 0.3)) if t < T_END + 0.3 else dict(REST)
    b = (t - T_DANCE) / BEAT
    i = int(b)
    u = b - i
    prev, cur = MOVES[(i - 1) % 8] if i > 0 else dict(REST, squat=5), MOVES[i % 8]
    if (i // 8) % 2 == 1:                                             # second time round: swap the feet
        cur = dict(cur, liftL=cur.get("liftR", 0), liftR=cur.get("liftL", 0))
    st = _mix(prev, cur, ease(u / 0.45))                              # snap onto the beat, then hold
    land = max(0.0, 1 - u / 0.18) if u < 0.18 else 0                  # little compression as the foot lands
    st["squat"] += 2 * land
    st["head"] += 2.5 * math.sin(2 * math.pi * u) * (1 if i % 2 else -1)  # head bobs off the beat (follow-through)
    return st


def cal_state(t):
    turn = pace(t, 9.0, 10.1) * (1 - pace(t, 11.05, 11.4))           # slowly turns away, eases back for the loop
    closed = 9.75 < t < 11.05
    blink = (1.30 < t < 1.40) or (6.05 < t < 6.15)
    return turn, closed, blink


# ================================================================== frame
BX, CX = 196, 404                                                    # screen x of Brody and Cal (native)


def frame(t):
    img = WORLD.render(CAM, t, "golden")
    st = brody_state(t)
    pose = st.pop("pose")
    can, (fx, fy) = brody_rig(pose, **{k: int(round(v)) if k not in ("torso", "head") else v for k, v in st.items()})
    shadow(img, BX + 4, 70 - int(st.get("hop", 0) * -2))
    shadow(img, CX, 46)
    turn, closed, blink = cal_state(t)
    draw_cal(img, CX, t, turn, closed, blink)
    big = can.resize((can.width * K, can.height * K), Image.NEAREST)
    img.alpha_composite(big, (int(BX - fx * K), int(GROUND - fy * K)))
    if 2.0 <= t < 2.7:                                                # the realisation pop (canonical fx art)
        fxs = Image.open(os.path.join(SPR, "fx_exclaim.png")).convert("RGBA")
        k = pace(t, 2.0, 2.08) * (1 - pace(t, 2.55, 2.7))
        fb = fxs.resize((fxs.width * K, fxs.height * K), Image.NEAREST)
        a = np.asarray(fb).copy(); a[..., 3] = (a[..., 3] * k).astype(np.uint8)
        img.alpha_composite(Image.fromarray(a), (BX + 40, GROUND - 151 * K - fb.height + 30))
    img = TT.title(img, HOOK, 1.0, y=140, size=24)
    return Hm.finish(img, "golden")


# ================================================================== audio (no music: river + stomps on the beat)
SR = 48000


def sound():
    n = int(SR * DUR)
    rng = np.random.default_rng(7)
    w = rng.standard_normal(n)
    river = np.convolve(w, np.ones(60) / 60, "same")
    river = river / (np.abs(river).max() + 1e-9) * 0.10
    a = river.copy()
    tt = np.arange(int(SR * 0.09)) / SR
    stomp = np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 40) * 0.35
    b = 0
    while T_DANCE + b * BEAT < T_END:
        s = int((T_DANCE + b * BEAT) * SR)
        a[s:s + len(stomp)] += stomp[: max(0, min(len(stomp), n - s))]
        b += 1
    return np.stack([a, a], 1)


def write_wav(path, x):
    import wave
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(y.tobytes())


if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True)
    if "--still" in sys.argv:
        T = float(sys.argv[sys.argv.index("--still") + 1])
        frame(T).save("/tmp/e2/es_still.png"); print("ok")
    elif "--worker" in sys.argv:
        for i in range(NF):
            p = os.path.join(FR, f"f{i:04d}.png")
            if not os.path.exists(p):
                frame(i / FPS).convert("RGB").save(p + ".tmp.png"); os.replace(p + ".tmp.png", p)
            if i % 30 == 0:
                print("frame", i, flush=True)
        print("rendered")
    elif "--encode" in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f%04d.png"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "/tmp/e2/_es.mp4"], check=True)
        write_wav("/tmp/e2/_es.wav", sound())
        base = os.path.join(OUT, "FISHWAY_EMPTY_FISHING_SPOT")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/e2/_es.mp4", "-i", "/tmp/e2/_es.wav",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", base + "_NO_MUSIC.mp4"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/e2/_es.mp4", "-c:v", "copy", "-an",
                        base + "_NO_AUDIO.mp4"], check=True)
        print("done")
