"""FISHWAY - CAL & BRODY: THE INTERROGATION  V2   (15.55 s, 270x480 game grid -> 1080x1920, 30 fps)

A targeted revision of interrogation.py (which stays untouched as the comparison master).
This file imports the original and overrides only what the V2 notes asked for:

  1  opening text "He had one job."
  2  S1a  folder slam on a tighter 3x grid: Cal's hand drives it down, corner-first tilt, contact
          squash, a 3-frame camera jolt, papers shifting out, the pen bouncing, dust
  3  Cal  harder face (tools/hardface.py): brows down and in, no friendly look, brim shadow
  4  room one hard overhead light, darker corners, Brody's shadow on the wall, depth falloff
  5  S3   overhead on a 2x grid at real proportions: open folder, coffee, recorder, Brody's
          clasped hands at the top, Cal's forearm from the bottom, the photo turning as it slides
  6  S4   the photo rebuilt: 37 anglers at three depths, varied poses, overlapping, crossing lines
  7  S5   Brody's close-up and the group chat line: the ORIGINAL shot function, unchanged
  8  pauses tightened (17.9 s -> 15.55 s)
  9  audio: same takes, same crime-drama bed; no music cues or comedy effects added
 S1a 0.00-0.70 | S1b 0.70-2.75 | S2a 2.75-4.15 | S2b 4.15-5.45 | S3 5.45-7.85 | S4 7.85-10.55
 S5 10.55-14.95 (original S5 from 0.40 s in) | S6 14.95-15.55 logo

python3 reels/interrogation/interrogation_v2.py [--clean]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv, sys.argv = sys.argv, sys.argv[:1]          # the original reads its own argv: give it the defaults
import interrogation as I
sys.argv = _argv

import numpy as np
from PIL import Image, ImageDraw

from pixelstudio import CW, CH, SR, Shot, render, finish, font
from actlib import bob
from netfix import brody as brody_frame
from hardface import cal_hard
import labkit as K

CLEAN = "--clean" in sys.argv
I.CLEAN = CLEAN                                   # the reused S5 draws its captions through the original

METAL, METAL_D, METAL_L = I.METAL, I.METAL_D, I.METAL_L
WARM, GLASS = I.WARM, I.GLASS
SKIN, SKIN_D, SKIN_L = (232, 176, 132), (150, 96, 64), (248, 200, 160)
CAL_SLEEVE, CAL_SLEEVE_D = (104, 106, 116), (64, 66, 74)                 # Cal's grey hoodie
BRO_SLEEVE, BRO_SLEEVE_D = (222, 156, 36), (150, 96, 20)                 # Brody's yellow jacket

# ================================================================== timing (tightened)
CUTS = [0.0, 0.70, 2.75, 4.15, 5.45, 7.85, 10.55, 14.95, 15.55]
DUR = CUTS[-1]
S5_SKIP = 0.40                                     # the original S5, entered 0.4 s later (shorter silence)
AT = {"once": 0.80, "tell": 2.95, "nobody": 4.30, "explain": 5.60, "37": 8.25,
      "chat": CUTS[6] + (I.AT["chat"] - I.CUTS[6]) - S5_SKIP}
V, SUBS = I.V, I.SUBS


def dur(k):
    return len(V[k]) / SR


def speaking(k, T):
    return AT[k] <= T < AT[k] + dur(k)


def mouth_open(k, T):
    if not speaking(k, T):
        return False
    i = int((T - AT[k]) * SR)
    seg = V[k][max(0, i - 600): i + 600]
    return float(np.sqrt(np.mean(seg ** 2))) > 0.035


def shot_of(T):
    return max(i for i, c in enumerate(CUTS[:-1]) if T >= c)


def captions(img, T, y=348):
    for k in AT:
        if AT[k] <= T < AT[k] + dur(k) + 0.25 and (speaking(k, T) or shot_of(T) == shot_of(AT[k] + dur(k) - 0.01)):
            I.caption(img, SUBS[k], y)


HOOK_LINE = "He had one job."


def hook_text(img, T):
    if CLEAN or T < 0.74:
        return
    d = ImageDraw.Draw(img)
    y = 70
    d.line([(18, y - 6), (40, y - 6)], fill=(190, 40, 40), width=2)
    f = font(15)
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        d.text((18 + dx, y + dy), HOOK_LINE, font=f, fill=(0, 0, 0))
    d.text((18, y), HOOK_LINE, font=f, fill=(236, 232, 222))


# ================================================================== light
def pool(w, h, cx, cy, rx, ry, amb, peak):
    return I.light_pool(w, h, cx, cy, rx, ry, amb=amb, peak=peak)


def grade(img, cx, cy, rx, ry, amb=0.30, peak=1.06, corner=0.55):
    """One hard overhead source: light falls off fast, and the corners go nearly black."""
    w, h = img.size
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1 - corner * np.clip(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2 - 0.35, 0, 1)
    a[..., :3] *= (pool(w, h, cx, cy, rx, ry, amb, peak) * v)[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def shadow_of(im, alpha=150, color=(0, 0, 0)):
    a = np.array(im)
    s = np.zeros_like(a)
    s[..., :3] = color
    s[..., 3] = (a[..., 3] > 0) * alpha
    return Image.fromarray(s)


# ================================================================== hands (top-down, any scale / angle)
def _xf(pts, cx, cy, ang, s, mirror=False):
    c, n = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    out = []
    for x, y in pts:
        x = -x if mirror else x
        x, y = x * s, y * s
        out.append((cx + x * c - y * n, cy + x * n + y * c))
    return out


def hand_down(d, cx, cy, ang, s, sleeve, sleeve_d, mirror=False, arm=60, cuff=True):
    """A right hand flat on the table seen from above (mirror=True: a left hand). (cx, cy) is the
    wrist; the fingers point along `ang` (degrees clockwise from straight up). Forearm, cuff,
    back of the hand, four fingers of different length held together, thumb on the inner side."""
    X = lambda pts: _xf(pts, cx, cy, ang, s, mirror)
    out = (24, 18, 18)
    d.polygon(X([(-5.2, 0), (5.2, 0), (7.4, arm), (-7.4, arm)]), fill=sleeve, outline=out)         # forearm
    if cuff:
        d.polygon(X([(-5.6, 0.5), (5.6, 0.5), (6.0, 3.5), (-6.0, 3.5)]), fill=sleeve_d)
    d.polygon(X([(-4.6, -1.5), (-7.4, -4.8), (-8.6, -8.6), (-7.6, -10.2), (-5.8, -8.8), (-5.0, -6)]),
              fill=SKIN, outline=out)                                                            # thumb, tucked in
    # back of the hand and the four fingers as ONE shape (held together, pressing down)
    d.polygon(X([(-4.8, 0), (-5.6, -6), (-5.0, -10.5), (-4.9, -15.2), (-4.2, -16.4), (-2.6, -16.2),
                 (-2.3, -17.2), (-1.2, -17.8), (0.0, -17.3), (0.3, -16.9), (1.3, -17.1), (2.3, -16.4),
                 (2.5, -15.4), (3.5, -15.6), (4.4, -14.6), (4.6, -10.4), (5.6, -5.5), (4.6, 0)]),
              fill=SKIN, outline=out)
    for a0, a1 in [((-2.5, -16.0), (-2.4, -11.4)), ((0.1, -17.0), (0.1, -11.2)), ((2.4, -16.2), (2.4, -11.0))]:
        d.line(X([a0, a1]), fill=SKIN_D)                                                         # gaps between fingers
    for p in X([(-3.7, -10.8), (-1.2, -11.0), (1.2, -10.8), (3.4, -10.4)]):                     # knuckles
        d.point(p, fill=SKIN_L)
    d.line(X([(-4.2, -4), (4.0, -4.4)]), fill=SKIN_D)


def hands_clasped(d, cx, cy, s, sleeve, sleeve_d, t):
    """Brody's forearms from the top edge (he sits there, facing down-frame), his hands meeting
    and overlapping on the table. One hand keeps shifting: he can't sit still."""
    fid = np.sin(t * 9) * 3
    hand_down(d, cx + 9 * s, cy - 10 * s, 222 + fid, s, sleeve, sleeve_d, mirror=True, arm=60)   # his left (frame right)
    hand_down(d, cx - 9 * s, cy - 10 * s, 136, s, sleeve, sleeve_d, arm=60)                     # his right, on top


# ================================================================== S1a the slam (3x grid)
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def rect_pts(x0, y0, x1, y1, ang=0.0, cx=None, cy=None, s=1.0):
    cx = (x0 + x1) / 2 if cx is None else cx
    cy = (y0 + y1) / 2 if cy is None else cy
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    c, n = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    return [(cx + ((x - cx) * c - (y - cy) * n) * s, cy + ((x - cx) * n + (y - cy) * c) * s) for x, y in pts]


SLAM_HIT = 0.20
SHAKE = {0: (1, 3), 1: (-1, -2), 2: (0, 1), 3: (0, -1)}                     # frames after contact -> (dx, dy)


def folder_layers(o, d, ang, s, squash, sheet, photo):
    """The case folder at rest coordinates (10..80 x 44..108) on the 96x166 slam canvas."""
    cx, cy = 45, 76
    X = lambda x0, y0, x1, y1: rect_pts(x0 - squash, y0 + squash / 2, x1 + squash, y1, ang, cx, cy, s)
    if sheet:                                                                # a page shoved out of the right side
        d.polygon(X(74 + sheet, 54, 84 + sheet, 100), fill=(236, 232, 220), outline=(150, 146, 136))
    if photo:                                                                # a print sliding out bottom-left
        d.polygon(X(4 - photo, 90, 26 - photo, 110), fill=(30, 32, 36), outline=(200, 200, 196))
    d.polygon(X(14, 38, 40, 45), fill=(196, 160, 98), outline=(110, 84, 48))            # tab
    d.polygon(X(10, 44, 80, 108), fill=(206, 170, 108), outline=(110, 84, 48))
    d.polygon(X(12, 104, 78, 107), fill=(236, 232, 220))                                # paper edges
    d.polygon(X(46, 52, 76, 62), fill=(234, 230, 220), outline=(150, 140, 120))         # case label
    d.polygon(X(16, 84, 52, 85), fill=(176, 140, 88))
    d.polygon(X(16, 90, 44, 91), fill=(176, 140, 88))
    d.polygon(X(60, 92, 76, 100), fill=(168, 30, 30))                                   # red CONFIDENTIAL tab
    if abs(ang) < 0.5 and s == 1.0:
        d.text((48 - squash, 52), "0247", font=font(8), fill=(40, 40, 46))


def s1a(t, p):
    W, H = 96, 166
    a = np.zeros((H, W, 3), np.float32) + np.array(METAL, np.float32)
    a += np.random.default_rng(8).normal(0, 3, (H, W, 1))
    for y in range(0, H, 7):
        a[y] *= 0.93
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in [(4, 130, 30, 131), (60, 20, 92, 21)]:            # scratches in the steel
        d.line([(x0, y0), (x1, y1)], fill=(120, 126, 134))
    fr = int(round(t * 30))
    hit_fr = int(round(SLAM_HIT * 30))
    k = min(1.0, t / SLAM_HIT)
    after = fr - hit_fr
    # --- the pen (it bounces when the folder lands)
    dt = t - SLAM_HIT
    lift, slide = 0.0, 0.0
    if 0 <= dt < 0.16:
        lift, slide = 4 * np.sin(np.pi * dt / 0.16), dt / 0.16 * 3
    elif 0.16 <= dt < 0.27:
        lift, slide = 1.2 * np.sin(np.pi * (dt - 0.16) / 0.11), 3 + (dt - 0.16) / 0.11
    elif dt >= 0.27:
        slide = 4
    px0, py0, px1, py1 = 64 + slide, 136, 86 + slide, 125 - slide * 0.5
    ov = Image.new("RGBA", img.size)
    o = ImageDraw.Draw(ov)
    o.line([(px0 + 1, py0 + 2), (px1 + 1, py1 + 2)], fill=(0, 0, 0, 150), width=2)          # pen shadow (stays)
    # --- folder shadow: soft and wide while it is high, hard and tight on contact
    spread = 12 * (1 - k) ** 1.2
    o.polygon(rect_pts(13 - spread, 49 - spread, 85 + spread, 114 + spread), fill=(0, 0, 0, int(60 + 120 * k)))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    d.line([(px0, py0 - lift), (px1, py1 - lift * 1.2)], fill=(34, 52, 110), width=2)       # pen
    d.line([(px1 - 4, py1 - lift * 1.2 + 2), (px1, py1 - lift * 1.2)], fill=(200, 200, 206))
    # --- the folder (+ Cal's hand driving it down)
    if t < SLAM_HIT:
        fall = (1 - k) ** 2
        ang, s, lift_y = -9 * fall, 1 + 0.32 * fall, -46 * fall
        if fr >= 1:                                                         # motion streak: last frame's position, faint
            pk = max(0.0, (t - 1 / 30) / SLAM_HIT)
            pf = (1 - pk) ** 2
            gl = Image.new("RGBA", img.size)
            gd = ImageDraw.Draw(gl)
            gd.polygon([(x, y - 46 * pf) for x, y in rect_pts(10, 44, 80, 108, -9 * pf, 45, 76, 1 + 0.32 * pf)],
                       fill=(206, 170, 108, 70))
            img.alpha_composite(gl)
        lay = Image.new("RGBA", img.size)
        folder_layers(None, ImageDraw.Draw(lay), ang, s, 0, 0, 0)
        hand_down(ImageDraw.Draw(lay), 45 + (64 - 45) * s, 76 + (96 - 76) * s, -28 + ang, 1.9 * s,
                  CAL_SLEEVE, CAL_SLEEVE_D)
        img.alpha_composite(lay, (0, int(lift_y)))
    else:
        squash = 1.5 if after == 0 else 0.5 if after == 1 else 0
        sheet = 8 * ease((t - SLAM_HIT) / 0.22)
        photo = 6 * ease((t - SLAM_HIT - 0.03) / 0.25)
        lay = Image.new("RGBA", img.size)
        ld = ImageDraw.Draw(lay)
        folder_layers(None, ld, 0, 1.0, squash, sheet, photo)
        img.alpha_composite(lay)
        if t < 0.30 + 0.25:                                                 # dust squeezed out from under it
            u = (t - SLAM_HIT) / 0.35
            ov = Image.new("RGBA", img.size)
            o = ImageDraw.Draw(ov)
            for j in range(16):
                angj = j * np.pi / 8 + 0.2
                r = 4 + u * 16
                o.point((45 + np.cos(angj) * (37 + r), 76 + np.sin(angj) * (34 + r * 0.7)),
                        fill=(214, 214, 210, int(160 * max(0, 1 - u))))
            img.alpha_composite(ov)
        lift_off = ease((t - 0.42) / 0.14)                                  # he holds it down, then takes the hand back
        hl = Image.new("RGBA", img.size)
        hd = ImageDraw.Draw(hl)
        hand_down(hd, 64 + lift_off * 40, 96 + lift_off * 90, -28 + lift_off * 10, 1.9, CAL_SLEEVE, CAL_SLEEVE_D)
        if lift_off < 1:
            img.alpha_composite(shadow_of(hl, 110), (2, 3))
            img.alpha_composite(hl)
    img = grade(img, 48, 72, 46, 64, amb=0.30, peak=1.10, corner=0.6)
    dx, dy = SHAKE.get(after, (0, 0)) if after >= 0 else (0, 0)
    img = img.crop((3 + dx, 3 + dy, 93 + dx, 163 + dy))
    return img.resize((CW, CH), Image.NEAREST)


# ================================================================== S1b wide room (1x)
def build_wide():
    a = I.concrete(CW, CH) * pool(CW, CH, 150, 230, 90, 160, 0.40, 1.16)[..., None]
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 392, CW, CH], fill=(26, 30, 36))
    d.line([(0, 392), (CW, 392)], fill=(18, 20, 26))
    mx0, my0, mx1, my1 = 186, 140, 266, 262
    d.rectangle([mx0 - 3, my0 - 3, mx1 + 3, my1 + 3], fill=METAL_D)
    d.rectangle([mx0, my0, mx1, my1], fill=GLASS)
    for k in range(3):
        d.line([(mx0 + 10 + k * 22, my1 - 4), (mx0 + 40 + k * 22, my0 + 6)], fill=(36, 44, 58))
    I.clock(d, 46, 118, 13)
    return img


WIDE = build_wide()


def s1b(t, p):
    T = CUTS[1] + t
    img = WIDE.copy()
    sway = int(round(np.sin(T * 1.3) * 1))
    pose = "brody_think"
    bs, pad = brody_frame(pose)
    bs = bs.transpose(Image.FLIP_LEFT_RIGHT)
    w0 = I.sprite(pose).width
    off = bs.width - pad - w0
    y = I.TABLE_Y - 90 - bob(T, period=2.2, amp=1)
    bx = int(162 - w0 / 2) - off
    sh = shadow_of(bs, 120, (8, 10, 14))                                    # his shadow on the back wall
    sh = sh.resize((int(sh.width * 1.12), int(sh.height * 1.12)), Image.NEAREST)
    img.alpha_composite(sh, (bx + 4 + sway, y - 14))
    ov = Image.new("RGBA", img.size)                                        # the lamp's hot spot on the wall above him
    ImageDraw.Draw(ov).ellipse([110 + sway, 150, 190 + sway, 200], fill=WARM + (14,))
    img.alpha_composite(ov)
    I.lamp(img, 150, 46, sway)
    ov = Image.new("RGBA", img.size)                                        # dust hanging in the cone
    o = ImageDraw.Draw(ov)
    rng = np.random.default_rng(4)
    for j in range(16):
        x0, y0, sp = rng.uniform(100, 200), rng.uniform(70, 320), rng.uniform(2, 5)
        yy = 70 + (y0 - 70 + T * sp) % 250
        half = 14 + (yy - 60) * 0.23
        xx = 150 + sway + ((x0 - 150) / 50) * half
        o.point((xx, yy), fill=(255, 230, 190, 70))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    I.chair_back(d, 162, 268)
    img.alpha_composite(bs, (bx, y))
    I.table_front(img)
    ov = Image.new("RGBA", img.size)                                        # the table's shadow on panel and floor
    o = ImageDraw.Draw(ov)
    o.rectangle([16, I.TABLE_Y + 27, CW - 16, I.TABLE_Y + 40], fill=(0, 0, 0, 120))
    o.rectangle([0, 393, CW, 412], fill=(0, 0, 0, 120))
    img.alpha_composite(ov)
    I.folder_closed(img, 84, I.TABLE_Y + 5)
    I.recorder(img, 200, I.TABLE_Y + 6, T)
    img = grade(img, 152, 250, 105, 170, amb=0.30, peak=1.08, corner=0.65)
    hook_text(img, T)
    captions(img, T)
    return img


# ================================================================== S2a MCU Cal (2x grid)
def s2a(t, p):
    T = CUTS[2] + t
    w, h = CW // 2, CH // 2
    a = I.concrete(w, h, seed=11, base=(50, 58, 68)) * pool(w, h, 70, 60, 60, 70, 0.42, 1.10)[..., None]
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([96, 30, 100, 200], fill=(34, 38, 46))
    d.rectangle([101, 30, 135, 200], fill=(40, 46, 54))
    state = "talk" if mouth_open("tell", T) else "blink" if I.blink(T, [3.85]) else "serious"
    face = I.extend(cal_hard(state), 20)
    push = int(p * 6)
    fx, fy = 22 + push // 2, 88 + push
    img.alpha_composite(shadow_of(face, 90, (6, 8, 12)), (fx + 10, fy - 4))  # hard light: his shadow on the door
    img.alpha_composite(face, (fx, fy))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 162, w, h], fill=METAL)
    d.line([(0, 162), (w, 162)], fill=METAL_L)
    d.line([(0, 163), (w, 163)], fill=METAL_D)
    img = grade(img, 56, 70, 52, 90, amb=0.34, peak=1.06, corner=0.6)
    img = img.resize((CW, CH), Image.NEAREST)
    captions(img, T)
    return img


# ================================================================== S2b OTS onto Brody (2x grid)
def _sil(im, fill=(20, 23, 28), rim=(40, 38, 38)):
    a = np.array(I.silhouette(im, rim))
    m = (a[..., 3] > 0) & (a[..., :3].sum(-1) < 60)
    a[m, :3] = fill                                  # a dark shape that still reads against the black corner
    return Image.fromarray(a)


CAL_SIL = _sil(cal_hard("serious"))


def s2b(t, p):
    T = CUTS[3] + t
    w, h = CW // 2, CH // 2
    a = I.concrete(w, h, seed=5) * pool(w, h, 82, 90, 50, 70, 0.40, 1.16)[..., None]
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([92, 50, w, 170], fill=GLASS)
    d.rectangle([90, 48, 92, 172], fill=METAL_D)
    away = 4.92 <= T < 5.26
    state = "talk" if mouth_open("nobody", T) else "down" if away else "blink" if I.blink(T, [5.30]) else "nervous"
    face = I.brody_bust_img(state, facing_cal=True)                       # he breaks eye contact by looking down
    fy = 96 - bob(T, period=1.8, amp=1)
    img.alpha_composite(face, (62, fy))                                     # sprite's cropped side runs off frame
    d = ImageDraw.Draw(img)
    d.rectangle([0, 168, w, h], fill=METAL); d.line([(0, 168), (w, 168)], fill=METAL_L)
    img = grade(img, 86, 110, 48, 80, amb=0.34, peak=1.08, corner=0.6)
    img.alpha_composite(CAL_SIL, (-8, 104))                                 # Cal: dark foreground, overlapping Brody's
    d = ImageDraw.Draw(img)                                                 # cropped sprite edge like a real OTS
    d.polygon([(0, 164), (48, 164), (62, 180), (66, h), (0, h)], fill=(20, 23, 28))
    d.line([(48, 164), (62, 180), (66, h)], fill=(40, 38, 38))
    img = img.resize((CW, CH), Image.NEAREST)
    captions(img, T)
    return img


# ================================================================== S3 overhead evidence (2x grid, real proportions)
TW, TH = CW // 2, CH // 2                           # 135 x 240 grid px  ~ 50 x 90 cm of table


def build_top2():
    a = np.zeros((TH, TW, 3), np.float32) + np.array(METAL, np.float32)
    a += np.random.default_rng(21).normal(0, 3, (TH, TW, 1))
    for y in range(0, TH, 5):
        a[y] *= 0.95
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in [(10, 120, 40, 118), (96, 200, 128, 204), (60, 20, 84, 22)]:
        d.line([(x0, y0), (x1, y1)], fill=(122, 128, 136))
    ov = Image.new("RGBA", img.size)
    o = ImageDraw.Draw(ov)
    # coffee: a ring stain, then the paper cup (lid, sip slot)
    o.ellipse([4, 92, 26, 114], outline=(70, 52, 30, 120))
    o.ellipse([12, 60, 38, 86], fill=(0, 0, 0, 120))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    d.ellipse([8, 56, 34, 82], fill=(236, 232, 224), outline=(120, 116, 110))
    d.ellipse([12, 60, 30, 78], fill=(40, 40, 44), outline=(20, 20, 22))
    d.rectangle([18, 62, 24, 64], fill=(14, 14, 16))
    # the open case folder on Cal's side (bottom left): prints and typed pages
    ov = Image.new("RGBA", img.size)
    ImageDraw.Draw(ov).polygon(rect_pts(-6, 150, 58, 232, 7), fill=(0, 0, 0, 120))
    img.alpha_composite(ov, (2, 3))
    d = ImageDraw.Draw(img)
    d.polygon(rect_pts(-6, 150, 58, 232, 7), fill=(206, 170, 108), outline=(110, 84, 48))
    d.polygon(rect_pts(-2, 154, 52, 226, 4), fill=(236, 232, 220), outline=(160, 156, 146))
    for k in range(7):
        y = 170 + k * 7
        d.line(rect_pts(4, y, 40 - (k % 3) * 8, y, 4)[:2], fill=(150, 150, 158))
    d.polygon(rect_pts(26, 156, 48, 172, 4), fill=(64, 64, 70), outline=(30, 30, 34))   # mugshot print
    d.polygon(rect_pts(33, 159, 41, 167, 4), fill=(120, 110, 100))
    d.line([(2, 158), (6, 150)], fill=(190, 194, 200), width=2)                          # paper clip
    # the pen, by the folder
    d.line([(60, 214), (78, 196)], fill=(34, 52, 110), width=2)
    return img


TOP2 = build_top2()


def photo_back(rot):
    im = Image.new("RGBA", (50, 36))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 49, 35], fill=(240, 238, 232), outline=(170, 168, 160))
    for k in range(4):
        d.line([(6, 8 + k * 4), (30 - k * 3, 8 + k * 4)], fill=(222, 220, 214))
    d.rectangle([33, 23, 47, 33], fill=(236, 210, 70), outline=(120, 100, 30))
    d.text((35, 22), "03", font=font(8), fill=(40, 34, 20))
    return im.rotate(rot, Image.NEAREST, expand=True)


SLIDE = (5.85, 7.05)                                 # the photo travels from Cal to Brody
WITHDRAW = (7.15, 7.45)


def s3(t, p):
    T = CUTS[4] + t
    img = TOP2.copy()
    d = ImageDraw.Draw(img)
    I.recorder(img, 98, 70, T, s=2)
    hl = Image.new("RGBA", img.size)                                        # Brody's side (top): clasped hands
    hands_clasped(ImageDraw.Draw(hl), 70, 58 + bob(T, period=1.6, amp=1), 1.7, BRO_SLEEVE, BRO_SLEEVE_D, T)
    img.alpha_composite(shadow_of(hl, 110), (2, 3))
    img.alpha_composite(hl)
    u = ease((T - SLIDE[0]) / (SLIDE[1] - SLIDE[0]))
    cx, cy = 84 - 14 * u, 190 - 82 * u                                     # photo centre
    rot = -16 + 13 * u                                                      # it turns a little as he pushes it
    ph = photo_back(rot)
    img.alpha_composite(shadow_of(ph, 140), (int(cx - ph.width / 2) + 2, int(cy - ph.height / 2) + 3))
    img.alpha_composite(ph, (int(cx - ph.width / 2), int(cy - ph.height / 2)))
    w = ease((T - WITHDRAW[0]) / (WITHDRAW[1] - WITHDRAW[0]))
    if w < 1:
        r = np.radians(rot)                                                 # fingertips on the photo's near edge
        wx = cx + np.sin(-r) * 0 + 6 * np.cos(r) + w * 30
        wy = cy + 18 + 22 + w * 90
        hl = Image.new("RGBA", img.size)
        hand_down(ImageDraw.Draw(hl), wx, wy, -18 - rot * 0.4 + w * 8, 2.0, CAL_SLEEVE, CAL_SLEEVE_D, arm=70)
        img.alpha_composite(shadow_of(hl, 120), (3, 4))
        img.alpha_composite(hl)
    img = grade(img, 70, 120, 70, 115, amb=0.32, peak=1.10, corner=0.6)
    img = img.resize((CW, CH), Image.NEAREST)
    captions(img, T)
    return img


# ================================================================== S4 the photograph: 37 anglers (1x)
PHOTO = I.PHOTO
PW, PH = PHOTO[2] - PHOTO[0], PHOTO[3] - PHOTO[1]          # 234 x 344
JACKETS = [(196, 52, 46), (60, 90, 150), (226, 166, 40), (70, 110, 70), (110, 110, 120), (150, 80, 130),
           (230, 120, 40), (40, 60, 70), (170, 150, 110), (90, 60, 40), (200, 200, 196), (36, 40, 46)]
HATS = [(30, 30, 34), (150, 100, 60), (200, 40, 40), (236, 236, 230), (70, 90, 60), (40, 60, 110), (226, 120, 30)]
WADERS = [(54, 66, 52), (66, 60, 50), (44, 50, 56), (80, 76, 60)]
FACE = (226, 176, 136)
ROD = (26, 26, 28)
LINE = (168, 186, 196)                              # mono line: faint against the water


def angler(d, x, y, h, facing, pose, rng, wade=None):
    """One angler, feet at (x, y), h px tall. facing: 'away' (back to camera), 'l' or 'r'.
    pose: drift / cast / net / idle / sit. wade: water line y (body below it hidden).
    Returns the float position (or None) so the caller can draw the line last."""
    jk = JACKETS[int(rng.integers(len(JACKETS)))]
    ht = HATS[int(rng.integers(len(HATS)))]
    wd = WADERS[int(rng.integers(len(WADERS)))]
    head = max(2, int(round(h * 0.15)))
    sit = pose == "sit"
    leg = int(h * (0.25 if sit else 0.44))
    torso = max(3, int(h * 0.34))
    bw = max(2, int(round(h * 0.27)))
    top = y - leg - torso - head
    sx = 1 if facing == "r" else -1 if facing == "l" else (1 if rng.random() < 0.5 else -1)
    # legs / waders
    if sit:
        d.rectangle([x - bw // 2, y - leg, x + bw // 2 + sx * max(2, h // 6), y], fill=wd)
    else:
        d.rectangle([x - bw // 2, y - leg, x - 1, y], fill=wd)
        d.rectangle([x, y - leg, x + bw // 2, y], fill=wd)
        if h >= 18:
            d.line([(x - bw // 2, y - leg), (x + bw // 2, y - leg)], fill=tuple(int(c * 0.7) for c in wd))   # wader belt
    # torso + shoulders
    ty0 = y - leg - torso
    d.rectangle([x - bw // 2 - (1 if h >= 14 else 0), ty0, x + bw // 2 + (1 if h >= 14 else 0), y - leg], fill=jk)
    if h >= 20:                                                             # vest / pack strap detail
        d.line([(x - bw // 2 + 1, ty0 + 1), (x + bw // 2 - 1, y - leg - 1)], fill=tuple(int(c * 0.72) for c in jk))
    # head + hat
    hx0 = x - head // 2
    if facing == "away":
        d.rectangle([hx0, top + 1, hx0 + head, top + head], fill=(60, 44, 34))       # back of the head
    else:
        d.rectangle([hx0, top + 1, hx0 + head, top + head], fill=FACE)
        d.point((hx0 + (head if sx > 0 else 0), top + head // 2 + 1), fill=FACE)
    d.rectangle([hx0 - (1 if h >= 16 else 0), top - (1 if h >= 20 else 0), hx0 + head + (1 if h >= 16 else 0), top + 1], fill=ht)
    if h >= 16 and facing != "away":
        d.line([(hx0 + (head if sx > 0 else -2), top + 1), (hx0 + (head + 2 if sx > 0 else 0), top + 1)], fill=ht)   # brim
    if wade is not None:                                                    # hide everything under the water line
        return ("wade", x, bw)
    return None


def rod(d, hx, hy, L, ang, sx, water_y, rng, sag=True):
    """Rod from the hands (hx, hy) at `ang` degrees above horizontal toward side sx, a float under
    the tip on the water. Returns the float point."""
    a = np.radians(ang)
    tip = (hx + sx * L * np.cos(a), hy - L * np.sin(a))
    d.line([(hx, hy), tip], fill=ROD)
    fy = max(water_y, tip[1] + int(rng.integers(5, 13)))
    fl = (tip[0] + sx * rng.integers(0, 3), fy)
    d.line([tip, fl], fill=LINE)
    d.point(fl, fill=(240, 80, 50))
    d.point((fl[0], fl[1] - 1), fill=(250, 240, 230))
    return fl


def build_photo2():
    world = K.WoodlandRiver(PW, "day", seed=5, horizon=120, bank_y=285, water="riffle", far="pines")
    full = world.render(0.0).convert("RGBA")
    scene = full.crop((0, 20, PW, 20 + PH))
    d = ImageDraw.Draw(scene)
    rng = np.random.default_rng(370)
    # far gravel bank + the parking lot showing through the pines
    d.rectangle([0, 98, PW, 103], fill=(150, 136, 110))
    d.line([(0, 103), (PW, 103)], fill=(110, 100, 84))
    for tx, c in [(30, (180, 40, 36)), (52, (220, 220, 214)), (150, (40, 60, 110)), (196, (90, 90, 96))]:
        d.rectangle([tx, 90, tx + 13, 96], fill=c); d.rectangle([tx + 7, 87, tx + 12, 90], fill=c)
        d.point((tx + 2, 97), fill=(20, 20, 20)); d.point((tx + 10, 97), fill=(20, 20, 20))
    floats = []
    people = []                                     # (feet_y, kind, args) drawn back to front
    # ---- far bank: 12 small anglers in three clumps, facing the river (toward camera, 3/4)
    for gx, n in [(14, 4), (88, 5), (176, 3)]:
        for j in range(n):
            people.append((101 + int(rng.integers(-1, 2)), "far", (gx + j * 9 + int(rng.integers(-3, 4)), 11 + int(rng.integers(0, 3)))))
    # ---- mid river: 9 waders shoulder-to-shoulder along the riffle seam (a diagonal), two pairs close
    seam = [(24, 150), (44, 158), (58, 163), (86, 172), (104, 178), (120, 186), (148, 194), (166, 202), (200, 214)]
    for x, yv in seam:
        people.append((yv, "wade", (x + int(rng.integers(-2, 3)), 20 + (yv - 150) // 6)))
    # ---- near bank: 16, mostly seen from behind, crowded, overlapping, some gear
    near = [(12, 262), (26, 270), (40, 258), (58, 266), (70, 274), (86, 260), (100, 268), (118, 262),
            (132, 276), (150, 264), (168, 270), (186, 258), (204, 268), (222, 262),          # crowded back row
            (40, 322), (178, 330)]                                                       # two on the rocks, close
    for x, yv in near:
        people.append((yv, "near", (x + int(rng.integers(-3, 4)), 24 + (yv - 258) // 3)))
    assert len(people) == 37, len(people)
    # gear on the near bank (drawn behind the people who stand in front of it)
    for gx, gy, kind in [(44, 262, "cooler"), (110, 256, "bucket"), (158, 262, "pack"), (196, 258, "cooler"),
                         (74, 286, "tube"), (128, 292, "chair"), (8, 290, "pack")]:
        if kind == "cooler":
            d.rectangle([gx, gy - 7, gx + 12, gy], fill=(236, 236, 230), outline=(120, 120, 120))
            d.rectangle([gx, gy - 7, gx + 12, gy - 5], fill=(40, 90, 160))
        elif kind == "bucket":
            d.rectangle([gx, gy - 8, gx + 7, gy], fill=(226, 120, 30), outline=(120, 60, 10))
        elif kind == "pack":
            d.rounded_rectangle([gx, gy - 9, gx + 9, gy], 2, fill=(60, 80, 60), outline=(30, 40, 30))
        elif kind == "tube":
            d.line([(gx, gy), (gx + 22, gy - 6)], fill=(40, 40, 46), width=3)
        elif kind == "chair":
            d.rectangle([gx, gy - 8, gx + 12, gy - 3], fill=(40, 80, 130))
            d.line([(gx, gy), (gx + 12, gy - 8)], fill=(30, 30, 30)); d.line([(gx + 12, gy), (gx, gy - 8)], fill=(30, 30, 30))
    lines_after = []
    poses_near = ["drift", "drift", "cast", "idle", "drift", "net", "drift", "sit"]
    for k, (fy, kind, args) in enumerate(sorted(people, key=lambda q: q[0])):
        x, h = args
        if kind == "far":
            facing = "l" if rng.random() < 0.5 else "r"
            angler(d, x, fy, h, facing, "idle", rng)
            hx, hy = x, fy - int(h * 0.6)
            sx = 1 if facing == "r" else -1
            lines_after.append((hx, hy, int(h * 1.7), int(rng.integers(32, 58)), sx, 106))
        elif kind == "wade":
            facing = ["l", "r", "away"][int(rng.integers(3))]
            angler(d, x, fy + 8, h, facing, "drift", rng)
            # water over the legs: repaint the river band, then a ripple ring
            scene.paste(full.crop((x - 8, fy + 20, x + 9, fy + 29)), (x - 8, fy))
            d = ImageDraw.Draw(scene)
            d.line([(x - 5, fy), (x + 5, fy)], fill=(200, 222, 236))
            d.point((x - 7, fy + 1), fill=(170, 200, 220)); d.point((x + 7, fy + 1), fill=(170, 200, 220))
            hx, hy = x, fy - int(h * 0.15)
            sx = 1 if rng.random() < 0.6 else -1                           # most drift downstream (right)
            lines_after.append((hx, hy, int(h * 1.8), int(rng.integers(30, 60)), sx, fy + int(rng.integers(-6, 12))))
        else:
            pose = poses_near[k % len(poses_near)]
            facing = "away" if rng.random() < 0.75 else ("l" if x > PW / 2 else "r")
            angler(d, x, fy, h, facing, pose, rng)
            hx, hy = x + int(rng.integers(-2, 3)), fy - int(h * 0.55)
            sx = 1 if (x < PW / 2) == (rng.random() < 0.7) else -1
            if pose == "net":                                               # landing net held out low
                d.line([(hx, hy), (hx + sx * 12, hy + 4)], fill=(40, 40, 40))
                d.ellipse([hx + sx * 12 - 4, hy + 2, hx + sx * 12 + 4, hy + 8], outline=(40, 40, 40))
                lines_after.append((hx, hy - 2, int(h * 1.4), 70, -sx, None))
            elif pose == "cast":
                lines_after.append((hx, hy, int(h * 1.9), 78, sx, None))
            elif pose == "idle":
                lines_after.append((hx, hy, int(h * 1.6), 84, sx, None))
            else:
                lines_after.append((hx, hy, int(h * 2.1), int(rng.integers(38, 60)), sx, 0))
    for hx, hy, L, ang, sx, wy in lines_after:                              # rods and lines last: they cross over
        if wy is None:                                                      # rod held up, line slack to the reel
            a = np.radians(ang)
            tip = (hx + sx * L * np.cos(a), hy - L * np.sin(a))
            d.line([(hx, hy), tip], fill=ROD)
            d.line([tip, (tip[0] + sx * 2, tip[1] + 8)], fill=LINE)
        else:
            rod(d, hx, hy, L, ang, sx, wy, rng)
    a = np.asarray(scene).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.92 + np.array([18, 12, 0])                 # printed, slightly warm
    scene = Image.fromarray(I.quant(a, 5))
    d = ImageDraw.Draw(scene)
    d.text((PW - 62, PH - 16), "11 29 '26 06:12", font=font(7), fill=(255, 150, 40))
    return scene


PHOTO_IMG = build_photo2()


def build_s4():
    """The print face-up on the table, with 16 px of extra table below for a slow tilt down."""
    a = np.zeros((CH + 16, CW, 3), np.float32) + np.array(METAL, np.float32)
    a += np.random.default_rng(22).normal(0, 3, (CH + 16, CW, 1))
    img = Image.fromarray(I.quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PHOTO
    ov = Image.new("RGBA", img.size)
    ImageDraw.Draw(ov).rectangle([x0 - 3, y0, x1 + 9, y1 + 10], fill=(0, 0, 0, 140))
    img.alpha_composite(ov)
    d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], fill=(244, 242, 236), outline=(170, 168, 160))
    img.alpha_composite(PHOTO_IMG, (x0, y0))
    d.rectangle([x0 - 4, y1 - 18, x0 + 58, y1 - 4], fill=(236, 210, 70), outline=(120, 100, 30))
    d.text((x0, y1 - 17), "EXHIBIT 03", font=font(8), fill=(40, 34, 20))
    return img


S4_IMG = build_s4()


def s4(t, p):
    T = CUTS[5] + t
    dy = int(round(ease(p) * 16))
    img = S4_IMG.crop((0, dy, CW, dy + CH))
    img = grade(img, 135, 250 - dy, 150, 230, amb=0.45, peak=1.05, corner=0.5)
    captions(img, T, y=32)                         # above the print, so the crowd stays readable
    return img


# ================================================================== S5 / S6 (original functions)
def s5(t, p):
    """Brody's close-up + confession: the original shot, unchanged, with only the V2 room light laid
    over it (same single overhead source, darker corners) so it cuts in with the new shots."""
    I.CLEAN = True
    img = I.s5(t + S5_SKIP, p)
    I.CLEAN = CLEAN
    img = grade(img.convert("RGBA"), 150, 120, 170, 260, amb=0.62, peak=1.04, corner=0.55)
    captions(img, CUTS[6] + t)
    return img


s6 = I.s6
DRAW = [s1a, s1b, s2a, s2b, s3, s4, s5, s6]
SHOTS = [Shot(CUTS[i + 1] - CUTS[i], f, f.__name__) for i, f in enumerate(DRAW)]

# ================================================================== audio (same takes, tighter placement)
N = int(SR * DUR)
tt = np.arange(N) / SR
put, noise, env = I.put, I.noise, I.env


def table_slam():
    """Heavier than V1: a deep body thump, the slap of card stock, the steel table ringing."""
    n = int(1.2 * SR); x = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (62 * np.exp(-x * 5) + 34) * x) * np.exp(-x * 5.5)
    slap = noise(n, 1, 2) * np.exp(-x * 55)
    ring = (np.sin(2 * np.pi * 380 * x) + 0.5 * np.sin(2 * np.pi * 921 * x) + 0.3 * np.sin(2 * np.pi * 1530 * x)) \
        * np.exp(-x * 6) * 0.14
    return ((thump * 1.0 + slap * 0.7 + ring) * 0.85).astype(np.float32)


def pen_tap(v=0.10, seed=30):
    n = int(0.04 * SR)
    return (noise(n, seed, 1) * env(n, 0.0005, 0.004) * v).astype(np.float32)


def ambience():
    room = noise(N, 2, 200) * 0.05
    hum = (np.sin(2 * np.pi * 120 * tt) * 0.010 + np.sin(2 * np.pi * 240 * tt) * 0.004).astype(np.float32)
    a = (room + hum).astype(np.float32)
    for s in np.arange(1.0, CUTS[7], 1.0):
        put(a, I.tick(), s)
    a[tt >= CUTS[7]] = 0
    return a


def sfx():
    s = np.zeros(N, np.float32)
    put(s, table_slam(), SLAM_HIT)
    put(s, pen_tap(0.10, 30), SLAM_HIT + 0.16)                             # the pen lands...
    put(s, pen_tap(0.05, 31), SLAM_HIT + 0.27)                             # ...and settles
    put(s, I.paper_slide(0.25) * 0.8, SLAM_HIT + 0.02)                     # pages shift in the folder
    put(s, I.creak(), 4.92)                                                # Brody shifts, looks away
    put(s, I.paper_slide(SLIDE[1] - SLIDE[0]), SLIDE[0])
    put(s, I.bass_hit(0.35), CUTS[5])
    put(s, I.creak(0.35, 7), CUTS[6] + 0.12)
    put(s, I.bass_hit(0.6), CUTS[7])
    return s


def drone():
    base = (np.sin(2 * np.pi * 49 * tt) + 0.6 * np.sin(2 * np.pi * 73.4 * tt + 0.4 * np.sin(2 * np.pi * 0.13 * tt))
            + 0.25 * np.sin(2 * np.pi * 98.3 * tt))
    pad = noise(N, 15, 60) * 0.5
    lvl = np.interp(tt, [0, 0.8, 2.75, 7.85, CUTS[6] - 0.7, CUTS[6] + 0.5, DUR], [0.0, 0.25, 0.45, 0.8, 0.85, 0.0, 0.0])
    return ((base * 0.05 + pad * 0.06) * lvl).astype(np.float32)


def dialogue():
    v = np.zeros(N, np.float32)
    for k, at in AT.items():
        put(v, V[k] / np.abs(V[k]).max() * 0.9, at)
    return v


def mux(video, wav, out):
    """Two-pass loudnorm (linear) to a true -14 LUFS for Reels; V1's one-pass mux landed near -17."""
    import json, subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = ("loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={input_i}:measured_TP={input_tp}:"
          "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}").format(**m)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-af", af,
                    "-shortest", "-movflags", "+faststart", out], check=True)


def mix():
    vo, amb, fx, mu = dialogue(), ambience(), sfx(), drone()
    return vo, amb, fx, mu, vo * 1.0 + amb * 0.9 + fx * 1.0 + mu * 1.0


if __name__ == "__main__":
    name = "V2_CLEAN_NO_SUBTITLES" if CLEAN else "V2"
    if "--frames" in sys.argv:                                              # QA stills only
        os.makedirs("/tmp/v2", exist_ok=True)
        for T in [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]:
            i = shot_of(T)
            sh = SHOTS[i]
            tl = T - CUTS[i]
            finish(sh.draw(tl, tl / max(1e-6, sh.seconds - 1 / 30))).save(f"/tmp/v2/f_{T:05.2f}.png")
        sys.exit()
    vo, amb, fx, mu, full = mix()
    base = os.path.join(I.OUT, f"_video_{name}.mp4")
    render(SHOTS, base, amb)
    wav = os.path.join(I.OUT, f"_{name}.wav")
    I.write_wav(wav, full)
    mux(base, wav, os.path.join(I.OUT, f"FISHWAY_THE_INTERROGATION_{name}.mp4"))
    os.remove(base); os.remove(wav)
    if not CLEAN:
        finish(s1b(1.2, 0.5)).save(os.path.join(I.OUT, "FISHWAY_THE_INTERROGATION_V2_COVER.jpg"), quality=94)
    print("done", name, DUR)
