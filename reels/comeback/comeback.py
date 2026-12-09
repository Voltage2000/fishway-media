"""FISHWAY | The Comeback - dark-mode iMessage meme, 11.5 s, 1080x1920. Rendered at 60 fps (genuine samples);
the 30 fps file is every other frame. No music (the owner adds the reference audio in Instagram Edits).

  0.0-1.0  typing dots, then Cal's message arrives
  2.0      Brody replies with a video message (no text); it starts playing at 2.5
  2.5-11.5 the video: a retired legend's comeback, shot far too seriously
           A 2.50-4.40  seated on the garage bench, head down, then looks up        (slow push-in)
           B 4.40-5.90  close-up: tightens his boot laces, two hard tugs            (push-in)
           C 5.90-7.40  close-up: lowers his brown cap on, tugs the brim            (push-in)
           D 7.40-8.90  close-up: his hand closes on the rod in the rack and lifts it (push-in)
           E 8.90-11.5  walks away toward the open garage door, backlit             (slow push)

Everything is pixel art at sprite resolution: each shot is painted on a small canvas where 1 px = 1 sprite px,
then the camera crops and scales it (nearest-neighbour up to a whole number, box filter down to the exact
size, so pixels stay square during push-ins). Brody is only ever the canonical Master Sprite Sheet V2 art
(brody_idle / brody_pump / the rear WalkRig); hands, boot and cap close-ups are cut from those sprites.

Run: python3 reels/comeback/comeback.py --still 3.0 5.0 ...   -> /tmp/e2/cb_still.png
     python3 reels/comeback/comeback.py --render                -> frames + both MP4s in library/reels/comeback/
"""
import math
import os
import subprocess
import sys

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
sys.path[:0] = [os.path.join(D, p) for p in ("../dream_rod", "../empty_spot", "../skilltree", "../../tools", "../feels_anim",
                                             "../feels_ep03", "../feels", "../feels_ep02")]

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

import dream_rod as DR                     # dark-mode iMessage pieces (bubbles, header, input bar, fonts)
import brody_dance as BD                   # canonical Brody rig (legs, poses) from the Empty Fishing Spot
import poc02 as P2                         # rear walk rig
from walkrig import Proj

W, H = 1080, 1920
FPS, DUR = 60, 11.5
NF = int(round(FPS * DUR))
OUT = os.path.join(ROOT, "library", "reels", "comeback")
FR = "/tmp/e2/cb_frames"
CAL_TEXT = "ik you said you're done with fishing this year but the steelhead are running"
T_TYPE, T_MSG, T_VID, T_PLAY = 0.25, 1.0, 2.0, 2.5
VW, VH = 760, 1100                         # the video message on screen
VX, VY = W - 40 - VW, 600
SHOT_T = [(2.5, "A"), (4.4, "B"), (5.9, "C"), (7.4, "D"), (8.9, "E")]
SPR = BD.SPR


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pace(t, a, b):
    return ease((t - a) / (b - a))


def lerp(a, b, u):
    return a + (b - a) * u


def load(n):
    return np.asarray(Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")).copy()


def rgb(a):
    return (a[..., i].astype(int) for i in range(4))


# ================================================================== canonical parts
IDLE = load("brody_idle")
PUMP = load("brody_pump")
SKIN_D = (196, 120, 80)
JACKET = [(118, 60, 0), (176, 96, 4), (226, 140, 10), (246, 176, 36)]   # shade -> light (from the sprite)
OUTL = (26, 18, 14)


def cut(a, box, keep="skin"):
    """Crop a part out of a sprite: the skin pixels in the box + the dark outline touching them."""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1].copy()
    r, g, b, al = rgb(sub)
    skin = (al > 0) & (r > 170) & (g > 95) & (r - b > 50)
    m = skin
    dark = (al > 0) & (r < 110) & (g < 80)
    m = m | (ndimage.binary_dilation(skin, iterations=1) & dark)
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        m = lab == (1 + int(np.argmax(sizes)))
    sub[~m] = 0
    ys, xs = np.nonzero(m)
    return Image.fromarray(sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def arm_piece(a, box):
    """Forearm cuff + fist cut straight out of the canonical sprite (skin + jacket + their outline)."""
    x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1].copy()
    r, g, b, al = rgb(sub)
    skin = (al > 0) & (r > 170) & (g > 95) & (r - b > 50) & ~((r > 200) & (b < 60))
    jack = (al > 0) & (r > 150) & (g > 70) & (b < 70)
    keep = skin | jack
    dark = (al > 0) & (r < 110) & (g < 90) & (b < 90)
    m = keep | (ndimage.binary_dilation(keep, iterations=1) & dark)
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
    m = lab == (1 + int(np.argmax(sizes)))
    sub[~m] = 0
    ys, xs = np.nonzero(m)
    return Image.fromarray(sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


ARM_R = arm_piece(IDLE, (72, 84, 97, 124))     # his right forearm + fist (screen right), cuff on top
ARM_L = arm_piece(IDLE, (8, 86, 40, 124))      # his left forearm + fist


def sleeve(d, a, b, far_a, far_b):
    """Jacket sleeve as a quad: (a, b) is the cuff's top edge, (far_a, far_b) runs off frame. Sprite colours."""
    d.polygon([a, b, far_b, far_a], fill=(244, 156, 2), outline=(10, 4, 2))
    k = 0.3
    sa = (a[0] + (b[0] - a[0]) * (1 - k), a[1] + (b[1] - a[1]) * (1 - k))
    sfa = (far_a[0] + (far_b[0] - far_a[0]) * (1 - k), far_a[1] + (far_b[1] - far_a[1]) * (1 - k))
    d.polygon([sa, b, far_b, sfa], fill=(186, 92, 2))
    d.line([b, far_b], fill=(10, 4, 2))
    d.line([a, far_a], fill=(10, 4, 2))


# serious face: the grin is painted over with beard and closed into a flat line; lids can lower (focus / blink)
EYES = ((53, 59), (67, 73))                       # eye columns in brody_idle; eye rows 36-41


def serious(a, lids=0.0):
    a = a.copy()
    beard = np.array(a[57, 60, :3], int)
    reg = a[49:57, 54:72]
    lum = reg[..., :3].astype(int).sum(-1)
    off = (reg[..., 3] > 0) & (np.abs(lum - beard.sum()) > 60)
    reg[off, :3] = beard
    a[52, 57:69, :3] = (34, 18, 12)                                       # set jaw: one flat dark line
    a[53, 58:68, :3] = (58, 36, 24)
    skin = tuple(int(v) for v in a[44, 62, :3])
    if lids > 0.2:
        for x0, x1 in EYES:
            y1 = 39 if lids < 0.8 else 42
            reg = a[36:y1, x0:x1]
            reg[reg[..., 3] > 0, :3] = skin
            a[y1 - 1 if lids < 0.8 else 40, x0:x1, :3] = (34, 20, 14)
    return a


def add_pose(name, arr):
    up = np.where(BD._leg_mask(arr)[..., None], 0, arr).astype(np.uint8)
    up = BD._main_only(BD._tidy_upper(up, "brody_idle"))
    BD.POSES[name] = (up, BD.POSES["brody_idle"][1], BD.POSES["brody_idle"][2])


add_pose("serious", serious(IDLE))
add_pose("serious_half", serious(IDLE, 0.5))
add_pose("serious_shut", serious(IDLE, 1.0))


# ================================================================== light + camera
def light(img, spots, ambient=0.42, levels=None):
    """Cinematic light on a sprite-res canvas: warm/cool pools over a dark ambient. spots: (x, y, rx, ry, rgb, gain)."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    hh, ww = a.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww]
    k = np.full((hh, ww, 3), ambient, np.float32)
    for x, y, rx, ry, col, gain in spots:
        r = np.sqrt(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2)
        fall = np.clip(1 - r, 0, 1) ** 1.6 * gain
        k += fall[..., None] * (np.array(col, np.float32) / 255.0)
    a = a * k
    v = np.sqrt(((xx - ww / 2) / (ww * 0.7)) ** 2 + ((yy - hh / 2) / (hh * 0.7)) ** 2)   # vignette
    a *= np.clip(1.15 - 0.55 * v, 0.45, 1.0)[..., None]
    a = np.clip(a, 0, 255)
    if levels:
        a = np.round(a / levels) * levels
    out = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
    return out


def camera(canvas, cx, cy, s):
    """Crop the sprite-res canvas around (cx, cy) at s output px per canvas px -> VW x VH."""
    vw, vh = VW / s, VH / s
    x0, y0 = cx - vw / 2, cy - vh / 2
    n = int(math.ceil(s))
    ix0, iy0 = int(math.floor(x0)), int(math.floor(y0))
    ix1, iy1 = int(math.ceil(x0 + vw)) + 1, int(math.ceil(y0 + vh)) + 1
    crop = canvas.crop((ix0, iy0, ix1, iy1)).convert("RGB")
    big = crop.resize((crop.width * n, crop.height * n), Image.NEAREST)
    fx, fy = (x0 - ix0) * n, (y0 - iy0) * n
    big = big.crop((int(round(fx)), int(round(fy)), int(round(fx + vw * n)), int(round(fy + vh * n))))
    if n == s:
        return big.resize((VW, VH), Image.NEAREST)
    return big.resize((VW, VH), Image.BOX)


def motes(d, t, box, n, col, seed):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        px, py, sp, ph = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(1.5, 4), rng.uniform(0, 6.28)
        x = x0 + (px - x0 + 2 * math.sin(t * 0.7 + ph)) % (x1 - x0)
        y = y0 + (py - y0 - sp * t) % (y1 - y0)
        a = int(110 + 90 * math.sin(t * 2 + ph))
        d.point((x, y), fill=col + (max(30, a),))


# ================================================================== the garage set (sprite px)
GW, GH = 260, 360
FLOOR_Y = 268


def garage_base():
    img = Image.new("RGBA", (GW, GH), (40, 36, 42, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, FLOOR_Y, 9):                                         # wall siding
        d.line([(0, y), (GW, y)], fill=(34, 31, 37))
    for y in range(FLOOR_Y, GH):                                           # concrete floor, a touch lighter near the wall
        c = int(62 - (y - FLOOR_Y) * 0.06)
        d.line([(0, y), (GW, y)], fill=(c, c - 2, c - 3))
    d.line([(0, FLOOR_Y), (GW, FLOOR_Y)], fill=(24, 22, 26), width=2)
    rng = np.random.default_rng(4)
    for _ in range(60):
        x, y = rng.uniform(0, GW), rng.uniform(FLOOR_Y + 4, GH)
        d.point((x, y), fill=(50, 48, 50))
    d.line([(40, 300), (70, 312), (78, 340)], fill=(46, 44, 46))           # crack
    # pegboard + tools (right)
    d.rectangle([170, 96, 250, 200], fill=(86, 64, 48), outline=(30, 22, 18))
    for yy in range(100, 198, 6):
        for xx in range(174, 248, 6):
            d.point((xx, yy), fill=(58, 44, 34))
    d.rectangle([186, 110, 190, 150], fill=(150, 150, 156)); d.ellipse([182, 104, 194, 114], outline=(150, 150, 156), width=2)  # wrench
    d.line([(206, 112), (214, 150)], fill=(40, 40, 46), width=3); d.line([(214, 112), (206, 150)], fill=(40, 40, 46), width=3)  # pliers
    d.ellipse([202, 106, 210, 114], outline=(220, 96, 46), width=2); d.ellipse([210, 106, 218, 114], outline=(220, 96, 46), width=2)
    for k in range(3):                                                     # spools
        cx = 230 + (k % 2) * 10
        cy = 116 + k * 22
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=[(80, 150, 120), (200, 190, 170), (220, 110, 60)][k], outline=(20, 20, 22))
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(36, 36, 40))
    d.ellipse([184, 160, 212, 194], outline=(30, 30, 32), width=2)        # spare net hoop
    # shelf with tackle boxes (left)
    d.rectangle([8, 120, 70, 124], fill=(96, 70, 50), outline=(30, 22, 18))
    d.rectangle([12, 100, 40, 120], fill=(120, 140, 150), outline=(36, 42, 48))
    d.rectangle([42, 106, 66, 120], fill=(60, 120, 96), outline=(20, 40, 32))
    # trophy on the shelf: the "retired legend" (generic cup, no text)
    d.polygon([(50, 92), (60, 92), (58, 100), (52, 100)], fill=(214, 170, 60), outline=(90, 64, 20))
    d.rectangle([53, 100, 57, 104], fill=(170, 130, 40)); d.rectangle([50, 104, 60, 106], fill=(110, 80, 40))
    # rod rack (left wall)
    for k, x in enumerate((14, 24, 34)):
        d.line([(x, 150), (x + 2, 266)], fill=(22, 18, 18), width=2)
        d.rectangle([x + 1, 232, x + 3, 252], fill=(150, 108, 66))
        d.rectangle([x - 2, 240, x + 1, 245], fill=(52, 52, 58))
    d.rectangle([6, 160, 44, 163], fill=(96, 70, 50))
    # the work lamp hanging over the bench
    d.line([(130, 0), (130, 40)], fill=(20, 18, 20))
    d.polygon([(118, 40), (142, 40), (148, 52), (112, 52)], fill=(52, 70, 60), outline=(20, 24, 22))
    d.ellipse([124, 50, 136, 56], fill=(255, 236, 190))
    return img


def bench(d, x0, x1, y):
    d.rectangle([x0, y, x1, y + 6], fill=(126, 88, 56), outline=(36, 24, 16))
    d.line([(x0 + 1, y + 1), (x1 - 1, y + 1)], fill=(156, 114, 76))
    for x in (x0 + 6, x1 - 9):
        d.rectangle([x, y + 7, x + 4, FLOOR_Y + 70], fill=(96, 66, 42), outline=(36, 24, 16))


GARAGE = garage_base()


def put(canvas, spr, x, y):
    canvas.alpha_composite(spr, (int(x), int(y))) if x >= 0 and y >= 0 else _clip(canvas, spr, int(x), int(y))


def _clip(canvas, spr, x, y):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(canvas.width, x + spr.width), min(canvas.height, y + spr.height)
    if x1 > x0 and y1 > y0:
        canvas.alpha_composite(spr.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def shadow(canvas, cx, cy, rx, ry, a=110):
    lay = Image.new("RGBA", canvas.size)
    ImageDraw.Draw(lay).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(10, 8, 8, a))
    canvas.alpha_composite(lay)


LAMP = (130, 64, 120, 150, (255, 210, 140), 1.25)


# ------------------------------------------------------------------ A: on the bench
def shot_a(t):
    u = (t - 2.5) / 1.9
    img = GARAGE.copy()
    d = ImageDraw.Draw(img)
    bx, feet = 128, FLOOR_Y + 66
    bench(d, 70, 186, feet - 46)
    shadow(img, bx, feet, 46, 5)
    breath = 1 if math.sin(2 * math.pi * (t - 2.5) / 1.5) > 0.3 else 0
    pose = "serious_half" if u < 0.62 else ("serious_shut" if 0.8 < u < 0.84 else "serious")   # eyes down, looks up, blinks
    nod = 2 if u < 0.62 else int(round(2 * (1 - pace(u, 0.62, 0.74))))
    can, (fx, fy) = BD.rig(pose, squat=22, kneeL=5, kneeR=5, head=0.0)
    a = np.asarray(can).copy()
    if breath or nod:                                                   # rows above the waist: breathing; head: nod
        top = a[:BD.OY + BD.HIP + 22 - 2].copy()
        a[:BD.OY + BD.HIP + 22 - 2] = 0
        a[:BD.OY + BD.HIP + 22 - 2 - breath] = top[breath:] if breath else top
        if nod:
            neck = BD.OY + BD.NECK + 22 - breath
            head = a[:neck].copy()
            a[:neck] = 0
            a[nod:neck + nod] = np.where(head[..., 3:4] > 0, head, a[nod:neck + nod])
            a[neck:neck + nod] = np.where(a[neck:neck + nod, ..., 3:4] > 0, a[neck:neck + nod], head[neck - nod:neck])
    can = Image.fromarray(a)
    put(img, can, bx - fx, feet - fy)
    img = light(img, [LAMP, (30, 200, 80, 140, (120, 140, 200), 0.35)], ambient=0.44)
    motes(ImageDraw.Draw(img), t, (96, 56, 166, 200), 26, (255, 224, 170), 1)
    return camera(img, 128, 205 - 8 * ease(u), lerp(3.3, 3.9, ease(u)))


# ------------------------------------------------------------------ B: boot laces
BOOT_BOX = (0, 108, 94, 151)                       # both lower legs + boots from the canonical legs


def boot_sprite():
    a = BD.LEGS.copy()
    x0, y0, x1, y1 = BOOT_BOX
    sub = a[y0:y1, x0:x1].copy()
    sub[:, :10] = 0                                # (drop the rod-butt pixels at the far left)
    return Image.fromarray(sub)


BOOT = boot_sprite()
LACE = (232, 218, 186)


def shot_b(t):
    u = (t - 4.4) / 1.5
    cw, ch = 120, 210
    img = Image.new("RGBA", (cw, ch), (56, 54, 56, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, 92):
        d.line([(0, y), (cw, y)], fill=(38, 34, 40))
    d.line([(0, 92), (cw, 92)], fill=(22, 20, 24), width=2)
    for yy in range(96, ch, 7):
        d.line([(0, yy), (cw, yy)], fill=(52, 50, 52))
    d.rectangle([92, 50, 98, 94], fill=(96, 66, 42), outline=(36, 24, 16))  # bench leg behind
    bx, by = 13, 120
    shadow(img, bx + 50, by + BOOT.height - 1, 46, 3, 150)
    tug = max(math.exp(-((u - 0.34) / 0.05) ** 2), math.exp(-((u - 0.64) / 0.05) ** 2))   # two hard tugs
    squash = 1 if tug > 0.6 else 0                 # the boot sinks a pixel on each pull
    img.alpha_composite(BOOT, (bx, by + squash))
    d = ImageDraw.Draw(img)
    # laces on the boot tongue: three crossings, tightening (rows close up) on each tug
    tx, ty = bx + 32, by + 32 + squash
    gap = 3 if tug < 0.5 else 2
    rows = [ty - i * gap for i in range(3)]
    for i in range(2):
        d.line([(tx - 3, rows[i]), (tx + 3, rows[i + 1])], fill=LACE)
        d.line([(tx + 3, rows[i]), (tx - 3, rows[i + 1])], fill=LACE)
    for y in rows:
        d.point((tx - 4, y), fill=(30, 22, 16)); d.point((tx + 4, y), fill=(30, 22, 16))
    # the two lace ends run up to his fists
    lift = 6 * pace(u, 0.0, 0.22) + 4 * tug
    spread = 3 * tug
    hl = (tx - 14 - spread, ty - 14 - lift)        # fist positions (bottom-centre of the fist)
    hr = (tx + 14 + spread, ty - 14 - lift)
    top = rows[-1]
    sag = 0 if tug > 0.4 else 3
    d.line([(tx - 3, top), ((tx - 3 + hl[0]) / 2, (top + hl[1]) / 2 + sag), (hl[0] + 4, hl[1] - 3)], fill=LACE)
    d.line([(tx + 3, top), ((tx + 3 + hr[0]) / 2, (top + hr[1]) / 2 + sag), (hr[0] - 4, hr[1] - 3)], fill=LACE)
    for arm, (hx, hy), off in ((ARM_L, hl, -12), (ARM_R, hr, 12)):
        ax, ay = int(hx - arm.width / 2), int(hy - arm.height)
        sleeve(d, (ax + 1, ay + 1), (ax + arm.width - 2, ay + 1), (ax + 1 + off, -4), (ax + arm.width - 2 + off, -4))
        img.alpha_composite(arm, (ax, ay))
    img = light(img, [(62, 70, 90, 120, (255, 210, 140), 1.2)], ambient=0.42)
    motes(ImageDraw.Draw(img), t, (10, 10, 110, 110), 14, (255, 224, 170), 2)
    return camera(img, 48, 112 + 2 * ease(u), lerp(7.0, 7.8, ease(u)))


# ------------------------------------------------------------------ C: the cap
HEAD = IDLE[0:96, 16:97].copy()                   # head + shoulders of brody_idle (cols 16-96)
HEAD[:56, :14] = 0                                 # drop the pack / rod tips behind his left shoulder
CAP_Y = 35                                         # rows above this line belong to the cap (brim included)


def cap_layers():
    a = HEAD.copy()
    r, g, b, al = rgb(a)
    capm = np.zeros(a.shape[:2], bool)
    capm[:CAP_Y] = al[:CAP_Y] > 0
    cap = np.where(capm[..., None], a, 0).astype(np.uint8)
    rest = np.where(capm[..., None], 0, a).astype(np.uint8)
    # hair dome under the cap (only seen while the cap is lifted)
    hair = Image.new("RGBA", (a.shape[1], a.shape[0]))
    hd = ImageDraw.Draw(hair)
    cols = np.nonzero(al[CAP_Y - 1] > 0)[0]
    x0, x1 = cols.min() + 4, cols.max() - 10
    hd.ellipse([x0, CAP_Y - 20, x1, CAP_Y + 14], fill=(62, 38, 26), outline=OUTL)
    for k in range(6):
        hd.line([(x0 + 6 + k * 6, CAP_Y - 14 + (k % 2) * 2), (x0 + 10 + k * 6, CAP_Y - 4)], fill=(86, 56, 38))
    return Image.fromarray(cap), Image.fromarray(rest), hair


CAP, NOCAP, HAIR = cap_layers()
SERIOUS_HEAD = serious(IDLE)[0:96, 16:97]
SERIOUS_HEAD[:56, :14] = 0


def shot_c(t):
    u = (t - 5.9) / 1.5
    cw, ch = 110, 160
    img = Image.new("RGBA", (cw, ch), (40, 36, 42, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, ch, 9):
        d.line([(0, y), (cw, y)], fill=(34, 31, 37))
    d.rectangle([84, 30, 110, 92], fill=(86, 64, 48), outline=(30, 22, 18))   # pegboard edge behind
    hx, hy = 14, 52
    face = Image.fromarray(np.where(np.asarray(NOCAP)[..., 3:4] > 0, SERIOUS_HEAD, 0).astype(np.uint8))
    img.alpha_composite(HAIR, (hx, hy))
    img.alpha_composite(face, (hx, hy))
    lift = 7 * (1 - pace(u, 0.12, 0.55))                                 # lowers it on ...
    press = 1 if 0.55 < u < 0.62 else 0                                   # ... presses it down ...
    tilt = -4 * math.exp(-((u - 0.72) / 0.06) ** 2)                       # ... and tugs the brim
    cap = CAP.rotate(tilt, resample=Image.NEAREST, center=(40, CAP_Y)) if tilt < -0.5 else CAP
    img.alpha_composite(cap, (hx, int(hy - lift + press)))
    away = pace(u, 0.82, 1.0)                                             # hands drop away at the end
    by = hy - lift + press + CAP_Y - 2 + 46 * away                        # fists grip the brim edge (cap's lower rim)
    from PIL import ImageOps
    for arm, cx, off in ((ImageOps.flip(ARM_L), hx + 18, -10), (ImageOps.flip(ARM_R), hx + 70, 10)):
        ax, ay = int(cx - arm.width / 2), int(by - 6 + (2 if (tilt < -1 and off > 0) else 0))
        yb = ay + arm.height - 2
        sleeve(d, (ax + 1, yb), (ax + arm.width - 2, yb), (ax + 1 + off, ch + 4), (ax + arm.width - 2 + off, ch + 4))
        img.alpha_composite(arm, (ax, ay))
    img = light(img, [(70, 30, 100, 90, (255, 210, 140), 1.15), (0, 70, 40, 90, (140, 160, 220), 0.4)], ambient=0.36)
    if u > 0.8:                                                           # a glint across the cap patch
        k = (u - 0.8) / 0.2
        gd = ImageDraw.Draw(img, "RGBA")
        gx = hx + 30 + 30 * k
        gd.line([(gx, hy + 6), (gx + 3, hy + 2)], fill=(255, 250, 230, int(220 * (1 - abs(2 * k - 1)))), width=2)
    return camera(img, 54, 82 - 4 * ease(u), lerp(7.0, 7.9, ease(u)))


# ------------------------------------------------------------------ D: the rod
def shot_d(t):
    u = (t - 7.4) / 1.5
    cw, ch = 110, 160
    img = Image.new("RGBA", (cw, ch), (40, 36, 42, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, ch, 9):
        d.line([(0, y), (cw, y)], fill=(34, 31, 37))
    d.rectangle([0, 66, cw, 70], fill=(96, 70, 50), outline=(30, 22, 18))   # rack bar
    for x in (18, 30):                                                        # the other rods, out of focus behind
        d.line([(x, 0), (x + 2, ch)], fill=(26, 22, 22), width=2)
    rise = 7 * pace(u, 0.5, 0.75) + 2 * math.sin(math.pi * pace(u, 0.75, 1.0))
    rx = 58
    top, bot = -10 - rise, 150 - rise
    d.line([(rx, top), (rx + 2, bot)], fill=(24, 20, 20), width=3)          # blank
    d.line([(rx + 1, top), (rx + 3, bot)], fill=(70, 56, 46))
    gy0, gy1 = 96 - rise, 132 - rise
    d.rectangle([rx - 1, gy0, rx + 4, gy1], fill=(158, 112, 66), outline=(60, 40, 24))   # cork grip
    for yy in range(int(gy0) + 3, int(gy1), 4):
        d.line([(rx, yy), (rx + 3, yy)], fill=(136, 94, 54))
    d.ellipse([rx - 9, gy1 - 18, rx + 1, gy1 - 6], fill=(52, 52, 58), outline=(16, 16, 18))   # centrepin reel
    d.ellipse([rx - 6, gy1 - 15, rx - 2, gy1 - 9], fill=(150, 150, 158))
    for gy in (20, 50):
        d.point((rx - 1, gy - rise), fill=(210, 210, 216))
    # his fist comes in from the right, closes on the cork and lifts the rod off the rack
    reach = pace(u, 0.05, 0.45)
    arm = ARM_R.rotate(-90, expand=True)                                  # cuff to the right, fist to the left
    hxp = lerp(cw + 4, rx - 4, reach)                                     # fist's left edge
    hyp = 108 - rise - arm.height / 2
    ax, ay = int(hxp), int(hyp)
    xr = ax + arm.width - 2
    sleeve(d, (xr, ay + 1), (xr, ay + arm.height - 2), (cw + 30, ay - 6), (cw + 30, ay + arm.height + 8))
    img.alpha_composite(arm, (ax, ay))
    if u > 0.45:                                                          # cork shows above and below the grip
        d.rectangle([rx - 1, gy0, rx + 4, ay - 1], fill=(158, 112, 66), outline=(60, 40, 24))
    img = light(img, [(70, 90, 80, 110, (255, 210, 140), 1.2)], ambient=0.42)
    if u > 0.75:                                                          # light runs up the blank
        k = (u - 0.75) / 0.25
        gd = ImageDraw.Draw(img, "RGBA")
        gy = lerp(gy0 - 6, -10, k)
        gd.line([(rx + 1, gy), (rx + 1, gy - 10)], fill=(255, 246, 220, int(230 * (1 - k))), width=1)
    dust = ImageDraw.Draw(img, "RGBA")
    if u > 0.5:                                                           # dust shaken off the rack
        rng = np.random.default_rng(9)
        for i in range(10):
            px, sp = rng.uniform(40, 80), rng.uniform(20, 50)
            py = 66 + sp * (u - 0.5) * 3
            dust.point((px + 3 * math.sin(i + u * 6), py), fill=(220, 200, 170, int(180 * (1 - u))))
    return camera(img, 62, 92 - 6 * ease(u), lerp(6.8, 7.6, ease(u)))


# ------------------------------------------------------------------ E: walk to the open door
def _rigid_pack(rig):
    m = rig.m
    if "pack" in m:
        m["torso"] = m["torso"] | m.pop("pack") | m.pop("gear", np.zeros_like(m["torso"]))
    rig.sh_tilt = rig.hip_tilt = 0
    rig.L = dict(rig.L, hem=(0, 0))


_rigid_pack(P2.RIG_BRO)
STRIDE = 2 * P2.RIG_BRO.step
RIG_SCALE = 151.0 / 205.0                          # rear rig sprite -> canonical sprite pixels


def door_set():
    img = Image.new("RGBA", (GW, GH), (30, 28, 34, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, 300, 9):
        d.line([(0, y), (GW, y)], fill=(26, 24, 30))
    # open garage door: daylight
    door = (52, 70, 208, 262)
    sky = Image.new("RGBA", (door[2] - door[0], door[3] - door[1]))
    sd = ImageDraw.Draw(sky)
    for y in range(sky.height):
        u = y / sky.height
        sd.line([(0, y), (sky.width, y)], fill=(int(lerp(236, 255, u)), int(lerp(224, 236, u)), int(lerp(200, 196, u))))
    sd.polygon([(0, 150), (30, 138), (70, 146), (110, 134), (156, 144), (156, 192), (0, 192)], fill=(176, 150, 110))   # driveway trees, bleached
    img.alpha_composite(sky, door[:2])
    d.rectangle([door[0] - 4, door[1] - 10, door[2] + 4, door[1]], fill=(58, 56, 62), outline=(20, 18, 22))   # rolled-up door
    d.rectangle([door[0] - 6, door[1], door[0] - 1, door[3]], fill=(46, 44, 50))
    d.rectangle([door[2] + 1, door[1], door[2] + 6, door[3]], fill=(46, 44, 50))
    for y in range(262, GH):                                              # floor, lit from the door
        c = int(70 - (y - 262) * 0.08)
        d.line([(0, y), (GW, y)], fill=(c, c - 2, c - 4))
    d.polygon([(52, 262), (208, 262), (250, GH), (10, GH)], fill=(92, 88, 82))   # light spilling in on the floor
    d.rectangle([4, 120, 40, 124], fill=(96, 70, 50))
    for x in (8, 18, 28):
        d.line([(x, 130), (x + 2, 262)], fill=(22, 18, 18), width=2)      # empty slot in the rack is his rod
    return img, door


DOOR_SET, DOOR = door_set()


def shot_e(t):
    u = (t - 8.9) / 2.6
    img = DOOR_SET.copy()
    walked = 1.15 * max(0.0, t - 9.05)                                    # m walked (starts after a beat)
    dist = 2.2 + walked                                                    # distance from camera (m)
    sc = RIG_SCALE * 2.2 / dist * 1.05
    ph = (walked / STRIDE) % 1
    spr, anchor, feet, hands, info = P2.RIG_BRO.frame(ph, Proj())
    a = np.asarray(spr).astype(np.float32)                                 # backlit: dark body, warm rim
    al = a[..., 3] > 0
    edge = al & ~ndimage.binary_erosion(al, iterations=2)
    body = a[..., :3] * 0.38 + np.array([6, 6, 10])
    rim = np.array([255, 226, 170]) * 0.85 + a[..., :3] * 0.15
    a[..., :3] = np.where(edge[..., None], rim, body)
    spr = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    n = 2
    big = spr.resize((spr.width * n, spr.height * n), Image.NEAREST).convert("RGBa")
    sm = big.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BOX).convert("RGBA")
    fy = 352 - (352 - 262) * (1 - 2.2 / dist) * 1.25                       # feet climb toward the door line
    fx = 130
    ax, ay = anchor[0] * sc, anchor[1] * sc
    shadow(img, fx, fy + 6 * sc, 22 * sc * 1.6, 3, 90)
    _clip(img, sm, int(fx - ax), int(fy - ay))
    img = light(img, [(130, 180, 170, 200, (255, 236, 200), 1.3), (130, 330, 140, 90, (255, 230, 190), 0.5)], ambient=0.42)
    motes(ImageDraw.Draw(img), t, (50, 70, 210, 262), 40, (255, 246, 220), 3)
    end = pace(t, 11.0, 11.5)                                             # last half second: the light swallows him
    if end > 0:
        a = np.asarray(img).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - 0.35 * end) + np.array([255, 240, 214]) * 0.35 * end
        img = Image.fromarray(a.astype(np.uint8))
    return camera(img, 130, 180 - 6 * ease(u), lerp(3.05, 3.3, ease(u)))


SHOTS = {"A": shot_a, "B": shot_b, "C": shot_c, "D": shot_d, "E": shot_e}


def video_frame(t):
    name = "A"
    for t0, n in SHOT_T:
        if t >= t0:
            name = n
    return SHOTS[name](max(t, 2.5))


# ================================================================== the iMessage screen
F_TEXT = DR.F_TEXT
LINE_H = 58
MAXW = 700


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if font.getlength(nxt) <= maxw:
            cur = nxt
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def text_bubble_ml(text):
    lines = wrap(text, F_TEXT, MAXW - 68)
    pad_x, pad_y = 34, 22
    w = int(max(F_TEXT.getlength(l) for l in lines) + 2 * pad_x)
    h = len(lines) * LINE_H + 2 * pad_y - 6
    m = DR.bubble_mask(w, h, "left")
    tile = Image.new("RGBA", m.size, DR.GREY + (0,))
    tile.putalpha(m)
    d = ImageDraw.Draw(tile)
    for i, l in enumerate(lines):
        d.text((30 + pad_x, pad_y - 6 + i * LINE_H), l, font=F_TEXT, fill=(255, 255, 255))
    return tile


def typing_bubble(t):
    m = DR.bubble_mask(150, 92, "left")
    tile = Image.new("RGBA", m.size, DR.GREY + (0,))
    tile.putalpha(m)
    d = ImageDraw.Draw(tile)
    for i in range(3):
        k = 0.5 + 0.5 * math.sin(t * 9 - i * 0.9)
        c = int(110 + 80 * k)
        d.ellipse([30 + 36 + i * 26 - 9, 46 - 9, 30 + 36 + i * 26 + 9, 46 + 9], fill=(c, c, c + 4))
    return tile


def cal_avatar():
    im = Image.new("RGB", (124, 124))
    gd = ImageDraw.Draw(im)
    for y in range(124):
        c = int(160 - y * 0.55)
        gd.line([(0, y), (124, y)], fill=(c, c, c + 4))
    m = Image.new("L", (248, 248), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 248, 248], fill=255)
    im.putalpha(m.resize((124, 124), Image.LANCZOS))
    d = ImageDraw.Draw(im)
    d.text((62 - DR.F_AV.getlength("C") / 2, 26), "C", font=DR.F_AV, fill=(255, 255, 255))
    return im


DR.CONTACT = "Cal"
DR.AVATAR = cal_avatar()
MSG = text_bubble_ml(CAL_TEXT)
INPUT_Y = H - DR.INPUT.height - 40
R_VID = 36
VMASK = Image.new("L", (VW * 2, VH * 2), 0)
ImageDraw.Draw(VMASK).rounded_rectangle([0, 0, VW * 2 - 1, VH * 2 - 1], R_VID * 2, fill=255)
VMASK = VMASK.resize((VW, VH), Image.LANCZOS)
F_SMALL = DR.F_SMALL


def play_icon(img, k):
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    cx, cy, r = VX + VW // 2, VY + VH // 2, 64
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(30, 30, 32, int(150 * k)))
    d.polygon([(cx - 20, cy - 32), (cx - 20, cy + 32), (cx + 34, cy)], fill=(255, 255, 255, int(235 * k)))
    img.alpha_composite(lay)


def speaker_icon(img):
    d = ImageDraw.Draw(img, "RGBA")
    x, y = VX + 26, VY + 26
    d.rounded_rectangle([x - 8, y - 8, x + 52, y + 44], 16, fill=(20, 20, 22, 150))
    d.polygon([(x + 4, y + 10), (x + 14, y + 10), (x + 26, y), (x + 26, y + 36), (x + 14, y + 26), (x + 4, y + 26)], fill=(255, 255, 255, 230))
    for r in (10, 18):
        d.arc([x + 22 - r, y + 18 - r, x + 22 + r, y + 18 + r], -50, 50, fill=(255, 255, 255, 230), width=3)


def screen(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    lab = "Today 1:51 PM"
    d.text((W / 2 - F_SMALL.getlength(lab) / 2, 326), lab, font=F_SMALL, fill=(142, 142, 147))
    my = 380
    if T_TYPE <= t < T_MSG:
        k = ease((t - T_TYPE) / 0.2)
        tb = typing_bubble(t)
        _fade_paste(img, tb, DR.MARGIN_L - 30, my, k)
    if t >= T_MSG:
        k = ease((t - T_MSG) / 0.25)
        s = 0.9 + 0.1 * k
        tile = MSG.resize((int(MSG.width * s), int(MSG.height * s)), Image.LANCZOS) if s < 0.999 else MSG
        _fade_paste(img, tile, DR.MARGIN_L - 30, my + int((1 - k) * 20), k)
    if t >= T_VID:
        k = ease((t - T_VID) / 0.3)
        frame = video_frame(t if t >= T_PLAY else 2.5).convert("RGBA")
        if t < T_PLAY + 0.15:                                             # poster frame, dimmed, before it plays
            frame = Image.blend(frame, Image.new("RGBA", frame.size, (0, 0, 0, 255)), 0.25)
        frame.putalpha(VMASK)
        y = VY + int((1 - k) * 60)
        _fade_paste(img, frame, VX, y, k)
        if t < T_PLAY + 0.3:
            play_icon(img, k * (1 - ease((t - T_PLAY) / 0.3)))
        elif k >= 1:
            speaker_icon(img)
        lab = "Delivered"
        dd = ImageDraw.Draw(img)
        dd.text((W - DR.MARGIN_R - F_SMALL.getlength(lab) - 4, VY + VH + 8), lab, font=F_SMALL, fill=(142, 142, 147, int(255 * k)))
    img = DR.header(img.convert("RGB")).convert("RGBA")
    img.paste(DR.INPUT, (0, INPUT_Y), DR.INPUT)
    return img.convert("RGB")


def _fade_paste(img, tile, x, y, k):
    if k < 1:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * k)))
    img.alpha_composite(tile, (int(x), int(y)))


# ================================================================== audio: light foley (no music)
SR = 48000


def sound():
    n = int(SR * DUR)
    a = np.zeros(n)
    rng = np.random.default_rng(5)

    def add(x, at, g=1.0):
        s = int(at * SR)
        e = min(n, s + len(x))
        if 0 <= s < n:
            a[s:e] += g * x[:e - s]

    def tone(f, dur, decay):
        tt = np.arange(int(SR * dur)) / SR
        return np.sin(2 * np.pi * f * tt) * np.exp(-tt * decay)

    def noise(dur, decay, smooth=1):
        x = rng.standard_normal(int(SR * dur))
        if smooth > 1:
            x = np.convolve(x, np.ones(smooth) / smooth, "same")
        return x * np.exp(-np.arange(len(x)) / SR * decay)

    add(tone(880, 0.25, 14) + 0.5 * np.pad(tone(1320, 0.2, 18), (0, 2400)), T_MSG, 0.18)        # generic receive pop
    add(noise(0.25, 16, 30), T_VID, 0.08)                                     # send swoosh
    room = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same")
    a[int(T_PLAY * SR):] += room[int(T_PLAY * SR):] / (np.abs(room).max() + 1e-9) * 0.03   # garage room tone
    for u in (0.32, 0.62):                                                    # lace tugs
        add(noise(0.08, 50, 3), 4.4 + u * 1.5, 0.22)
    add(noise(0.12, 30, 12), 5.9 + 0.58 * 1.5, 0.2)                           # cap pressed on
    add(tone(2400, 0.4, 8) * 0.5, 7.4 + 0.47 * 1.5, 0.16); add(noise(0.05, 80, 2), 7.4 + 0.47 * 1.5, 0.16)  # grip: click + ring
    for k in range(4):                                                        # footsteps to the door
        add(noise(0.07, 60, 6), 9.05 + k * 0.46, 0.16 * (1 - k * 0.15))
    return np.stack([a, a], 1)


def write_wav(path, x):
    import wave
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(y.tobytes())


if __name__ == "__main__":
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        ims = [screen(T).resize((540, 960)) for T in ts]
        s = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims):
            s.paste(im, (540 * i, 0))
        s.save("/tmp/e2/cb_still.png")
        screen(ts[-1]).save("/tmp/e2/cb_still_full.png")
        print("ok")
    elif "--render" in sys.argv:
        os.makedirs(FR, exist_ok=True)
        os.makedirs(OUT, exist_ok=True)
        for i in range(NF):
            p = os.path.join(FR, f"f{i:04d}.png")
            if not os.path.exists(p):
                screen(i / FPS).save(p)
            if i % 60 == 0:
                print("frame", i, flush=True)
        write_wav("/tmp/e2/_cb.wav", sound())
        base = os.path.join(OUT, "FISHWAY_THE_COMEBACK")
        for fps, name, extra in ((60, base + "_60FPS_NO_MUSIC.mp4", []),
                                 (30, base + "_NO_MUSIC.mp4", ["-vf", "select='not(mod(n\\,2))',setpts=N/30/TB"])):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(FR, "f%04d.png"),
                            "-i", "/tmp/e2/_cb.wav", *extra, "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", name], check=True)
        print("done")
